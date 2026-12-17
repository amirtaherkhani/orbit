# Orbit data and migrations

How Orbit stores its own data next to Grafana's, how its database migrations run, and how an upgrade or a downgrade stays safe. Every rule here was decided by the owner on 2026-12-16 during FEA-65 (#65, PR #108), unless another date is given. The general principles behind them are in `ARCHITECTURE.md`, section 4; the agent rules are in `.claude/rules/orbit-structure.md` ("Database migrations") and `.claude/rules/orbit-data.md`.

Status labels: **Built** means it is in PR #108 and tested on SQLite, MySQL and PostgreSQL. **Planned** means an issue exists and nothing is built yet. **Rule** means it is a rule for future work, with nothing to build.

## 1. Principles

- **Follow Grafana first.** Orbit uses Grafana's own migrator, types, naming and lock. A new pattern is added only where Grafana has nothing, and then in Grafana's style. Reason: every Grafana update stays a small, predictable change. Example: Orbit's log table `orbit_migration_log` has the same columns as Grafana's `migration_log`, because Grafana's migrator builds both.
- **Modular, with one boundary.** Only one Orbit file talks to Grafana's migration engine. Reason: if Grafana changes its engine, one small file changes, not every Orbit migration. Example: `migrations.go` lists Orbit's steps; `engine.go` alone calls `NewScopedMigrator` and `RunMigrations`.
- **Data safety first.** No change may lose data in production or staging. Reason: a lost row can't be rebuilt from code. Example: migrations only add; a column is removed one release after the code stops using it.

## 2. How Orbit's migrations run (Built)

1. Grafana runs all of its own migrations first (`sqlstore.ProvideService`).
2. Grafana then builds `orbit.ProvideService` (seam SM13 in `pkg/server/bootstrap/wire/sets.go`, SM15 in `pkg/registry/backgroundsvcs/background_services.go`), which calls `migrations.Migrate`.
3. `engine.go` runs the safety checks (section 6), then Orbit's own migrator, `migrator.NewScopedMigrator(engine, cfg, "orbit")`, which logs to `orbit_migration_log`.
4. The first failure, Grafana's or Orbit's, stops Grafana's start-up.

Why a scoped migrator: Grafana's unified storage, secrets and vector stores use the same function for their own tables, so it is a Grafana pattern, not an Orbit invention. Grafana's `migration_log` and its golden ID test never see Orbit's migrations, so seam SM14 (a line in Grafana's `migrations.go`) was withdrawn.

## 3. Writing a migration (Rule, checked by tests)

