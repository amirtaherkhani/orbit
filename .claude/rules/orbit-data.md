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
- Orphan rows are removed by a cleanup job, never by a trigger or a cascade on Grafana's tables.

## Timing

- Orbit's migrations run after all of Grafana's have succeeded (`orbit.ProvideService` is built after `sqlstore.ProvideService`, which runs Grafana's). The first failure, Grafana's or Orbit's, stops start-up.
- They run under Grafana's migration lock: Orbit's scoped migrator computes the same advisory lock key from the database name (`GenerateAdvisoryLockID`, `pkg/services/sqlstore/migrator`), so on MySQL and PostgreSQL only one instance runs migrations at a time. No Grafana code changes for this. SQLite has no lock across processes, so one Grafana process per SQLite file.
- Many replicas (Kubernetes or Docker, approved by the owner 2026-12-16): do exactly what Grafana does and add nothing of Orbit's own: no retry loop, no second lock, no lock-cleanup job.
  - Use MySQL or PostgreSQL. SQLite runs one replica only.
  - Keep `[database] migration_locking = true`. On MySQL, set `locking_attempt_timeout_sec` (for example 60) so a replica waits for the lock instead of failing at once. PostgreSQL ignores it (`pg_try_advisory_lock`) and fails at once.
  - A replica that can't get the lock stops start-up, and Kubernetes or Docker restarts it, as for Grafana. So the startup probe allows a few restarts while one replica migrates. Example: three pods start; pod A migrates, B and C fail and restart, then start normally once A is done.
  - A pod that dies while holding the lock frees it when the database closes its connection.
  - A check that decides whether this build may run (the version gate, #116) is written and read in the same run, under the lock. The current read-only checks (`checkGrafana`, `checkNoNewerOrbit`) run before the lock and only stop start-up.

## Migrations

Follow "Database migrations" in `orbit-structure.md`: `orbit_` prefix, add-only, append to the end of the list, never edit or reorder a shipped one, one small change per migration (MySQL commits DDL at once and can't roll it back), and expand-then-contract for Orbit's own table changes (add the new shape, move the data, remove the old shape only in a later release).
