package migrations

import (
	"context"
	"errors"
	"fmt"
	"slices"
	"time"

	"github.com/Masterminds/semver/v3"

	"github.com/grafana/grafana/pkg/registry"
	"github.com/grafana/grafana/pkg/services/sqlstore/migrator"
	"github.com/grafana/grafana/pkg/setting"
	"github.com/grafana/grafana/pkg/util/xorm"
)

// This file is Orbit's one boundary to Grafana's migration engine
// (pkg/services/sqlstore/migrator): it alone creates and runs a Grafana
// Migrator, adds the log table and reads Grafana's [database] lock settings.
// If a Grafana update changes the engine, only this file changes; the
// migration list in migrations.go talks to Steps, never to the engine.
// .orbit/contracts.json and engine_test.go fail when the engine calls used
// here change or disappear.
//
// Safety rules this file enforces before any Orbit migration runs (a failed
// check stops Grafana's start-up with an error that names the problem, and
// writes nothing):
//  1. Every migration Grafana registers is recorded as successful in Grafana's
//     migration_log. This catches a failed or unfinished Grafana run and
//     [database] skip_migrations on a database that was never migrated.
//  2. Every Grafana column in GrafanaColumns exists.
//  3. This build is not older than the oldest Orbit version recorded in
//     orbit_schema_compat (the version gate). Unlike 1 and 2, this is read
//     inside the migration run, under Grafana's lock, so a replica never
//     decides while another one is still migrating.
//  4. No restore of Orbit's tables stopped half-way (restore.go).
//
// Before the first migration that has not run, copy.go copies Orbit's own
// tables: the way back, which restore.go takes.
//
// Rules the code cannot enforce, kept in .claude/rules/orbit-data.md
// (Migrations): one schema change per migration, because MySQL
// commits DDL at once and cannot roll it back; keep migration_locking on
// when several Grafana instances share a database; keep data steps short,
// because they run inside start-up; back up before an upgrade, because the
// copy covers Orbit's tables only.

// Scope names Orbit's migrator. Grafana's engine names the log table
// <scope>_migration_log.
const Scope = "orbit"

// LogTable is where the engine records each Orbit migration that has run.
// It must never be renamed: a new name would make the engine run every
// migration again on a database that already has Orbit's tables.
const LogTable = Scope + "_migration_log"

// Steps is all that Orbit's migration list needs from the engine: add one
// migration, in order, under an ID that never changes.
type Steps interface {
	AddMigration(id string, m migrator.Migration)
}

// Grafana's Migrator must keep satisfying Steps; the build fails otherwise.
var _ Steps = (*migrator.Migrator)(nil)

// Migrate checks the database (the rules above), then runs the Orbit
// migrations that have not run yet, inside Grafana's migration lock when
// [database] migration_locking is on (the default). grafana is the same
// migration list Grafana ran at start-up, so the check matches this build.
// version is this build's Orbit version (.orbit/VERSION).
func Migrate(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg, grafana registry.DatabaseMigrator, version string) error {
	return migrate(ctx, engine, cfg, grafana, version, AddMigrations)
}

// migrate is Migrate with the migration list as an argument, so that tests can
// run older and newer Orbit builds against one database.
func migrate(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg, grafana registry.DatabaseMigrator, version string, add func(Steps)) error {
	if err := checkGrafana(engine, cfg, grafana); err != nil {
		return fmt.Errorf("orbit migrations not run: %w", err)
	}

	err := run(ctx, engine, cfg, func(mg *migrator.Migrator) {
		mg.AddMigration("check the oldest orbit version for this database", &versionGate{version: version})
		mg.AddMigration("copy orbit's tables before new migrations", &copyBeforeMigrating{version: version})
		mg.AddCreateMigration()
		add(mg)
		mg.AddMigration("finish the orbit upgrade", &finishUpgrade{})
	})
	// The gate is not a failed migration: show the operator its message without
	// the engine's "migration failed" in front.
	var stop *gateError
	if errors.As(err, &stop) {
		return fmt.Errorf("orbit migrations not run: %w", stop)
	}
	return err
}

