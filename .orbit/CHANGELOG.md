# Orbit changelog

All notable changes to Orbit, the fork layer on top of Grafana. Grafana's own changes are in Grafana's `CHANGELOG.md`.
Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Release names: `v<grafana>+orbit.<n>` (`.claude/rules/orbit-git.md`).

## [Unreleased]

### Added
- Removal check (`check-removal.mjs`, in CI): takes Orbit out of a copy of the repository and fails, with file and line, when the rest is not stock Grafana (OPS-208).
- Orbit's backend API in Grafana's resource format, `/apis/apps.orbit-lab.dev/v0alpha1`: list the organisation's apps, read one, and accept one after its review. Everyone in the organisation reads, only its administrators accept. Off by default; Grafana's `[grafana-apiserver] runtime_config` switches it on (`.orbit/docs/FEATURES.md`). It replaces `GET /api/orbit`, which is removed (APP-121, OD38).
- Orphan cleanup: every hour, one server removes the rows that Orbit kept for a deleted Grafana organization, only after Grafana confirms that it is gone; rows of an uninstalled plugin stay. Switch it off with `[orbit] orphan_cleanup_enabled = false` (APP-118, seam SM15 now 3 lines).
- Copy of Orbit's own tables before every Orbit migration, in the same database, newest only, and `grafana cli orbit restore` to put them back after an upgrade that went wrong; an upgrade or a restore that stops half-way never replaces the copy (FEA-117, seam SM16).
- Version gate for Orbit downgrades: the new table `orbit_schema_compat` records the oldest Orbit version that can still run on the database; that version and newer ones start, an older one stops before it writes anything and asks for the backup (IMP-116).
- Design canvas: Grafana's Assistant in Orbit's frame, off by default: workspace, home and Settings pages, chat beside the page, page tabs, and its place in the dock and menu (DES-63).
- Design canvas: the Prototype takes the Energy app from "Continue setup" to Enabled: the setup controls, "Save and validate", "Enable and migrate" and the steps after an update work, and the enabled app shows on Apps, in the menu and in the dock (DES-145).
- Design canvas: the "New" badge is C15 StatusChip `kind="new"` on every board; the six boards that drew their own badge (C05, C06, C10, C11, R09, R10) now mount it (DES-19).
- Board click test `.orbit/design/tools/canvas_test/run.mjs` (Node, jsdom): `sweep` reports which controls on a board work, which do nothing and any runtime errors; `flow` runs named click paths and fails when one breaks, starting with the Prototype's logo-returns-Home paths. The Design runtime stays out of the repository (local cache), so there is no CI job (OPS-134).
- `orbit-artifacts-sync` skill: every sync or publish compares the live claude.ai version with `artifacts.json`, and every new live version, a rename included, is recorded in the same pull request (AI-137).
- Rules cleanup (AI-182): the guard now checks the auto-merge exception on GitHub and lets only those merges through, every work branch needs an issue number, and every write to GitHub's API or removal of a worktree asks the owner. Reads of GitHub no longer ask.
- `orbit-artifacts-sync` skill: every change in a design artifact gets a docs check, and its pull request states the result before it leaves draft (AI-180).
- Design canvas: C26 · Icon, one component for every icon, with Grafana's icon names and sizes; all boards use it, and the lifecycle boards now show Grafana icons instead of line icons (DES-17).
- Backend module `pkg/orbit` (FEA-65): `GET /api/orbit` (signed-in users) returns the Orbit API version and the organisation's app lifecycle rows from the new `orbit_app_lifecycle` table, created by Orbit's own migrator (`orbit_migration_log`) behind one adapter to Grafana's migration engine, which stops start-up before Orbit writes anything if Grafana's migrations are incomplete, a Grafana column Orbit refers to is missing, or a newer Orbit used the database; wired by seams SM13 and SM15 (SM14 withdrawn), and tested on SQLite, MySQL and PostgreSQL in CI.
- First Orbit shell, a placeholder frame behind a kill switch: off by default, so Orbit looks like stock Grafana; `?orbitShell=on` turns it on in that browser and `?orbitShell=off` turns it off again.
- `orbit-git.md`: a narrow auto-merge exception for OPS/DOC pull requests that touch only docs or CI config, are under 30 lines, and pass every check.
- `orbit-git.md` and the `orbit-git-workflow` skill: a work branch always names a real GitHub issue; a session finds or files the issue before creating the branch. Removes the old "without an issue" branch-naming form.
- An `in progress` label marks a task a session has started, so no other session starts it twice; board sync shows it as `In progress`, cloud sessions included.
- The weekly upstream watch opens one `UPD` issue for each new Grafana release, and the task board adds it as `Proposed`.
- Grafana update checker (`check-grafana.mjs`, in CI) and rules: lists what a new Grafana version changes or breaks for Orbit, with a plan per part.
- Go vulnerability check (`orbit-govulncheck.yml`, weekly and on Go module changes): lists known vulnerabilities in the Go dependencies of the shipped binary, and fails only for those reached from `pkg/orbit/`.
- Session start reports merged design files that claude.ai does not show yet, and the agent publishes them.
- Tasks are GitHub Issues on the Orbit board, with IDs by group such as `BUG-09` and `DES-15`. They replace `.orbit/TASKS.md`.
- `.orbit/scripts/board.mjs` and the `orbit-task-board` skill move tasks on the board and fix statuses that do not match GitHub; `.orbit/docs/TASKS.md` explains task IDs.
- The `/orbit-tasks` command lists tasks by group or status, shows one, and approves, starts, proposes or syncs them. Syncing no longer resets a task that was just added.
- Design canvas: the app pages, the Apps and Bookmarks pages and the Prototype use the C23 page header, which now takes an app icon, a status chip, a lifecycle button and button icons; for review before any product code.
- Design canvas: C23 · PageHeader + PageTabs, one shared page header on the page templates, as Grafana's `Page` draws it (title, info items, subtitle, actions; tabs only when the page has children); for review before any product code.
- Design canvas: C22 · AppBreadcrumb, one shared breadcrumb on every screen, with trails that follow Grafana (Home first, app management under Administration › Plugins and data) and crumbs that navigate in the prototype; for review before any product code.
- Design canvas: C21 · AppShell, one frame for every screen (warm banner, one 10px container, 1440x900 with the page scrolling inside), and a glass restyle of the C02 TopBar with the Orbit icon; for review before any product code.
- Design canvas: R12 · Component catalog and `.orbit/design/components.json`, one contract per shared component (props, states, events and keys, data), rendered by `lc_components` onto R12, R06–R11 and the R03 naming table.
- Design canvas: board S22 Menu flow (Home, Menu, Apps, Page with a state switcher), a flow link on S04, S06, S08, S11 and S20, and its row in R03; for review before any product code.
- Design canvas: shared component boards C01–C20 mounted by every screen, board S23 · Prototype (the shell loads every view in place), and six canvas pages; for review before any product code.
- Project files: architecture docs, design boards and builders, architecture map, guard scripts, agent rules and skills, CI workflows.
- Design canvas: the decided frame on R01, R06 and P01 (top bar 64px, breadcrumb row 48px, places for the stock top-bar parts, bottom space for the dock owned by the shell) and the collapsed breadcrumb on C22 and R11 (OD5, OD6, OD7, OD36).

