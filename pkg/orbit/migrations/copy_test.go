package migrations

import (
	"fmt"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"

	"github.com/grafana/grafana/pkg/infra/db"
	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/testutil"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// release03 plus a table of its own, so that a restore also has a table to remove.
func release04(s Steps) {
	release03(s)
	s.AddMigration("test 0.4.0: create orbit_test_new table", migrator.NewAddTableMigration(migrator.Table{
		Name:    "orbit_test_new",
		Columns: []*migrator.Column{{Name: "id", Type: migrator.DB_BigInt, IsPrimaryKey: true, IsAutoIncrement: true}},
	}))
}

// failing is add with a last migration that fails, as after a bad release.
func failing(add func(Steps)) func(Steps) {
	return func(s Steps) {
		add(s)
		s.AddMigration("test: fails", migrator.NewRawSQLMigration("ALTER TABLE orbit_no_such_table DROP COLUMN x"))
	}
}

func (g gateDB) restore(t *testing.T, add func(Steps)) error {
	t.Helper()
	return restore(t.Context(), g.engine, g.cfg, add)
}

func (g gateDB) session(t *testing.T) *xorm.Session {
	t.Helper()
	sess := g.engine.NewSession()
	t.Cleanup(sess.Close)
	return sess
}

func (g gateDB) dialect() migrator.Dialect { return migrator.NewDialect(g.engine.DriverName()) }

// copies returns the recorded copies, after checking that every copied table in
// the database belongs to one of them.
func (g gateDB) copies(t *testing.T) []*tableCopy {
	t.Helper()
	sess := g.session(t)
	copies, err := readCopies(sess)
	require.NoError(t, err)
	tables, err := tablesWithPrefix(sess, g.dialect(), copyPrefix)
	require.NoError(t, err)
	for _, table := range tables {
		require.True(t, slices.ContainsFunc(copies, func(c *tableCopy) bool { return strings.HasPrefix(table, c.prefix()) }), "%s belongs to no copy", table)
	}
	return copies
}

// onlyCopy returns the copy, after checking that there is exactly one.
func (g gateDB) onlyCopy(t *testing.T, status string) *tableCopy {
	t.Helper()
	copies := g.copies(t)
	require.Len(t, copies, 1)
	require.Equal(t, status, copies[0].Status)
	return copies[0]
}

// orbitState returns the columns, indexes and rows of Orbit's own tables,
// without the copies.
func (g gateDB) orbitState(t *testing.T) map[string]any {
	t.Helper()
	metas, err := g.engine.DBMetas()
	require.NoError(t, err)
	names, err := orbitTables(g.session(t), g.dialect())
	require.NoError(t, err)
	state := map[string]any{}
	for _, table := range metas {
		if !slices.Contains(names, table.Name) {
			continue
		}
		var columns, indexes []string
		for _, c := range table.Columns() {
			columns = append(columns, fmt.Sprintf("%s %s(%d) null=%t pk=%t auto=%t default=%q", c.Name, c.SQLType.Name, c.Length, c.Nullable, c.IsPrimaryKey, c.IsAutoIncrement, c.Default))
		}
		for _, i := range table.Indexes {
			indexes = append(indexes, fmt.Sprintf("%s %d %v", i.Name, i.Type, i.Cols))
		}
		slices.Sort(indexes)
		rows, err := g.engine.SQL("SELECT * FROM " + table.Name + " ORDER BY id").Query()
		require.NoError(t, err)
		state[table.Name] = []any{columns, indexes, rows}
	}
	return state
}

// grafanaTables returns the row count of every table that is not Orbit's.
func (g gateDB) grafanaTables(t *testing.T) map[string]int64 {
	t.Helper()
	sess := g.session(t)
	all, err := tablesWithPrefix(sess, g.dialect(), "")
	require.NoError(t, err)
	counts := map[string]int64{}
	for _, table := range all {
		if !strings.HasPrefix(table, "orbit_") && table != "sqlite_sequence" { // SQLite's own list of auto-increment tables.
			counts[table], err = countRows(sess, table)
			require.NoError(t, err)
		}
	}
	require.Contains(t, counts, "org")
	return counts
}

func (g gateDB) addApp(t *testing.T, plugin string) {
	t.Helper()
	now := time.Now().UTC().Truncate(time.Second)
	_, err := g.engine.Insert(&lifecycleRow{OrgID: 1, PluginID: plugin, Status: "enabled", Created: now, Updated: now})
	require.NoError(t, err)
}

// apps returns the plugin IDs in a table with the columns of orbit_app_lifecycle.
func (g gateDB) apps(t *testing.T, table string) []string {
	t.Helper()
	ids, err := queryStrings(g.session(t), "SELECT plugin_id FROM "+table+" ORDER BY id")
	require.NoError(t, err)
	return ids
}

// TestIntegrationCopyBeforeMigrating checks when the copy is made, kept and
// replaced, on the database GRAFANA_TEST_DB selects.
func TestIntegrationCopyBeforeMigrating(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	t.Run("a first install and a start without new migrations copy nothing", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		assert.Empty(t, g.copies(t))
		exists, err := g.engine.IsTableExist(tableCopyTable.Name)
		require.NoError(t, err)
		assert.False(t, exists)
	})

	t.Run("each upgrade copies Orbit's tables only, and only the newest copy stays", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		g.addApp(t, "app-in-0.1.0")
		grafana := g.grafanaTables(t)

		require.NoError(t, g.start(t, "0.2.0", release02))
		first := g.onlyCopy(t, copyReady)
		assert.Equal(t, "0.2.0", first.OrbitVersion)
		assert.WithinDuration(t, time.Now(), first.Created, time.Minute)
		tables, err := first.tables(g.session(t), g.dialect())
		require.NoError(t, err)
		assert.Equal(t, []string{AppLifecycleTable.Name, LogTable, SchemaCompatTable.Name}, tables)
		assert.Equal(t, []string{"app-in-0.1.0"}, g.apps(t, first.tableFor(AppLifecycleTable.Name)))

		g.addApp(t, "app-in-0.2.0")
		require.NoError(t, g.start(t, "0.2.0", release02))
		assert.Equal(t, first.ID, g.onlyCopy(t, copyReady).ID, "nothing new to run: the copy stays")

		require.NoError(t, g.start(t, "0.3.0", release03))
		second := g.onlyCopy(t, copyReady)
		assert.Greater(t, second.ID, first.ID)
		assert.Equal(t, []string{"app-in-0.1.0", "app-in-0.2.0"}, g.apps(t, second.tableFor(AppLifecycleTable.Name)))
		assert.Equal(t, grafana, g.grafanaTables(t), "Grafana's tables are not touched")
	})

	t.Run("a copy that fails half-way runs no migration and keeps the old copy", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		g.addApp(t, "app-in-0.1.0")
		require.NoError(t, g.start(t, "0.2.0", release02))
		old := g.onlyCopy(t, copyReady)

		// The copy of this table, the last one, gets a name that is too long.
		long := "orbit_z" + strings.Repeat("z", 50)
		_, err := g.engine.Exec("CREATE TABLE " + long + " (id BIGINT NOT NULL PRIMARY KEY)")
		require.NoError(t, err)
		before := g.orbitState(t)
		require.ErrorContains(t, g.start(t, "0.3.0", release03), "copy "+long+" before migrating")
		assert.Equal(t, before, g.orbitState(t))
		copies := g.copies(t)
		require.Equal(t, old.ID, currentCopy(copies).ID)
		assert.Equal(t, []string{"app-in-0.1.0"}, g.apps(t, old.tableFor(AppLifecycleTable.Name)))
		if db.IsTestDbMySQL() {
			assert.Len(t, copies, 2, "MySQL keeps the unfinished copy until the next start")
		}

		_, err = g.engine.Exec("DROP TABLE " + long)
		require.NoError(t, err)
		require.NoError(t, g.start(t, "0.2.0", release02))
		assert.Equal(t, old.ID, g.onlyCopy(t, copyReady).ID, "the next start removes the unfinished copy")
		require.NoError(t, g.start(t, "0.3.0", release03))
		assert.Greater(t, g.onlyCopy(t, copyReady).ID, old.ID)
	})

	t.Run("an old copy that was not deleted is deleted at the next start", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		require.NoError(t, g.start(t, "0.2.0", release02))
		// As on MySQL after a crash between "the new copy counts" and the delete.
		sess := g.session(t)
		next := &tableCopy{Status: copyReady, OrbitVersion: "0.3.0"}
		_, err := sess.Insert(next)
		require.NoError(t, err)
		require.NoError(t, copyTable(sess, g.dialect(), LogTable, next.tableFor(LogTable)))

		require.NoError(t, g.start(t, "0.2.0", release02))
		assert.Equal(t, next.ID, g.onlyCopy(t, copyReady).ID)
	})

	t.Run("an upgrade that failed half-way keeps the copy from before it", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		g.addApp(t, "app-in-0.1.0")
		before := g.orbitState(t)

		for range 3 { // The pod restarts and fails again.
			require.ErrorContains(t, g.start(t, "0.3.0", failing(release03)), "test: fails")
		}
		c := g.onlyCopy(t, copyUpgrading)
		require.NoError(t, g.start(t, "0.4.0", release04), "a fixed release finishes the upgrade")
		assert.Equal(t, c.ID, g.onlyCopy(t, copyReady).ID)

		require.NoError(t, g.restore(t, AddMigrations))
		assert.Equal(t, before, g.orbitState(t))
	})

	t.Run("after a failed upgrade and a normal start, the next upgrade copies again", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		require.Error(t, g.start(t, "0.2.0", failing(release02)))
		c := g.onlyCopy(t, copyUpgrading)

		require.NoError(t, g.start(t, "0.1.0", AddMigrations), "0.1.0 can still run, so it goes on")
		assert.Equal(t, c.ID, g.onlyCopy(t, copyReady).ID)
		g.addApp(t, "app-after-the-failure")

		require.NoError(t, g.start(t, "0.3.0", release03))
		next := g.onlyCopy(t, copyReady)
		assert.Greater(t, next.ID, c.ID)
		assert.Equal(t, []string{"app-after-the-failure"}, g.apps(t, next.tableFor(AppLifecycleTable.Name)))
	})
}

