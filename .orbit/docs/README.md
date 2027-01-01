# Orbit: design boards and architecture

Design and architecture work for a custom UI layered on **Grafana v13.4.1** (`base` in `.orbit/seams.json`): a shell with a dock, apps (Monitoring, Management, Maintenance, Quality, Energy), pages, sub pages and tabs, and page bookmarks.

**Status:** see `HANDOFF.md`, and start there.

## Layout

| Path | What it is |
| --- | --- |
| `.orbit/design/project/` | The design canvas: `canvas.json` (board positions, row titles, order) and one `*.dc.html` file per board. The board IDs in use: `.claude/rules/orbit-structure.md`. Same files as the live claude.ai artifact (`.orbit/published/`, `.orbit/artifacts.json`). |
| `.orbit/docs/ARCHITECTURE.md` | Overlay architecture, upstream sync, apps model, seams, risks, open decisions (OD1 onwards), revision notes, and a traceability table from boards to modules (section 21). |
| `.orbit/docs/MIGRATIONS.md` | Orbit's data and database migrations: how they run, the rules, the migration lock with many replicas, upgrades and downgrades, built versus planned. |
| `.orbit/docs/FEATURES.md` | How to switch Grafana's Assistant features and the new admin side panel on or off. |
| `.orbit/docs/TASKS.md` | Task IDs, issues and statuses explained. |
| `.orbit/design/tools/` | The build chain for the generated boards (`build_all.sh`) and its helpers; base files in `.orbit/design/pre_lifecycle/`. |
| `.orbit/map/` | The architecture map builder (`build_map.py`). |
| `.orbit/scripts/`, `.claude/`, `.github/workflows/orbit-*` | Guards, agent rules and skills, hooks, CI. See `.claude/rules/orbit-git.md`. |

## The app lifecycle (decided 2026-11-16)

Apps are installed with `grafana-cli`. The UI then takes each app through Initialize, Review, Setup, Validate, Enable and Migrate, with 13 lifecycle statuses. App health runs after Enable (Grafana answers it only for an enabled app). Button positions follow Grafana (section 10.11, boards P01 and P07). See `ARCHITECTURE.md`, section 10.9, and board R10.

## The apps model (decided 2026-11-06)

- **App**: a plugin with its own accent colour. The app home (`defaultNav`) is not a bookmark.
- **Page**: a nav item below the app with a URL. Can be bookmarked.
- **Sub page**: a child of a page. Can be bookmarked.
- **Tab**: `pageNav` inside a page. Not a bookmark.

Details, the Grafana v13.3.0 code it was checked against, and the open decision OD22 (nesting in our own code versus enabling `grafana.pluginPathNesting`) are in `ARCHITECTURE.md`, section 10.

## Viewing the boards

The boards are design-canvas files, not plain web pages: they use `{{ }}` holes, `<sc-if>` / `<sc-for>` and a `class Component extends DCLogic` block, and need the Claude Design runtime to render. To view them, publish the contents of `design/` as the `project/` folder of a Design artifact.

For a static snapshot of one board in a given state (needs Node):

```sh
sh tools/py tools/dcrender.py project/AppsPin.dc.html out.html '{}'   # from .orbit/design/
```

The last argument is a JSON object merged into the component state before `renderVals()` runs.

## UI reference

New layouts and components start from Grafana UI and its design principles; the current designs stay as they are. Preview components in the Grafana UI Storybook:
https://developers.grafana.com/ui/latest/index.html?path=/docs/docs-overview-intro--docs
How to use it: `ARCHITECTURE.md`, section 4.1. Icons: section 10.12. Button positions: section 10.11.

## Names and versions (decided 2026-11-17)

- **Namespace `orbit`:** everything the fork adds uses this one name: `.orbit/`, `public/app/orbit/`, `pkg/orbit/`, the branch `orbit` and work branches `orbit-<type>/<issue>-<topic>`, `grafana.ini` sections `[orbit]` and `[orbit.apps]`, tables `orbit_*`, API `/apis/apps.orbit-lab.dev/…` (off by default, `FEATURES.md`), skills `.claude/skills/orbit-*`. Checked: no Grafana path or setting uses it.
- **Versions:** Grafana's version stays upstream. Formats of Orbit's releases: `.claude/rules/orbit-git.md`, Tags and releases. The Orbit API version is a separate SemVer in `.orbit/VERSION` (0.1.0 until v1).
- **AI files:** Grafana's `CLAUDE.md`, `AGENTS.md`, skills and `.gitignore` are never edited; ours sit in our own folders.
- Details: `ARCHITECTURE.md`, sections 13.4-13.6.

## Tools

- **Prerequisites (once per machine):** Python 3.13 in a virtual environment outside the repository, with `playwright` 1.63, `Pillow` and Chromium, plus Node (already needed by Grafana):
  ```sh
  uv venv --seed ~/.venvs/orbit-design --python 3.13      # or: python3.13 -m venv ~/.venvs/orbit-design
  ~/.venvs/orbit-design/bin/python -m pip install playwright==1.63.0 pillow
  ~/.venvs/orbit-design/bin/python -m playwright install chromium
  ```
  These are the versions the published boards were built with. A newer Python (3.15) may lack ready packages, so keep 3.13 here.