- Table names start with `orbit_`. Example: `orbit_app_lifecycle`.
- Add-only and append-only: a new migration goes at the end of the list; a shipped one is never edited, renamed or reordered. `TestMigrationIDsAreAppendOnly` in `engine_test.go` keeps the list of released IDs and fails if one changes.
- One small schema change per migration. Reason: MySQL commits a schema change at once and can't roll it back, so a failed step must leave little behind.
- Change Orbit's own tables in steps across releases (expand, then contract): add the new shape, move the data, remove the old shape in a later release. Example: replace `status` by adding `state`, copying the values, and dropping `status` one release later.
- No migration depends on a feature flag.
- Start-up migrations only change the schema or small data. A big data move runs as a separate Orbit job after start-up, because Kubernetes can kill a pod in the middle of a long step and MySQL keeps the half that ran. Example: copying a million rows is a job, not a migration.
- Every migration is tested on SQLite, MySQL and PostgreSQL (`TestIntegrationEngineContract`). Testing the oldest database versions Grafana supports too is planned (#120).
- The operator takes a database backup before every upgrade.
- One database per worktree or branch in development, and only merged builds on staging, or reset staging's database first. A branch's migrations stay in the database, so another branch then refuses to start. Example: test PR #108 on staging, then deploy `orbit` again, and staging stops.

## 4. Tables and columns (Built for `orbit_app_lifecycle`)

Every column follows Grafana's own convention for the same kind of data: the same migrator type, length and nullability, and a numeric id or a `uid` exactly where Grafana uses each.

| Kind of data | Orbit uses | Grafana example |
| --- | --- | --- |
| Organization | `org_id` `DB_BigInt` | every Grafana table |
| User reference | numeric `user.id`, `DB_BigInt` (for example `accepted_by`) | `library_element.created_by` |
| Plugin | `plugin_id` `DB_NVarchar(190)` | `plugin_setting.plugin_id` |
| Version | `DB_NVarchar(50)` | `plugin_setting.plugin_version` |
| `uid` | `DB_NVarchar(40)` | `dashboard.uid` |
| Times | `created`, `updated` `DB_DateTime` not null | most tables |

Where Grafana's older tables differ (`dashboard.created_by` is `DB_Int`), Orbit follows the referenced column and Grafana's newer tables.

## 5. Relations to Grafana data

- **One way only (Rule).** Orbit points at Grafana; Grafana's tables never change and never know about Orbit. No foreign key to a Grafana table, and never `ALTER` a Grafana table. Example: extra fields for a dashboard would go in a side table `orbit_dashboard_ext`, keyed by Grafana's `org_id` and `uid`.
- **One adapter per Grafana entity (Rule).** Orbit reads Grafana data through Grafana's own services (`org.Service`, `user.Service`), never with SQL joins. `engine.go`'s safety checks are the one exception.
- **Missing data is normal (Rule).** A deleted user or organization that an Orbit row points to is treated as not found, never as a crash.
- **Orphan cleanup (Planned, #118).** A job removes Orbit rows whose Grafana organization or plugin is gone. Example: org 7 is deleted; the next run removes the `orbit_app_lifecycle` rows with `org_id = 7`.

## 6. Start-up safety checks (Built)

Before any Orbit migration runs, `engine.go` stops start-up with a clear message when:

- Grafana's `migration_log` is missing (Grafana's migrations didn't run, for example with `skip_migrations`);
- any Grafana migration has not succeeded;
- a Grafana column that Orbit's tables refer to is missing (`GrafanaColumns` in `migrations.go`, today `org.id` and `user.id`);
- `orbit_migration_log` holds migrations this build doesn't know, because a newer Orbit used the database (`checkNoNewerOrbit`).

`TestIntegrationSafetyChecks` covers each case on all three databases.

A Grafana warning is not a reason to stop (owner's decision, 2026-12-16: follow Grafana's behaviour). Grafana's migrations have no warning state, only success or failure. Its one warning line, "Skipping migration: Already executed, but not recorded in migration log", means the change was already in the database, so Grafana records it as done and carries on. Example: after a restore, an index already exists; Grafana logs the warning, records the migration, and Orbit starts normally. Stopping there would stop healthy servers.

## 7. Many replicas and the migration lock (Built; replica rule approved 2026-12-16)

What Grafana does, and so what Orbit does:

- On MySQL and PostgreSQL, Grafana takes a database lock before migrating, keyed by the database name (`GenerateAdvisoryLockID`). Orbit's scoped migrator builds the same key, so Grafana and Orbit share one lock and two replicas never migrate at the same time. No Grafana code changes for this.
- Settings (`[database]`): `migration_locking = true` (default) and `locking_attempt_timeout_sec` (default 0). MySQL waits that many seconds (`GET_LOCK`); PostgreSQL ignores it and fails at once (`pg_try_advisory_lock`).
- A replica that can't get the lock fails start-up. Grafana has no retry; Kubernetes or Docker restarts the pod.
- The lock belongs to the database connection, so a pod that dies frees it when the database closes the connection. Grafana has no stale-lock cleanup.
- SQLite has no lock across processes: one replica per SQLite file. Grafana's high-availability docs also require MySQL or PostgreSQL.

Rules for Orbit:

- Add nothing of Orbit's own: no retry loop, no second lock, no lock-cleanup job.
- Use MySQL or PostgreSQL for more than one replica. On MySQL, set `locking_attempt_timeout_sec` (for example 60) so replicas wait instead of restarting.
- Allow a few restarts in the startup probe. Example: three pods start; pod A migrates, B and C fail and restart, then start normally once A is done.
- Known, accepted cost: each pod takes the lock twice (Grafana's run, then Orbit's), so on PostgreSQL a pod may restart a little more often. The result is the same.
- The version gate (#116) writes and reads its record in the same run, under the lock, so an old pod in a rolling update never decides on half-written data.

## 8. Upgrades and downgrades

- **Backup before upgrade (Rule).** The operator backs up the database before every Orbit or Grafana upgrade; it is a step of the release runbook (`ARCHITECTURE.md` 13.2).
- **Refuse a newer database (Built).** Until #116 ships, an older Orbit refuses any database that a newer one migrated, and the way back is that backup.
- **Version gate (Planned, #116).** A small Orbit table records the oldest Orbit version that can still run on this database. That version, and every newer one, starts normally; an older one stops before writing anything and asks the operator to restore the backup. Example: 2.0 adds an optional column and records "oldest 1.9", so 1.9 still starts; 2.1 drops a column and records "oldest 2.0", so 1.9 stops.
- **Copy before migrating (Planned, #117).** Before a new Orbit migration, Orbit copies only its own `orbit_` tables, and a restore command puts them back. Only the newest copy is kept. Example: after 2.0 migrates, the 1.9 copy is the way back; when 2.1 migrates, it makes a new copy and deletes the 1.9 one. Reason: keeping every copy would fill the server disk.
- **Rejected:** undo ("down") migrations. They can lose data, and Grafana has none.
- **Only for a future big data move:** keeping old and new data side by side behind a setting, as Grafana's unified storage does (`dualWriterMode`, `_legacy` tables).

## 9. Grafana updates

- Before merging a Grafana update, read the diff of Grafana's migrator, `pkg/services/sqlstore/migrator` (`.claude/rules/orbit-update.md`).
- If the engine changed, change `engine.go` and its entry in `.orbit/contracts.json`; `TestIntegrationEngineContract` must stay green on all three databases.

## 10. Built and planned at a glance

| Item | State |
| --- | --- |
| Own scoped migrator and `orbit_migration_log` | Built, PR #108 |
| One adapter file `engine.go`, contract test | Built, PR #108 |
| Append-only check, 3-database tests | Built, PR #108 |
| Start-up safety checks | Built, PR #108 |
| Shared Grafana lock | Built, PR #108 |
| Column conventions | Built for `orbit_app_lifecycle`; rule for new tables |
| Many-replica rule | Rule, this page and `orbit-data.md` |
| Version gate | Planned, #116 |
| Copy and restore of `orbit_` tables | Planned, #117 |
| Orphan cleanup job | Planned, #118 |
| Remove stale SM14 mentions (map, HANDOFF) | Planned, #119 |
| Tests on the oldest supported database versions | Planned, #120 |
| Big data moves as a job, one database per branch | Rule, section 3 |
