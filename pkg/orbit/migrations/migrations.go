// Package migrations creates and changes the orbit_* tables of the Orbit backend
// module.
//
// Orbit runs its own migrator with its own log table, orbit_migration_log, the
// way Grafana's unified storage does (pkg/storage/unified/sql/db/migrations). So
// Orbit's migrations never enter Grafana's migration list or its golden file
// (OD23, decided again 2026-12-16 in FEA-65).
//
// Rules (.claude/rules/orbit-structure.md): only add migrations, never edit or
// delete one that has run, and keep schema changes additive.
package migrations

import (
	"context"

	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// Scope names Orbit's migrator: its log table is orbit_migration_log.
const Scope = "orbit"

// AppLifecycleTable is the per-organisation state of each Orbit app (OD23).
// Enabled is not stored here: it stays Grafana's own plugin setting.
var AppLifecycleTable = migrator.Table{
	Name: "orbit_app_lifecycle",
	Columns: []*migrator.Column{
		{Name: "id", Type: migrator.DB_BigInt, IsPrimaryKey: true, IsAutoIncrement: true},
		{Name: "org_id", Type: migrator.DB_BigInt, Nullable: false},
		{Name: "plugin_id", Type: migrator.DB_NVarchar, Length: 190, Nullable: false},
		{Name: "status", Type: migrator.DB_NVarchar, Length: 40, Nullable: false},
		{Name: "accepted_by", Type: migrator.DB_BigInt, Nullable: true},
		{Name: "accepted_at", Type: migrator.DB_DateTime, Nullable: true},
		{Name: "accepted_version", Type: migrator.DB_NVarchar, Length: 50, Nullable: true},
		{Name: "schema_version", Type: migrator.DB_NVarchar, Length: 50, Nullable: true},
		{Name: "created", Type: migrator.DB_DateTime, Nullable: false},
		{Name: "updated", Type: migrator.DB_DateTime, Nullable: false},
	},
	Indices: []*migrator.Index{
		{Cols: []string{"org_id", "plugin_id"}, Type: migrator.UniqueIndex},
	},
}

// AddMigrations registers every Orbit migration with mg, in order. New ones go at the end.
func AddMigrations(mg *migrator.Migrator) {
	mg.AddCreateMigration()
	mg.AddMigration("create orbit_app_lifecycle table", migrator.NewAddTableMigration(AppLifecycleTable))
	mg.AddMigration("add unique index orbit_app_lifecycle.org_id_plugin_id",
		migrator.NewAddIndexMigration(AppLifecycleTable, AppLifecycleTable.Indices[0]))
}

// Migrate runs the Orbit migrations that have not run yet, with Grafana's
// [database] locking settings.
func Migrate(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg) error {
	mg := migrator.NewScopedMigrator(engine, cfg, Scope)
	AddMigrations(mg)

	sec := cfg.Raw.Section("database")
	return mg.RunMigrations(ctx,
		sec.Key("migration_locking").MustBool(true),
		sec.Key("locking_attempt_timeout_sec").MustInt(),
	)
}
