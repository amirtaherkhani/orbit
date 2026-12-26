# Orbit: main sessions and sub-sessions

For every Claude Code session in this repository (owner, 2026-12-19, AI-162; areas 2026-12-26, AI-182).

## Main sessions

| Session | Area |
| --- | --- |
| `Design` | Design canvas, boards, architecture map, their sync with claude.ai and the click test |
| `Frontend` | `public/app/orbit/` |
| `Backend` | `pkg/orbit/` |
| `Ops` | CI, releases, scripts, hooks, GitHub setup |
| `Docs` | `.orbit/docs/` |
| `Upstream` | Grafana updates |

- A task goes to the main session of its area.
- Never let two sessions work on the same file at once. If another session's open task or pull request changes a file you need, wait for its merge or tell the owner.

## Session management

- Any Claude Code session whose name starts with a capital letter (for example `Design`) is a persistent "main" session. Use the `persistent-main-sessions` skill for how to handle it: it makes no commits of its own, and it sends real task work to disposable sub-sessions, each in its own worktree from the newest `origin/orbit`.
- Git allows a branch in only one folder, and `orbit` is checked out in the main checkout. So a main session in a worktree stays on the branch Claude made for it, and `session-start.mjs` moves it forward to the newest `orbit`.
- **Where Orbit differs from the skill:** a sub-session's work reaches `orbit` only through a pull request the owner merges, or the auto-merge exception (`orbit-git.md`). Never merge it locally. After the merge, update `orbit` ("After a merge", `orbit-git.md`), then tell the owner that the sub-session and its worktree can go, and remove them after their yes (`orbit-git.md`, Worktrees).
- Small things stay in the main session: a question, a read, a single command.
- The skill is the owner's own and is not in this repository. Where it is missing, for example in a cloud session, follow the lines above.
