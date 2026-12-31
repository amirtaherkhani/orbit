---
name: orbit-artifacts-sync
description: Use when changing the Orbit design boards or the architecture map, when publishing them to claude.ai, or when copying changes made on claude.ai back into the repo (.orbit/design, .orbit/map, .orbit/published, .orbit/artifacts.json).
---

# Design canvas and architecture map

The repo is the source. claude.ai shows and shares the result.

| Artifact | Source in the repo | Built by | Live copy |
| --- | --- | --- | --- |
| Design canvas "Orbit UI Design" | `.orbit/design/project/` (80 boards + `canvas.json`) | `sh .orbit/design/tools/build_all.sh` | `.orbit/published/design/project/` |
| "Orbit Architecture Map" | `.orbit/map/build_map.py` | `sh .orbit/design/tools/py .orbit/map/build_map.py` | `.orbit/published/map/index.html` |

Both sit in the `Orbit` folder on the claude.ai Artifacts page. Slugs, URLs, last published versions and file hashes: `.orbit/artifacts.json`.

## Before you start

```bash
sh .orbit/design/tools/py --check
```

The design tools are Python and always run through this launcher; never activate a virtual environment or call `python3` yourself. If the check fails, stop and show the owner the install commands it prints (Python 3.13 in `~/.venvs/orbit-design`, `playwright` 1.63, `Pillow`, Chromium). Board heights depend on the fonts of the machine: if a build on another machine changes files in `.orbit/design/project/`, do not commit them; report them to the owner.

## Where to run it

The `Design` session or a sub-session of it, signed in to the owner's claude.ai account, with a tool that reads and publishes artifacts: `Artifact` in a Terminal session, `claude-artifacts` in the desktop app. The owner does not switch to a claude.ai chat for this.

- Map: one file, `index.html`. Before republishing, read the whole live page once.
- Canvas: made from the Design type. Only the `project/` files are ours; the type's files (`SKILL.md`, `index.html`, `artifact-type/*`) cannot be changed. Read the type's `SKILL.md` once before the first change in a session. Publish only the changed `project/` files.
- Both refuse a publish over a newer live version: then read again, and stop and tell the owner if the live files differ from `.orbit/published/` (someone changed them on claude.ai).

## Version check (every sync and publish, AI-137)

The session-start check compares file content only, never version numbers, and only a session with the claude.ai tools can read the live version. So at the start of every sync or publish:

1. Read the live version of both artifacts (`get_artifact`) and compare it with `version` in `.orbit/artifacts.json`.
2. Same version: go on.
3. Different version, and the live files match `.orbit/published/` (canvas: `list_files` sha256; map: `read_artifact`, which adds only the `<!doctype>` head line and the closing `</body></html>`): update only `version` and `published` (the date of that version) in `artifacts.json`, in the same pull request as the task, or on its own `orbit-design/<issue>-…` branch if the task makes none.
4. Different version and different files: follow "Bring back changes made on claude.ai" first.

Anything that makes a new live version records it in `artifacts.json` in the same pull request: a publish, a review publish the owner approved, a rename or a title change. Example: #123 renamed the map and updated `.orbit/published/map/index.html`, but kept the old version, so `artifacts.json` was wrong for six days until #135.

## Docs check (every design change, AI-180)

The owner, 2026-12-26: when anything changes in a design artifact, check the docs against it and update them if needed. This covers all three ways a change arrives: a board or map change, an automatic sync, and changes brought back from claude.ai.

1. List what changed: board IDs, component names, and the old texts, sizes and behaviour.
2. Search the docs, rules and skills for each of them, and read every hit:

   ```bash
   git grep -nE 'S08|C23|PageHeader' -- .orbit/docs .orbit/AGENTS.md '.claude/rules/orbit-*.md' '.claude/skills/orbit-*'
   ```

   If a board was added or removed, search for the board count and the ID ranges too.
3. Correct what is no longer true, in the same pull request. Leave old revision notes as they are: they are history. If the change contradicts a recorded decision (`OD`), ask the owner; never rewrite the decision to match a board.
4. State the result in the pull request body, also when nothing needed an update: `Docs check: updated <files>` or `Docs check: nothing to update, searched <words>`. A sync pull request may link the result in the pull request that merged the change.

## Change a board or the map (owner's decision, 2026-11-19: review on the live canvas before implementation)

