# Orbit: folders, files and names

This repository is **Orbit**, a fork of Grafana. Grafana's own guidance in `AGENTS.md` still applies to Grafana code. These rules add what is specific to Orbit and win where they are stricter. Full background: `.orbit/docs/ARCHITECTURE.md`.

## The one principle

Grafana stays as shipped. Everything we add lives in our own folders, under one name: `orbit`. Deleting the `orbit` paths and reverting the seam lines must give stock Grafana again.

## Where things go

| What | Folder |
| --- | --- |
| Frontend code | `public/app/orbit/` with `entry.ts`, `shell/`, `pages/`, `apps/`, `upstream/`, `theme/` |
| Backend code | `pkg/orbit/` (service, `migrations/` with Orbit's own migrator, `cli/` with `grafana cli orbit`); its API is in Grafana's resource format, `/apis/apps.orbit-lab.dev/v0alpha1`, off by default (ARCHITECTURE section 12) |
| Fork tooling, guards, hooks | `.orbit/scripts/` |
| Seam allow-list | `.orbit/seams.json` |
| Version, changelog, compatibility | `.orbit/VERSION`, `.orbit/CHANGELOG.md`, `.orbit/COMPAT.md` |
| Docs | `.orbit/docs/` (`ARCHITECTURE.md`, `HANDOFF.md`, runbooks). Never Grafana's `docs/` |
| Design boards (source of the claude.ai design canvas) | `.orbit/design/project/` (80 `*.dc.html` on six canvas pages + `canvas.json`), builders in `.orbit/design/tools/`, base files in `.orbit/design/pre_lifecycle/` |
| Architecture map (source of its artifact) | `.orbit/map/` |
| Exact copies of the live artifacts | `.orbit/published/`, indexed in `.orbit/artifacts.json` |
| Agent files of ours | `.claude/rules/orbit-*.md`, `.claude/skills/orbit-*/`, `.claude/settings.json`, `.claude/launch.json`, `.orbit/AGENTS.md` and `.orbit/CLAUDE.md` (`@AGENTS.md`) |
| CI of ours | `.github/workflows/orbit-*.yml` |

## Never

- Edit a Grafana file, except a seam listed in `.orbit/seams.json`, within its line limit. A hook blocks the rest. If an upstream edit is truly needed, use the `orbit-seam-change` skill.
- Edit Grafana's agent files: root `CLAUDE.md`, root `AGENTS.md`, any `AGENTS.md` outside our folders, Grafana's `.claude/skills/*`, `AI_POLICY.md`, `.gitignore` (OD35).
- Edit generated files by hand (`pkg/server/bootstrap/wire/wire_gen.go`, `pkg/server/wire_gen.go`): change the source and run `make gen-go`.
- Edit Grafana's `CHANGELOG.md`, `package.json` version or `Makefile` version. Grafana's version stays exactly upstream.

## Names

- Settings: `[orbit]`, `[orbit.apps]`, `[orbit.audit]` in `grafana.ini`. Not Grafana feature toggles.
- Database tables: prefix `orbit_`. HTTP API: Grafana's resource format, group `apps.orbit-lab.dev` (domain not bought yet: buy before the first release with this API), versions `v0alpha1` → `v1beta1` → `v1` (owner, 2026-12-16). User storage: `orbit-…`. CSS class prefix and i18n namespace: `orbit`.
- Files in `public/app/orbit/`: Grafana's style. Components `PascalCase.tsx`, hooks `useThing.ts`, tests next to the file as `*.test.tsx`.
- Our skills and rules start with `orbit-`. Tracked despite Grafana's `.gitignore`, so add new ones with `git add -f`.
- No app plugin ID starts with `grafana-orbit`.

## Reaching Grafana

Each Orbit layer reaches a Grafana part through one thin boundary of its own: one small file or folder, so that a Grafana update changes only that place. Examples: `public/app/orbit/upstream/` for the frontend, `pkg/orbit/migrations/engine.go` for the database. Build on Grafana's own standards, types and design language; never copy or fork a Grafana part to change it.

## Database migrations

Data comes first: a migration must never lose or break data in production or staging. Orbit's tables start with `orbit_` and come only from `pkg/orbit/migrations`, and a migration that has run is never edited, reordered or deleted. All rules, for writing, running and downgrading: `orbit-data.md`, Migrations.

## IDs used in docs, boards and commits

Each ID is unique. Boards: `R01`-`R14` reference, `C01`-`C32` components (`C24`, `C30`, `C31` reserved), `S01`-`S32` screens, `P01`-`P07` page templates, `M02` mock content (`M01` reserved). Seams `SM01`-`SM16` (`SM14` withdrawn), risks `RK01`-`RK24`, decisions `OD1`-`OD40`, triggers `T1`-`T6`, layers `L1`-`L7`. Tasks: `BUG-09`, `DES-15` and so on (`.claude/rules/orbit-tasks.md`). `S11` is always a board, `SM11` always a seam. Board R03 explains every ID and tag.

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
- Reports stay on the owner's computer in `~/.cache/orbit/reports/`, never in the repository: it is public.
- Pull request comment: the heading `Canvas click test · <mode> · <board> · <short SHA>`, then the line `Result: <n> ✔ · <n> ✘`. When and how the click test runs: the `orbit-artifacts-sync` skill.

## UI

Build from `@grafana/ui` and theme tokens first; the Grafana UI Storybook is the reference. Follow the button zones (ARCHITECTURE.md 10.11), icons from Unicons or Tabler stored as `grafana:<name>` / `tabler:<name>` (10.12), and the page templates P01-P07.

UI code follows the design canvas. A change to a screen is first made on the canvas, published for review and approved by the owner (`orbit-artifacts-sync`); product code for it starts after that design pull request is merged.
