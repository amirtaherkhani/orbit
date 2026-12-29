package orbit

import (
	"errors"
	"net/http"
	"testing"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	apierrors "k8s.io/apimachinery/pkg/api/errors"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/apiserver/pkg/authorization/authorizer"

	authlib "github.com/grafana/authlib/types"
	"github.com/grafana/grafana-app-sdk/logging"

	"github.com/grafana/grafana/pkg/apimachinery/identity"
	"github.com/grafana/grafana/pkg/infra/log"
	"github.com/grafana/grafana/pkg/orbit/apis/manifestdata"
	"github.com/grafana/grafana/pkg/services/accesscontrol/acimpl"
	"github.com/grafana/grafana/pkg/services/accesscontrol/manifestroles"
	"github.com/grafana/grafana/pkg/setting"
)

func newTestInstaller(t *testing.T) *appInstaller {
	t.Helper()
	i, err := newAppInstaller(&lifecycleService{store: &fakeLifecycleStore{}}, authlib.OrgNamespaceFormatter, nil)
	require.NoError(t, err)
	return i
}

// Every version is off until the owner decides otherwise (OD38), so that only
// [grafana-apiserver] runtime_config switches the API on.
func TestNoVersionIsServedByDefault(t *testing.T) {
	versions := manifestdata.LocalManifest().ManifestData.Versions
	require.NotEmpty(t, versions)
	for _, v := range versions {
		assert.False(t, v.Served, v.Name)
	}
}

// Where the installer gives Grafana no storage, Grafana stores the resource in its
// unified storage. So a new version or kind must fail here until it has Orbit's own.
func TestEveryVersionUsesOrbitsStorage(t *testing.T) {
	i := newTestInstaller(t)
	manifest := i.ManifestData()
	for _, v := range manifest.Versions {
		require.NotEmpty(t, v.Kinds)
		for _, k := range v.Kinds {
			gvr := schema.GroupVersionResource{Group: manifest.Group, Version: v.Name, Resource: k.Resource}
			assert.IsType(t, &lifecycleStorage{}, i.GetLegacyStorage(gvr), gvr.String())
			assert.IsType(t, &lifecycleStatus{}, i.GetLegacyStatus(gvr, nil), gvr.String())
		}
	}
	assert.Nil(t, i.GetLegacyStorage(schema.GroupVersionResource{Group: manifest.Group, Version: "v0alpha1", Resource: "others"}))
}

// Grafana builds the names of the permissions it checks; Orbit's roles must use the same.
func TestFixedRolesMatchGrafanaActions(t *testing.T) {
	names := func(subresource string, verbs ...string) []string {
		return manifestroles.VerbActions(groupResource.Group, []string{groupResource.Resource + subresource}, verbs, logging.DefaultLogger)
	}
	assert.Equal(t, []string{actionRead}, names("", "get", "list"))
	assert.Equal(t, []string{actionReadStatus}, names("/status", "get"))
	assert.Equal(t, []string{actionAccept}, names("/accept", "create"))

	for _, r := range fixedRoles() {
		for _, p := range r.Role.Permissions {
			if p.Action == actionAccept {
				assert.Equal(t, []string{"Admin"}, r.Grants, "only administrators may accept an app")
			}
		}
	}
}

func TestToAPIError(t *testing.T) {
	for _, tt := range []struct {
		err  error
		code int32
	}{
		{errAppNotFound, http.StatusNotFound},
		{errNotInReview, http.StatusConflict},
		{errPluginNotLoaded, http.StatusConflict},
		{errOtherVersion, http.StatusConflict},
		{errors.New("pq: secret detail"), http.StatusInternalServerError},
	} {
		var status apierrors.APIStatus
		require.ErrorAs(t, toAPIError(tt.err, "acme-app", log.NewNopLogger()), &status)
		assert.Equal(t, tt.code, status.Status().Code, tt.err.Error())
		assert.NotContains(t, status.Status().Message, "secret")
	}
}

