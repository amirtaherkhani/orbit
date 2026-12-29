---
paths:
  - "pkg/orbit/**"
  - ".orbit/docs/MIGRATIONS.md"
---

# Orbit: how Orbit's data relates to Grafana's

For every Claude agent that designs or changes Orbit's tables or the code that reads them (`pkg/orbit/`). The owner's direction, 2026-12-16: relations go one way only. Orbit points at Grafana; Grafana's tables never change and never know about Orbit, because a change there breaks every Grafana update.

## Relations

- Every Orbit column follows Grafana's own convention for the same kind of data: the same migrator type, length and nullability, and a numeric id or a `uid` in the same places Grafana's own tables use each. Before adding a column, read how Grafana's newer tables store that kind of data and copy it. Examples: `org_id` is `DB_BigInt`; a user reference (`created_by`, `user_id`) is the numeric `user.id`, `DB_BigInt`; a plugin is `plugin_id` `DB_NVarchar(190)`; a `uid` is `DB_NVarchar(40)`; `created`/`updated` are `DB_DateTime` not null. Where Grafana's older tables differ (for example `dashboard.created_by` is `DB_Int`), follow the referenced column's own type and the newer tables.
- Never add a foreign key to a Grafana table.
- Never alter a Grafana table or add a column to one. Extra fields for a Grafana entity go in an Orbit side table, `orbit_<thing>_ext`, keyed the way Grafana's own tables refer to that entity.
- When an Orbit table starts to refer to a Grafana column, add that column to `GrafanaColumns` in `pkg/orbit/migrations/migrations.go`, so start-up stops if a Grafana update removes it.

## Access

- Orbit code never joins or queries Grafana's tables with SQL. It reads Grafana data through one small Orbit interface per Grafana entity, with one adapter that calls Grafana's own service (for example `user.Service`, `org.Service`). The same one-boundary rule as `engine.go` and `public/app/orbit/upstream/`.
- The one exception is `pkg/orbit/migrations/engine.go`: its safety checks read Grafana's `migration_log` and column metadata before Orbit's migrations run.

## Missing data

- A Grafana entity that an Orbit row points to may be gone (deleted user, dashboard or app). That is normal: treat it as not found, never crash or fail the request.
- Rows of a deleted organization are removed by the orphan cleanup (`pkg/orbit/cleanup.go`), never by a trigger or a cascade on Grafana's tables. A new Orbit table with an `org_id` goes into `OrgTables` in `pkg/orbit/migrations/migrations.go` (tested by `TestIntegrationOrgTables`).
- Rows of an uninstalled plugin stay (owner, 2026-12-28), as Grafana's `plugin_setting` rows do. A plugin that is missing on one server is no proof that it was uninstalled.

## Timing