- **No activation needed:** every tool runs through `sh tools/py <script.py>`, which picks `$ORBIT_PYTHON`, then `~/.venvs/orbit-design/bin/python`, then `python3`. `sh tools/py --check` tells you whether the packages are there; `build_all.sh` runs that check first and stops before changing any file.
- Board heights are measured in a headless browser with the machine's fonts. A build on macOS can differ by a few pixels from the published boards, which were built on Linux; do not commit such differences without checking them.
- `tools/build_all.sh` is the only way to rebuild the generated boards. It runs the builders in the order listed in the script, from `lc_tag_short` to `lc_fit`. `lc_components` renders R12 and R13 · Component catalog, R14 (the second part of R10), the "Components on this board" sections on R06–R11 and the R03 naming table from `.orbit/design/components.json`, the one source of every shared component's contract. Each builder starts from a fixed snapshot, so the chain can run any number of times. Running one step alone is refused or gives a partial result.
- `lifecycle_kit.py` holds the 13 statuses, their seven colour groups, icons and lifecycle buttons.
- `tag_kit.py` holds the tags that mark a claim (Verified, Inferred, Custom and so on): kinds, colours and meanings. Builders write the short form `<span class="rtg tv">Decided</span>`; `lc_tag.py` turns each one into a mount of C32 Tag and stops on a label it does not know. It also turns the places where a builder says "off by default", "experimental" or "later" in plain text into tags (its list `SAY`), and `lc_tag_short.py` undoes the mounts at the start of the next build.
- `tile_kit.py` holds the five sizes of the app tile. `lc_tile.py` draws C25 IconTile from them and mounts it on every board that draws a tile, with a check that the icon stays the same; it stops on a tile it does not know. The icon of each app and page is in `tileIcon()` in `tools/s22/mock.js`.
- `button_kit.py` holds the kinds, sizes and states of the action button, with the Grafana `variant` and `fill` of each. `lc_button_board.py` draws C27 Button from them, before `lc_header.py` mounts it. `lc_button.py` mounts it on every board that draws a button and takes the old styles away; it stops on a button it does not know. Every board that shows a button also gets the hover and focus rules, in a `<style data-c27>` of its own.
- `docpage_kit.py` holds the frame of a document board (R01-R14, P01-P07 and S13): its head and its text styles. `lc_docpage.py` draws C30 DocPage from it, mounts the head on each of these boards and writes the styles there between two marks. The ID and the title come from the board's name in `canvas.json`, so a builder only writes a plain `<h1>`, and `lc_tag_short.py` puts that plain title back at the start of the next build. It stops if a board keeps its own copy.
- `lc_sample.py` holds the sample dashboard, its numbers and its look. It draws board M02 and mounts it in place of every drawn copy; it stops if a copy is left, or if S03, P04 or the Prototype does not show it.
- `lc_r12.py` applies the button zones and the `PageTreeRow` component; `tpl_build.py` builds the page templates P03-P07 and the button zone table on P01; `lc_fit.py` fits every board's height and keeps an 80px gap between canvas rows. The live canvas hides everything below 8000px, so `lc_fit.py` stops the build and names any board that is taller: split or shorten it. Check of that limit: `sh .orbit/design/tools/py .orbit/design/tools/lc_fit_test.py`. It measures each board at its own width and in Inter, the live canvas's font, read from Grafana's `public/fonts/`.
- `ARCHITECTURE.md` is edited directly. The retired builders were not moved into the repository: they would undo later decisions.
- The scripts find their folders from their own location (`ROOT` at the top of each), so run them from anywhere inside the repository. Run `build_all.sh` twice: the second run must change nothing.
- **Click test (`tools/canvas_test/run.mjs`, Node, OPS-134):** loads a board headless in jsdom with the Design type's runtime and presses real buttons. `sweep <board>` lists the controls on the first screen that work, the links to other boards, the ones that do nothing, and runtime errors, which include a link to a missing board; it only reports. `flow <board> <file.json>` runs named paths (clicks, text, key presses, and checks of the screen, the focus and what is open; the steps are listed in `run.mjs`) and exits 1 when one breaks; `flows/prototype.json` holds the paths of the S23 Prototype. Boards come from `.orbit/published/design/project/` unless `--dir` says otherwise. The runtime is never in the repository (owner's decision, 2026-12-17): a Claude session reads `artifact-type/dc-runtime.js` from the canvas artifact and saves it outside the repository, by default `~/.cache/orbit/dc-runtime.js` (`--runtime` or `$ORBIT_DC_RUNTIME` for another place). Install jsdom once with `npm ci --prefix .orbit/design/tools/canvas_test`. There is no CI job, because CI has no runtime: the Design session runs `flow Prototype.dc.html` on the owner's computer for every design pull request, posts the result as a pull request comment, and keeps the pull request a draft until it shows `0 ✘` (OPS-147; naming in `orbit-structure.md`, "Test reports"). It checks wiring, not looks: it does not replace the owner's look check in a real browser.

## Not included

- The Design artifact type's own runtime files (`SKILL.md`, `artifact-type/`, `index.html`). They are published by the type, not authored here. The click test reads the runtime from a local cache outside the repository, never from a committed copy.
- Backup folders, `*.before-*.html` snapshots, screenshots and render output (`.orbit/.gitignore`).
- The legacy tablet and mobile variants (`*_t`, `*_m`), `AppsRepo`, `AppsRepoManage` and `ExtDock` were deleted on 2026-11-16 (old concepts).
