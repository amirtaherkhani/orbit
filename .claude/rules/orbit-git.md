# Orbit: branches, commits, pull requests, tags and releases

These rules are enforced. `.orbit/scripts/agent-guard.mjs` runs before every shell command and file edit and blocks what breaks them; CI checks them again on every pull request. Do not try to get around a block: report it to the owner.

## Remotes

- `origin` is `amirtaherkhani/orbit`. `upstream` is `grafana/grafana`: fetch only, never push.
- Fetch Grafana tags one at a time: `git fetch upstream tag v13.3.2 --no-tags`.

### Grafana's branches (owner, 2026-12-19, AI-158)

For every agent and tool that works on this repository: Claude Code, Claude Duet, cloud sessions and any other.

- **On GitHub, never touch them.** Grafana's branches in `grafana/grafana`, and the 1,100+ copies in `amirtaherkhani/orbit`, stay as they are. Never delete, rename or change one, and never offer a list or command to delete them. "Remove old branches" from the owner means `orbit-*` or local branches; ask before anything wider.
- **On a computer, never fetch them.** A clone gets only `main` and `orbit*` from `origin`, and no branches from `upstream`. Never widen this.
- **Do not fetch as a routine.** Fetch only when the owner asks for it, when a task the owner approved needs it, or after a merge (below), and then only the branch it needs: `git fetch origin orbit` to start a work branch. Fetch all of `main` and `orbit*` (`git fetch origin`) only when the owner asks. To look at something on GitHub, read it with `gh` or `git ls-remote`, which store nothing.
- Worktree branches are local, so fetching neither brings nor removes them. They get their `orbit-` name before the first push (Branches, below), and then `orbit*` covers them.
- Grafana updates need only the release tag, and `orbit-upstream-watch` reads Grafana's tags on GitHub, so neither depends on these settings.
- The settings live in `.git/config`, which Git does not share: worktrees of a clone have them, a new clone does not. Check with `git config --get-all remote.origin.fetch`. If it prints `+refs/heads/*:…`, tell the owner and, after their yes, run the commands in `.orbit/docs/GITHUB-SETUP.md`, "Which branches a clone fetches".

## Branches

| Branch | What it is | Who changes it |
| --- | --- | --- |
| `main` | Mirror of Grafana's `main`. Never commit to it | The owner, with GitHub's "Sync fork" |
| `orbit` | The product: one Grafana release plus our commits. The default branch. It never changes name; the Grafana version it holds is `base` in `.orbit/seams.json` | Only through pull requests the owner merges |
| `hotfix/<version>`, e.g. `hotfix/13.3.1` | Only when an old release needs a fix: made by the owner from that release's tag | Only through pull requests the owner merges |
| `orbit-<type>/<issue>-<topic>` | Short-lived work branch, one pull request | You |

- Work branch name: `orbit-<type>/<issue>-<topic>`, for example `orbit-ci/91-govulncheck`. Always a real GitHub issue number: find it or file one (`.claude/rules/orbit-tasks.md`) before creating the branch. A `UPD` update branch names its `UPD` issue too: `orbit-update/<issue>-<tag>`, for example `orbit-update/111-v13.4.1`. The one exception is `orbit-design/sync-<date>`, the automatic design sync, which has no task (`orbit-artifacts-sync`). Types: `feat`, `fix`, `seam`, `design`, `docs`, `update`, `release`, `ci`, `tooling`. Topic in lowercase with hyphens.
- The prefix keeps Orbit's branches apart from Grafana's (ARCHITECTURE.md, revision note 101). List them with `git branch -r --list 'origin/orbit-*'`. Claude desktop's Branch prefix setting is global for every project, so it stays as it is.
- Start every task from the newest `origin/orbit`, never from a local copy: `git fetch origin orbit && git switch -c orbit-feat/<issue>-<topic> origin/orbit`.
- Never commit on `main`, `orbit`, `hotfix/*` or a detached HEAD.
- The guard blocks a commit or push on a branch without the `orbit-` prefix or the issue number and prints the rename command; the `guards` check in CI fails a pull request whose head branch lacks them (`hotfix/*`, `dependabot/*` and `renovate/*` heads pass).

## Worktrees