func TestAPISwitchedOn(t *testing.T) {
	for value, want := range map[string]bool{
		"":                                 false,
		"apps.orbit-lab.dev/v0alpha1=true": true,
		"example.grafana.app/v0alpha1=true, apps.orbit-lab.dev/v0alpha1=true": true,
		"apps.orbit-lab.dev/v0alpha1=false":                                   false,
		"apps.orbit-lab.dev/v0alpha1":                                         false,
		"apps.orbit-lab.dev/v1=true":                                          false,
		"example.grafana.app/v0alpha1=true":                                   false,
		"api/all=true":                                                        false,
		"api/alpha=true":                                                      false,
	} {
		cfg := setting.NewCfg()
		_, err := cfg.Raw.Section("grafana-apiserver").NewKey("runtime_config", value)
		require.NoError(t, err)
		assert.Equal(t, want, apiSwitchedOn(cfg), value)
	}

	t.Setenv("GF_GRAFANA_APISERVER_RUNTIME_CONFIG", "apps.orbit-lab.dev/v0alpha1=true")
	assert.True(t, apiSwitchedOn(setting.NewCfg()), "from the environment")
}

func TestAuthorizer(t *testing.T) {
	user := func(orgID int64, admin bool, actions ...string) *identity.StaticRequester {
		permissions := map[string][]string{}
		for _, a := range actions {
			permissions[a] = []string{""}
		}
		return &identity.StaticRequester{
			Type: authlib.TypeUser, UserUID: "u", OrgID: orgID, IsGrafanaAdmin: admin,
			Namespace:   authlib.OrgNamespaceFormatter(orgID),
			Permissions: map[int64]map[string][]string{orgID: permissions},
		}
	}
	all := []string{actionRead, actionReadStatus, actionAccept}
	request := func(verb, subresource string) authorizer.AttributesRecord {
		return authorizer.AttributesRecord{
			Verb: verb, Namespace: "default", APIGroup: groupResource.Group, APIVersion: "v0alpha1",
			Resource: resourceName, Subresource: subresource, Name: "acme-app", ResourceRequest: true,
		}
	}
	other := request("get", "")
	other.Resource = "something"

	for name, tt := range map[string]struct {
		user *identity.StaticRequester
		req  authorizer.AttributesRecord
		want authorizer.Decision
	}{
		"list":                 {user(1, false, actionRead), request("list", ""), authorizer.DecisionAllow},
		"get":                  {user(1, false, actionRead), request("get", ""), authorizer.DecisionAllow},
		"status":               {user(1, false, actionReadStatus), request("get", "status"), authorizer.DecisionAllow},
		"accept":               {user(1, false, actionAccept), request("create", "accept"), authorizer.DecisionAllow},
		"no permission":        {user(1, false), request("get", ""), authorizer.DecisionDeny},
		"a reader accepts":     {user(1, false, actionRead, actionReadStatus), request("create", "accept"), authorizer.DecisionDeny},
		"another organisation": {user(2, false, all...), request("get", ""), authorizer.DecisionDeny},
		"a server admin, in another organisation": {user(2, true, all...), request("create", "accept"), authorizer.DecisionDeny},
		"create the resource":                     {user(1, true, all...), request("create", ""), authorizer.DecisionDeny},
		"delete the resource":                     {user(1, true, all...), request("delete", ""), authorizer.DecisionDeny},
		"write the status":                        {user(1, true, all...), request("update", "status"), authorizer.DecisionDeny},
		"an unknown subresource":                  {user(1, true, all...), request("get", "accept"), authorizer.DecisionDeny},
		"an unknown resource":                     {user(1, true, all...), other, authorizer.DecisionDeny},
		"API information":                         {user(1, false), authorizer.AttributesRecord{Verb: "get", Path: "/apis"}, authorizer.DecisionNoOpinion},
	} {
		t.Run(name, func(t *testing.T) {
			got, _, err := newAuthorizer(acimpl.ProvideAccessControlTest()).Authorize(identity.WithRequester(t.Context(), tt.user), tt.req)
			require.NoError(t, err)
			assert.Equal(t, tt.want, got)
		})
	}

	got, _, err := newAuthorizer(acimpl.ProvideAccessControlTest()).Authorize(t.Context(), request("get", ""))
	require.Error(t, err)
	assert.Equal(t, authorizer.DecisionDeny, got, "nobody signed in")
}
