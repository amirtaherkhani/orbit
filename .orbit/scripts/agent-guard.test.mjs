#!/usr/bin/env node
// Tests for agent-guard.mjs. Run: node .orbit/scripts/agent-guard.test.mjs  (CI runs it in orbit-ci.yml)
// Builds a throw-away git repository with a seams.json and checks the decision for each case.
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, realpathSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const guard = join(dirname(fileURLToPath(import.meta.url)), 'agent-guard.mjs');
// macOS's temp folder is a symlink, and git reports real paths.
const repo = realpathSync(mkdtempSync(join(tmpdir(), 'orbit-guard-')));
const g = (...a) => execFileSync('git', a, { cwd: repo, stdio: 'ignore' });
g('init', '-q', '-b', 'orbit');
g('config', 'user.email', 't@example.com');
g('config', 'user.name', 't');
mkdirSync(join(repo, '.orbit'));
writeFileSync(join(repo, '.orbit', 'seams.json'), JSON.stringify({ base: 'v13.3.1', edits: [{ id: 'SM01', file: 'public/app/routes/RoutesWrapper.tsx', maxChangedLines: 2 }], generated: ['pkg/server/wire_gen.go'] }));
g('add', '.');
g('commit', '-q', '-m', 'init');
// A worktree inside the checkout, as Claude Code makes them: files there are judged against the worktree.
const wt = join(repo, '.claude', 'worktrees', 'w1');
g('worktree', 'add', '-q', '--detach', wt);

// A stand-in for gh: the branch name decides which pull requests GitHub reports. Other branches have none.
const bin = realpathSync(mkdtempSync(join(tmpdir(), 'orbit-guard-bin-')));
writeFileSync(join(bin, 'gh'), `#!/bin/sh
open='{"number":8,"state":"open","merged_at":null}'
merged='{"number":7,"state":"closed","merged_at":"2026-12-18T18:03:35Z"}'
case "$2" in
  *pr-open*) echo "[$open]" ;;
  *pr-merged*) echo "[$merged]" ;;
  *pr-closed*) echo '[{"number":6,"state":"closed","merged_at":null}]' ;;
  *pr-reopened*) echo "[$open,$merged]" ;;
  *pr-unreadable*) exit 1 ;;
  *) echo '[]' ;;
esac
`, { mode: 0o755 });

