package migrations

import (
	"os"
	"strings"
	"testing"
	"time"

	"github.com/Masterminds/semver/v3"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/testutil"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// Three made-up releases for the version gate, after this build's real list:
// 0.2.0 adds a column that older versions ignore, 0.3.0 drops a column that
// 0.2.0 no longer uses, so 0.2.0 is the oldest version that still runs.
func release02(s Steps) {
	AddMigrations(s)
	s.AddMigration("test 0.2.0: add note", migrator.NewAddColumnMigration(AppLifecycleTable,
		&migrator.Column{Name: "test_note", Type: migrator.DB_NVarchar, Length: 40, Nullable: true}))
}

func release03(s Steps) {
	release02(s)
	s.AddMigration("test 0.3.0: set oldest orbit version to 0.2.0", NewOldestVersionMigration("0.2.0"))
	s.AddMigration("test 0.3.0: drop accepted_version", dropAcceptedVersion())
}

func dropAcceptedVersion() migrator.Migration {
	return migrator.NewRawSQLMigration("ALTER TABLE orbit_app_lifecycle DROP COLUMN accepted_version")
}

type gateDB struct {
	engine *xorm.Engine
	cfg    *setting.Cfg
}

func newGateDB(t *testing.T) gateDB {
	t.Helper()
	cfg := setting.NewCfg()
	return gateDB{engine: db.NewTestStore(t, db.WithCfg(cfg)).GetEngine(), cfg: cfg}
}

// start is one Orbit build starting on the database.
func (g gateDB) start(t *testing.T, version string, add func(Steps)) error {
	t.Helper()
	return migrate(t.Context(), g.engine, g.cfg, grafanaMigrations, version, add)
}

// snapshot returns the columns and rows of every Orbit table and of Grafana's
// migration_log, to show that a build wrote nothing.
func (g gateDB) snapshot(t *testing.T) map[string]any {
	t.Helper()
	tables, err := g.engine.DBMetas()
	require.NoError(t, err)
	all := map[string]any{}
	for _, table := range tables {
		if !strings.HasPrefix(table.Name, "orbit_") && table.Name != "migration_log" {
			continue
		}
		rows, err := g.engine.SQL("SELECT * FROM " + table.Name + " ORDER BY id").Query()
		require.NoError(t, err)
		all[table.Name] = []any{table.ColumnsSeq(), rows}
	}
	require.Contains(t, all, LogTable)
	return all
}

// TestIntegrationVersionGate checks the version gate on the database
// GRAFANA_TEST_DB selects: a compatible older Orbit starts, one that is too old
// stops with the message, and neither writes anything.
func TestIntegrationVersionGate(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	t.Run("a compatible older version starts and changes nothing", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.2.0", release02))
		before := g.snapshot(t)

		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		assert.Equal(t, before, g.snapshot(t))

		now := time.Now().UTC().Truncate(time.Second)
		_, err := g.engine.Insert(&lifecycleRow{OrgID: 1, PluginID: "orbit-test-app", Status: "enabled", Created: now, Updated: now})
		require.NoError(t, err, "the older version can still write its rows")
	})

	t.Run("a version that is too old stops with the message and changes nothing", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.3.0", release03))
		before := g.snapshot(t)

		err := g.start(t, "0.1.0", AddMigrations)
		require.EqualError(t, err, "orbit migrations not run: this is Orbit 0.1.0, but a newer Orbit changed this database and it now needs Orbit 0.2.0 or newer: Orbit changed nothing; run Orbit 0.2.0 or newer, or restore the database backup taken before the upgrade")
		assert.Equal(t, before, g.snapshot(t))

		require.NoError(t, g.start(t, "0.2.0", release02), "the oldest version itself starts")
		require.NoError(t, g.start(t, "0.3.0", release03), "the newest version starts again")
		assert.Equal(t, before, g.snapshot(t))
	})

	t.Run("a version that is too old stops after an upgrade that failed half-way", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		failed := func(s Steps) {
			release03(s)
			s.AddMigration("test 0.3.0: fails", migrator.NewRawSQLMigration("ALTER TABLE orbit_no_such_table DROP COLUMN x"))
		}
		require.ErrorContains(t, g.start(t, "0.3.0", failed), "test 0.3.0: fails")
		before := g.snapshot(t)

		require.ErrorContains(t, g.start(t, "0.1.0", AddMigrations), "needs Orbit 0.2.0 or newer")
		assert.Equal(t, before, g.snapshot(t))
		require.NoError(t, g.start(t, "0.2.0", release02))
	})

	t.Run("compares version numbers, and the highest record counts", func(t *testing.T) {
		g := newGateDB(t)
		record := func(s Steps) {
			AddMigrations(s)
			s.AddMigration("test: oldest 0.10.0", NewOldestVersionMigration("0.10.0"))
			s.AddMigration("test: oldest 0.9.0", NewOldestVersionMigration("0.9.0"))
		}
		require.NoError(t, g.start(t, "0.10.0", record))

		require.ErrorContains(t, g.start(t, "0.9.0", record), "needs Orbit 0.10.0 or newer")
		require.NoError(t, g.start(t, "0.10.0", record))
		require.NoError(t, g.start(t, "1.0.0", record))
	})

	t.Run("stops when a record or this build's version is not a version number", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		require.ErrorContains(t, g.start(t, "dev", AddMigrations), `"dev", is not a version number`)

		_, err := g.engine.Insert(&schemaCompat{OldestVersion: "broken", Created: time.Now()})
		require.NoError(t, err)
		require.ErrorContains(t, g.start(t, "0.1.0", AddMigrations), `orbit_schema_compat holds "broken"`)
	})
}

