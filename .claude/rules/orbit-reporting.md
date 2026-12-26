# Orbit: how to explain work to the owner

For every Claude agent in this repository. Applies to every task, plan and code change you propose or report. The owner's instruction, 2026-12-10.

## Every task

Short and clear, in simple words. Answer two questions first:
1. What is the task?
2. What do you want to change?

If anything is ambiguous, ask the owner before starting changes.

Whenever a task starts, stops or ends, say its exact state: finished, in progress, blocked (by what), waiting for the owner's answer, waiting for the merge, or failed (why). Always give a pull request as its full link.

Always read Grafana's code and Orbit's latest code read-only whenever a discussion or task needs it, without asking the owner. Any change still needs the owner's yes. The owner's instruction, 2026-12-16 (AI-114).

## Design changes (the design canvas, `.orbit/design/`)

Say what changes in the design or component, or what is wrong with it. Also give a screenshot or the path on the canvas: page, board ID and name, link. Example: page 3 Components, board C23 · PageHeader + PageTabs.

## Code changes

Describe the issue simply. If it is complicated, split the change into small steps.