// run runs the migrations that add gives it with Orbit's own migrator, inside
// Grafana's migration lock when [database] migration_locking is on.
func run(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg, add func(*migrator.Migrator)) error {
	mg := migrator.NewScopedMigrator(engine, cfg, Scope)
	add(mg)
	sec := cfg.Raw.Section("database")
	return mg.RunMigrations(ctx,
		sec.Key("migration_locking").MustBool(true),
		sec.Key("locking_attempt_timeout_sec").MustInt(),
	)
}

// knownMigrations returns the IDs that a run of add logs.
func knownMigrations(engine *xorm.Engine, cfg *setting.Cfg, add func(Steps)) []string {
	mg := migrator.NewScopedMigrator(engine, cfg, Scope)
	mg.AddCreateMigration()
	add(mg)
	return mg.GetMigrationIDs(true)
}

// checkGrafana enforces rules 1 and 2. Grafana's engine leaves no lasting
// trace of a failure or a warning: a failed migration's log row is rolled back
// with it, and a migration skipped by its condition ("already executed, but not
// recorded") is logged as a success. A registered migration missing from the
// log is therefore the signal Orbit can rely on.
func checkGrafana(engine *xorm.Engine, cfg *setting.Cfg, grafana registry.DatabaseMigrator) error {
	mg := migrator.NewMigrator(engine, cfg)
	exists, err := engine.IsTableExist("migration_log")
	if err != nil {
		return fmt.Errorf("check Grafana's migration_log: %w", err)
	}
	if !exists {
		return fmt.Errorf("the migration_log table is missing: Grafana's migrations have not run (check [database] skip_migrations)")
	}

	grafana.AddMigration(mg)
	done, err := mg.GetMigrationLog()
	if err != nil {
		return fmt.Errorf("read Grafana's migration_log: %w", err)
	}
	var missing []string
	for _, id := range mg.GetMigrationIDs(true) {
		if _, ok := done[id]; !ok {
			missing = append(missing, id)
		}
	}
	if len(missing) > 0 {
		return fmt.Errorf("%d Grafana migrations have not run successfully, the first is %q: fix Grafana's migrations first (see Grafana's start-up log and [database] skip_migrations)", len(missing), missing[0])
	}

	for _, c := range GrafanaColumns {
		sql, args := mg.Dialect.ColumnCheckSQL(c.Table, c.Column)
		rows, err := engine.SQL(sql, args...).Query()
		if err != nil {
			return fmt.Errorf("check Grafana column %s.%s: %w", c.Table, c.Column, err)
		}
		if len(rows) == 0 {
			return fmt.Errorf("the Grafana column %s.%s, which Orbit's tables refer to, is missing", c.Table, c.Column)
		}
	}
	return nil
}

// schemaCompat is one row of orbit_schema_compat: from this row on, only
// OldestVersion and newer Orbit versions can run on the database.
type schemaCompat struct {
	ID            int64     `xorm:"pk autoincr 'id'"`
	OldestVersion string    `xorm:"oldest_version"`
	Created       time.Time `xorm:"created"`
}

// TableName tells xorm which table schemaCompat maps to.
func (schemaCompat) TableName() string { return SchemaCompatTable.Name }

// oldestVersionMigration records the oldest Orbit version that can still run on
// the database. It is a migration of its own, so it runs once, in order and
// under the lock, and is stored before the change that needs it: if that change
// then fails half-way, an Orbit that is too old already stops.
type oldestVersionMigration struct {
	migrator.MigrationBase
	version string
}

var _ migrator.CodeMigration = (*oldestVersionMigration)(nil)

// NewOldestVersionMigration returns the migration that records version as the
// oldest Orbit version that can still run on the database.
func NewOldestVersionMigration(version string) migrator.Migration {
	return &oldestVersionMigration{version: version}
}

// SQL implements migrator.Migration. It is only the description in the log.
func (m *oldestVersionMigration) SQL(migrator.Dialect) string {
	return "code migration: oldest orbit version " + m.version
}

// Exec implements migrator.CodeMigration.
func (m *oldestVersionMigration) Exec(sess *xorm.Session, _ *migrator.Migrator) error {
	_, err := sess.Insert(&schemaCompat{OldestVersion: m.version, Created: time.Now()})
	return err
}

// gateError is the version gate's reason to stop start-up.
type gateError struct{ msg string }

