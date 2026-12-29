package orbit

import (
	"context"
	"fmt"
	"strconv"
	"strings"

	apierrors "k8s.io/apimachinery/pkg/api/errors"
	"k8s.io/apimachinery/pkg/apis/meta/internalversion"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/apimachinery/pkg/runtime"
	"k8s.io/apimachinery/pkg/runtime/schema"
	"k8s.io/apiserver/pkg/registry/rest"

	"github.com/grafana/grafana/pkg/apimachinery/utils"
	grafanarest "github.com/grafana/grafana/pkg/apiserver/rest"
	"github.com/grafana/grafana/pkg/infra/log"
	"github.com/grafana/grafana/pkg/orbit/apis/orbit/v0alpha1"
	"github.com/grafana/grafana/pkg/services/apiserver/endpoints/request"
	gapiutil "github.com/grafana/grafana/pkg/services/apiserver/utils"
)

var groupResource = schema.GroupResource{Group: v0alpha1.APIGroup, Resource: resourceName}

var (
	_ grafanarest.Storage = (*lifecycleStorage)(nil)
	_ rest.Getter         = (*lifecycleStatus)(nil)
)

// lifecycleStorage serves the rows of orbit_app_lifecycle as AppLifecycle resources:
// what Grafana calls legacy storage. It only reads. Orbit creates and removes the rows
// itself, and an app moves on through a route such as accept, where the rules are
// checked, so create, update and delete answer 405.
type lifecycleStorage struct {
	lifecycles *lifecycleService
	namespacer request.NamespaceMapper
	table      rest.TableConvertor
	log        log.Logger
}

func newLifecycleStorage(lifecycles *lifecycleService, namespacer request.NamespaceMapper, logger log.Logger) *lifecycleStorage {
	return &lifecycleStorage{
		lifecycles: lifecycles,
		namespacer: namespacer,
		log:        logger,
		table: utils.NewTableConverter(groupResource, utils.TableColumns{
			Definition: []metav1.TableColumnDefinition{
				{Name: "Name", Type: "string", Format: "name"},
				{Name: "State", Type: "string", Description: "Where the app stands"},
				{Name: "Accepted Version", Type: "string", Description: "The plugin version that was last accepted"},
			},
			Reader: func(obj any) ([]any, error) {
				a, ok := obj.(*v0alpha1.AppLifecycle)
				if !ok {
					return nil, fmt.Errorf("expected AppLifecycle, got %T", obj)
				}
				version := ""
				if a.Status.AcceptedVersion != nil {
					version = *a.Status.AcceptedVersion
				}
				return []any{a.Name, a.Status.State, version}, nil
			},
		}),
	}
}

func (s *lifecycleStorage) New() runtime.Object { return v0alpha1.AppLifecycleKind().ZeroValue() }
func (s *lifecycleStorage) NewList() runtime.Object {
	return v0alpha1.AppLifecycleKind().ZeroListValue()
}
func (s *lifecycleStorage) Destroy()              {}
func (s *lifecycleStorage) NamespaceScoped() bool { return true } // namespace == org
func (s *lifecycleStorage) GetSingularName() string {
	return strings.ToLower(v0alpha1.AppLifecycleKind().Kind())
}

func (s *lifecycleStorage) ConvertToTable(ctx context.Context, object runtime.Object, options runtime.Object) (*metav1.Table, error) {
	return s.table.ConvertToTable(ctx, object, options)
}

func (s *lifecycleStorage) List(ctx context.Context, _ *internalversion.ListOptions) (runtime.Object, error) {
	ns, err := request.NamespaceInfoFrom(ctx, true)
	if err != nil {
		return nil, apierrors.NewBadRequest(err.Error())
	}
	rows, err := s.lifecycles.list(ctx, ns.OrgID)
	if err != nil {
		return nil, toAPIError(err, "", s.log)
	}
	list := &v0alpha1.AppLifecycleList{Items: make([]v0alpha1.AppLifecycle, 0, len(rows))}
	for i := range rows {
		list.Items = append(list.Items, *toResource(&rows[i], s.namespacer))
	}
	return list, nil
}

func (s *lifecycleStorage) Get(ctx context.Context, name string, _ *metav1.GetOptions) (runtime.Object, error) {
	ns, err := request.NamespaceInfoFrom(ctx, true)
	if err != nil {
		return nil, apierrors.NewBadRequest(err.Error())
	}
	row, err := s.lifecycles.get(ctx, ns.OrgID, name)
	if err != nil {
		return nil, toAPIError(err, name, s.log)
	}
	return toResource(row, s.namespacer), nil
}

func (s *lifecycleStorage) Create(context.Context, runtime.Object, rest.ValidateObjectFunc, *metav1.CreateOptions) (runtime.Object, error) {
	return nil, apierrors.NewMethodNotSupported(groupResource, "create")
}

func (s *lifecycleStorage) Update(context.Context, string, rest.UpdatedObjectInfo, rest.ValidateObjectFunc, rest.ValidateObjectUpdateFunc, bool, *metav1.UpdateOptions) (runtime.Object, bool, error) {
	return nil, false, apierrors.NewMethodNotSupported(groupResource, "update")
}

func (s *lifecycleStorage) Delete(context.Context, string, rest.ValidateObjectFunc, *metav1.DeleteOptions) (runtime.Object, bool, error) {
	return nil, false, apierrors.NewMethodNotSupported(groupResource, "delete")
}

// lifecycleStatus serves the status subresource, read-only, from the same rows.
type lifecycleStatus struct {
	storage *lifecycleStorage
}

func (s *lifecycleStatus) New() runtime.Object { return s.storage.New() }
func (s *lifecycleStatus) Destroy()            {}
func (s *lifecycleStatus) Get(ctx context.Context, name string, options *metav1.GetOptions) (runtime.Object, error) {
	return s.storage.Get(ctx, name, options)
}

func toResource(row *AppLifecycle, namespacer request.NamespaceMapper) *v0alpha1.AppLifecycle {
	r := &v0alpha1.AppLifecycle{
		TypeMeta: metav1.TypeMeta{
			APIVersion: v0alpha1.GroupVersion.String(),
			Kind:       v0alpha1.AppLifecycleKind().Kind(),
		},
		ObjectMeta: metav1.ObjectMeta{
			Name:              row.PluginID,
			Namespace:         namespacer(row.OrgID),
			ResourceVersion:   strconv.FormatInt(row.Updated.UnixMilli(), 10),
			CreationTimestamp: metav1.NewTime(row.Created),
		},
		Spec: v0alpha1.AppLifecycleSpec{},
		Status: v0alpha1.AppLifecycleStatus{
			State:           row.Status,
			AcceptedVersion: row.AcceptedVersion,
			AcceptedAt:      row.AcceptedAt,
			SchemaVersion:   row.SchemaVersion,
		},
	}
	r.UID = gapiutil.CalculateClusterWideUID(r)
	return r
}
