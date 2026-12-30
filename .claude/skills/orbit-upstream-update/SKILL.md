---
name: orbit-upstream-update
description: Use when Grafana publishes a new release (patch, minor or major, e.g. v13.3.2 or v13.4.0) and the owner asks to bring it into Orbit, or to check what a new Grafana release would break.
---

# Bring a new Grafana release into Orbit

There is one product branch, `orbit`. A new Grafana release comes in through one branch `orbit-update/<issue>-<tag>` and one pull request, merged with a merge commit. Nothing is rebased, nothing is force-pushed, and the default branch never changes. Only start when the owner asks. Read `RULES.md` in this folder first: what to check and change, and in which order. Git rules: `.claude/rules/orbit-git.md`.

The method, tested on 2026-11-19 by merging v13.3.1 into a copy of Orbit on v13.2.6: a plain `git merge` gives hundreds of conflicts in Grafana's own files (245 there), because Grafana's release tags sit on separate release branches. We never solve those by hand. Grafana's files are taken **exactly** as the new tag has them, our files are kept, and only the seam lines are applied again.

## 0. Look first (read only)

```bash
git fetch upstream tag <new> --no-tags                 # e.g. v13.3.2
node -p "require('./.orbit/seams.json').base"           # current base, e.g. v13.3.1
node .orbit/scripts/check-grafana.mjs --to <new>        # what it changes for Orbit: ✔ holds, ! read again, ✘ gone
```

The task is the release's `UPD` issue, opened by the weekly `orbit-upstream-watch` workflow: find it with `gh issue list --repo amirtaherkhani/orbit --label UPD --state all --search "<new> in:title"`. If there is none, create it (`orbit-task-board` skill). Start only after the owner's yes to that issue, and move it to `In progress`.

Report to the owner: every ✘ and !, and release-note items that touch the chrome, navigation, Preferences or plugin loading. What to do with each: `RULES.md`.

## 1. Update branch

```bash
git fetch origin orbit
git switch -c orbit-update/<issue>-v13.3.2 origin/orbit  # the number of the release's UPD issue
OLD=$(node -p "require('./.orbit/seams.json').base")     # v13.3.1
node .orbit/scripts/list-ours.mjs > /tmp/orbit-ours.list # BEFORE read-tree: it removes our scripts from the disk
```

## 2. Merge the tag

```bash
git merge --no-ff --no-commit v13.3.2 || true           # conflicts are expected; do not solve them
git read-tree --reset -u v13.3.2                        # every file = the tag exactly (the guard asks the owner)
xargs -0 git checkout HEAD -- < /tmp/orbit-ours.list    # our files back, unchanged
for f in $(node -p "require('./.orbit/seams.json').edits.map(e=>e.file).join(' ')"); do
  git diff "$OLD" HEAD -- "$f" > /tmp/orbit-seam.patch
  if [ -s /tmp/orbit-seam.patch ]; then git apply --3way /tmp/orbit-seam.patch; fi
done
```

- `"$OLD"` must be the base that `orbit` really has. A wrong base turns the seam patch into a revert of Grafana's code. `check-seams` catches that (too many changed lines).
- A seam patch that does not apply means Grafana changed that spot: open the file, keep Grafana's new code, put our line back by hand, and tell the owner.
- Set `"base": "v13.3.2"` in `.orbit/seams.json` and `main.version=13.3.2` (no `v`) in `.claude/launch.json` (the owner approves both edits; `check-seams` fails when they differ), then `make gen-go` if a backend seam exists.
- `git add -A && git commit -m "orbit(update): merge Grafana v13.3.2"`. Check that it is a merge commit: `git log -1 --format=%P` shows two parents.

## 3. Check