function run(tool, input, branch) {
  if (branch) {
    g('switch', '-q', '-C', branch);
  }
  const r = spawnSync('node', [guard], { input: JSON.stringify({ tool_name: tool, tool_input: input, cwd: repo }), env: { ...process.env, PATH: `${bin}:${process.env.PATH}`, CLAUDE_PROJECT_DIR: repo }, encoding: 'utf8' });
  return r.stdout ? JSON.parse(r.stdout).hookSpecificOutput.permissionDecision : 'allow';
}
const cases = [
  // [expected, tool, input, branch]
  ['deny', 'Bash', { command: 'git push --force origin orbit-feat/x' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin +orbit-feat/x' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push --force-with-lease' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push upstream orbit-feat/x' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin orbit' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin orbit/13.3.1' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin hotfix/13.3.1' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin HEAD:main' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push' }, 'orbit'],
  ['allow', 'Bash', { command: 'git push -u origin orbit-feat/x' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'git push' }, 'orbit-design/menu-flow'],
  // AI-156: no push once the branch's pull request is merged or closed.
  ['allow', 'Bash', { command: 'git push origin orbit-feat/1-pr-open' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin orbit-feat/1-pr-merged' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-merged'],
  ['deny', 'Bash', { command: 'git push -u origin HEAD' }, 'orbit-feat/1-pr-closed'],
  ['allow', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-reopened'],
  ['ask', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-unreadable'],
  // OPS-105: work branches carry the orbit- prefix; commits and pushes on other branches are blocked with a rename hint.
  ['deny', 'Bash', { command: 'git push origin claude/some-session' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push -u origin feat/x' }, 'feat/x'],
  ['deny', 'Bash', { command: 'git push' }, 'worktree-quiet-river'],
  ['deny', 'Bash', { command: 'git push -u origin HEAD' }, 'claude/quiet-river'],
  ['allow', 'Bash', { command: 'git push -u origin HEAD' }, 'orbit-ci/91-govulncheck'],
  ['allow', 'Bash', { command: 'git push -u origin orbit-update/v13.4.1' }, 'orbit-update/v13.4.1'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'docs/x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'worktree-quiet-river'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'orbit-misc/x'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(ci): add govulncheck"' }, 'orbit-ci/91-govulncheck'],
  ['allow', 'Bash', { command: 'git branch -m orbit-ci/91-govulncheck' }, 'worktree-quiet-river'],
  ['ask', 'Bash', { command: 'git push myfork orbit-feat/x' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'git push origin v13.3.1+orbit.1' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'git push origin v13.3.1+orbit.2.rc.1' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin v13.3.1-orbit.1' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin --tags' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git push origin orbit/feat-x' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(shell): add dock bookmarks"' }, 'my-branch'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(update): merge Grafana v13.3.2"' }, 'orbit-update/v13.3.2'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(shell): add dock"' }, 'orbit'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(fix): x y z"' }, 'hotfix/13.3.1'],
  ['deny', 'Bash', { command: 'git commit -m "add dock"' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(seam): swap import"' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(seam): SM01 swap AppChrome import"' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'git add -A && git commit -m "orbit(shell): add dock bookmarks"' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git commit --no-verify -m "orbit(docs): x y z"' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git merge v13.3.2' }, 'orbit'],
  ['allow', 'Bash', { command: 'git merge v13.3.2' }, 'orbit-update/v13.3.2'],
  ['deny', 'Bash', { command: 'gh pr merge 12 --squash' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'gh pr create --base orbit --title "orbit(docs): x y z" --body-file b.md' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'gh pr create --base main --title "orbit(docs): x y z"' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'gh pr create --base orbit --title "fix stuff"' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'gh pr view 12' }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'git tag -d v13.3.1+orbit.1' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'git reset --hard HEAD~1' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'git read-tree --reset -u v13.3.2' }, 'orbit-update/v13.3.2'],
  ['deny', 'Bash', { command: "sed -i 's/a/b/' public/app/core/x.ts" }, 'orbit-feat/x'],
  ['deny', 'Bash', { command: 'echo hi > conf/defaults.ini' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'echo hi > public/app/orbit/x.ts' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'yarn typecheck 2>&1 | tail -5' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'pip install playwright' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: '~/.venvs/orbit-design/bin/python -m pip install pillow' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'uv pip install playwright==1.63.0' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'python -m playwright install chromium' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'brew install python@3.13' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'yarn add left-pad' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'yarn install --immutable' }, 'orbit-feat/x'],
  ['allow', 'Bash', { command: 'sh .orbit/design/tools/py --check' }, 'orbit-feat/x'],
  ['deny', 'Edit', { file_path: join(repo, 'AGENTS.md') }, null],
  ['deny', 'Edit', { file_path: join(repo, '.claude/skills/add-e2e-selectors/SKILL.md') }, null],
  ['deny', 'Write', { file_path: join(repo, 'public/app/core/components/AppChrome/AppChrome.tsx') }, null],
  ['deny', 'Edit', { file_path: join(repo, 'pkg/server/wire_gen.go') }, null],
  ['ask', 'Edit', { file_path: join(repo, 'public/app/routes/RoutesWrapper.tsx') }, null],
  ['ask', 'Edit', { file_path: join(repo, '.claude/settings.json') }, null],
  ['ask', 'Edit', { file_path: join(repo, '.claude/launch.json') }, null],
  ['ask', 'Edit', { file_path: join(repo, '.orbit/seams.json') }, null],
  ['allow', 'Write', { file_path: join(repo, 'public/app/orbit/shell/AppShell.tsx') }, null],
  ['allow', 'Write', { file_path: join(repo, 'pkg/orbit/service.go') }, null],
  ['allow', 'Write', { file_path: join(repo, '.claude/skills/orbit-new/SKILL.md') }, null],
  ['allow', 'Write', { file_path: '/tmp/scratch.txt' }, null],
  ['allow', 'Bash', { command: 'cd .orbit/design && echo x > project/A.dc.html' }, 'orbit-design/x'],
  ['deny', 'Bash', { command: 'cd public/app && echo x > core/a.tsx' }, 'orbit-design/x'],
  ['deny', 'Bash', { command: 'cd .orbit && cd .. && echo x > project/a.txt' }, 'orbit-design/x'],
  ['allow', 'Bash', { command: 'node .orbit/scripts/clean-worktrees.mjs' }, 'orbit-feat/x'],
  ['ask', 'Bash', { command: 'node .orbit/scripts/clean-worktrees.mjs --apply' }, 'orbit-feat/x'],
  ['allow', 'Write', { file_path: join(wt, '.orbit/design/tools/s22/logic.js') }, null],
  ['deny', 'Write', { file_path: join(wt, 'public/app/core/components/AppChrome/AppChrome.tsx') }, null],
  ['ask', 'Edit', { file_path: join(wt, '.orbit/seams.json') }, null],
  ['deny', 'Edit', { file_path: join(wt, 'AGENTS.md') }, null],
];
let fail = 0;
for (const [exp, tool, input, branch] of cases) {
  const got = run(tool, input, branch);
  const ok = got === exp;
  fail += ok ? 0 : 1;
  console.log(`${ok ? '✔' : '✘'} ${exp.padEnd(5)} ${tool} ${input.command || input.file_path.replace(repo, '<repo>')}${branch ? `  [on ${branch}]` : ''}${ok ? '' : `  -> got ${got}`}`);
}
console.log(`\nResult: ${cases.length - fail} ✔ · ${fail} ✘`);
process.exit(fail ? 1 : 0);