// pausedMigration stops in the middle of a migration run until it is released.
type pausedMigration struct {
	migrator.MigrationBase
	reached, release chan struct{}
}

func (m *pausedMigration) SQL(migrator.Dialect) string { return "test: pause" }

func (m *pausedMigration) Exec(*xorm.Session, *migrator.Migrator) error {
	close(m.reached)
	<-m.release
	return nil
}

// TestIntegrationVersionGateRollingUpdate restarts an old replica while a new
// one is in the middle of its migrations. MySQL and PostgreSQL only: SQLite has
// no lock across processes and runs one replica.
func TestIntegrationVersionGateRollingUpdate(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)
	if db.IsTestDbSQLite() {
		t.Skip("SQLite runs one replica only")
	}

	for _, tc := range []struct {
		name       string
		newVersion string
		newList    func(Steps)
		wantErr    string // of the old replica, once the new one is done
	}{
		{name: "compatible old replica", newVersion: "0.2.0", newList: release02},
		{name: "old replica that is too old", newVersion: "0.3.0", newList: release03, wantErr: "needs Orbit 0.2.0 or newer"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			g := newGateDB(t)
			require.NoError(t, g.start(t, "0.1.0", AddMigrations))

			pause := &pausedMigration{reached: make(chan struct{}), release: make(chan struct{})}
			newDone := make(chan error, 1)
			go func() {
				newDone <- g.start(t, tc.newVersion, func(s Steps) {
					// The pause comes first after the released list, before the
					// new release says which versions it shuts out.
					paused := false
					tc.newList(stepsFunc(func(id string, m migrator.Migration) {
						if !paused && strings.HasPrefix(id, "test ") {
							s.AddMigration("test: pause", pause)
							paused = true
						}
						s.AddMigration(id, m)
					}))
				})
			}()
			select {
			case <-pause.reached:
			case err := <-newDone:
				require.NoError(t, err)
				t.Fatal("the new replica did not pause")
			}

			// The old replica restarts now. It can't get the lock, so it stops
			// without deciding, and Kubernetes or Docker restarts it.
			before := g.snapshot(t)
			require.ErrorIs(t, g.start(t, "0.1.0", AddMigrations), migrator.ErrLockDB)
			assert.Equal(t, before, g.snapshot(t))

			// On MySQL a replica can wait for the lock instead. It must then
			// decide on the finished record, not on the one from before the wait.
			var waiting chan error
			if db.IsTestDbMySQL() {
				waitCfg := setting.NewCfg()
				_, err := waitCfg.Raw.Section("database").NewKey("locking_attempt_timeout_sec", "60")
				require.NoError(t, err)
				waiting = make(chan error, 1)
				go func() {
					waiting <- gateDB{engine: g.engine, cfg: waitCfg}.start(t, "0.1.0", AddMigrations)
				}()
				select {
				case err := <-waiting:
					t.Fatalf("the old replica did not wait for the lock: %v", err)
				case <-time.After(2 * time.Second):
				}
			}

			close(pause.release)
			require.NoError(t, <-newDone)
			check := func(err error) {
				t.Helper()
				if tc.wantErr == "" {
					require.NoError(t, err)
				} else {
					require.ErrorContains(t, err, tc.wantErr)
				}
			}
			after := g.snapshot(t)
			if waiting != nil {
				check(<-waiting)
			}
			check(g.start(t, "0.1.0", AddMigrations))
			assert.Equal(t, after, g.snapshot(t))
		})
	}
}

