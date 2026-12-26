# Tasks and their IDs

How to read a task ID and find its issue. Agents follow the rules in `.claude/rules/orbit-tasks.md`; if the two differ, the rules win.

Tasks are [GitHub Issues](https://github.com/amirtaherkhani/orbit/issues) on the [Orbit board](https://github.com/users/amirtaherkhani/projects/5). The issues are public, the board is private.

## The ID

`BUG-59` has two parts:

- **`BUG`** is the group: what kind of task it is. The issue has a label with the same name.
- **`59`** is the GitHub issue number, so `BUG-59` is [issue #59](https://github.com/amirtaherkhani/orbit/issues/59).

A task that waits on an open decision (`OD5`, for example) also has the label `OD`. It starts only after the owner settles that decision with Claude, in questions or a call (`.claude/rules/orbit-tasks.md`).

| Prefix | Group | Example |
| --- | --- | --- |
| `BUG` | Something broken | `BUG-59` Orbit name check skips Grafana's file names |
| `APP` | Orbit apps | - |
| `DES` | Design: canvas, boards, components | `DES-62` Show Grafana v13.4.0 changes on the boards |
| `AI` | Claude rules, skills, Duet, AI features | `AI-04` Sync claude.ai when the merged designs change |
| `UPD` | New Grafana versions | `UPD-60` Write the Grafana update checker and rules |
| `OPS` | CI/CD, releases, scripts, settings | `OPS-66` Sync a task's issue status |
| `DOC` | Documentation, architecture map | `DOC-61` Bring the architecture docs up to Grafana v13.4.0 |
| `FEA` | Something new for users | `FEA-64` Build the first shell test |
| `IMP` | Making something that exists better | - |

Which prefix to choose:

1. Something is broken: `BUG`.
2. It fits `APP`, `DES`, `AI`, `UPD`, `OPS` or `DOC`: that one.
3. Otherwise `FEA` if it is new, `IMP` if it already exists.

Numbers have gaps, because GitHub counts issues and pull requests together. A number is never used twice.

## Tasks 01 to 32 are different

They are older than the issues, so their ID is not their issue number.

| Tasks | Issue |
| --- | --- |
| `BUG-01`, `BUG-02`, `UPD-03`, `AI-04` (first called `TK1` to `TK4`) | None: done before the issues |
| `DES-05`, `DES-06`, `DES-07`, `BUG-08` | None: done before the issues |
| `BUG-09` to `BUG-14` | #30 to #35 |
| `DES-15` to `DES-32` | #36 to #53 |

For 09 to 32, the issue number is the task number plus 21: `DES-15` is #36.

## IDs that are not tasks

| Looks like | What it is |
| --- | --- |
| `DES-15`, with a hyphen | A task |
| `#36` | A GitHub issue or pull request |
| `C24`, `R07`, `S23`, `P01` | A design board |
| `SM01`, `RK01`, `OD1`, `T1`, `L1` | A seam, risk, decision, trigger or layer |

Task `DES-15` makes board `C24`. Board R03 explains the IDs that are not tasks.

## Status

| Status | Meaning |
| --- | --- |
| `Proposed` | Suggested; waiting for the owner's yes |
| `Approved` | The owner said yes; nobody has started |
| `In progress` | A session is working on it, or its pull request is still a draft. The session adds the label `in progress` to the issue; any session can see it, and board sync shows the issue here |
| `Waiting for PR` | The pull request is ready, not a draft; the owner merges it |
| `Done` | Merged |

To check the board against GitHub: `node .orbit/scripts/board.mjs check`. To fix it: `node .orbit/scripts/board.mjs sync`.

## The command

Type it in a Claude session in this repository. Only you can run it, so `approve` and `start` count as your yes.

| Command | What it does |
| --- | --- |
| `/orbit-tasks` | All open tasks, by group |
| `/orbit-tasks bug` | One group |
| `/orbit-tasks approved` | One status: `proposed`, `approved`, `progress`, `pr` or `done` |
| `/orbit-tasks 46` or `/orbit-tasks DES-25` | One task in full |
| `/orbit-tasks approve 46` | Approves it, without starting it |
| `/orbit-tasks start 46` | Approves it and does it |
| `/orbit-tasks new <text>` | Proposes a task |
| `/orbit-tasks sync` | Fixes wrong statuses on the board |
