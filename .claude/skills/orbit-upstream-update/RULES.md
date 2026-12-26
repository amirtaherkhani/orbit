# Rules for a Grafana update

What to check and change in Orbit when its Grafana version changes. Branches, merging and tags: `orbit-git.md`. Commands: `SKILL.md` in this folder.

`.orbit/contracts.json` lists what Orbit relies on in Grafana. `node .orbit/scripts/check-grafana.mjs` compares it with a Grafana version: ✔ holds, ! changed (read it again), ✘ gone (Orbit must change).

## The task for an update

The weekly `orbit-upstream-watch` workflow opens one `UPD` issue for each Grafana release newer than `base` ("UPD-<n>: Bring Grafana <tag> into Orbit"), unless one exists; `board.mjs sync` adds it as `Proposed`. That issue is the task for the update: work starts only after the owner's yes (`orbit-tasks.md`), and the `orbit-update/<issue>-<tag>` pull request closes it (`Closes #<n>`). If no issue exists, create one first (`orbit-task-board` skill). The watch never copies Grafana's issues.

## Every update, in this order

1. **Before the merge:** run the checker with `--to <new tag>` and give the owner the result.
2. **Merge** the tag on `orbit-update/<issue>-<tag>`.
3. **Fix every ✘** on the same branch. An update with a ✘ is never ready.
4. **Plan:** write `.orbit/docs/updates/<tag>.md` from `--from <old tag> --plan`. Every ! and ✘ gets one line: what changed for Orbit, and the fix or the issue ID.
5. **Docs:** correct `ARCHITECTURE.md`, add a revision note, then set `docsCheckedAt` in `contracts.json` to the new tag.
6. **Design:** changed boards go through `orbit-artifacts-sync` in an `orbit-design/<issue>-<topic>` pull request.
7. **New work** is an issue on the board, `Proposed`. An update adds no features.

## Frontend

- Fix a Grafana change in `public/app/orbit/upstream/`, never in the code that calls it.
- A new part in Grafana's frame (top bar, side panel, page area) needs a decision: keep, replace or leave out. If it needs a place on screen, the owner decides on the canvas first.
- A Grafana feature flag that becomes on by default counts as a new part.
- Check that the breadcrumb trail still arrives in the same shape (`buildBreadcrumbs`, the `Breadcrumb` type, `pageNav`): Orbit's `AppBreadcrumb` only draws it.
- `AppShell` draws the same page anchors as Grafana's frame (`main-view`, `floating-boundary`, `pageContent`).

## Backend

- Seam lines go back into Grafana's new code; `wire_gen.go` only through `make gen-go`.
- Before the merge, read Grafana's changes to its migration engine (`git diff <old tag> <new tag> -- pkg/services/sqlstore/migrator/`). If the engine or its rules changed, change only `pkg/orbit/migrations/engine.go` and, if needed, the rules in `.claude/rules/orbit-data.md` (Migrations), then run the Orbit tests on SQLite, MySQL and PostgreSQL.
- Read "Supported databases" in the new tag's `docs/sources/setup-grafana/installation/_index.md` and the database versions in its `.github/workflows/pr-test-integration.yml` and `devenv/docker/blocks/postgres_tests/.env`. Move the `backend-db` matrix in `orbit-ci.yml` (oldest, grafana, newest) to match.
- A released Orbit migration is never edited or reordered: add a new one (`orbit-data.md`, Migrations).
- Orbit's API and tables do not change because Grafana's did. If they must, the Orbit API version goes up (`orbit-git.md`).

## Infrastructure

- Use the Node, Go and package manager versions of the new tag.
- Set `main.version` in `.claude/launch.json` to the new tag without the `v`, so that the preview reports the right version. `check-seams.mjs` fails until it matches `base`.
- Grafana's new workflows must be switched off again: remind the owner, who does it.

## Keeping the checker right

- Code that starts using a new part of Grafana adds it to `contracts.json` in the same pull request.
- Never remove or loosen a `needs` line just to get rid of a ✘: change it only together with the Orbit code or docs that relied on it.
