package migrations

import (
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/infra/db"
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
}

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
	require.NoError(t, Migrate(t.Context(), engine, cfg))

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

		require.NoError(t, Migrate(t.Context(), engine, cfg))
		require.NoError(t, Migrate(t.Context(), engine, cfg))

		assert.Equal(t, before, readLog(t))
		var rows []lifecycleRow
		require.NoError(t, engine.Find(&rows))
		require.Len(t, rows, 1)
		assert.Equal(t, "orbit-test-app", rows[0].PluginID)
		assert.Equal(t, "enabled", rows[0].Status)
	})
}