// stepsFunc lets a test look at each migration as it is added.
type stepsFunc func(id string, m migrator.Migration)

func (f stepsFunc) AddMigration(id string, m migrator.Migration) { f(id, m) }

// TestOldestVersionsFitThisBuild checks the versions that the migration list
// records: they only go up, and this build may run on the database it migrated.
func TestOldestVersionsFitThisBuild(t *testing.T) {
	b, err := os.ReadFile("../../../.orbit/VERSION")
	require.NoError(t, err)
	version := semver.MustParse(strings.TrimSpace(string(b)))

	var last *semver.Version
	AddMigrations(stepsFunc(func(id string, m migrator.Migration) {
		o, ok := m.(*oldestVersionMigration)
		if !ok {
			return
		}
		v, err := semver.StrictNewVersion(o.version)
		require.NoError(t, err, id)
		if last != nil {
			assert.True(t, v.GreaterThan(last), "%s: the oldest version must go up", id)
		}
		assert.False(t, v.GreaterThan(version), "%s: this build is %s and could not start on its own database; raise .orbit/VERSION", id, version)
		last = v
	}))
	require.NotNil(t, last, "the list records no oldest version")
}

// breakingWithoutOldestVersion returns the IDs of the migrations that may shut
// out an older Orbit (anything but a new table, column or index) and that no
// NewOldestVersionMigration step stands directly before. The first step only
// starts the record, so it does not count.
func breakingWithoutOldestVersion(add func(Steps)) []string {
	var missing []string
	records, raised := 0, false
	add(stepsFunc(func(id string, m migrator.Migration) {
		switch m.(type) {
		case *oldestVersionMigration:
			records++
			raised = records > 1
		case *migrator.AddTableMigration, *migrator.AddColumnMigration, *migrator.AddIndexMigration:
			raised = false
		default:
			if !raised {
				missing = append(missing, id)
			}
		}
	}))
	return missing
}

func TestBreakingMigrationsRaiseTheOldestVersion(t *testing.T) {
	assert.Empty(t, breakingWithoutOldestVersion(AddMigrations), "add a NewOldestVersionMigration step directly before these migrations")

	// The check itself: 0.3.0 raises the version, a drop without it is found.
	assert.Empty(t, breakingWithoutOldestVersion(release03))
	assert.Equal(t, []string{"drop"}, breakingWithoutOldestVersion(func(s Steps) {
		AddMigrations(s)
		s.AddMigration("drop", dropAcceptedVersion())
	}))
}