func (e *gateError) Error() string { return e.msg }

// versionGate enforces rules 3 and 4. It is the first step of every run and only
// reads. It is never logged as done, so it runs at every start.
type versionGate struct {
	migrator.MigrationBase
	version string
}

var _ migrator.CodeMigration = (*versionGate)(nil)

// SkipMigrationLog implements migrator.Migration.
func (g *versionGate) SkipMigrationLog() bool { return true }

// SQL implements migrator.Migration. It is only a description.
func (g *versionGate) SQL(migrator.Dialect) string { return "code migration: orbit version gate" }

// Exec implements migrator.CodeMigration.
func (g *versionGate) Exec(sess *xorm.Session, mg *migrator.Migrator) error {
	copies, err := readCopies(sess)
	if err != nil {
		return err
	}
	if c := currentCopy(copies); c != nil && c.Status == copyRestoring {
		return &gateError{fmt.Sprintf("a restore of Orbit's tables did not finish: Orbit changed nothing; run \"%s\" again", RestoreCommand)}
	}
	unknown, err := unknownMigrations(sess, mg)
	if err != nil {
		return err
	}
	oldest, err := oldestVersion(sess)
	if err != nil {
		return err
	}
	if oldest == nil {
		if len(unknown) == 0 {
			return nil // A database without a record: new, or from an Orbit before the gate.
		}
		return &gateError{fmt.Sprintf("%s has %d migrations this Orbit build does not know, the first is %q, and %s does not say which Orbit versions can use this database: Orbit changed nothing; run the newer Orbit version, or restore the database backup taken before the upgrade", LogTable, len(unknown), unknown[0], SchemaCompatTable.Name)}
	}

	version, err := semver.NewVersion(g.version)
	if err != nil {
		return &gateError{fmt.Sprintf("the version of this Orbit build, %q, is not a version number: %s", g.version, err)}
	}
	if version.LessThan(oldest) {
		wayBack := "restore the database backup taken before the upgrade"
		if _, _, err := usableCopy(sess, mg.Dialect, mg.GetMigrationIDs(true)); err == nil {
			wayBack = fmt.Sprintf("go back to this version with \"%s\", which puts back the copy of Orbit's tables from before the upgrade", RestoreCommand)
		}
		return &gateError{fmt.Sprintf("this is Orbit %s, but a newer Orbit changed this database and it now needs Orbit %s or newer: Orbit changed nothing; run Orbit %s or newer, or %s", version, oldest, oldest, wayBack)}
	}
	if len(unknown) > 0 {
		mg.Logger.Info("A newer Orbit used this database, and this version can still run on it", "version", version, "oldestVersion", oldest, "unknownMigrations", len(unknown))
	}
	return nil
}

// unknownMigrations returns the logged Orbit migrations that this build does not
// know, sorted: a newer Orbit ran them.
func unknownMigrations(sess *xorm.Session, mg *migrator.Migrator) ([]string, error) {
	done, err := loggedMigrations(sess, LogTable)
	if err != nil {
		return nil, err
	}
	unknown := without(done, mg.GetMigrationIDs(true))
	slices.Sort(unknown)
	return unknown, nil
}

// oldestVersion returns the highest version recorded in orbit_schema_compat, or
// nil when there is no record. A record that is not a version stops start-up:
// Orbit cannot tell whether it may run.
func oldestVersion(sess *xorm.Session) (*semver.Version, error) {
	exists, err := sess.IsTableExist(SchemaCompatTable.Name)
	if err != nil || !exists {
		return nil, err
	}
	var rows []schemaCompat
	if err := sess.Find(&rows); err != nil {
		return nil, fmt.Errorf("read %s: %w", SchemaCompatTable.Name, err)
	}
	var oldest *semver.Version
	for _, r := range rows {
		v, err := semver.NewVersion(r.OldestVersion)
		if err != nil {
			return nil, &gateError{fmt.Sprintf("%s holds %q, which is not a version number: Orbit changed nothing; restore the database backup", SchemaCompatTable.Name, r.OldestVersion)}
		}
		if oldest == nil || v.GreaterThan(oldest) {
			oldest = v
		}
	}
	return oldest, nil
}
