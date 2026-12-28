# Orbit data and migrations

How Orbit stores its own data next to Grafana's, how its database migrations run, and how an upgrade or a downgrade stays safe. Every rule here was decided by the owner on 2026-12-16 during FEA-65 (#65, PR #108), unless another date is given. The general principles behind them are in `ARCHITECTURE.md`, section 4; the agent rules are in `.claude/rules/orbit-data.md`, and if the two differ, those win.

Status labels: **Built** means it is in the code and tested on SQLite, MySQL and PostgreSQL. **Planned** means an issue exists and nothing is built yet. **Rule** means it is a rule for future work, with nothing to build.

## 1. Principles

- **Follow Grafana first.** Orbit uses Grafana's own migrator, types, naming and lock. A new pattern is added only where Grafana has nothing, and then in Grafana's style. Reason: every Grafana update stays a small, predictable change. Example: Orbit's log table `orbit_migration_log` has the same columns as Grafana's `migration_log`, because Grafana's migrator builds both.
- **Modular, with one boundary.** Only one Orbit file talks to Grafana's migration engine. Reason: if Grafana changes its engine, one small file changes, not every Orbit migration. Example: `migrations.go` lists Orbit's steps; `engine.go` alone calls `NewScopedMigrator` and `RunMigrations`.
- **Data safety first.** No change may lose data in production or staging. Reason: a lost row can't be rebuilt from code. Example: migrations only add; a column is removed one release after the code stops using it.

## 2. How Orbit's migrations run (Built)

1. Grafana runs all of its own migrations first (`sqlstore.ProvideService`).
2. Grafana then builds `orbit.ProvideService` (seam SM13 in `pkg/server/bootstrap/wire/sets.go`, SM15 in `pkg/registry/backgroundsvcs/background_services.go`), which calls `migrations.Migrate`.
3. `engine.go` runs the safety checks (section 6), then Orbit's own migrator, `migrator.NewScopedMigrator(engine, cfg, "orbit")`, which logs to `orbit_migration_log`. The first step of that run is the version gate, the second makes the copy (section 8).
4. The first failure, Grafana's or Orbit's, stops Grafana's start-up.

Why a scoped migrator: Grafana's unified storage, secrets and vector stores use the same function for their own tables, so it is a Grafana pattern, not an Orbit invention. Grafana's `migration_log` and its golden ID test never see Orbit's migrations, so seam SM14 (a line in Grafana's `migrations.go`) was withdrawn.

## 3. Writing a migration (Rule, checked by tests)

- Table names start with `orbit_`. Example: `orbit_app_lifecycle`.
- Add-only and append-only: a new migration goes at the end of the list; a shipped one is never edited, renamed or reordered. `TestMigrationIDsAreAppendOnly` in `engine_test.go` keeps the list of released IDs and fails if one changes.
- One small schema change per migration. Reason: MySQL commits a schema change at once and can't roll it back, so a failed step must leave little behind.
- Change Orbit's own tables in steps across releases (expand, then contract): add the new shape, move the data, remove the old shape in a later release. Example: replace `status` by adding `state`, copying the values, and dropping `status` one release later.
- A change that an older Orbit can't run with (a dropped or renamed column or table, a data rewrite) gets a `NewOldestVersionMigration("<version>")` step directly before it. `<version>` is the oldest Orbit version whose code works after the change. `TestBreakingMigrationsRaiseTheOldestVersion` fails when the step is missing. Section 8 has the example.
- A new column on an existing table is nullable or has a default, because an older Orbit that still runs doesn't fill it. No test checks this.
- No migration depends on a feature flag.
- Start-up migrations only change the schema or small data. A big data move runs as a separate Orbit job after start-up, because Kubernetes can kill a pod in the middle of a long step and MySQL keeps the half that ran. Example: copying a million rows is a job, not a migration.
- Every migration is tested on SQLite, MySQL and PostgreSQL (`TestIntegrationEngineContract`). CI also runs them on the oldest versions in Grafana's docs (MySQL 8.0, PostgreSQL 12) and on the newest releases (#120).
- A table name has at most 51 characters and does not start with `orbit_copy`: the copy of a table (section 8) puts its number in front of the name, and PostgreSQL allows 63. `TestTableNamesLeaveRoomForACopy` checks both.
- The operator takes a database backup before every upgrade.
- One database per worktree or branch in development, and only merged builds on staging, or reset staging's database first. A branch's migrations stay in the database, and the version gate doesn't stop the next branch: both have the same Orbit version. Example: PR A adds a column on staging and is changed before its merge; staging keeps the first shape, because its log says that migration already ran.

