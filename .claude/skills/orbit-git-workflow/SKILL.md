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

Find or file the issue this branch belongs to first (`.claude/rules/orbit-tasks.md`): a work branch always names a real issue number.

```bash
git switch -c orbit-<type>/<issue>-<topic> origin/orbit   # e.g. orbit-ci/91-govulncheck
```

Types: feat, fix, seam, design, docs, update, release, ci, tooling. In a worktree (desktop app or `claude --worktree`) the session starts on Claude's own branch name: find or file the issue, then rename before the first commit, `git branch -m orbit-ci/91-govulncheck`. The guard blocks commits and pushes on a branch without the `orbit-` prefix or the issue number, and CI fails the pull request.

Every task starts from `orbit`, the default branch. The Grafana version it holds is `base` in `.orbit/seams.json`.

## 2. Work

- Code only in `public/app/orbit/`, `pkg/orbit/`, `.orbit/`. A Grafana file needs a seam: stop and use `orbit-seam-change`.
- Frontend and backend changes go in separate pull requests.
- Tests next to the code. Contract test for every new `upstream/` function, next to it in `public/app/orbit/upstream/`.
- Code that starts using a new part of Grafana adds it to `.orbit/contracts.json` in the same pull request.

## 3. Commit

```bash
git add <paths>                          # name paths; for new orbit skills or rules: git add -f
git commit -m "orbit(<scope>): <summary>"
```

Scopes: seam, shell, apps, pages, acl, backend, design, docs, ci, release, update, tooling. Seam commits name the ID: `orbit(seam): SM13 register pkg/orbit provider`.

Add one line under `## [Unreleased]` in `.orbit/CHANGELOG.md` (Added / Changed / Fixed). `orbit-git.md` lists the changes that need none.

## 4. Check (all must pass before the push)

The same checks as the `guards` job in `orbit-ci.yml`. Bring in the newest `orbit` first, or GitHub refuses the merge:

```bash
git fetch origin orbit && git merge origin/orbit
node .orbit/scripts/check-seams.mjs
node .orbit/scripts/check-removal.mjs
node .orbit/scripts/check-boundaries.mjs
node .orbit/scripts/check-namespace.mjs
node .orbit/scripts/check-grafana.mjs
node .orbit/scripts/check-branch.mjs "$(git branch --show-current)"
node .orbit/scripts/check-title.mjs --range origin/orbit..HEAD
for t in .orbit/scripts/*.test.mjs; do node "$t" > /dev/null && echo "✔ $t" || echo "✘ $t"; done   # only if .orbit/scripts changed
```

Then the repository's own checks for what changed. Since Grafana 13.4 the package manager is pnpm (see `packageManager` in `package.json`):

```bash
pnpm run typecheck
pnpm run lint
pnpm exec jest --no-watch public/app/orbit
go test ./pkg/orbit/...
make gen-go && git diff --exit-code pkg/server/bootstrap/wire/wire_gen.go pkg/server/wire_gen.go   # only if pkg/orbit wiring changed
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

Body: `Closes #<issue number>` when it finishes a task (`.claude/rules/orbit-tasks.md`), what and why, IDs touched (boards, seams, ODs), checks run, what was not checked. When the pull request is ready, not a draft, move the task's issue to `Waiting for PR` on the board (`orbit-task-board` skill), and after the merge check that it shows `Done` ("Keeping the status in sync" in `.claude/rules/orbit-tasks.md`). Then report branch, commits (`git log --oneline origin/orbit..HEAD`), changed files (`git diff --stat origin/orbit...HEAD`), check results with ✔ ✘ ? ○ and the PR link, and stop with a **Status: Waiting for PR** block. Never merge, except under the auto-merge exception in `orbit-git.md`; otherwise the owner squash-merges. An `orbit-update/*` pull request must not be squashed: end the message with the merge-button reminder from the `orbit-upstream-update` skill.

## When something is blocked

The hook's reason says which rule. Do not try another way to do the same thing. Tell the owner what you wanted to do and why.
