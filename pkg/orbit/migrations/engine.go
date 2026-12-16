package migrations

import (
	"context"

	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// This file is Orbit's one boundary to Grafana's migration engine
// (pkg/services/sqlstore/migrator): it alone creates and runs a Grafana
// Migrator, adds the log table and reads Grafana's [database] lock settings.
// If a Grafana update changes the engine, only this file changes; the
// migration list in migrations.go talks to Steps, never to the engine.
// .orbit/contracts.json and engine_test.go fail when the engine calls used
// here change or disappear.

// Scope names Orbit's migrator. Grafana's engine names the log table
// <scope>_migration_log.
const Scope = "orbit"

// LogTable is where the engine records each Orbit migration that has run.
// It must never be renamed: a new name would make the engine run every
// migration again on a database that already has Orbit's tables.
const LogTable = Scope + "_migration_log"

// Steps is all that Orbit's migration list needs from the engine: add one
// migration, in order, under an ID that never changes.
type Steps interface {
	AddMigration(id string, m migrator.Migration)
}

// Grafana's Migrator must keep satisfying Steps; the build fails otherwise.
var _ Steps = (*migrator.Migrator)(nil)

// Migrate runs the Orbit migrations that have not run yet, inside Grafana's
// migration lock when [database] migration_locking is on (the default).
func Migrate(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg) error {
	mg := migrator.NewScopedMigrator(engine, cfg, Scope)
	mg.AddCreateMigration()
	AddMigrations(mg)

	sec := cfg.Raw.Section("database")
	return mg.RunMigrations(ctx,
		sec.Key("migration_locking").MustBool(true),
		sec.Key("locking_attempt_timeout_sec").MustInt(),
	)
}
