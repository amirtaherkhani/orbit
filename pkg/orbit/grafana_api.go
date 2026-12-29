package orbit

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"strings"

	apierrors "k8s.io/apimachinery/pkg/api/errors"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/apiserver/pkg/authorization/authorizer"
	"k8s.io/apiserver/pkg/registry/rest"
	restclient "k8s.io/client-go/rest"
	cliflag "k8s.io/component-base/cli/flag"

	authlib "github.com/grafana/authlib/types"
	"github.com/grafana/grafana-app-sdk/app"
	"github.com/grafana/grafana-app-sdk/simple"

	"github.com/grafana/grafana/pkg/apimachinery/identity"
	appsdkapiserver "github.com/grafana/grafana/pkg/apiserver/appsdk"
	grafanarest "github.com/grafana/grafana/pkg/apiserver/rest"
	"github.com/grafana/grafana/pkg/infra/log"
	"github.com/grafana/grafana/pkg/orbit/apis/manifestdata"
	"github.com/grafana/grafana/pkg/orbit/apis/orbit/v0alpha1"
	"github.com/grafana/grafana/pkg/services/accesscontrol"
	"github.com/grafana/grafana/pkg/services/apiserver/appinstaller"
	"github.com/grafana/grafana/pkg/services/apiserver/endpoints/request"
	"github.com/grafana/grafana/pkg/setting"
)

var (
	_ appsdkapiserver.AppInstaller       = (*appInstaller)(nil)
	_ appinstaller.AuthorizerProvider    = (*appInstaller)(nil)
	_ appinstaller.LegacyStorageProvider = (*appInstaller)(nil)
	_ appinstaller.LegacyStatusProvider  = (*appInstaller)(nil)
)

// appInstaller puts Orbit's API, /apis/apps.orbit-lab.dev, into Grafana's API server.
// It is built like Grafana's own apps (for example pkg/registry/apps/shorturl), from
// the kinds in kinds/ and the code generated from them in apis/ (make -C pkg/orbit
// generate).
//
// It is registered through Grafana's builder.APIRegistrar, as Grafana's own API groups
// in pkg/registry/apis do, so it needs no line in a Grafana file.
type appInstaller struct {
	appsdkapiserver.AppInstaller
	storage    *lifecycleStorage
	authorizer authorizer.Authorizer
}

// apiSwitchedOn tells whether Grafana's own setting names Orbit's API (OD38):
// [grafana-apiserver] runtime_config = apps.orbit-lab.dev/v0alpha1=true.
//
// "served: false" in the manifest should be enough, but Grafana 13.4.1 enables every
// version of a registered app again (pkg/services/apiserver/service.go, where start calls
// EnableVersions), so Orbit doesn't register its app while the API is off. Nor does
// api/all=true or api/alpha=true switch it on: only its own name does.
func apiSwitchedOn(cfg *setting.Cfg) bool {
	versions := cliflag.ConfigurationMap{}
	if err := versions.Set(cfg.SectionWithEnvOverrides("grafana-apiserver").Key("runtime_config").String()); err != nil {
		return false // Grafana's API server reports the error and doesn't start
	}
	return versions[v0alpha1.GroupVersion.String()] == "true"
}

func newAppInstaller(lifecycles *lifecycleService, namespacer request.NamespaceMapper, access accesscontrol.AccessControl) (*appInstaller, error) {
	logger := log.New("orbit.api")
	manifest := manifestdata.LocalManifest()
	newApp := func(cfg app.Config) (app.App, error) { return newLifecycleApp(cfg, lifecycles, logger) }
	installer, err := appsdkapiserver.NewDefaultAppInstaller(
		simple.NewAppProvider(manifest, nil, newApp),
		app.Config{
			KubeConfig:   restclient.Config{}, // Grafana sets it when it starts the app
			ManifestData: *manifest.ManifestData,
		},
		manifestdata.NewGoTypeAssociator(),
	)
	if err != nil {
		return nil, err
	}
	return &appInstaller{
		AppInstaller: installer,
		storage:      newLifecycleStorage(lifecycles, namespacer, logger),
		authorizer:   newAuthorizer(access),
	}, nil
}

// GetAuthorizer implements appinstaller.AuthorizerProvider: Grafana's RBAC decides, with
// the actions in grafana_access.go.
func (i *appInstaller) GetAuthorizer() authorizer.Authorizer { return i.authorizer }