### Changed
- Design canvas: the breadcrumb turns narrow below 769px (OD36), and its two menus use the shared glass surface (DES-126).
- Design canvas: the Orbit logo in the top bar (C02) opens Home, as Grafana's `HomeLogo` does; in the S23 Prototype it works from every view and closes any open menu or panel (DES-131).
- The claude.ai artifacts are named "Orbit UI Design" (design canvas) and "Orbit Architecture Map", in the `Orbit` folder on claude.ai; the repo uses the new names.
- Work branches are named `orbit-<type>/<issue>-<topic>` (for example `orbit-ci/91-govulncheck`), so they stand apart from Grafana's branches; the agent guard blocks commits and pushes on other branch names with a rename hint, and CI fails a pull request from one. Grafana updates use `orbit-update/<tag>`.
- A clone fetches only `main` and `orbit*`; Grafana's branches stay on GitHub and are never changed there. The rule and the commands for a new clone are in `orbit-git.md` (AI-158).
- Design canvas: the C21 frame has a dark blue banner and a blurred glass container, and the C02 TopBar icon, search and add button use the same glass; for review before any product code.
- The architecture docs and map are on Grafana v13.4.1, describe `grafana cli orbit restore` (seam SM16) and record two decisions: how the first `/apis/` version is switched on (OD38) and that the Administration pages follow Grafana (OD39) (DOC-195).
- Grafana base is v13.4.1 (was v13.4.0): 7 security fixes, Go 1.27.5 and `golang.org/x/net` v0.65.0 (UPD-184).
- Grafana base is v13.4.0 (was v13.3.1); frontend commands use pnpm instead of yarn.
- Design tools run through `.orbit/design/tools/py`, which finds the right Python without activating an environment and stops early when `playwright` or `Pillow` is missing.
- The agent guard asks the owner before installing packages, browsers or tool versions.
- One product branch `orbit` instead of one branch per Grafana release. A Grafana release comes in through one `update/<tag>` pull request (merge commit); new `.orbit/scripts/list-ours.mjs`; the guard protects `orbit` and `hotfix/*` and asks before `git read-tree --reset`.
- The agent guard judges a file against the work tree that holds it, so sessions in a Claude Code worktree (`.claude/worktrees/<name>`) can write Orbit files there; Grafana files there stay read-only.
- Session start fetches `origin/orbit` and fast-forwards the owner's main checkout when it is clean and on `orbit`; work branches start from `origin/orbit`; rules for worktree sessions (pull request only, no local merge).
- `clean-worktrees.mjs` lists worktrees whose exact commit was merged on GitHub and removes them with `--apply` (the guard asks); session start points to it when a worktree's branch is gone.
- The guard follows `cd` and `pushd` inside a shell command, so a write such as `cd .orbit/design && … > project/x` is judged from `.orbit/design`.
- Work branches are pushed and their pull requests into `orbit` opened without asking, once every check passes; PR titles are checked by the guard. Tags, releases, settings and merges still need the owner.
- The agent guard blocks a push to a branch whose pull requests are all merged or closed, and asks the owner when it cannot read them on GitHub; a design pull request leaves draft only after its approval is recorded (AI-156).
- Session start fetches `orbit` only when it moved on GitHub, then brings the main checkout and the session's worktree up to date when they are clean and have no commits of their own (OPS-160).

