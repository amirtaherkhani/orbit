package migrations

import (
	"context"
	"slices"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/services/featuremgmt"
	grafanamigrations "github.com/grafana/grafana/pkg/services/sqlstore/migrations"
	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/tests/testsuite"
	"github.com/grafana/grafana/pkg/util/testutil"
)

func TestMain(m *testing.M) {
	testsuite.Run(m)
}

// released lists every Orbit migration ID that has shipped, in order. Append a
// new ID here when you add a migration; never change, reorder or remove one,
// because databases that already ran it would break or run it again.
var released = []string{
	"create orbit_app_lifecycle table",
	"add unique index orbit_app_lifecycle.org_id_plugin_id",
	"create orbit_schema_compat table",
	"set oldest orbit version to 0.1.0",
}

// testVersion is the Orbit version the tests below run as.
const testVersion = "0.1.0"

// grafanaMigrations is the migration list the test store ran, the same one
// Grafana passes to Orbit at start-up.
var grafanaMigrations registry.DatabaseMigrator = grafanamigrations.ProvideOSSMigrations(featuremgmt.WithFeatures())

type idRecorder []string

func (r *idRecorder) AddMigration(id string, _ migrator.Migration) { *r = append(*r, id) }

func TestMigrationIDsAreAppendOnly(t *testing.T) {
	var got idRecorder
	AddMigrations(&got)

	require.GreaterOrEqual(t, len(got), len(released), "a released migration was removed")
	assert.Equal(t, released, []string(got[:len(released)]), "released migration IDs must stay as they are, in the same order; add new ones at the end")
	assert.Len(t, got, len(released), "add the new migration ID to released in this test too")
}

type lifecycleRow struct {
	ID       int64     `xorm:"pk autoincr 'id'"`
	OrgID    int64     `xorm:"org_id"`
	PluginID string    `xorm:"plugin_id"`
	Status   string    `xorm:"status"`
	Created  time.Time `xorm:"created"`
	Updated  time.Time `xorm:"updated"`
}

func (lifecycleRow) TableName() string { return AppLifecycleTable.Name }

// TestIntegrationEngineContract checks what Orbit relies on in Grafana's
// migration engine, on the database GRAFANA_TEST_DB selects (SQLite by default,
// MySQL and PostgreSQL in CI). It fails when a Grafana update changes it.
func TestIntegrationEngineContract(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	cfg := setting.NewCfg()
	engine := db.NewTestStore(t, db.WithCfg(cfg)).GetEngine()
	require.NoError(t, Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion))

	type logRow struct {
		MigrationID string `xorm:"migration_id"`
		Success     bool   `xorm:"success"`
	}
	readLog := func(t *testing.T) []logRow {
		t.Helper()
		var rows []logRow
		require.NoError(t, engine.Table(LogTable).Cols("migration_id", "success").OrderBy("id").Find(&rows))
		return rows
	}

	t.Run("the engine logs each migration once, in order, in orbit_migration_log", func(t *testing.T) {
		want := append([]string{"create " + LogTable + " table"}, released...)
		rows := readLog(t)
		require.Len(t, rows, len(want))
		for i, r := range rows {
			assert.Equal(t, want[i], r.MigrationID)
			assert.True(t, r.Success, r.MigrationID)
		}
	})

	t.Run("running again keeps existing data and runs nothing", func(t *testing.T) {
		now := time.Now().UTC().Truncate(time.Second)
		_, err := engine.Insert(&lifecycleRow{OrgID: 1, PluginID: "orbit-test-app", Status: "enabled", Created: now, Updated: now})
		require.NoError(t, err)
		before := readLog(t)

		require.NoError(t, Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion))
		require.NoError(t, Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion))

		assert.Equal(t, before, readLog(t))
		var rows []lifecycleRow
		require.NoError(t, engine.Find(&rows))
		require.Len(t, rows, 1)
		assert.Equal(t, "orbit-test-app", rows[0].PluginID)
		assert.Equal(t, "enabled", rows[0].Status)
	})
}