- Orbit's migrations run after all of Grafana's have succeeded (`orbit.ProvideService` is built after `sqlstore.ProvideService`, which runs Grafana's). The first failure, Grafana's or Orbit's, stops start-up.
- They run under Grafana's migration lock: Orbit's scoped migrator computes the same advisory lock key from the database name (`GenerateAdvisoryLockID`, `pkg/services/sqlstore/migrator`), so on MySQL and PostgreSQL only one instance runs migrations at a time. No Grafana code changes for this. SQLite has no lock across processes, so one Grafana process per SQLite file.
- Many replicas (Kubernetes or Docker, approved by the owner 2026-12-16): do exactly what Grafana does and add nothing of Orbit's own: no retry loop, no second lock, no lock-cleanup job.
  - Use MySQL or PostgreSQL. SQLite runs one replica only.
  - Keep `[database] migration_locking = true`. On MySQL, set `locking_attempt_timeout_sec` (for example 60) so a replica waits for the lock instead of failing at once. PostgreSQL ignores it (`pg_try_advisory_lock`) and fails at once.
  - A replica that can't get the lock stops start-up, and Kubernetes or Docker restarts it, as for Grafana. So the startup probe allows a few restarts while one replica migrates. Example: three pods start; pod A migrates, B and C fail and restart, then start normally once A is done.
  - A pod that dies while holding the lock frees it when the database closes its connection.
  - A check that decides whether this build may run (the version gate, `versionGate` in `engine.go`) is written and read in the same run, under the lock. The checks on Grafana's data (`checkGrafana`) run before the lock and only stop start-up.

## Migrations

Data comes first: a migration must never lose or break data in production or staging. How it all works, with examples: `.orbit/docs/MIGRATIONS.md`.

**Writing one**

- Grafana's rules: tables, columns and indexes use Grafana's migrator types (`migrator.Table`, `Column`, `Index`) and naming (lowercase snake_case, `id` primary key, `created`/`updated`); each migration has a fixed ID and runs once.
- Orbit's tables start with `orbit_` and come only from `pkg/orbit/migrations`, never from Grafana's migration list. Orbit runs its own migrator, with its own log table `orbit_migration_log`, which is never renamed.
- Only `pkg/orbit/migrations/engine.go` calls Grafana's migration engine (`NewScopedMigrator`, `RunMigrations`, the `[database]` lock settings). The migration list in `migrations.go` talks only to `Steps`. If Grafana changes its engine, change `engine.go` and its `contracts.json` entry, nothing else.
- Only add migrations, at the end, and add the new ID to `released` in `engine_test.go`. Never edit, reorder or delete one that has run.
- Expand, then contract: add the new shape first, move the data, and remove the old shape only in a later release, after the data is checked.
- A change an older Orbit can't run with (drop, rename, data rewrite) gets a `NewOldestVersionMigration("<version>")` step directly before it, naming the oldest Orbit version whose code works after it. It can't be above `.orbit/VERSION`: raise that in the same pull request. Tested by `TestBreakingMigrationsRaiseTheOldestVersion` and `TestOldestVersionsFitThisBuild`.
- A new column on an existing table is nullable or has a default: an older Orbit that still runs doesn't fill it. No test checks this.
- One schema change per migration, with Grafana's migration types (they check before they create, so a rerun after a crash is safe): MySQL commits DDL at once and can't roll it back.
- Start-up migrations only change the schema or small data (owner, 2026-12-16). A big data move runs as a separate Orbit job after start-up, because Kubernetes can kill a pod in the middle of a long step and MySQL keeps the half that ran. Example: copying a million rows is a job, not a migration.
- Never put a migration behind a feature flag (Grafana's rule).
- Every migration is tested on SQLite, MySQL and PostgreSQL in CI (`orbit-ci.yml`, jobs `backend` and `backend-db`), including a rerun that must keep existing rows.

**Running them**

- Back up the database before upgrading Orbit or Grafana on production or staging.
- Before any Orbit migration runs, `engine.go` stops start-up, writing nothing, if: a migration Grafana registers is not logged as successful in `migration_log` (a failed or unfinished Grafana run, or `[database] skip_migrations` on a database that was never migrated); a Grafana column in `GrafanaColumns` is missing; this build is older than the oldest version in `orbit_schema_compat`; `orbit_migration_log` holds an ID this build doesn't know and no oldest version is recorded; or a restore of Orbit's tables did not finish. Grafana leaves no lasting trace of a migration warning, so a missing successful log row is the signal. Tested by `TestIntegrationSafetyChecks`, `TestIntegrationVersionGate` and `TestIntegrationRestore`.
- Never edit `orbit_migration_log` or `orbit_` tables by hand, in development too: reset a broken development database instead.
- One database per worktree or branch in development, and only merged builds on staging, or reset staging's database first (owner, 2026-12-16). A branch's migrations stay in the database, and the version gate doesn't stop the next branch, because both have the same Orbit version.

**Downgrades** (owner, 2026-12-16): a version gate plus a copy of Orbit's own tables. Undo ("down") migrations are rejected: they can lose data, and Grafana has none. Keeping old and new data side by side behind a setting, as Grafana's unified storage does, is only for a future big data move.

- Version gate (built, #116): an old column or table is removed only one release later. `orbit_schema_compat` records the oldest Orbit version that can still run on this database. That version, and every newer one, starts normally, even with migrations it doesn't know. An older one stops before writing anything, with a clear message that names the way back: the restore command, or the backup.
- Copy before migrating (built, #117): before a new Orbit migration runs, Orbit copies only its own `orbit_` tables, never Grafana's, inside the same database (`copy.go`), and `grafana cli orbit restore` puts them back (`restore.go`, seam SM16). An upgrade that stopped half-way keeps the copy from before it. Tested by `TestIntegrationCopyBeforeMigrating` and `TestIntegrationRestore`.
- A restore builds the old tables from the migration list, so an edited or removed migration breaks the way back too. Table names starting with `orbit_copy` are for the copies; other names have at most 51 characters.
- Keep only the newest copy: after 2.0 migrates fine, the 1.9 copy stays as the way back; when 2.1 migrates, it makes a new copy and deletes the 1.9 one. Keeping every copy would fill the server disk over time.
