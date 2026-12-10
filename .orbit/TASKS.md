# Orbit tasks

Only tasks the owner approved. Rules: `.claude/rules/orbit-tasks.md`.

| ID | Task | What changes | Priority | Status | Next step |
| --- | --- | --- | --- | --- | --- |
| TK1 | Stop the failed-run emails | The release tag pattern in `.github/workflows/orbit-release.yml` | - | Done | - |
| TK2 | Fix the weekly Grafana release check | `.github/workflows/orbit-upstream-watch.yml` reports in its run instead of opening an issue | - | Done | - |
| TK3 | Bring in Grafana v13.4.0 | The Grafana base of `orbit`, from v13.3.1 | - | Done | - |
| TK4 | Sync claude.ai when the merged designs change | `session-start.mjs` finds unpublished files; the `orbit-artifacts-sync` skill publishes them | - | Waiting for PR | The owner merges the pull request |