// GetLegacyStorage implements appinstaller.LegacyStorageProvider. Orbit's data stays in
// orbit_app_lifecycle (OD38), so every version of the resource gets Orbit's own storage:
// where this returns nil, Grafana stores the data in its unified storage instead.
func (i *appInstaller) GetLegacyStorage(gvr schema.GroupVersionResource) grafanarest.Storage {
	if gvr.GroupResource() != groupResource {
		return nil
	}
	return i.storage
}

// GetLegacyStatus implements appinstaller.LegacyStatusProvider. Without it, Grafana leaves
// a status route in place that writes to its unified storage.
func (i *appInstaller) GetLegacyStatus(_ schema.GroupVersionResource, _ *appsdkapiserver.StatusREST) rest.Storage {
	return &lifecycleStatus{storage: i.storage}
}

func newLifecycleApp(cfg app.Config, lifecycles *lifecycleService, logger log.Logger) (app.App, error) {
	a, err := simple.NewApp(simple.AppConfig{
		Name:       cfg.ManifestData.AppName,
		KubeConfig: cfg.KubeConfig,
		ManagedKinds: []simple.AppManagedKind{{
			Kind: v0alpha1.AppLifecycleKind(),
			CustomRoutes: simple.AppCustomRouteHandlers{
				{Method: http.MethodPost, Path: "accept"}: acceptHandler(lifecycles, logger),
			},
		}},
	})
	if err != nil {
		return nil, err
	}
	if err := a.ValidateManifest(cfg.ManifestData); err != nil {
		return nil, err
	}
	return a, nil
}

// acceptHandler answers POST …/applifecycles/<plugin-id>/accept.
func acceptHandler(lifecycles *lifecycleService, logger log.Logger) simple.AppCustomRouteHandler {
	return func(ctx context.Context, w app.CustomRouteResponseWriter, req *app.CustomRouteRequest) error {
		pluginID := req.ResourceIdentifier.Name
		// Grafana sets no namespace in the context of a custom route, only in the request.
		ns, err := authlib.ParseNamespace(req.ResourceIdentifier.Namespace)
		if err != nil || ns.OrgID < 1 {
			return apierrors.NewBadRequest("the path needs the namespace of an organisation")
		}
		user, err := identity.GetRequester(ctx)
		if err != nil {
			return apierrors.NewUnauthorized("no identity found for the request")
		}
		var body v0alpha1.CreateAcceptRequestBody
		if err := json.NewDecoder(req.Body).Decode(&body); err != nil {
			return apierrors.NewBadRequest("the request body must be JSON with the reviewed version")
		}
		body.Version = strings.TrimSpace(body.Version)
		if body.Version == "" {
			return apierrors.NewBadRequest("version is required: send the plugin version that was reviewed")
		}

		row, err := lifecycles.accept(ctx, ns.OrgID, pluginID, body.Version, userIDOf(user))
		if err != nil {
			return toAPIError(err, pluginID, logger)
		}
		logger.Info("App accepted", "org", ns.OrgID, "plugin", pluginID, "version", body.Version, "user", user.GetUID())
		w.Header().Set("Content-Type", "application/json")
		return json.NewEncoder(w).Encode(v0alpha1.CreateAcceptResponse{
			State:           row.Status,
			AcceptedVersion: *row.AcceptedVersion,
			AcceptedAt:      *row.AcceptedAt,
		})
	}
}

// userIDOf returns the caller's user.id, or nil when the caller has no row in Grafana's
// user table (for example an access policy).
func userIDOf(user identity.Requester) *int64 {
	if !user.IsIdentityType(authlib.TypeUser, authlib.TypeServiceAccount) {
		return nil
	}
	id, err := user.GetInternalID()
	if err != nil || id < 1 {
		return nil
	}
	return &id
}

// toAPIError turns an error of lifecycleService into the Kubernetes status error that
// Grafana's resource APIs answer with. An unknown error is logged, and the caller only
// learns that something failed.
func toAPIError(err error, pluginID string, logger log.Logger) error {
	switch {
	case errors.Is(err, errAppNotFound):
		return apierrors.NewNotFound(groupResource, pluginID)
	case errors.Is(err, errNotInReview), errors.Is(err, errPluginNotLoaded), errors.Is(err, errOtherVersion):
		return apierrors.NewConflict(groupResource, pluginID, err)
	default:
		logger.Error("Orbit app lifecycle request failed", "plugin", pluginID, "error", err)
		return apierrors.NewInternalError(fmt.Errorf("the app lifecycle could not be read or saved"))
	}
}
