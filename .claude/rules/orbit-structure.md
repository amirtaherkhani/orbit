# Orbit: folders, files and names

This repository is **Orbit**, a fork of Grafana. Grafana's own guidance in `AGENTS.md` still applies to Grafana code. These rules add what is specific to Orbit and win where they are stricter. Full background: `.orbit/docs/ARCHITECTURE.md`.

## The one principle

Grafana stays as shipped. Everything we add lives in our own folders, under one name: `orbit`. Deleting the `orbit` paths and reverting the seam lines must give stock Grafana again.

## Where things go

| What | Folder |
| --- | --- |
| Frontend code | `public/app/orbit/` with `entry.ts`, `shell/`, `pages/`, `apps/`, `upstream/`, `theme/` |
| Backend code | `pkg/orbit/` (service, `migrations/` with Orbit's own migrator); its API is planned in Grafana's resource format `/apis/apps.orbit-lab.dev/…` (ARCHITECTURE section 12, #121) |
| Fork tooling, guards, hooks | `.orbit/scripts/` |
| Seam allow-list | `.orbit/seams.json` |
| Version, changelog, compatibility | `.orbit/VERSION`, `.orbit/CHANGELOG.md`, `.orbit/COMPAT.md` |
| Docs | `.orbit/docs/` (`ARCHITECTURE.md`, `HANDOFF.md`, runbooks). Never Grafana's `docs/` |
| Design boards (source of the claude.ai design canvas) | `.orbit/design/project/` (72 `*.dc.html` on six canvas pages + `canvas.json`), builders in `.orbit/design/tools/`, base files in `.orbit/design/pre_lifecycle/` |
| Architecture map (source of its artifact) | `.orbit/map/` |
| Exact copies of the live artifacts | `.orbit/published/`, indexed in `.orbit/artifacts.json` |
| Agent files of ours | `.claude/rules/orbit-*.md`, `.claude/skills/orbit-*/`, `.claude/settings.json`, `.claude/launch.json`, and `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md`) inside our folders |
| CI of ours | `.github/workflows/orbit-*.yml` |

## Never

- Edit a Grafana file, except a seam listed in `.orbit/seams.json`, within its line limit. A hook blocks the rest. If an upstream edit is truly needed, use the `orbit-seam-change` skill.
- Edit Grafana's agent files: root `CLAUDE.md`, root `AGENTS.md`, any `AGENTS.md` outside our folders, Grafana's `.claude/skills/*`, `AI_POLICY.md`, `.gitignore` (OD35).
- Edit generated files by hand (`pkg/server/bootstrap/wire/wire_gen.go`, `pkg/server/wire_gen.go`): change the source and run `make gen-go`.
- Edit Grafana's `CHANGELOG.md`, `package.json` version or `Makefile` version. Grafana's version stays exactly upstream.

## Names

- Settings: `[orbit]`, `[orbit.apps]`, `[orbit.audit]` in `grafana.ini`. Not Grafana feature toggles.
- Database tables: prefix `orbit_`. HTTP API: Grafana's resource format, group `apps.orbit-lab.dev` (domain not bought yet: buy before #121's first release), versions `v0alpha1` → `v1beta1` → `v1` (owner, 2026-12-16). User storage: `orbit-…`. CSS class prefix and i18n namespace: `orbit`.
- Files in `public/app/orbit/`: Grafana's style. Components `PascalCase.tsx`, hooks `useThing.ts`, tests next to the file as `*.test.tsx`.
- Our skills and rules start with `orbit-`. Tracked despite Grafana's `.gitignore`, so add new ones with `git add -f`.
- No app plugin ID starts with `grafana-orbit`.

## Reaching Grafana

Each Orbit layer reaches a Grafana part through one thin boundary of its own: one small file or folder, so that a Grafana update changes only that place. Examples: `public/app/orbit/upstream/` for the frontend, `pkg/orbit/migrations/engine.go` for the database. Build on Grafana's own standards, types and design language; never copy or fork a Grafana part to change it.

