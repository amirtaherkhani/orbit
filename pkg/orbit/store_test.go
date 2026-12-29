package orbit

import (
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	appsdkapiserver "github.com/grafana/grafana/pkg/apiserver/appsdk"
	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/infra/serverlock"
	"github.com/grafana/grafana/pkg/infra/tracing"
	"github.com/grafana/grafana/pkg/orbit/migrations"
	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/services/accesscontrol/actest"
	"github.com/grafana/grafana/pkg/services/apiserver/builder"
	"github.com/grafana/grafana/pkg/services/featuremgmt"
	"github.com/grafana/grafana/pkg/services/org"
	"github.com/grafana/grafana/pkg/services/org/orgimpl"
	"github.com/grafana/grafana/pkg/services/pluginsintegration/pluginstore"
	"github.com/grafana/grafana/pkg/services/quota/quotatest"
	"github.com/grafana/grafana/pkg/services/sqlstore"
	grafanamigrations "github.com/grafana/grafana/pkg/services/sqlstore/migrations"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/storage/legacysql"
	"github.com/grafana/grafana/pkg/util/testutil"
)

// grafanaMigrations is the migration list the test store ran, the same one
// Grafana passes to Orbit at start-up.
func grafanaMigrations() registry.DatabaseMigrator {
	return grafanamigrations.ProvideOSSMigrations(featuremgmt.WithFeatures())
}

// newOrbitStore starts Orbit the way Grafana does: on a database that already has
// Grafana's own tables, ProvideService runs Orbit's migrations.
// The database is the one GRAFANA_TEST_DB selects: SQLite by default, MySQL or
// PostgreSQL with GRAFANA_TEST_DB=mysql|postgres (RK24).
func newOrbitStore(t *testing.T) (*sqlstore.SQLStore, *setting.Cfg) {
	t.Helper()
	cfg := setting.NewCfg()
	sqlStore := db.NewTestStore(t, db.WithCfg(cfg))
	provideOrbit(t, sqlStore, cfg)
	return sqlStore, cfg
}

// fakeRegistrar keeps the installers that Grafana's API server would get.
type fakeRegistrar struct {
	installers []appsdkapiserver.AppInstaller
}

func (r *fakeRegistrar) RegisterAPI(builder.APIGroupBuilder) {}
func (r *fakeRegistrar) RegisterAppInstaller(i appsdkapiserver.AppInstaller) {
	r.installers = append(r.installers, i)
}

// provideOrbit is one Grafana server starting Orbit on the database, with
// Grafana's own organisation service and server lock.
func provideOrbit(t *testing.T, sqlStore *sqlstore.SQLStore, cfg *setting.Cfg) (*Service, org.Service) {
	t.Helper()
	legacyDB := legacysql.NewDatabaseProvider(sqlStore)
	orgService, err := orgimpl.ProvideService(legacyDB, cfg, quotatest.New(false, nil))
	require.NoError(t, err)
	lock := serverlock.ProvideService(legacyDB, tracing.InitializeTracerForTest())
	registrar := &fakeRegistrar{}
	s, err := ProvideService(cfg, sqlStore, grafanaMigrations(), orgService, lock,
		registrar, actest.FakeService{}, actest.FakeAccessControl{}, pluginstore.NewFakePluginStore())
	require.NoError(t, err)
	require.Empty(t, registrar.installers, "Orbit's API is off by default")
	return s, orgService
}

func TestIntegrationMigrations(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	sqlStore, cfg := newOrbitStore(t)
	engine := sqlStore.GetEngine()

	for _, table := range []string{"orbit_migration_log", migrations.AppLifecycleTable.Name, migrations.SchemaCompatTable.Name} {
		exists, err := engine.IsTableExist(table)
		require.NoError(t, err)
		require.True(t, exists, "%s was not created", table)
	}

	t.Run("each migration is logged in orbit_migration_log, not in Grafana's migration_log", func(t *testing.T) {
		n, err := engine.Table("orbit_migration_log").Where("success = ?", true).Count()
		require.NoError(t, err)
		assert.EqualValues(t, 5, n, "log table, orbit_app_lifecycle, its index, orbit_schema_compat, its first record")

		n, err = engine.Table("migration_log").Where("migration_id LIKE ?", "%orbit%").Count()
		require.NoError(t, err)
		assert.Zero(t, n)
	})

	t.Run("running them again on a migrated database changes nothing", func(t *testing.T) {
		require.NoError(t, migrations.Migrate(t.Context(), engine, cfg, grafanaMigrations(), APIVersion))
		n, err := engine.Table("orbit_migration_log").Count()
		require.NoError(t, err)
		assert.EqualValues(t, 5, n)
	})

	t.Run("one row per organisation and app", func(t *testing.T) {
		now := time.Now().UTC().Truncate(time.Second)
		err := sqlStore.WithDbSession(t.Context(), func(sess *db.Session) error {
			if _, err := sess.Insert(&AppLifecycle{OrgID: 1, PluginID: "acme-app", Status: "review", Created: now, Updated: now}); err != nil {
				return err
			}
			_, err := sess.Insert(&AppLifecycle{OrgID: 1, PluginID: "acme-app", Status: "setup", Created: now, Updated: now})
			return err
		})
		require.Error(t, err, "a second row for the same org and app must be refused")
	})
}

func TestIntegrationListAppLifecycles(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	sqlStore, _ := newOrbitStore(t)
	s := &sqlStoreImpl{db: sqlStore}

	empty, err := s.listAppLifecycles(t.Context(), 1)
	require.NoError(t, err)
	assert.NotNil(t, empty)
	assert.Empty(t, empty)

	now := time.Now().UTC().Truncate(time.Second)
	acceptedBy := int64(7)
	version := "1.2.0"
	rows := []*AppLifecycle{
		{OrgID: 1, PluginID: "zeta-app", Status: "enabled", AcceptedBy: &acceptedBy, AcceptedAt: &now, AcceptedVersion: &version, Created: now, Updated: now},
		{OrgID: 1, PluginID: "acme-app", Status: "review", Created: now, Updated: now},
		{OrgID: 2, PluginID: "acme-app", Status: "setup", Created: now, Updated: now},
	}
	require.NoError(t, sqlStore.WithDbSession(t.Context(), func(sess *db.Session) error {
		for _, r := range rows {
			if _, err := sess.Insert(r); err != nil {
				return err
			}
		}
		return nil
	}))

	got, err := s.listAppLifecycles(t.Context(), 1)
	require.NoError(t, err)
	require.Len(t, got, 2, "only the rows of org 1")
	assert.Equal(t, "acme-app", got[0].PluginID)
	assert.Nil(t, got[0].AcceptedBy)
	assert.Nil(t, got[0].AcceptedAt)
	assert.Equal(t, "zeta-app", got[1].PluginID)
	require.NotNil(t, got[1].AcceptedBy)
	assert.Equal(t, acceptedBy, *got[1].AcceptedBy)
	require.NotNil(t, got[1].AcceptedAt)
	assert.True(t, now.Equal(*got[1].AcceptedAt), "accepted_at %v, want %v", *got[1].AcceptedAt, now)
	assert.Equal(t, &version, got[1].AcceptedVersion)
}