```bash
node .orbit/scripts/check-seams.mjs          # Grafana files equal the tag, except seam lines
node .orbit/scripts/check-namespace.mjs
node .orbit/scripts/check-boundaries.mjs
node .orbit/scripts/check-grafana.mjs        # what Orbit relies on is still there: no ✘
git diff --quiet HEAD^1 HEAD -- $(tr '\0' ' ' < /tmp/orbit-ours.list) && echo "our files unchanged"   # except seams.json base and launch.json version
make gen-go && git diff --exit-code pkg/server/bootstrap/wire/wire_gen.go pkg/server/wire_gen.go
node .orbit/scripts/check-removal.mjs --generate   # without Orbit, everything equals the new tag
pnpm run typecheck && pnpm run lint && pnpm exec jest --no-watch public/app/orbit     # the package manager of the new tag
go test ./pkg/orbit/...
```

A failing contract test in `public/app/orbit/upstream/` points at one adapter: fix the adapter, not its callers, in a new commit on the same branch.
Then write the plan and bring the docs up to date, on the same branch:

```bash
mkdir -p .orbit/docs/updates
node .orbit/scripts/check-grafana.mjs --from "$OLD" --plan > .orbit/docs/updates/v13.3.2.md
```

That is the raw list. Read Grafana's change behind every ! and ✘, then replace each entry with what it means for Orbit and the fix or issue ID (`.orbit/docs/updates/v13.4.0.md` is the example). Correct the references it lists under Docs, then set `docsCheckedAt` in `.orbit/contracts.json` to the new tag.

## 4. Test build (when the owner wants)

A release candidate can be tagged on the update branch before it reaches `orbit`: `v13.3.2+orbit.1.rc.1` with the `orbit-release` skill, step 3. Its image is built by `orbit-release.yml` and can be tested. Fixes go into new commits on the same branch, and the next candidate is `rc.2`.

## 5. Pull request

When every check passes, push and run `gh pr create --base orbit --title "orbit(update): merge Grafana v13.3.2"`. The body must say: **merge with "Create a merge commit", do not squash**, and `Closes #<n>` for the release's `UPD` issue. Move that issue to `Waiting for PR`. The merge commit is what tells Git that `orbit` contains Grafana's tag.

**Remind the owner in chat, every time** (owner's decision, 2026-12-10: GitHub offers "Squash and merge" and the owner sometimes forgets to change it). Every message that says an `orbit-update/*` pull request is open, ready or waiting ends with this, in the owner's language:

! **Grafana update: choose "Create a merge commit", not "Squash and merge".** (PR link)

Only this one line, only for `orbit-update/*` pull requests.

When the owner says it is merged, check before anything else:

```bash
git fetch origin orbit && git merge-base --is-ancestor v13.3.2 origin/orbit && echo "merged correctly"
```

If that fails, look at the pull request on GitHub. Still open: repeat the reminder. Merged: it was squashed. Tell the owner and repair it: from `origin/orbit`, which already has the tag's files, make `orbit-update/<issue>-v13.3.2-history`, run `git merge -s ours --no-ff -m "orbit(update): record the merge of Grafana v13.3.2" v13.3.2`, check that `check-seams` passes, and open a second pull request. It needs the same reminder.

**Turn Grafana's workflows off again.** A Grafana update can add workflow files, and GitHub turns new workflow files on (v13.4.0 turned on 9 of them; one failed on every closed pull request). Only Orbit workflows run in the fork (ARCHITECTURE.md note 82). Switching workflows off is a repository setting, so the owner runs it: ask the owner to run the command in `.orbit/docs/GITHUB-SETUP.md` step 2 again. Never run it yourself, and never delete or edit a Grafana workflow file. When the owner says it is done, check:

```bash
gh api 'repos/amirtaherkhani/orbit/actions/workflows?per_page=100&page=1' --jq '.workflows[] | select(.state=="active") | .path'   # repeat with page=2, 3, … until a page has no workflows
```

Only Orbit's own workflows, `.github/workflows/orbit-*.yml`, may be listed. Any other path: tell the owner which ones are still on.

Then release `v13.3.2+orbit.1` with `orbit-release`. Nothing else changes.