## Database migrations

Data comes first: a migration must never lose or break data in production or staging. Orbit follows Grafana's migration rules plus its own:

- Grafana's rules: tables, columns and indexes use Grafana's migrator types (`migrator.Table`, `Column`, `Index`) and naming (lowercase snake_case, `id` primary key, `created`/`updated`); each migration has a fixed ID and runs once.
- Orbit's tables start with `orbit_` and come only from `pkg/orbit/migrations`, never from Grafana's migration list. Orbit runs its own migrator, with its own log table `orbit_migration_log`, which is never renamed.
- Only `pkg/orbit/migrations/engine.go` calls Grafana's migration engine (`NewScopedMigrator`, `RunMigrations`, the `[database]` lock settings). The migration list in `migrations.go` talks only to `Steps`. If Grafana changes its engine, change `engine.go` and its `contracts.json` entry, nothing else.
- Only add migrations, at the end, and add the new ID to `released` in `engine_test.go`. Never edit, reorder or delete one that has run.
- Keep schema changes additive: add new tables and columns first; remove old ones only in a later release, after the data is moved and checked.
- Every migration is tested on SQLite, MySQL and PostgreSQL in CI (`orbit-ci.yml`, jobs `backend` and `backend-db`), including a rerun that must keep existing rows.
- Back up the database before upgrading Orbit or Grafana on production or staging.
- Before any Orbit migration runs, `engine.go` stops start-up, writing nothing, if: a migration Grafana registers is not logged as successful in `migration_log` (a failed or unfinished Grafana run, or `[database] skip_migrations` on a database that was never migrated); a Grafana column in `GrafanaColumns` is missing; or `orbit_migration_log` holds an ID this build doesn't know (a newer Orbit used the database). Grafana leaves no lasting trace of a migration warning, so a missing successful log row is the signal. Tested by `TestIntegrationSafetyChecks`.
- Orbit's tables store Grafana IDs (`org_id`, `user_id`) without foreign keys and never alter Grafana's tables. Each column follows Grafana's own convention for that kind of data (`orbit-data.md`). When an Orbit table starts to refer to a Grafana column, add it to `GrafanaColumns` in `migrations.go`.
- Downgrades (the owner's decision, 2026-12-16): a version gate plus a copy of Orbit's own tables. Undo ("down") migrations are rejected: they can lose data, and Grafana has none. Keeping old and new data side by side behind a setting, as Grafana's unified storage does, is only for a future big data move.
  - Version gate (#116): migrations stay add-only, and an old column or table is removed only one release later. A small Orbit table records the oldest Orbit version that can still run on this database. That version, and every newer one, starts normally. An older one stops before writing anything, with a clear message telling the operator to restore the backup.
  - Copy before migrating (#117): before a new Orbit migration runs, Orbit copies only its own `orbit_` tables, never Grafana's, and a restore command puts them back.
  - Keep only the newest copy: after 2.0 migrates fine, the 1.9 copy stays as the way back; when 2.1 migrates, it makes a new copy and deletes the 1.9 one. Keeping every copy would fill the server disk over time.
  - Until #116 ships, an older Orbit refuses any database a newer one has migrated (`checkNoNewerOrbit`), and the way back is the backup taken before the upgrade.
- One schema change per migration, with Grafana's migration types (they check before they create, so a rerun after a crash is safe): MySQL commits DDL at once and can't roll it back.
- Keep `[database] migration_locking` on (the default) when several Grafana instances share a database: Orbit's migrations run under Grafana's lock. For many replicas, follow "Timing" in `orbit-data.md`; the full picture is in `.orbit/docs/MIGRATIONS.md`.
- Migrations run during start-up: keep data steps small and quick, never a long backfill, and never put a migration behind a feature flag (Grafana's rule).
- Start-up migrations only change the schema or small data (owner, 2026-12-16). A big data move runs as a separate Orbit job after start-up, because Kubernetes can kill a pod in the middle of a long step and MySQL keeps the half that ran. Example: copying a million rows is a job, not a migration.
- Never edit `orbit_migration_log` or `orbit_` tables by hand, in development too: reset a broken development database instead.
- One database per worktree or branch in development, and only merged builds on staging, or reset staging's database first (owner, 2026-12-16). A branch's migrations stay in the database, so another branch then refuses to start (`checkNoNewerOrbit`). Example: test PR #108 on staging, then deploy `orbit` again, and staging stops.

## IDs used in docs, boards and commits

Each ID is unique. Boards: `R01`-`R14` reference, `C01`-`C28` components (`C24`, `C25`, `C27` reserved), `S01`-`S29` screens, `P01`-`P07` page templates. Seams `SM01`-`SM15` (`SM14` withdrawn), risks `RK01`-`RK24`, decisions `OD1`-`OD40`, triggers `T1`-`T6`, layers `L1`-`L7`. Tasks: `BUG-09`, `DES-15` and so on (`.claude/rules/orbit-tasks.md`). `S11` is always a board, `SM11` always a seam. Board R03 explains every ID and tag.

## Layers (frontend)

Imports point down. Only `public/app/orbit/upstream/` (L5, the anti-corruption layer) may import Grafana internals (`app/...`). `apps/` imports only `upstream/`; `shell/` and `pages/` import `apps/`, `upstream/`, `theme/`. Public packages (`@grafana/ui`, `@grafana/data`, ...) are fine everywhere. Checked by `node .orbit/scripts/check-boundaries.mjs`.

## Tools and their languages

| What | Language | How to run |
| --- | --- | --- |
| Product code (`public/app/orbit/`, `pkg/orbit/`) | TypeScript, Go (Grafana's standards) | Grafana's own commands (`pnpm …`, `go test …`) |
| Guards and checks (`.orbit/scripts/`) | Node (`.mjs`) | `node .orbit/scripts/<script>.mjs` |
| Design and map builders (`.orbit/design/tools/`, `.orbit/map/`) | Python 3.13 with `playwright` 1.63, `Pillow` and Chromium | **Always through the launcher:** `sh .orbit/design/tools/py <script.py> [args]`. `build_all.sh` uses it by itself |
| Board click test (`.orbit/design/tools/canvas_test/`) | Node (`.mjs`) with `jsdom` | `node .orbit/design/tools/canvas_test/run.mjs sweep …` or `… flow …` (`.orbit/docs/README.md`, Tools) |

- Never activate a virtual environment and never call `python3` directly for design tools. The launcher picks `$ORBIT_PYTHON`, then `~/.venvs/orbit-design/bin/python`, then `python3`.
- Before design work, run `sh .orbit/design/tools/py --check`. If it fails, nothing was changed: show the owner the install commands it prints. Never install packages, browsers or Python versions yourself; the guard asks the owner first.
- Do not port the design tools to another language: their output is the published design, and the docs describe them (owner's decision, 2026-11-19).

## Test reports

How every session names test output, so reports and comments are easy to find and compare (OPS-147).

- Report file: `<yyyy-mm-dd>_<task>_<test>_<target>.md`, for example `2026-12-17_OPS-147_canvas-flow_Prototype.md`. The test name is lowercase with hyphens; the task ID and the board name are written as they are.
- Reports stay on the Mac mini in `~/.cache/orbit/reports/`, never in the repository: it is public.
- Pull request comment: the heading `Canvas click test · <mode> · <board> · <short SHA>`, then the line `Result: <n> ✔ · <n> ✘`. When and how the click test runs: the `orbit-artifacts-sync` skill.

## UI

Build from `@grafana/ui` and theme tokens first; the Grafana UI Storybook is the reference. Follow the button zones (ARCHITECTURE.md 10.11), icons from Unicons or Tabler stored as `grafana:<name>` / `tabler:<name>` (10.12), and the page templates P01-P07.

UI code follows the design canvas. A change to a screen is first made on the canvas, published for review and approved by the owner (`orbit-artifacts-sync`); product code for it starts after that design pull request is merged.
