# Orbit handoff

Read this first in a new session. It replaces the design chat on claude.ai (2026-10-31 to 2026-11-19), which cannot be moved. Details and every decision: `ARCHITECTURE.md`.

## What Orbit is

A fork of Grafana OSS (`github.com/amirtaherkhani/orbit`, public) for a production-line monitoring product. It replaces Grafana's frame (side menu, top bar) with a new shell: a dock, a menu sheet, an app switcher and a breadcrumb. It adds **apps** (Grafana app plugins with an Orbit lifecycle: Initialize, Review, Setup, Validate, Enable, Migrate) and page **bookmarks**. Grafana itself stays as shipped: our code is in `public/app/orbit/` and `pkg/orbit/`, and Grafana files change only at the seams in `.orbit/seams.json`.

## Where it stands (2026-12-26)

| Area | Status |
| --- | --- |
| Grafana | v13.4.1 (`base` in `.orbit/seams.json`). What that update changed: `updates/v13.4.1.md` |
| Frontend (`public/app/orbit/`) | ◐ A first shell, an empty frame behind a kill switch, off by default (FEA-64, PR #107). None of the design is built yet |
| Backend (`pkg/orbit/`) | ◐ The API `/apis/apps.orbit-lab.dev/v0alpha1` (off by default, APP-121), the `orbit_app_lifecycle` table and Orbit's own migrations, tested on SQLite, MySQL and PostgreSQL (FEA-65, PR #108) |
| Design canvas and architecture map (claude.ai) | ◐ In work. Sources in `.orbit/design/` and `.orbit/map/`, live versions in `.orbit/artifacts.json` |
| Rules, skills, hooks, CI | ✔ In use. One product branch, `orbit` |
| GitHub settings | ✔ As in `GITHUB-SETUP.md` |

## What comes next

- Tasks and their order: the [Orbit board](https://github.com/users/amirtaherkhani/projects/5). Nothing starts without the owner's yes (`.claude/rules/orbit-tasks.md`).
- Versions: a proposal in ARCHITECTURE.md section 16, waiting for OD4 (#129).
- Open decisions: ARCHITECTURE.md section 20, every entry marked **Open**. Unverified items: section 15.
- Not written yet: the deletable check (ARCHITECTURE.md 13.3).

How to work with the owner: `.claude/rules/orbit-reporting.md`, `orbit-git.md` and `orbit-tasks.md`.

## Artifacts on claude.ai

| Artifact | Link | Source |
| --- | --- | --- |
| Orbit UI Design (design canvas) | https://claude.ai/artifact/Ws6sBN15bhF8SpMd1nbUEY | `.orbit/design/` |
| Orbit Architecture Map | https://claude.ai/artifact/EPLoHu8XdqusP6VrmsUVUU | `.orbit/map/` |

Both sit in the `Orbit` folder on the claude.ai Artifacts page. How they are changed, reviewed and synced: the `orbit-artifacts-sync` skill.

## Known gaps

- Some board tags say "Verified in v13.3.0": correct for what was read then; `check-grafana.mjs` checks at each update what Orbit relies on.
- `orbit-ci.yml` has no deletable check yet, and GitHub's own actions are pinned to major versions, not commit SHAs.
- Design tools need Python 3.13 with `playwright` and `Pillow` (`.orbit/docs/README.md`, Tools); they run through `sh .orbit/design/tools/py`, never with an activated environment.
