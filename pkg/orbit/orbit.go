// Package orbit is the Orbit backend module: the app lifecycle state that Orbit
// owns, in its own orbit_* tables, behind its own API under /api/orbit
// (.orbit/docs/ARCHITECTURE.md section 12, OD23).
//
// Grafana reaches it through two seams only: SM13 lists ProvideService in
// pkg/server/bootstrap/wire/sets.go, and SM15 makes Grafana build it at start-up in
// pkg/registry/backgroundsvcs/background_services.go. Deleting this folder and
// reverting those lines gives stock Grafana again (left-over orbit_* tables are
// ignored).
package orbit

import (
	"context"
	"fmt"

	"github.com/grafana/grafana/pkg/api/routing"
	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/setting"
)

// APIVersion is the Orbit API version that apps depend on. It must equal
// .orbit/VERSION (checked by TestAPIVersionMatchesVersionFile). The version gate
// compares it with the oldest version the database allows (migrations/engine.go).
const APIVersion = "0.1.0"

// Service is the Orbit backend module.
type Service struct {
	store store
}

// ProvideService brings Orbit's tables up to date and registers its HTTP API, the
// same way Grafana's own services register theirs (for example
// queryhistory.ProvideService). grafanaMigrations is the migration list Grafana
// ran at start-up; Orbit checks it is complete before running its own. Grafana
// does not start if that check or the migrations fail, as with its own.
func ProvideService(cfg *setting.Cfg, sqlStore db.DB, grafanaMigrations registry.DatabaseMigrator, routeRegister routing.RouteRegister) (*Service, error) {
	if err := migrations.Migrate(context.Background(), sqlStore.GetEngine(), cfg, grafanaMigrations, APIVersion); err != nil {
		return nil, fmt.Errorf("orbit: database migrations: %w", err)
	}
	s := &Service{store: &sqlStoreImpl{db: sqlStore}}
	s.registerAPIEndpoints(routeRegister)
	return s, nil
}