- A session may run in a worktree (`.claude/worktrees/<name>`, made by the Claude desktop app or `claude --worktree`). It is only a separate folder for one work branch; `orbit` stays checked out in the main checkout.
- A worktree starts on Claude's own branch name (`worktree-<name>`, `claude/<name>`). Rename it before the first commit: `git branch -m orbit-ci/91-govulncheck`. The folder keeps Claude's name; only the branch changes.
- Work in a worktree ends like any other: commit on the work branch, run the checks, push it, open a pull request into `orbit`. The owner merges on GitHub.
- Never merge a work branch into `orbit` locally, and never suggest the desktop app's merge or "apply" button: a local merge leaves the local `orbit` different from GitHub, and the ruleset refuses to push it.
- Removing a finished worktree is always the owner's decision. `node .orbit/scripts/clean-worktrees.mjs` marks as safe only clean worktrees whose exact commit was merged in a pull request on GitHub: show the owner that list, and after their yes run it with `--apply`. The guard asks for `--apply` and for `git worktree remove`. Never remove a worktree with uncommitted or unpushed work.

## After a merge (owner, 2026-12-19, OPS-160)

After a merge, the main checkout and the worktree in use are brought up to date, so nobody works with old rules or code.

- **At session start** `session-start.mjs` asks GitHub for the newest commit of `orbit`, which stores nothing. Only if it moved does it fetch `orbit`. Then it fast-forwards the main checkout and the session's worktree, each only when it is clean and has no commits of its own.
- **During a session**, as soon as you learn that a pull request was merged: if the main checkout is clean and still on the merged branch, run `git switch orbit` there first. Then run `node .orbit/scripts/session-start.mjs` and read changed rules again.
- **A branch with its own commits** is never changed by the script. Pull request open or not made yet: commit, then `git merge origin/orbit`, before the next change. Pull request merged: start a new branch from `origin/orbit`.
- Other worktrees are left alone, since another session may be working in them. Each is updated when its own session starts.

## Commits

