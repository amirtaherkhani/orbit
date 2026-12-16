# Orbit: how Orbit's data relates to Grafana's

For every Claude agent that designs or changes Orbit's tables or the code that reads them (`pkg/orbit/`). The owner's direction, 2026-12-16: relations go one way only. Orbit points at Grafana; Grafana's tables never change and never know about Orbit, because a change there breaks every Grafana update.

## Relations

- Orbit's tables refer to Grafana by stable keys only: `org_id` plus the entity's `uid` (or `plugin_id` for an app). Never store Grafana's internal numeric ids (`user.id`, `dashboard.id`, ...), and never add a foreign key to a Grafana table.
- Never alter a Grafana table or add a column to one. Extra fields for a Grafana entity go in an Orbit side table keyed by `org_id` and the Grafana `uid`: `orbit_<thing>_ext`.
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

## Migrations

Follow "Database migrations" in `orbit-structure.md`: `orbit_` prefix, add-only, append to the end of the list, never edit or reorder a shipped one, one small change per migration (MySQL commits DDL at once and can't roll it back), and expand-then-contract for Orbit's own table changes (add the new shape, move the data, remove the old shape only in a later release).
