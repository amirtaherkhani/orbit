# Orbit: main sessions and sub-sessions

For every Claude Code session in this repository (owner, 2026-12-19, AI-162).

## Session management

- Any Claude Code session whose name starts with a capital letter (for example `Design`) is a persistent "main" session. Use the `persistent-main-sessions` skill for how to handle it: keep it pinned to `orbit`, and route real task work into disposable sub-sessions, each in its own worktree from the newest `origin/orbit`.
- **Where Orbit differs from the skill:** a sub-session's work reaches `orbit` only through a pull request the owner merges, or the auto-merge exception (`orbit-git.md`). Never merge it locally. After the merge, update `orbit` ("After a merge", `orbit-git.md`), then remove the sub-session and its worktree, only when it has no uncommitted or unpushed work.
- Small things stay in the main session: a question, a read, a single command.
- The skill is the owner's own and is not in this repository. Where it is missing, for example in a cloud session, follow the lines above.