### Fixed
- Design canvas: no board is taller than the 8000px the live canvas shows. The component catalog is on R12 and the new R13, the second half of R10 is on the new R14, R03 is tighter, and the build stops when a board is over the limit (BUG-175)
- Design canvas, Prototype: every breadcrumb level opens its page or is plain text, and the caret on the current crumb opens C22's sibling pages menu (one overlay at a time, Esc closes it); C22 takes `targets`, `siblings`, `open`, `onMenu` and `onPick` (BUG-143).
- Design canvas, app manage view (C17, S15, Prototype): the menu and dock switches flip and the menu and dock app selector follow them; Run checks, Check page and Test connections show a running state; a check's fix (C18) is a button only where it has a target. The click test also sees switches (BUG-144).
- Design canvas, Apps and Bookmarks (C12, C13, C08, S11, S12, Prototype): both search fields filter by name, "Open" shows the home page of the app, and "Read the manifest draft" links to S13. The click test can type into search fields (BUG-146).
- The agent guard test passes on macOS, where the temp folder is a symlink.
- The Grafana preview reports Grafana's real version instead of 10.2.0, and the seam check fails when a Grafana update forgets to raise it.
- The Claude app can start the Grafana preview on macOS: `.claude/launch.json` runs `go`, because macOS blocks `make` from the Documents folder.
- The Claude app can save its auto-verify setting: `.claude/launch.json` is in the repository, with auto-verify on.
- The guard and the seam check accept `.claude/launch.json`, where the Claude app saves its auto-verify setting; the owner approves each agent edit.
- The weekly Grafana release check no longer fails when issues are off: it reports in its run summary.
- The release workflow no longer fails on every push: its tag pattern was invalid.
- Design canvas: the dock sits at the bottom centre again on every screen and page board; a host div around the C01 Dock import carries its placement (`lc_compose.py`).
- Design canvas: every menu tile has an icon again (Drilldown, Alerting, Connections, Plugins and data sub pages show their section's icon); the build fails when a page has no tile icon.
- Design canvas: the C07 bookmark popover footer shows a short "In dock 2/6" above the progress pips, with Manage bookmarks on the right.
- Design canvas: R07 and R12 document the dock Starred button: it opens Grafana's starred dashboards list, `/dashboards?starred`.