1. Work branch `orbit-design/<issue>-<topic>`.
2. Edit the builder in `.orbit/design/tools/` (boards start from `.orbit/design/pre_lifecycle/`), never only the output: the next build would overwrite a hand edit.
3. Build twice; the second build must change nothing. Render and look: `sh tools/py tools/shot.py <Board>.dc.html` from `.orbit/design/`; the map: `sh .orbit/design/tools/py .orbit/map/shot_map.py`.
4. Check the live version against `.orbit/artifacts.json` (`list_files`, sha256). Different means changes on claude.ai: bring them back first (below).
5. Click test the changed boards first (`.orbit/docs/README.md`, Tools): `node .orbit/design/tools/canvas_test/run.mjs sweep <Board>.dc.html --dir .orbit/design/project`, and always `flow Prototype.dc.html .orbit/design/tools/canvas_test/flows/prototype.json --dir .orbit/design/project`, which must pass: a component change can break a Prototype path (OPS-147). If `~/.cache/orbit/dc-runtime.js` is missing, read `artifact-type/dc-runtime.js` from the canvas (`read_file`) and save it there, never in the repository. Put the sweep's lists in the review message.
   **Review publish**: publish only the changed files to the live artifact, from this branch. Give the owner the link and the list of changed boards, then wait. Nothing is recorded in `.orbit/published/` yet.
6. Owner says no: fix and publish again, or put the previous files back by publishing them from `.orbit/published/`.
7. Owner says yes: do the docs check (above), add a revision note in `.orbit/docs/ARCHITECTURE.md`, copy the published files into `.orbit/published/`, update `.orbit/artifacts.json` (version, date, sha256), commit `orbit(design): <what>`, checks, then push and PR (automatic when the checks pass). The merge is the backup. Before this push, check that the pull request is still open; until it is pushed, tell the owner "Do not merge yet: the approval is not recorded" (`orbit-git.md`, Push and pull requests).
8. Product code for the change starts only after that merge.

## Automatic sync (owner's decision, 2026-12-10)

At session start, `session-start.mjs` compares the files merged into `orbit` with `.orbit/published/` and says when claude.ai is behind. For those files only, publish without asking: the merge was the approval. Files on an unmerged branch still need the review above.

Only the `Design` session syncs, so that two sessions never publish at once. Any other session, and a Design session without a tool that publishes artifacts, tells the owner in one line that the sync is due and goes on with its task.

1. An open pull request from an `orbit-design/sync-*` branch that covers the files means another session did this: stop.
2. Start `orbit-design/sync-<date>` from `origin/orbit`. It is the one branch name without an issue number, because a sync has no task.
3. Read the live files. If a file to publish differs from both `.orbit/published/` and `origin/orbit`, or any other live file differs from `.orbit/published/`, the owner changed it on claude.ai: publish nothing and ask the owner.
4. Read the files in full, then publish the ones that differ from live, with the version just read as the base version. Files that already match need no publish.
5. Copy the published files into `.orbit/published/`, update `.orbit/artifacts.json` (version, date, sha256), do the docs check (above), commit, run the checks, push and open the pull request as a draft. Tell the owner in one line.
6. Click test it, as every design pull request (below), with `--dir .orbit/published/design/project`.

## Click test on every design pull request (OPS-147)

The Design runtime never leaves the owner's computer (owner, 2026-12-17), so CI cannot run the click test: the Design session there does, for every design pull request, the review kind above and the sync kind alike.

1. Run `flow Prototype.dc.html .orbit/design/tools/canvas_test/flows/prototype.json --dir <folder>` on the folder the pull request changes (`.orbit/design/project` or `.orbit/published/design/project`); for a board change, also `sweep` each changed board.
2. Save the report and post one pull request comment, named as `orbit-structure.md` ("Test reports") says, with the result line, the commit SHA and the runtime's sha256 (`shasum -a 256 ~/.cache/orbit/dc-runtime.js`); for a board change, the sweep lists too.
3. The pull request stays a draft until the comment for its latest commit shows `0 ✘`. A new push needs a new run and comment.
4. After `origin/orbit` is merged into the branch (`orbit-git.md`, Push and pull requests), the test runs again only when that update brought in a design or code change, backend or frontend (owner, 2026-12-26). Compare with the commit that was tested:

   ```bash
   git diff --name-only <tested commit> HEAD -- .orbit/design .orbit/map .orbit/published apps packages pkg public
   ```

   Files listed: run it again. Nothing listed: the last result still counts, so post one line that says so and names the new commit.

## Bring back changes made on claude.ai

The owner may move boards or leave comments on claude.ai. When asked, or when step 4 finds a difference: read the live file list (`list_files`), compare hashes with `artifacts.json`, copy changed files into `.orbit/published/` and, for `canvas.json` positions, into `.orbit/design/project/`, do the docs check (above), then commit on `orbit-design/sync-<date>`. Comments stay on claude.ai; list open ones in the PR body. A new live version number with identical files only needs the number updated in `artifacts.json`.

## Never

- Record a review publish in `.orbit/published/` or `artifacts.json` before the owner said yes.
- Publish to the type's files, or publish a file you did not read or build in this session.
- Edit `.orbit/published/` by hand: it is a copy of what is live.
- Make a new live version, a rename included, without recording it in `artifacts.json`.
