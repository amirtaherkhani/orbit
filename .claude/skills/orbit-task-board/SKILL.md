---
name: orbit-task-board
description: Use when an Orbit task changes status - it is proposed, approved, started, its pull request is opened, or it is merged or closed - and when the owner asks to update, sync or check the project (kanban) board.
---

# Orbit task board

Rules: `.claude/rules/orbit-tasks.md`. IDs: `.orbit/docs/TASKS.md`. Board: https://github.com/users/amirtaherkhani/projects/5. This is the procedure.

## Move one task

Use the issue number, not the number in the ID: `BUG-09` is issue 30.

```bash
node .orbit/scripts/board.mjs move 30 "In progress"
```

| When | Move it to |
| --- | --- |
| The issue is created | `Proposed` |
| The owner said yes to this task in chat | `Approved` |
| You start: right after making the work branch, before the first edit | `In progress` |
| Its pull request is open, in the same step | `Waiting for PR` |
| The owner merged it and the issue is closed | `Done` |
| Its pull request was closed without a merge | Ask the owner |
| Work stops and nobody is on it | `Approved`, and tell the owner why |

Never move a task to `Approved` without the owner's yes, and never start one that is still `Proposed`.

## Sync the board

```bash
node .orbit/scripts/board.mjs check   # list what is wrong, change nothing
node .orbit/scripts/board.mjs sync    # fix it
```

The `orbit-board-sync` workflow also runs `sync` on GitHub for every issue and pull request change, so the board is usually right already; if its run failed or the secret `ORBIT_BOARD_TOKEN` is missing, its notice says so. Run `sync` after the owner says a pull request is merged, and when they ask for the state of the board. Issues by the owner count, and the `UPD` issues that the `orbit-upstream-watch` workflow opens for new Grafana releases. It only sets what GitHub proves: `Done` for a completed issue, `Waiting for PR` for one that an open pull request closes, and `Proposed` for an issue missing from the board. It never approves or starts a task, and never opens or closes an issue. Report each `?` line to the owner.

## New task

1. Search first: `gh issue list --repo amirtaherkhani/orbit --state all --search "<words>"`.
2. Create it with one label and the four parts: `gh issue create --repo amirtaherkhani/orbit --title "<title>" --label <PREFIX> --body-file <file>`.
3. Put the ID in the title: `gh issue edit <n> --repo amirtaherkhani/orbit --title "<PREFIX>-<n>: <title>"`.
4. `node .orbit/scripts/board.mjs move <n> "Proposed"`.

If the board cannot be reached, say so and name the status the task should have.
