package migrations

import (
	"errors"
	"fmt"
	"slices"
	"strings"
	"time"

	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// This file keeps the way back from an Orbit upgrade: a copy of Orbit's own
// tables from just before the upgrade, inside the same database
// (.orbit/docs/MIGRATIONS.md, section 8). engine.go runs its steps; restore.go
// puts the copy back.
//
//   - copyBeforeMigrating runs after the version gate. When this build has
//     migrations that have not run, it copies every orbit_ table first.
//   - finishUpgrade runs last and records that the upgrade finished.
//
// Rules:
//   - Only orbit_ tables are copied, never a Grafana table.
//   - The new copy is complete before the old one is deleted, so a copy that
//     fails half-way loses nothing: no migration ran, and the old copy is there.
//   - An upgrade that stopped half-way keeps the copy from before it. Copying
//     again would replace the good tables with half-changed ones. The next copy
//     is made only after an Orbit version has started normally again.

// copyPrefix starts the name of every copied table: orbit_copy_<copy id>_<name
// without orbit_>. No table in the migration list may start with it.
const copyPrefix = "orbit_copy_"

// maxTableName is PostgreSQL's limit for a table name; MySQL's is 64. A longer
// name would be cut without an error, so copying stops instead.
const maxTableName = 63

// tableCopyTable records the copies. The migration list does not create it: it
// must exist before the list runs, and a restore must not touch it.
var tableCopyTable = migrator.Table{
	Name: "orbit_copy",
	Columns: []*migrator.Column{
		{Name: "id", Type: migrator.DB_BigInt, IsPrimaryKey: true, IsAutoIncrement: true},
		{Name: "status", Type: migrator.DB_NVarchar, Length: 40, Nullable: false},
		{Name: "orbit_version", Type: migrator.DB_NVarchar, Length: 50, Nullable: false},
		{Name: "created", Type: migrator.DB_DateTime, Nullable: false},
		{Name: "updated", Type: migrator.DB_DateTime, Nullable: false},
	},
	PrimaryKeys: []string{"id"},
}

const (
	copyUnfinished = "copying"   // Not complete: never used, deleted at the next start.
	copyUpgrading  = "upgrading" // Complete; the migrations after it have not all succeeded.
	copyReady      = "ready"     // Complete; an Orbit version has started normally since.
	copyRestoring  = "restoring" // Complete; a restore has started and not finished.
)

// tableCopy is one row of orbit_copy.
type tableCopy struct {
	ID           int64     `xorm:"pk autoincr 'id'"`
	Status       string    `xorm:"status"`
	OrbitVersion string    `xorm:"orbit_version"` // The build that made it, before its own migrations.
	Created      time.Time `xorm:"created"`
	Updated      time.Time `xorm:"updated"`
}

// TableName tells xorm which table tableCopy maps to.
func (tableCopy) TableName() string { return tableCopyTable.Name }

func (c *tableCopy) prefix() string { return fmt.Sprintf("%s%d_", copyPrefix, c.ID) }

// tableFor returns the name of the copy of an orbit_ table.
func (c *tableCopy) tableFor(table string) string {
	return c.prefix() + strings.TrimPrefix(table, Scope+"_")
}

func (c *tableCopy) setStatus(sess *xorm.Session, status string) error {
	if _, err := sess.ID(c.ID).Cols("status").Update(&tableCopy{Status: status}); err != nil {
		return fmt.Errorf("set the copy of Orbit's tables to %q: %w", status, err)
	}
	c.Status = status
	return nil
}

// copyBeforeMigrating is the step that makes the copy. It is never logged as
// done, so it runs at every start, under the migration lock.
type copyBeforeMigrating struct {
	migrator.MigrationBase
	version string
}

var _ migrator.CodeMigration = (*copyBeforeMigrating)(nil)

// SkipMigrationLog implements migrator.Migration.
func (s *copyBeforeMigrating) SkipMigrationLog() bool { return true }

// SQL implements migrator.Migration. It is only a description.
func (s *copyBeforeMigrating) SQL(migrator.Dialect) string {
	return "code migration: copy orbit tables"
}

// Exec implements migrator.CodeMigration. PostgreSQL and SQLite run it as one
// transaction. MySQL commits at each CREATE and DROP, so there the order
// matters: the copy counts only once its status leaves "copying".
func (s *copyBeforeMigrating) Exec(sess *xorm.Session, mg *migrator.Migrator) error {
	current, err := cleanCopies(sess, mg.Dialect)
	if err != nil {
		return err
	}
	pending, err := pendingMigrations(sess, mg)
	if err != nil || len(pending) == 0 {
		return err
	}
	if current != nil && current.Status == copyUpgrading {
		mg.Logger.Warn("An earlier Orbit upgrade did not finish: keeping the copy of Orbit's tables from before it", "copy", current.ID, "created", current.Created)
		return nil
	}
	tables, err := orbitTables(sess, mg.Dialect)
	if err != nil || len(tables) == 0 { // None: the first Orbit on this database.
		return err
	}

	start := time.Now()
	if _, err := sess.Exec(mg.Dialect.CreateTableSQL(&tableCopyTable)); err != nil {
		return fmt.Errorf("create %s: %w", tableCopyTable.Name, err)
	}
	next := &tableCopy{Status: copyUnfinished, OrbitVersion: s.version, Created: start, Updated: start}
	if _, err := sess.Insert(next); err != nil {
		return fmt.Errorf("record the copy of Orbit's tables: %w", err)
	}
	for _, table := range tables {
		if err := copyTable(sess, mg.Dialect, table, next.tableFor(table)); err != nil {
			return fmt.Errorf("copy %s before migrating: %w", table, err)
		}
	}
	if err := next.setStatus(sess, copyUpgrading); err != nil {
		return err
	}
	if current != nil {
		if err := deleteCopy(sess, mg.Dialect, current); err != nil {
			return err
		}
	}
	mg.Logger.Info("Copied Orbit's tables before migrating", "copy", next.ID, "tables", len(tables), "newMigrations", len(pending), "duration", time.Since(start))
	return nil
}

// finishUpgrade is the last step of a run: every migration of this build has
// succeeded, so the next upgrade makes a new copy.
type finishUpgrade struct {
	migrator.MigrationBase
}

var _ migrator.CodeMigration = (*finishUpgrade)(nil)

// SkipMigrationLog implements migrator.Migration.
func (s *finishUpgrade) SkipMigrationLog() bool { return true }

// SQL implements migrator.Migration. It is only a description.
func (s *finishUpgrade) SQL(migrator.Dialect) string { return "code migration: orbit upgrade finished" }

// Exec implements migrator.CodeMigration.
func (s *finishUpgrade) Exec(sess *xorm.Session, _ *migrator.Migrator) error {
	copies, err := readCopies(sess)
	if err != nil {
		return err
	}
	current := currentCopy(copies)
	if current == nil || current.Status != copyUpgrading {
		return nil
	}
	return current.setStatus(sess, copyReady)
}

// readCopies returns the recorded copies, the newest first.
func readCopies(sess *xorm.Session) ([]*tableCopy, error) {
	exists, err := sess.IsTableExist(tableCopyTable.Name)
	if err != nil || !exists {
		return nil, err
	}
	var copies []*tableCopy
	if err := sess.Desc("id").Find(&copies); err != nil {
		return nil, fmt.Errorf("read %s: %w", tableCopyTable.Name, err)
	}
	return copies, nil
}

// currentCopy returns the newest complete copy, or nil.
func currentCopy(copies []*tableCopy) *tableCopy {
	for _, c := range copies {
		if c.Status != copyUnfinished {
			return c
		}
	}
	return nil
}

// cleanCopies deletes every copy but the current one, which it returns: what a
// run that was killed on MySQL left behind.
func cleanCopies(sess *xorm.Session, d migrator.Dialect) (*tableCopy, error) {
	copies, err := readCopies(sess)
	if err != nil {
		return nil, err
	}
	current := currentCopy(copies)
	for _, c := range copies {
		if c == current {
			continue
		}
		if err := deleteCopy(sess, d, c); err != nil {
			return nil, err
		}
	}
	return current, nil
}

// deleteCopy drops a copy's tables, then its row: if it is stopped in between,
// the row still leads the next start to the tables that are left.
func deleteCopy(sess *xorm.Session, d migrator.Dialect, c *tableCopy) error {
	tables, err := tablesWithPrefix(sess, d, c.prefix())
	if err != nil {
		return err
	}
	for _, table := range tables {
		if _, err := sess.Exec(d.DropTable(table)); err != nil {
			return fmt.Errorf("delete the old copy %s: %w", table, err)
		}
	}
	if _, err := sess.ID(c.ID).Delete(&tableCopy{}); err != nil {
		return fmt.Errorf("delete copy %d from %s: %w", c.ID, tableCopyTable.Name, err)
	}
	return nil
}

// copyTable creates dst with the columns and rows of src. It copies values, not
// structure: a restore gets the structure from the migration list.
func copyTable(sess *xorm.Session, d migrator.Dialect, src, dst string) error {
	if len(dst) > maxTableName {
		return fmt.Errorf("the table name %s is longer than %d characters", dst, maxTableName)
	}
	from, to := d.Quote(src), d.Quote(dst)
	var statements []string
	switch d.DriverName() {
	case migrator.MySQL:
		// LIKE keeps the primary key, which some MySQL servers require
		// (sql_require_primary_key, group replication).
		statements = []string{"CREATE TABLE " + to + " LIKE " + from, "INSERT INTO " + to + " SELECT * FROM " + from}
	case migrator.Postgres:
		// Plain LIKE takes the columns only: no index names that clash, and no
		// default that uses the sequence of src.
		statements = []string{"CREATE TABLE " + to + " (LIKE " + from + ")", "INSERT INTO " + to + " SELECT * FROM " + from}
	case migrator.SQLite:
		statements = []string{"CREATE TABLE " + to + " AS SELECT * FROM " + from}
	default:
		return fmt.Errorf("unknown database type %q", d.DriverName())
	}
	for _, sql := range statements {
		if _, err := sess.Exec(sql); err != nil {
			return err
		}
	}
	return nil
}

// orbitTables returns Orbit's own tables, sorted, without the copies.
func orbitTables(sess *xorm.Session, d migrator.Dialect) ([]string, error) {
	tables, err := tablesWithPrefix(sess, d, Scope+"_")
	if err != nil {
		return nil, err
	}
	return slices.DeleteFunc(tables, func(name string) bool {
		return name == tableCopyTable.Name || strings.HasPrefix(name, copyPrefix)
	}), nil
}

// tablesWithPrefix lists the tables whose name starts with prefix, sorted. It
// reads through sess, so it sees what the running transaction has changed.
func tablesWithPrefix(sess *xorm.Session, d migrator.Dialect, prefix string) ([]string, error) {
	var sql string
	switch d.DriverName() {
	case migrator.MySQL:
		sql = "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE'"
	case migrator.Postgres:
		sql = "SELECT tablename FROM pg_tables WHERE schemaname = current_schema()"
	case migrator.SQLite:
		sql = "SELECT name FROM sqlite_master WHERE type = 'table'"
	default:
		return nil, fmt.Errorf("unknown database type %q", d.DriverName())
	}
	names, err := queryStrings(sess, sql)
	if err != nil {
		return nil, fmt.Errorf("list Orbit's tables: %w", err)
	}
	names = slices.DeleteFunc(names, func(name string) bool { return !strings.HasPrefix(name, prefix) })
	slices.Sort(names)
	return names, nil
}

// queryStrings returns the first column of a query.
func queryStrings(sess *xorm.Session, sql string) (values []string, err error) {
	rows, err := sess.QueryRows(sql)
	if err != nil {
		return nil, err
	}
	defer func() { err = errors.Join(err, rows.Close()) }()
	for rows.Next() {
		var v string
		if err := rows.Scan(&v); err != nil {
			return nil, err
		}
		values = append(values, v)
	}
	return values, rows.Err()
}

// loggedMigrations returns the IDs that a migration log table holds as
// successful, or none when the table does not exist.
func loggedMigrations(sess *xorm.Session, table string) ([]string, error) {
	exists, err := sess.IsTableExist(table)
	if err != nil || !exists {
		return nil, err
	}
	var done []migrator.MigrationLog
	if err := sess.Table(table).Find(&done); err != nil {
		return nil, fmt.Errorf("read %s: %w", table, err)
	}
	var ids []string
	for _, m := range done {
		if m.Success {
			ids = append(ids, m.MigrationID)
		}
	}
	return ids, nil
}

// pendingMigrations returns the migrations of this build that have not run yet.
func pendingMigrations(sess *xorm.Session, mg *migrator.Migrator) ([]string, error) {
	done, err := loggedMigrations(sess, LogTable)
	if err != nil {
		return nil, err
	}
	return without(mg.GetMigrationIDs(true), done), nil
}

// without returns the ids that are not in remove, in the same order.
func without(ids, remove []string) []string {
	return slices.DeleteFunc(slices.Clone(ids), func(id string) bool { return slices.Contains(remove, id) })
}