// TestIntegrationCopyWithManyReplicas starts several replicas of a new release at
// once. MySQL and PostgreSQL only: SQLite runs one replica.
func TestIntegrationCopyWithManyReplicas(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)
	if db.IsTestDbSQLite() {
		t.Skip("SQLite runs one replica only")
	}
	g := newGateDB(t)
	require.NoError(t, g.start(t, "0.1.0", AddMigrations))
	g.addApp(t, "app-in-0.1.0")
	before := g.orbitState(t)

	const replicas = 4
	done := make(chan error, replicas)
	for range replicas {
		go func() {
			var err error
			for range 200 { // Kubernetes restarts a replica that gets no lock.
				if err = migrate(t.Context(), g.engine, setting.NewCfg(), grafanaMigrations, "0.3.0", release03); err == nil {
					break
				}
				time.Sleep(50 * time.Millisecond)
			}
			done <- err
		}()
	}
	for range replicas {
		require.NoError(t, <-done)
	}
	assert.Equal(t, int64(1), g.onlyCopy(t, copyReady).ID, "one replica made one copy")
	require.NoError(t, g.restore(t, AddMigrations))
	assert.Equal(t, before, g.orbitState(t))
}

// TestIntegrationRestore checks the way back from an upgrade, on the database
// GRAFANA_TEST_DB selects.
func TestIntegrationRestore(t *testing.T) {
	testutil.SkipIntegrationTestInShortMode(t)

	// upgraded returns a database that went from 0.1.0 to 0.4.0, and its state
	// from just before.
	upgraded := func(t *testing.T) (gateDB, map[string]any) {
		t.Helper()
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		_, err := g.engine.Exec("INSERT INTO orbit_app_lifecycle (org_id, plugin_id, status, accepted_by, accepted_at, accepted_version, created, updated) VALUES (9007199254740993, 'برنامه-€-𝄞', 'it''s', 7, '2026-12-16 15:46:01', '1.0.0', '2026-12-16 15:46:02', '2026-12-16 15:46:03')")
		require.NoError(t, err)
		g.addApp(t, "deleted-app") // Leaves a gap in the ids.
		g.addApp(t, "app-in-0.1.0")
		_, err = g.engine.Exec("DELETE FROM orbit_app_lifecycle WHERE plugin_id = 'deleted-app'")
		require.NoError(t, err)
		before := g.orbitState(t)
		require.NoError(t, g.start(t, "0.4.0", release04))
		g.addApp(t, "app-in-0.4.0")
		return g, before
	}

	t.Run("puts tables, indexes and rows back, and the older version runs again", func(t *testing.T) {
		g, before := upgraded(t)
		grafana := g.grafanaTables(t)
		require.ErrorContains(t, g.start(t, "0.1.0", AddMigrations), `go back to this version with "grafana cli orbit restore"`)

		require.NoError(t, g.restore(t, AddMigrations)) // Run by the older version.
		assert.Equal(t, before, g.orbitState(t))
		assert.Equal(t, grafana, g.grafanaTables(t))
		c := g.onlyCopy(t, copyReady)

		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		assert.Equal(t, before, g.orbitState(t))
		g.addApp(t, "app-after-restore") // Gets a free id on every database.
		now := time.Now()
		_, err := g.engine.Insert(&lifecycleRow{OrgID: 1, PluginID: "app-after-restore", Status: "x", Created: now, Updated: now})
		require.Error(t, err, "the unique index is back")

		require.NoError(t, g.start(t, "0.4.0", release04), "the upgrade can run again")
		assert.Greater(t, g.onlyCopy(t, copyReady).ID, c.ID)
	})

	t.Run("the newer version can run it, and it can be repeated", func(t *testing.T) {
		g, before := upgraded(t)
		require.NoError(t, g.restore(t, release04))
		assert.Equal(t, before, g.orbitState(t))
		require.NoError(t, g.restore(t, release04))
		assert.Equal(t, before, g.orbitState(t))
	})

	t.Run("a restore that stopped half-way blocks every start until it is run again", func(t *testing.T) {
		g, before := upgraded(t)
		stops := func(s Steps) {
			AddMigrations(stepsFunc(func(id string, m migrator.Migration) {
				if id == "create orbit_schema_compat table" {
					m = migrator.NewRawSQLMigration("ALTER TABLE orbit_no_such_table DROP COLUMN x")
				}
				s.AddMigration(id, m)
			}))
		}
		require.ErrorContains(t, g.restore(t, stops), "the restore did not finish; the copy is unchanged, so run the restore again")
		c := g.onlyCopy(t, copyRestoring)
		assert.NotEqual(t, before, g.orbitState(t))

		half := g.orbitState(t)
		require.EqualError(t, g.start(t, "0.1.0", AddMigrations), `orbit migrations not run: a restore of Orbit's tables did not finish: Orbit changed nothing; run "grafana cli orbit restore" again`)
		require.ErrorContains(t, g.start(t, "0.4.0", release04), "a restore of Orbit's tables did not finish")
		assert.Equal(t, half, g.orbitState(t))
		assert.Equal(t, c.ID, g.onlyCopy(t, copyRestoring).ID)

		info, err := readCopy(g.engine, g.cfg, AddMigrations)
		require.NoError(t, err)
		assert.True(t, info.Interrupted)
		require.NoError(t, g.restore(t, AddMigrations))
		assert.Equal(t, before, g.orbitState(t))
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
	})

	t.Run("a restore killed while it dropped the tables can be run again", func(t *testing.T) {
		g, before := upgraded(t)
		require.NoError(t, g.onlyCopy(t, copyReady).setStatus(g.session(t), copyRestoring))
		for _, table := range []string{LogTable, SchemaCompatTable.Name} {
			_, err := g.engine.Exec("DROP TABLE " + table)
			require.NoError(t, err)
		}
		require.ErrorContains(t, g.start(t, "0.4.0", release04), "a restore of Orbit's tables did not finish")
		require.NoError(t, g.restore(t, AddMigrations))
		assert.Equal(t, before, g.orbitState(t))
	})

	t.Run("goes back from an upgrade that failed half-way", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
		g.addApp(t, "app-in-0.1.0")
		before := g.orbitState(t)
		require.Error(t, g.start(t, "0.4.0", failing(release04)))

		require.NoError(t, g.restore(t, AddMigrations))
		assert.Equal(t, before, g.orbitState(t))
		require.NoError(t, g.start(t, "0.1.0", AddMigrations))
	})

	t.Run("changes nothing without a copy or with a build that does not know the copy", func(t *testing.T) {
		g := newGateDB(t)
		require.NoError(t, g.start(t, "0.2.0", release02))
		before := g.snapshot(t)
		require.ErrorIs(t, g.restore(t, release02), ErrNoCopy)
		assert.Equal(t, before, g.snapshot(t))

		require.NoError(t, g.start(t, "0.3.0", release03))
		before = g.snapshot(t)
		require.EqualError(t, g.restore(t, AddMigrations), `the copy holds 1 migrations this Orbit build does not know, the first is "test 0.2.0: add note": run the restore with Orbit 0.3.0, which made the copy, or newer`)
		assert.Equal(t, before, g.snapshot(t))
		require.ErrorContains(t, g.start(t, "0.1.0", AddMigrations), "or restore the database backup taken before the upgrade", "this build cannot use the copy, so the message does not offer it")
	})

	t.Run("describes the copy and changes nothing", func(t *testing.T) {
		g, _ := upgraded(t)
		before := g.snapshot(t)
		info, err := readCopy(g.engine, g.cfg, AddMigrations)
		require.NoError(t, err)
		assert.Equal(t, "0.4.0", info.OrbitVersion)
		assert.False(t, info.Interrupted)
		assert.Equal(t, []CopiedTable{
			{Name: AppLifecycleTable.Name, RowsNow: 3, RowsOld: 2},
			{Name: LogTable, RowsNow: 9, RowsOld: 5},
			{Name: SchemaCompatTable.Name, RowsNow: 2, RowsOld: 1},
			{Name: "orbit_test_new", RowsNow: 0, RowsOld: -1},
		}, info.Tables)
		assert.Equal(t, before, g.snapshot(t))
	})

	t.Run("does not run while a replica migrates", func(t *testing.T) {
		if db.IsTestDbSQLite() {
			t.Skip("SQLite runs one replica only")
		}
		g, _ := upgraded(t)
		pause := &pausedMigration{reached: make(chan struct{}), release: make(chan struct{})}
		done := make(chan error, 1)
		go func() {
			done <- migrate(t.Context(), g.engine, g.cfg, grafanaMigrations, "0.5.0", func(s Steps) {
				release04(s)
				s.AddMigration("test: pause", pause)
			})
		}()
		select {
		case <-pause.reached:
		case err := <-done:
			t.Fatalf("the replica did not pause: %v", err)
		}
		before := g.orbitState(t)
		require.ErrorIs(t, g.restore(t, release04), migrator.ErrLockDB)
		assert.Equal(t, before, g.orbitState(t))
		close(pause.release)
		require.NoError(t, <-done)
	})
}

// TestTableNamesLeaveRoomForACopy keeps the names in the migration list short
// enough to copy and out of the way of the copies.
func TestTableNamesLeaveRoomForACopy(t *testing.T) {
	d := migrator.NewDialect(migrator.SQLite)
	AddMigrations(stepsFunc(func(id string, m migrator.Migration) {
		if _, ok := m.(*migrator.AddTableMigration); !ok {
			return
		}
		name := strings.Split(m.SQL(d), "`")[1]
		assert.True(t, strings.HasPrefix(name, Scope+"_"), "%s: the table name must start with orbit_", id)
		assert.False(t, name == tableCopyTable.Name || strings.HasPrefix(name, copyPrefix), "%s: this name is for the copies", id)
		assert.LessOrEqual(t, len((&tableCopy{ID: 999999}).tableFor(name)), maxTableName, "%s: the table name is too long to copy", id)
	}))
}
