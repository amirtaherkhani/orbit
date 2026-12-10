# Orbit tasks

Only tasks the owner approved. Rules and ID format: `.claude/rules/orbit-tasks.md`.

Next free number: **33**. 05–32 are taken by the component review list the owner saw in chat on 2026-12-10: 05–08 are done, 09–32 are not approved yet. 01–04 were `TK1`–`TK4`.

| ID | Task | What changes | Priority | Status | Next step |
| --- | --- | --- | --- | --- | --- |
| BUG-01 | Stop the failed-run emails | The release tag pattern in `.github/workflows/orbit-release.yml` | - | Done | - |
| BUG-02 | Fix the weekly Grafana release check | `.github/workflows/orbit-upstream-watch.yml` reports in its run instead of opening an issue | - | Done | - |
| UPD-03 | Bring in Grafana v13.4.0 | The Grafana base of `orbit`, from v13.3.1 | - | Done | - |
| AI-04 | Sync claude.ai when the merged designs change | `session-start.mjs` finds unpublished files; the `orbit-artifacts-sync` skill publishes them | - | Done | - |