## 4. Tables and columns (Built)

Every column follows Grafana's own convention for the same kind of data: the same migrator type, length and nullability, and a numeric id or a `uid` exactly where Grafana uses each.

| Kind of data | Orbit uses | Grafana example |
| --- | --- | --- |
| Organization | `org_id` `DB_BigInt` | every Grafana table |
| User reference | numeric `user.id`, `DB_BigInt` (for example `accepted_by`) | `library_element.created_by` |
| Plugin | `plugin_id` `DB_NVarchar(190)` | `plugin_setting.plugin_id` |
| Version | `DB_NVarchar(50)` | `plugin_setting.plugin_version` |
| `uid` | `DB_NVarchar(40)` | `dashboard.uid` |
| Times | `created`, `updated` `DB_DateTime` not null | most tables |

`orbit_schema_compat` has `created` and no `updated`, like Grafana's `dashboard_version`: its rows are only added, never changed.

Where Grafana's older tables differ (`dashboard.created_by` is `DB_Int`), Orbit follows the referenced column and Grafana's newer tables.

## 5. Relations to Grafana data

- **One way only (Rule).** Orbit points at Grafana; Grafana's tables never change and never know about Orbit. No foreign key to a Grafana table, and never `ALTER` a Grafana table. Example: extra fields for a dashboard would go in a side table `orbit_dashboard_ext`, keyed by Grafana's `org_id` and `uid`.
- **One adapter per Grafana entity (Rule).** Orbit reads Grafana data through Grafana's own services (`org.Service`, `user.Service`), never with SQL joins. `engine.go`'s safety checks are the one exception.
- **Missing data is normal (Rule).** A deleted user or organization that an Orbit row points to is treated as not found, never as a crash.
- **Orphan cleanup (Built, #118).** A job removes the Orbit rows of a deleted organization. Example: org 7 is deleted; the next run removes the `orbit_app_lifecycle` rows with `org_id = 7`.

### The orphan cleanup (Built, #118)

`pkg/orbit/cleanup.go`, built like Grafana's own folder clean-up (`pkg/services/folderreconcile`).

- **When:** at start-up and then every hour, on one server at a time: Grafana's server lock (`server_lock` table) skips a run that starts less than an hour after the last one, on any server. So a deleted organization's rows are gone after about an hour, or up to two.
- **What it removes:** rows of the tables in `OrgTables` (`migrations.go`) whose organization is missing from Grafana's list and which Grafana, asked again for that one ID, says does not exist. It removes 100 rows at a time and logs the table, the organization and the number of rows.
- **What it keeps:**
  - all rows, when Grafana's list fails or is empty;
  - an organization's rows, when the second question fails or finds it;
  - rows with an `org_id` below 1, which Grafana uses for "no organization";
  - rows of an uninstalled plugin (owner, 2026-12-28). Grafana keeps its `plugin_setting` rows too, so a plugin that is installed again finds its setup. Each server knows only the plugins it loaded itself, so a missing plugin can also be one that failed to load;
  - rows whose user in `accepted_by` was deleted: the history stays, and the user is unknown.
- **Switch it off:** `orphan_cleanup_enabled = false` in the `[orbit]` section of Grafana's config file, or `GF_ORBIT_ORPHAN_CLEANUP_ENABLED=false`, then restart. It is on by default.
- **A new Orbit table with an `org_id`** goes into `OrgTables`. `TestIntegrationOrgTables` fails when one is missing.

## 6. Start-up safety checks (Built)

Before any Orbit migration runs, `engine.go` stops start-up with a clear message, and Orbit writes nothing, when:

- Grafana's `migration_log` is missing (Grafana's migrations didn't run, for example with `skip_migrations`);
- any Grafana migration has not succeeded;
- a Grafana column that Orbit's tables refer to is missing (`GrafanaColumns` in `migrations.go`, today `org.id` and `user.id`);
- this build is older than the oldest Orbit version the database allows (the version gate, section 8);
- `orbit_migration_log` holds migrations this build doesn't know and the database has no oldest version recorded, so Orbit can't tell whether it may run;
- a restore of Orbit's tables started and did not finish (section 8).

The first three checks run before the lock and only read. The last three are the version gate and run under the lock. `TestIntegrationSafetyChecks` and `TestIntegrationVersionGate` cover the cases on all three databases.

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
- The version gate reads and writes its record in the migration run, under the lock, so an old pod in a rolling update never decides on half-written data. While a new pod migrates, an old pod that restarts gets no lock and stops; after its next restart it starts (compatible) or stops with the gate's message. `TestIntegrationVersionGateRollingUpdate` covers both on MySQL and PostgreSQL.

## 8. Upgrades and downgrades

- **Backup before upgrade (Rule).** The operator backs up the database before every Orbit or Grafana upgrade; it is a step of the release runbook (`ARCHITECTURE.md` 13.2).
- **Version gate (Built, #116).** The table `orbit_schema_compat` records the oldest Orbit version that can still run on this database. That version, and every newer one, starts normally, even when `orbit_migration_log` holds migrations it doesn't know; an older one stops before writing anything and tells the operator the way back.
  - Versions are Orbit versions (`.orbit/VERSION`, for example 0.1.0), not release tags. `.orbit/COMPAT.md` lists the Orbit version of each release.
  - The record changes only when a release needs it, with a migration step directly before the breaking change. Example: 2.0 adds an optional column and records nothing, so 1.9 still starts; 2.1 records "oldest 2.0" and then drops a column, so 1.9 stops and 2.0 starts.
  - The step comes before the change, not after it: if 2.1 fails half-way, 1.9 already stops instead of running on a half-changed table.
  - Rows are only added and the highest version counts, so an older Orbit can never lower it.
  - An Orbit that shuts out its own version could not start again. `TestOldestVersionsFitThisBuild` fails when the list records a version above `.orbit/VERSION`; raise `.orbit/VERSION` in the same pull request.
  - The gate runs at start-up only. A pod that is already running during a rolling update is not stopped, so never update across a version that shuts the running one out: go through the version in between, or stop the old pods first.
- **What the operator sees (Built).** Grafana doesn't start, and the last line of its output is:

  ```text
  Error: ✗ orbit: database migrations: orbit migrations not run: this is Orbit 1.9.0, but a newer Orbit changed this database and it now needs Orbit 2.0.0 or newer: Orbit changed nothing; run Orbit 2.0.0 or newer, or go back to this version with "grafana cli orbit restore", which puts back the copy of Orbit's tables from before the upgrade
  ```

  Without a copy that this version can use, the last part is "or restore the database backup taken before the upgrade".

- **Copy before migrating (Built, #117).** Before a new Orbit migration, Orbit copies only its own `orbit_` tables, and a restore command puts them back. Only the newest copy is kept. Example: after 2.0 migrates, the 1.9 copy is the way back; when 2.1 migrates, it makes a new copy and deletes the 1.9 one. Reason: keeping every copy would fill the server disk. Details: "The copy" and "Restoring" below.
- **Rejected:** undo ("down") migrations. They can lose data, and Grafana has none.
- **Only for a future big data move:** keeping old and new data side by side behind a setting, as Grafana's unified storage does (`dualWriterMode`, `_legacy` tables).

### The copy (Built, #117)

- It is in the same database, so every replica sees it and no server needs a disk for it: `orbit_app_lifecycle` becomes `orbit_copy_3_app_lifecycle` for copy 3. `orbit_copy` has one row for the copy: its status, the Orbit version that made it and the time.
- Orbit makes it in its migration run, under the lock, after the version gate and before the first new migration. A first install and a start without new migrations copy nothing.
- If the copy fails, for example because the disk is full, start-up stops and no migration runs. The old copy is deleted only after the new one is complete, so for a short time the database needs room for both.
- **An upgrade that stops half-way keeps the copy from before it**, however often the server restarts. A new copy would replace the good tables with half-changed ones. Example: 2.1 fails at its second migration and restarts ten times; the copy still holds the tables of 2.0. A new copy is made only after an Orbit version, the old or a fixed one, has started normally again.
- It is not a backup: it is in the same database, and it holds none of Grafana's tables. The backup before every upgrade stays a rule.
- During a rolling update, old pods can still write after the copy is made. Those rows are in the upgraded tables but not in the copy.

| `orbit_copy.status` | Meaning |
| --- | --- |
| `copying` | Not complete (MySQL only: the others undo it). Never used; deleted at the next start |
| `upgrading` | Complete. The migrations after it have not all succeeded |
| `ready` | Complete. An Orbit version has started normally since |
| `restoring` | Complete. A restore started and did not finish; no Orbit starts |

### Restoring (Built, #117)

1. Stop every Grafana server that uses the database.
2. See what would change. This changes nothing:

   ```bash
   grafana cli orbit restore
   ```

   ```text
   Copy of Orbit's tables, made 2027-03-02T10:15:04Z before the upgrade to Orbit 2.1.0:
     orbit_app_lifecycle: 14 rows now, 12 rows in the copy
     orbit_migration_log: 9 rows now, 6 rows in the copy
     orbit_schema_compat: 2 rows now, 1 row in the copy
   A restore loses everything Orbit stored after the copy was made. Grafana's own tables do not change.
   ```

3. Restore: `grafana cli orbit restore --yes`.
4. Start the Orbit version from before the upgrade. A newer one upgrades the tables again.

The command takes the same `--config` and `--homepath` as Grafana's other commands, before `orbit`: `grafana cli --homepath /usr/share/grafana --config /etc/grafana/grafana.ini orbit restore`. Like every Grafana command that uses the database, it first runs Grafana's own migrations of the version it belongs to. Either Orbit version can run it, the old or the new one. It takes the migration lock, so it stops when a server is migrating; it can't see a server that is only running, so step 1 is yours.

- **What it does:** it drops Orbit's tables, builds them again with the migrations that had run when the copy was made, and fills them from the copy. The list is append-only, so the old migrations give the same tables, keys and indexes on every database.
- **What is lost:** everything Orbit stored after the copy was made, and the tables that the newer version added. Grafana's own tables do not change.
- **If it stops half-way**, no Orbit starts until it has been run again. It then starts from the beginning, because a restore never changes the copy.
- The copy stays after a restore, so it can be repeated until the next upgrade.
- If the upgrade also brought a new Grafana version, Grafana's own tables are still the new ones. Going back to the older Grafana as well needs the database backup.

## 9. Grafana updates

- Before merging a Grafana update, read the diff of Grafana's migrator, `pkg/services/sqlstore/migrator` (`RULES.md` of the `orbit-upstream-update` skill).
- If the engine changed, change `engine.go` and its entry in `.orbit/contracts.json`; `TestIntegrationEngineContract` must stay green on all three databases.

## 10. Built and planned at a glance

| Item | State |
| --- | --- |
| Own scoped migrator and `orbit_migration_log` | Built, PR #108 |
| One adapter file `engine.go`, contract test | Built, PR #108 |
| Append-only check, 3-database tests | Built, PR #108 |
| Start-up safety checks | Built, PR #108 |
| Shared Grafana lock | Built, PR #108 |
| Column conventions | Built; rule for new tables |
| Many-replica rule | Rule, this page and `orbit-data.md` |
| Version gate and `orbit_schema_compat` | Built, #116 |
| Copy and restore of `orbit_` tables, `orbit_copy` | Built, #117 |
| Orphan cleanup job | Built, #118 |
| Remove stale SM14 mentions (map, HANDOFF) | Planned, #119 |
| Tests on the oldest supported database versions | Built, #120 |
| Big data moves as a job, one database per branch | Rule, section 3 |
