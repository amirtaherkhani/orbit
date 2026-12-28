package cli

import (
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"github.com/urfave/cli/v2"

	"github.com/grafana/grafana/pkg/cmd/grafana-cli/utils"
	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/orbit/migrations"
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

// TestIntegrationRestoreCommand runs the command as an operator does, on the
// database GRAFANA_TEST_DB selects.
func TestIntegrationRestoreCommand(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	cfg := setting.NewCfg()
	store := db.NewTestStore(t, db.WithCfg(cfg))
	engine := store.GetEngine()
	start := func() {
		t.Helper()
		require.NoError(t, migrations.Migrate(t.Context(), engine, cfg, grafanamigrations.ProvideOSSMigrations(featuremgmt.WithFeatures()), "0.1.0"))
	}
	run := func(args ...string) error {
		app := &cli.App{Commands: []*cli.Command{Command(func(action DBAction) func(*cli.Context) error {
			return func(c *cli.Context) error {
				return action(&utils.ContextCommandLine{Context: c}, cfg, store)
			}
		})}}
		return app.Run(append([]string{"grafana", "orbit", "restore"}, args...))
	}
	addApp := func(plugin string) {
		t.Helper()
		_, err := engine.Exec("INSERT INTO orbit_app_lifecycle (org_id, plugin_id, status, created, updated) VALUES (1, ?, 'enabled', ?, ?)", plugin, time.Now(), time.Now())
		require.NoError(t, err)
	}
	apps := func() (ids []string) {
		t.Helper()
		require.NoError(t, engine.Table(migrations.AppLifecycleTable.Name).Cols("plugin_id").OrderBy("id").Find(&ids))
		return ids
	}

	start()
	addApp("before-upgrade")
	require.ErrorIs(t, run("--yes"), migrations.ErrNoCopy)

	// Forget the last migration, so that the next start is an upgrade.
	_, err := engine.Table(migrations.LogTable).Where("migration_id = ?", "set oldest orbit version to 0.1.0").Delete(&migrator.MigrationLog{})
	require.NoError(t, err)
	start()
	addApp("after-upgrade")

	require.NoError(t, run())
	assert.Equal(t, []string{"before-upgrade", "after-upgrade"}, apps(), "without --yes nothing changes")

	require.NoError(t, run("--yes"))
	assert.Equal(t, []string{"before-upgrade"}, apps())
	start()
	assert.Equal(t, []string{"before-upgrade"}, apps())
}
