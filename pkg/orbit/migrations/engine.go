package migrations

import (
	"context"
	"fmt"
	"slices"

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
//  3. orbit_migration_log holds no migration ID that this build does not know:
//     a newer Orbit used this database, so running an older one (a downgrade)
//     could break its data.
//
// Rules the code cannot enforce, kept in .claude/rules/orbit-structure.md
// (Database migrations): one schema change per migration, because MySQL
// commits DDL at once and cannot roll it back; keep migration_locking on
// when several Grafana instances share a database; keep data steps short,
// because they run inside start-up; back up before an upgrade, because a
// migration cannot be undone.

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
func Migrate(ctx context.Context, engine *xorm.Engine, cfg *setting.Cfg, grafana registry.DatabaseMigrator) error {
	if err := checkGrafana(engine, cfg, grafana); err != nil {
		return fmt.Errorf("orbit migrations not run: %w", err)
	}

	mg := migrator.NewScopedMigrator(engine, cfg, Scope)
	mg.AddCreateMigration()
	AddMigrations(mg)
	if err := checkNoNewerOrbit(engine, mg); err != nil {
		return fmt.Errorf("orbit migrations not run: %w", err)
	}

	sec := cfg.Raw.Section("database")
	return mg.RunMigrations(ctx,
		sec.Key("migration_locking").MustBool(true),
		sec.Key("locking_attempt_timeout_sec").MustInt(),
	)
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

// checkNoNewerOrbit enforces rule 3.
func checkNoNewerOrbit(engine *xorm.Engine, mg *migrator.Migrator) error {
	exists, err := engine.IsTableExist(LogTable)
	if err != nil || !exists {
		return err
	}
	done, err := mg.GetMigrationLog()
	if err != nil {
		return fmt.Errorf("read %s: %w", LogTable, err)
	}
	known := mg.GetMigrationIDs(true)
	var unknown []string
	for id := range done {
		if !slices.Contains(known, id) {
			unknown = append(unknown, id)
		}
	}
	if len(unknown) > 0 {
		slices.Sort(unknown)
		return fmt.Errorf("%s has %d migrations this Orbit build does not know, the first is %q: a newer Orbit used this database; run that version, or restore the backup taken before the upgrade", LogTable, len(unknown), unknown[0])
	}
	return nil
}