const neverRan = "orbit test: grafana migration that never ran"

// withNeverRan is Grafana's migration list plus one migration that never ran,
// as after a failed or skipped Grafana run.
type withNeverRan struct{ registry.DatabaseMigrator }

func (w withNeverRan) AddMigration(mg *migrator.Migrator) {
	w.DatabaseMigrator.AddMigration(mg)
	mg.AddMigration(neverRan, migrator.NewRawSQLMigration(""))
}

// TestIntegrationSafetyChecks checks that each safety rule in engine.go stops
// Orbit's migrations with a clear error before they write anything, on the
// database GRAFANA_TEST_DB selects.
func TestIntegrationSafetyChecks(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	cfg := setting.NewCfg()
	engine := db.NewTestStore(t, db.WithCfg(cfg)).GetEngine()
	dialect := migrator.NewDialect(engine.DriverName())
	orbitTables := []string{AppLifecycleTable.Name, SchemaCompatTable.Name, LogTable}

	// Each case starts without Orbit's tables, so any Orbit write would show.
	dropOrbitTables := func(t *testing.T) {
		t.Helper()
		for _, table := range orbitTables {
			_, err := engine.Exec(dialect.DropTable(table))
			require.NoError(t, err)
		}
	}
	requireNoOrbitTables := func(t *testing.T) {
		t.Helper()
		for _, table := range orbitTables {
			exists, err := engine.IsTableExist(table)
			require.NoError(t, err)
			require.False(t, exists, "%s was written although the check failed", table)
		}
	}
	// t.Context() is already cancelled when Cleanup runs.
	t.Cleanup(func() {
		require.NoError(t, Migrate(context.WithoutCancel(t.Context()), engine, cfg, grafanaMigrations, testVersion))
	})

	t.Run("stops when a Grafana migration has not run", func(t *testing.T) {
		dropOrbitTables(t)
		err := Migrate(t.Context(), engine, cfg, withNeverRan{grafanaMigrations}, testVersion)
		require.ErrorContains(t, err, neverRan)
		requireNoOrbitTables(t)
	})

	t.Run("stops when a Grafana migration only has a failed log row", func(t *testing.T) {
		dropOrbitTables(t)
		_, err := engine.Table("migration_log").Insert(&migrator.MigrationLog{MigrationID: neverRan, Error: "test failure", Timestamp: time.Now()})
		require.NoError(t, err)
		t.Cleanup(func() {
			_, err := engine.Exec("DELETE FROM migration_log WHERE migration_id = ?", neverRan)
			require.NoError(t, err)
		})

		err = Migrate(t.Context(), engine, cfg, withNeverRan{grafanaMigrations}, testVersion)
		require.ErrorContains(t, err, neverRan)
		requireNoOrbitTables(t)
	})

	t.Run("stops when a Grafana column Orbit refers to is missing", func(t *testing.T) {
		dropOrbitTables(t)
		saved := GrafanaColumns
		GrafanaColumns = append(slices.Clone(saved), GrafanaColumn{Table: "org", Column: "orbit_no_such_column"})
		t.Cleanup(func() { GrafanaColumns = saved })

		err := Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion)
		require.ErrorContains(t, err, "org.orbit_no_such_column")
		requireNoOrbitTables(t)
	})

	t.Run("stops when a newer Orbit used the database and left no oldest version", func(t *testing.T) {
		dropOrbitTables(t)
		require.NoError(t, Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion))
		const newer = "orbit test: migration from a newer orbit"
		_, err := engine.Table(LogTable).Insert(&migrator.MigrationLog{MigrationID: newer, Success: true, Timestamp: time.Now()})
		require.NoError(t, err)
		_, err = engine.Exec("DELETE FROM " + dialect.Quote(SchemaCompatTable.Name))
		require.NoError(t, err)

		err = Migrate(t.Context(), engine, cfg, grafanaMigrations, testVersion)
		require.ErrorContains(t, err, newer)
		dropOrbitTables(t)
	})
}
