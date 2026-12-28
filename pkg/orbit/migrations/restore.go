package migrations

import (
	"context"
	"errors"
	"fmt"
	"slices"
	"strings"
	"time"

	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// This file puts the copy that copy.go made back: the way back from an Orbit
// upgrade (.orbit/docs/MIGRATIONS.md, section 8).
//
// A restore drops Orbit's tables, builds them again with the migrations that
// had run when the copy was made, and fills them from the copy. The migration
// list is append-only, so those migrations give the same tables, keys and
// indexes on every database. The restored orbit_schema_compat and
// orbit_migration_log let the older Orbit start again.
//
// MySQL cannot undo a DROP or CREATE, so a restore can stop half-way. The copy
// itself never changes during a restore, and its status is "restoring" until
// the last row is back: until then the version gate lets no Orbit start, and
// running the restore again starts it from the beginning.

// RestoreCommand is what the operator types to restore. The version gate names
// it in its message.
const RestoreCommand = "grafana cli orbit restore"

// ErrNoCopy means that the database holds no copy to restore.
var ErrNoCopy = errors.New("there is no copy of Orbit's tables in this database: Orbit makes one before an upgrade changes them")

// CopyInfo describes the copy that a restore would put back.
type CopyInfo struct {
	Created      time.Time
	OrbitVersion string // The Orbit version whose upgrade the copy was made for.
	Interrupted  bool   // A restore has started and not finished.
	Tables       []CopiedTable
}

// CopiedTable is one Orbit table, now and in the copy. Rows are -1 where the
// table does not exist.
type CopiedTable struct {
	Name             string
	RowsNow, RowsOld int64
}

// ReadCopy returns the copy that Restore would put back, or the reason why this
// build cannot restore it. It changes nothing.
func ReadCopy(engine *xorm.Engine, cfg *setting.Cfg) (*CopyInfo, error) {
	return readCopy(engine, cfg, AddMigrations)
}

func readCopy(engine *xorm.Engine, cfg *setting.Cfg, add func(Steps)) (*CopyInfo, error) {
	sess := engine.NewSession()
	defer sess.Close()
	d := migrator.NewDialect(engine.DriverName())

	c, _, err := usableCopy(sess, d, knownMigrations(engine, cfg, add))
	if err != nil {
		return nil, err
	}
	now, err := orbitTables(sess, d)
	if err != nil {
		return nil, err
	}
	old, err := c.tables(sess, d)
	if err != nil {
		return nil, err
	}

	info := &CopyInfo{Created: c.Created, OrbitVersion: c.OrbitVersion, Interrupted: c.Status == copyRestoring}
	names := append(slices.Clone(now), old...)
	slices.Sort(names)
	for _, name := range slices.Compact(names) {
		t := CopiedTable{Name: name, RowsNow: -1, RowsOld: -1}
		if slices.Contains(now, name) {
			if t.RowsNow, err = countRows(sess, name); err != nil {
				return nil, err
			}
		}
		if slices.Contains(old, name) {
			if t.RowsOld, err = countRows(sess, c.tableFor(name)); err != nil {
				return nil, err
			}
		}
		info.Tables = append(info.Tables, t)
	}
	return info, nil
}

// Restore replaces Orbit's tables with the copy from before the last upgrade,
// inside Grafana's migration lock. Everything Orbit stored since is lost, and no
// Grafana server may use the database meanwhile. The copy stays, so a restore
// can be repeated.
func Restore(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg) error {
	return restore(ctx, engine, cfg, AddMigrations)
}

func restore(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg, add func(Steps)) error {
	sess := engine.NewSession()
	defer sess.Close()
	c, ids, err := usableCopy(sess, migrator.NewDialect(engine.DriverName()), knownMigrations(engine, cfg, add))
	if err != nil {
		return err
	}

	err = run(ctx, engine, cfg, func(mg *migrator.Migrator) {
		mg.AddMigration("remove orbit's tables before a restore", &clearTables{copyID: c.ID})
		mg.AddCreateMigration()
		add(selectedSteps{Steps: mg, ids: ids})
		mg.AddMigration("fill orbit's tables from the copy", &fillTables{copyID: c.ID})
	})
	if errors.Is(err, migrator.ErrLockDB) {
		return fmt.Errorf("nothing was restored, because a Grafana server is migrating this database: stop every Grafana server that uses it, then run the restore again: %w", err)
	}
	if err != nil {
		return fmt.Errorf("the restore did not finish; the copy is unchanged, so run the restore again: %w", err)
	}
	return nil
}

// usableCopy returns the current copy and the migrations that had run when it
// was made. known lists the migrations of this build: it must know every one in
// the copy, or it could not build the old tables again.
func usableCopy(sess *xorm.Session, d migrator.Dialect, known []string) (*tableCopy, []string, error) {
	copies, err := readCopies(sess)
	if err != nil {
		return nil, nil, err
	}
	c := currentCopy(copies)
	if c == nil {
		return nil, nil, ErrNoCopy
	}
	tables, err := c.tables(sess, d)
	if err != nil {
		return nil, nil, err
	}
	if !slices.Contains(tables, LogTable) {
		return nil, nil, fmt.Errorf("the copy from %s has no %s, so it cannot be restored: restore the database backup taken before the upgrade", c.Created.UTC().Format(time.RFC3339), LogTable)
	}
	ids, err := loggedMigrations(sess, c.tableFor(LogTable))
	if err != nil {
		return nil, nil, err
	}
	if unknown := without(ids, known); len(unknown) > 0 {
		return nil, nil, fmt.Errorf("the copy holds %d migrations this Orbit build does not know, the first is %q: run the restore with Orbit %s, which made the copy, or newer", len(unknown), unknown[0], c.OrbitVersion)
	}
	return c, ids, nil
}

// tables returns the names of the tables in the copy, as Orbit knows them.
func (c *tableCopy) tables(sess *xorm.Session, d migrator.Dialect) ([]string, error) {
	names, err := tablesWithPrefix(sess, d, c.prefix())
	for i, name := range names {
		names[i] = Scope + "_" + strings.TrimPrefix(name, c.prefix())
	}
	return names, err
}

// selectedSteps adds only the migrations in ids.
type selectedSteps struct {
	Steps
	ids []string
}

func (s selectedSteps) AddMigration(id string, m migrator.Migration) {
	if slices.Contains(s.ids, id) {
		s.Steps.AddMigration(id, m)
	}
}

// clearTables is the first step of a restore: it marks the copy as being
// restored, then drops Orbit's tables, so that the next steps build them again.
type clearTables struct {
	migrator.MigrationBase
	copyID int64
}

var _ migrator.CodeMigration = (*clearTables)(nil)

// SkipMigrationLog implements migrator.Migration.
func (s *clearTables) SkipMigrationLog() bool { return true }

// SQL implements migrator.Migration. It is only a description.
func (s *clearTables) SQL(migrator.Dialect) string { return "code migration: drop orbit tables" }

// Exec implements migrator.CodeMigration.
func (s *clearTables) Exec(sess *xorm.Session, mg *migrator.Migrator) error {
	c, err := copyByID(sess, s.copyID)
	if err != nil {
		return err
	}
	// On MySQL the first DROP commits this mark, before any table is gone.
	if err := c.setStatus(sess, copyRestoring); err != nil {
		return err
	}
	tables, err := orbitTables(sess, mg.Dialect)
	if err != nil {
		return err
	}
	for _, table := range tables {
		if _, err := sess.Exec(mg.Dialect.DropTable(table)); err != nil {
			return fmt.Errorf("drop %s: %w", table, err)
		}
	}
	// The engine read the log before this step dropped it.
	mg.RemoveMigrationLogs(mg.GetMigrationIDs(false)...)
	return nil
}

// fillTables is the last step of a restore. It changes only rows, so it is one
// transaction on every database: all rows are back and the copy is ready again,
// or nothing happened.
type fillTables struct {
	migrator.MigrationBase
	copyID int64
}

var _ migrator.CodeMigration = (*fillTables)(nil)

// SkipMigrationLog implements migrator.Migration.
func (s *fillTables) SkipMigrationLog() bool { return true }

// SQL implements migrator.Migration. It is only a description.
func (s *fillTables) SQL(migrator.Dialect) string { return "code migration: fill orbit tables" }

// Exec implements migrator.CodeMigration.
func (s *fillTables) Exec(sess *xorm.Session, mg *migrator.Migrator) error {
	c, err := copyByID(sess, s.copyID)
	if err != nil {
		return err
	}
	copied, err := c.tables(sess, mg.Dialect)
	if err != nil {
		return err
	}
	built, err := orbitTables(sess, mg.Dialect)
	if err != nil {
		return err
	}
	for _, table := range copied {
		if !slices.Contains(built, table) {
			// A migration that MySQL ran but never logged made it, so no Orbit
			// version has used it yet.
			mg.Logger.Warn("Not restored: no logged migration creates this table", "table", table)
			continue
		}
		if err := fillTable(sess, mg, c.tableFor(table), table); err != nil {
			return fmt.Errorf("fill %s from the copy: %w", table, err)
		}
	}
	return c.setStatus(sess, copyReady)
}

// fillTable replaces the rows of dst, which the migrations may have written,
// with those of src.
func fillTable(sess *xorm.Session, mg *migrator.Migrator, src, dst string) error {
	d := mg.Dialect
	from, err := tableColumns(sess, d, src)
	if err != nil {
		return err
	}
	to, err := tableColumns(sess, d, dst)
	if err != nil {
		return err
	}
	if extra := without(from, to); len(extra) > 0 {
		mg.Logger.Warn("Not restored: no logged migration creates these columns", "table", dst, "columns", extra)
	}
	columns := slices.DeleteFunc(from, func(name string) bool { return !slices.Contains(to, name) })
	if _, err := sess.Exec("DELETE FROM " + d.Quote(dst)); err != nil {
		return err
	}
	if _, err := sess.Exec(d.CopyTableData(src, dst, columns, columns)); err != nil {
		return err
	}
	if d.DriverName() == migrator.Postgres && slices.Contains(columns, "id") {
		// PostgreSQL does not move a sequence when a row brings its own id.
		_, err := sess.Exec(fmt.Sprintf("SELECT setval(pg_get_serial_sequence('%s', 'id'), COALESCE(MAX(id), 0) + 1, false) FROM %s", d.Quote(dst), d.Quote(dst)))
		return err
	}
	return nil
}

// copyByID returns the current copy, which must still be the one that the
// restore looked at before it had the migration lock.
func copyByID(sess *xorm.Session, id int64) (*tableCopy, error) {
	copies, err := readCopies(sess)
	if err != nil {
		return nil, err
	}
	c := currentCopy(copies)
	if c == nil || c.ID != id {
		return nil, fmt.Errorf("the copy of Orbit's tables changed since the restore started: a Grafana server is using this database")
	}
	return c, nil
}

// tableColumns returns the column names of a table, in order.
func tableColumns(sess *xorm.Session, d migrator.Dialect, table string) (columns []string, err error) {
	rows, err := sess.QueryRows("SELECT * FROM " + d.Quote(table) + " WHERE 1 = 0")
	if err != nil {
		return nil, err
	}
	defer func() { err = errors.Join(err, rows.Close()) }()
	return rows.Columns()
}

func countRows(sess *xorm.Session, table string) (int64, error) {
	n, err := sess.Table(table).Count()
	if err != nil {
		return 0, fmt.Errorf("count the rows of %s: %w", table, err)
	}
	return n, nil
}