- Format: `orbit(<scope>): <summary>`, summary in the imperative, under 90 characters, no full stop.
- Scopes: `seam`, `shell`, `apps`, `pages`, `acl`, `backend`, `design`, `docs`, `ci`, `release`, `update`, `tooling`.
- A commit that edits a Grafana file is a seam commit: scope `seam`, names its ID, touches that seam only: `orbit(seam): SM01 swap AppChrome import`.
- One logical change per commit. Frontend and backend in separate pull requests (Grafana's rule).
- Never `--no-verify`, never `--amend` or `rebase` on a pushed branch: add a new commit.

## Push and pull requests

- Push and pull requests are automatic for work branches (owner's decision, 2026-11-21; for Orbit work branches this replaces the "ask before git push" gate in Grafana's AGENTS.md). When the work is done: run the checks (`orbit-git-workflow` skill), and only if every check passes, push the work branch to `origin` and open the pull request into `orbit`, without asking. Then report: branch, commits, changed files, check results, PR link.
- A failing check stops it: fix it or report it, never push red. Everything else still waits for the owner: pushing anything that is not a work branch, tags and releases, repository settings, and every merge.
- Never force-push, never push to `upstream`, `main`, `orbit` or `hotfix/*`, never push `--tags`.
- **Before every push to a work branch, all of these must hold** (owner, 2026-12-19, AI-156):
  1. The branch has an open pull request, or never had one. Read it from GitHub right before the push, not from memory: the owner may have merged in the meantime.
  2. Every check passed on the commit being pushed.
  3. The push is for that pull request's task only.
- **A branch must contain the newest `orbit` commit**, or GitHub refuses to merge it. Before the push that makes a pull request ready, and again when another pull request is merged first: `git fetch origin orbit && git merge origin/orbit`, then run the checks again. When a design pull request needs a new click test after such an update: `orbit-artifacts-sync`, Click test.
- **If the pull request is already merged or closed**, do not push: GitHub has deleted the branch, so the push would create it again and miss the merge. Start a new branch from `origin/orbit`, `git cherry-pick` only the missing commits, open a new pull request and tell the owner. The guard blocks such a push, and asks the owner when it cannot read GitHub.
- **After the push**, if Git prints `Create a pull request for …` although the branch had one, it was merged seconds before: do the same, and give the owner the command that deletes the branch.
- **A design pull request leaves draft only when all of these hold**: the owner approved the boards, the approval is recorded in it (`orbit-artifacts-sync` step 7), its body states the docs check result (`orbit-artifacts-sync`, Docs check), and the click test and checks are green on that commit. Then say "Recorded, ready to merge". Until then, every report about it says "Do not merge yet: the approval is not recorded".
- Open the pull request into `orbit` (or the `hotfix/*` branch the owner named) with `gh pr create --base orbit --title …`. Title in commit format, since pull requests are **squash-merged** and the title becomes the commit (except `orbit-update/*`, see below).
- Every pull request adds one line under `## [Unreleased]` in `.orbit/CHANGELOG.md`, unless it changes only `.orbit/docs/`, `.orbit/design/`, `.orbit/map/`, `.orbit/published/`, `.orbit/artifacts.json`, `.github/` or `.claude/`. CI checks it.
- Never merge, except under the auto-merge exception below. Merging is the owner's job, on GitHub. When checks are green, say the pull request is ready, give the link and stop. Never offer a reply button about merging ("Merged", "Both merged"): it merges nothing and looks as if it does. Never offer the app's merge button either: it cannot be relied on to use the right merge method.
- **Exception, auto-merge:** a session may merge a pull request without asking the owner only when all of these hold. `.orbit/scripts/auto-merge.mjs` checks them on GitHub before the merge, and the guard blocks every other merge:
  - It is ready (not a draft), into `orbit`, up to date with it, and every check is green.
  - Its branch names an open `DES`, `OPS` or `DOC` issue without the `OD` label. An `orbit-update/*` or `orbit-design/sync-*` pull request always waits for the owner.
  - **OPS/DOC:** it changes only docs (`.orbit/docs/`, `.orbit/*.md`) or Orbit's CI (`.github/workflows/orbit-*.yml`), in fewer than 30 lines.
  - **DES** (owner, 2026-12-17): it changes only the design, the map, their published copies, `.orbit/docs/` and the changelog.
  - It changes no rule, skill, setting or agent file (`.claude/`, `AGENTS.md`, `CLAUDE.md`): those always wait for the owner.
  - It needs no owner decision: its report names none, and a board change already has the owner's yes on its review publish (`orbit-artifacts-sync`, step 7). No script can check this one, so check it yourself.
- An auto-merge is one command on its own: `gh pr merge <number> --squash --match-head-commit <full SHA> --repo amirtaherkhani/orbit`. If the guard blocks it, do not try another way: say that the pull request is ready and give the link. After it, check the task as after a normal merge (`orbit-tasks.md`, step 3).

## Tags and releases

| Kind | Git tag | Docker image (GHCR) |
| --- | --- | --- |
| Release | `v<grafana>+orbit.<n>`, e.g. `v13.3.1+orbit.1` | `ghcr.io/amirtaherkhani/orbit:13.3.1-orbit.1` |
| Release candidate | `v<grafana>+orbit.<n>.rc.<m>`, e.g. `v13.3.1+orbit.2.rc.1` | `…:13.3.1-orbit.2-rc.1` |

- `<grafana>` is the Grafana version in the tagged commit, the `base` in `.orbit/seams.json` (base `v13.3.1` releases `v13.3.1+orbit.<n>`). `<n>` counts our releases on that Grafana version and starts at 1 after each update. `<m>` counts candidates for the coming `<n>`.
- Release tags are annotated, made on `orbit` after the release pull request is merged, and never moved or deleted. A release candidate may also be tagged on an `orbit-update/*` branch, to test a new Grafana version before it reaches `orbit`.
- Grafana's own version never changes. The Orbit API version in `.orbit/VERSION` follows SemVer: major when apps or users break (`ui.json`, Orbit's API `/apis/apps.orbit-lab.dev`, `orbit_` tables), minor for features, patch for fixes. It is `0.x` until v1.
- A release is prepared with the `orbit-release` skill. Pushing the tag starts `orbit-release.yml`, which builds the image and the GitHub release; the owner approves that push.

## Grafana updates

One branch, `orbit`, for every Grafana version (owner's decision, 2026-11-19). A new Grafana release, patch, minor or major, comes in only when the owner asks, on one `orbit-update/<issue>-<tag>` branch and through one pull request into `orbit`. The steps are in the `orbit-upstream-update` skill.

- That pull request is merged with **"Create a merge commit"**, never squashed: the merge commit records that `orbit` contains Grafana's tag, so the next update merges only the new changes. Say this in its body, and remind the owner in chat every time you mention that it is open or ready.
- Never rebase a pushed branch. Default branch, rulesets and settings stay as they are.
