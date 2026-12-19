---
name: orbit-git-workflow
description: Use for every change in the Orbit repo that ends in a commit, push or pull request - starting a work branch, committing, running the Orbit checks, and pushing and opening the PR into the orbit branch once every check passes.
---

# Orbit git workflow

Rules: `.claude/rules/orbit-git.md`. The guard hook enforces them; this is the procedure.

## 1. Start

```bash
git status --short                      # must be clean; if not, ask the owner what to do with the changes
git fetch origin orbit                  # only this branch, only when starting an approved task
```

Find or file the issue this branch belongs to first (`.claude/rules/orbit-tasks.md`) — a work branch always names a real issue number, never just a topic.

```bash
git switch -c orbit-<type>/<issue>-<topic> origin/orbit   # e.g. orbit-ci/91-govulncheck
```

Types: feat, fix, seam, design, docs, update, release, ci, tooling. In a worktree (desktop app or `claude --worktree`) the session starts on Claude's own branch name: find or file the issue, then rename before the first commit, `git branch -m orbit-ci/91-govulncheck`. The guard blocks commits and pushes on a branch without the `orbit-` prefix, and CI fails the pull request.

Every task starts from `orbit`, the default branch. The Grafana version it holds is `base` in `.orbit/seams.json`.

## 2. Work

- Code only in `public/app/orbit/`, `pkg/orbit/`, `.orbit/`. A Grafana file needs a seam: stop and use `orbit-seam-change`.
- Frontend and backend changes go in separate pull requests.
- Tests next to the code. Contract test for every new `upstream/` function.

## 3. Commit

```bash
git add <paths>                          # name paths; for new orbit skills or rules: git add -f
git commit -m "orbit(<scope>): <summary>"
```

Scopes: seam, shell, apps, pages, acl, backend, design, docs, ci, release, update, tooling. Seam commits name the ID: `orbit(seam): SM13 register pkg/orbit provider`.

Add one line under `## [Unreleased]` in `.orbit/CHANGELOG.md` (Added / Changed / Fixed), unless the PR is docs or CI only.

## 4. Check (all must pass before the push)

```bash
node .orbit/scripts/check-seams.mjs
node .orbit/scripts/check-boundaries.mjs
node .orbit/scripts/check-namespace.mjs
node .orbit/scripts/check-title.mjs --range orbit..HEAD
node .orbit/scripts/agent-guard.test.mjs     # only if .orbit/scripts changed
```

Then the repository's own checks for what changed. Since Grafana 13.4 the package manager is pnpm (see `packageManager` in `package.json`):

```bash
pnpm run typecheck
pnpm run lint
pnpm exec jest --no-watch public/app/orbit
go test ./pkg/orbit/...
make gen-go && git diff --exit-code pkg/server/wire_gen.go   # only if pkg/orbit wiring changed
```

## 5. Push (automatic when every check passed)

No question to the owner for a work branch (owner's decision, 2026-11-21). A failing check stops here.

```bash
git push -u origin orbit-<type>/<issue>-<topic>
```

## 6. Pull request

```bash
gh pr create --base orbit --title "orbit(<scope>): <summary>" --body-file <file>
```

Body: `Closes #<issue number>` when it finishes a task (`.claude/rules/orbit-tasks.md`), what and why, IDs touched (boards, seams, ODs), checks run, what was not checked. Move the task's issue to `Waiting for PR` on the board (`orbit-task-board` skill), and after the owner's merge check that it shows `Done` ("Keeping the status in sync" in `.claude/rules/orbit-tasks.md`). Then report branch, commits (`git log --oneline origin/orbit..HEAD`), changed files (`git diff --stat origin/orbit...HEAD`), check results with ✔ ✘ ? ○ and the PR link, and stop with a **Status: Waiting for PR** block. Never merge, except under the auto-merge exception in `orbit-git.md` (OPS/DOC docs-only, or DES with no open decision); otherwise the owner squash-merges. An `orbit-update/*` pull request must not be squashed: end the message with the merge-button reminder from the `orbit-upstream-update` skill.

## When something is blocked

The hook's reason says which rule. Do not try another way to do the same thing. Tell the owner what you wanted to do and why.
