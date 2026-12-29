// Package orbit is the Orbit backend module: the app lifecycle state that Orbit
// owns, in its own orbit_* tables, behind its own API in Grafana's resource format,
// /apis/apps.orbit-lab.dev (.orbit/docs/ARCHITECTURE.md section 12, OD23, OD38). The
// API is off by default; [grafana-apiserver] runtime_config =
// apps.orbit-lab.dev/v0alpha1=true switches it on.
//
// Grafana reaches it through two seams only: SM13 lists ProvideService in
// pkg/server/bootstrap/wire/sets.go, and SM15 makes Grafana build it at start-up
// and run its background work (cleanup.go) in
// pkg/registry/backgroundsvcs/background_services.go. Deleting this folder and
// reverting those lines gives stock Grafana again (left-over orbit_* tables are
// ignored).
package orbit

import (
	"context"
	"fmt"
	"time"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/infra/serverlock"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/services/accesscontrol"
	"github.com/grafana/grafana/pkg/services/apiserver/builder"
	"github.com/grafana/grafana/pkg/services/apiserver/endpoints/request"
	"github.com/grafana/grafana/pkg/services/org"
	"github.com/grafana/grafana/pkg/services/pluginsintegration/pluginstore"
	"github.com/grafana/grafana/pkg/setting"
)

// APIVersion is the Orbit API version that apps depend on. It must equal
// .orbit/VERSION (checked by TestAPIVersionMatchesVersionFile). The version gate
// compares it with the oldest version the database allows (migrations/engine.go).
const APIVersion = "0.1.0"

// Service is the Orbit backend module.
type Service struct {
	cleaner *orphanCleaner
}

var _ registry.BackgroundService = (*Service)(nil)
var _ registry.CanBeDisabled = (*Service)(nil)

// ProvideService brings Orbit's tables up to date and, when Grafana's configuration
// switches it on, registers Orbit's API with Grafana's API server, the same way Grafana's
// own API groups register theirs (for example userstorage.RegisterAPIService).
// grafanaMigrations is the migration list Grafana ran at start-up; Orbit checks it is
// complete before running its own. Grafana does not start if that check or the
// migrations fail, as with its own.
func ProvideService(cfg *setting.Cfg, sqlStore db.DB, grafanaMigrations registry.DatabaseMigrator, orgService org.Service,
	lock *serverlock.ServerLockService, apiRegistrar builder.APIRegistrar, roles accesscontrol.Service,
	access accesscontrol.AccessControl, plugins pluginstore.Store) (*Service, error) {
	if err := migrations.Migrate(context.Background(), sqlStore.GetEngine(), cfg, grafanaMigrations, APIVersion); err != nil {
		return nil, fmt.Errorf("orbit: database migrations: %w", err)
	}
	st := &sqlStoreImpl{db: sqlStore}

	if apiSwitchedOn(cfg) {
		if err := roles.DeclareFixedRoles(fixedRoles()...); err != nil {
			return nil, fmt.Errorf("orbit: declare fixed roles: %w", err)
		}
		lifecycles := &lifecycleService{store: st, plugins: &grafanaPlugins{store: plugins}, now: time.Now}
		installer, err := newAppInstaller(lifecycles, request.GetNamespaceMapper(cfg), access)
		if err != nil {
			return nil, fmt.Errorf("orbit: build the API: %w", err)
		}
		apiRegistrar.RegisterAppInstaller(installer)
	}

	return &Service{cleaner: newOrphanCleaner(cfg, st, &grafanaOrgs{service: orgService}, lock)}, nil
}

// Run is Orbit's background work, started by Grafana: the orphan cleanup.
func (s *Service) Run(ctx context.Context) error { return s.cleaner.run(ctx) }

// IsDisabled tells Grafana not to call Run when the orphan cleanup, Orbit's only
// background work, is switched off.
func (s *Service) IsDisabled() bool { return !s.cleaner.enabled }
