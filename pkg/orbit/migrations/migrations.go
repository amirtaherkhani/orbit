// Package migrations creates and changes the orbit_* tables of the Orbit backend
// module.
//
// Two parts, so that a Grafana update changes as little of Orbit as possible:
//   - migrations.go (this file): Orbit's tables, written with Grafana's own
//     migrator types (Table, Column, Index), and the ordered list of Orbit's
//     migrations. It talks only to Steps.
//   - engine.go: the one boundary to Grafana's migration engine. Orbit runs its
//     own scoped migrator with its own log table, orbit_migration_log, the way
//     Grafana's unified storage does, so Orbit's migrations never enter
//     Grafana's migration list or its golden file (OD23).
//
// Rules (.claude/rules/orbit-data.md, Migrations): Grafana's migration rules
// plus Orbit's own. Only add migrations at the end, never edit, reorder or
// delete one that has run (TestMigrationIDsAreAppendOnly), and keep schema
// changes additive. A change that an older Orbit cannot run with needs a
// NewOldestVersionMigration step directly before it
// (TestBreakingMigrationsRaiseTheOldestVersion).
package migrations

import (
	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
)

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

// SchemaCompatTable records the oldest Orbit version that can still run on this
// database, for the version gate in engine.go. Rows are only added, one for each
// change that shuts out older versions, and the highest version counts.
var SchemaCompatTable = migrator.Table{
	Name: "orbit_schema_compat",
	Columns: []*migrator.Column{
		{Name: "id", Type: migrator.DB_BigInt, IsPrimaryKey: true, IsAutoIncrement: true},
		{Name: "oldest_version", Type: migrator.DB_NVarchar, Length: 50, Nullable: false},
		{Name: "created", Type: migrator.DB_DateTime, Nullable: false},
	},
}

// OrgTables lists the Orbit tables whose rows belong to one organisation, by
// org_id. The orphan cleanup (pkg/orbit/cleanup.go) removes their rows when
// Grafana deletes the organisation. A table here has the columns id and org_id.
// TestIntegrationOrgTables fails when a table with an org_id is missing.
var OrgTables = []migrator.Table{AppLifecycleTable}

// GrafanaColumn is a column of a Grafana table that Orbit's data refers to.
type GrafanaColumn struct {
	Table, Column string
}

// GrafanaColumns lists the Grafana columns that Orbit's tables refer to. Orbit
// stores their values without a foreign key (orbit_app_lifecycle.org_id is
// org.id, accepted_by is user.id), so engine.go checks that they exist before
// any Orbit migration runs. Add a column here when an Orbit table starts to
// refer to it.
var GrafanaColumns = []GrafanaColumn{
	{Table: "org", Column: "id"},
	{Table: "user", Column: "id"},
}

// AddMigrations adds every Orbit migration to s, in order. New ones go at the
// end; an ID that has run never changes.
func AddMigrations(s Steps) {
	s.AddMigration("create orbit_app_lifecycle table", migrator.NewAddTableMigration(AppLifecycleTable))
	s.AddMigration("add unique index orbit_app_lifecycle.org_id_plugin_id",
		migrator.NewAddIndexMigration(AppLifecycleTable, AppLifecycleTable.Indices[0]))
	s.AddMigration("create orbit_schema_compat table", migrator.NewAddTableMigration(SchemaCompatTable))
	s.AddMigration("set oldest orbit version to 0.1.0", NewOldestVersionMigration("0.1.0"))
}
