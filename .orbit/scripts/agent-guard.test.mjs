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
answer="${join(bin, 'answers')}/$(printf %s "$2" | tr '/?&=' '____')"
if [ -f "$answer" ]; then cat "$answer"; exit; fi
case "$2" in
  *pr-open*) echo "[$open]" ;;
  *pr-merged*) echo "[$merged]" ;;
  *pr-closed*) echo '[{"number":6,"state":"closed","merged_at":null}]' ;;
  *pr-reopened*) echo "[$open,$merged]" ;;
  *pr-unreadable* | */pulls/99) exit 1 ;;
  *) echo '[]' ;;
esac
`, { mode: 0o755 });

// What GitHub answers about pull requests 20 and up: each is a good auto-merge, except for the changes named.
mkdirSync(join(bin, 'answers'));
const answer = (path, body) => writeFileSync(join(bin, 'answers', `repos/amirtaherkhani/orbit/${path}`.replace(/[/?&=]/g, '_')), JSON.stringify(body));
const shaOf = (number) => `${number}`.padStart(40, 'a');
function pull(number, { pr = {}, sha = shaOf(number), type = 'design', name = 'x', from = 'amirtaherkhani/orbit', labels = ['DES'], files = ['.orbit/design/project/X.dc.html'], checks = [] } = {}) {
  const branch = `orbit-${type}/${number}-${name}`;
  answer(`pulls/${number}`, { state: 'open', draft: false, base: { ref: 'orbit' }, head: { ref: branch, sha, repo: { full_name: from } }, changed_files: files.length, additions: 10, deletions: 5, mergeable_state: 'clean', ...pr });
  answer(`issues/${number}`, { state: 'open', labels: labels.map((name) => ({ name })) });
  answer(`pulls/${number}/files?per_page=100&page=1`, files.map((filename) => ({ filename })));
  const runs = [{ name: 'guards', status: 'completed', conclusion: 'success' }, ...checks];
  answer(`commits/${sha}/check-runs?per_page=100`, { total_count: runs.length, check_runs: runs });
}
const merge = (number) => ({ command: `gh pr merge ${number} --squash --match-head-commit ${shaOf(number)} --repo amirtaherkhani/orbit` });

function run(tool, input, branch) {
  if (branch) {
    g('switch', '-q', '-C', branch);
  }
  const r = spawnSync('node', [guard], { input: JSON.stringify({ tool_name: tool, tool_input: input, cwd: repo }), env: { ...process.env, PATH: `${bin}:${process.env.PATH}`, CLAUDE_PROJECT_DIR: repo }, encoding: 'utf8' });
  const out = r.stdout ? JSON.parse(r.stdout).hookSpecificOutput : { permissionDecision: 'allow', permissionDecisionReason: '' };
  return { got: out.permissionDecision, why: out.permissionDecisionReason };
}
const docs = { type: 'docs', labels: ['DOC'], files: ['.orbit/docs/README.md'] };
// [why it is refused, or null when it may be merged; what is special about it; the pull request]. AI-182: the auto-merge exception.
const merges = [
  [null, 'DES, green', {}],
  [null, 'DES, one check skipped', { labels: ['DES', 'in progress'], checks: [{ name: 'backend', status: 'completed', conclusion: 'skipped' }] }],
  [null, 'DOC, 15 lines', docs],
  [null, 'OPS, an Orbit workflow', { type: 'ci', labels: ['OPS'], files: ['.github/workflows/orbit-ci.yml'] }],
  ['30 lines', 'DOC, 30 lines', { ...docs, pr: { additions: 20, deletions: 10 } }],
  ['orbit-git.md', 'DOC, a rule file', { ...docs, files: ['.claude/rules/orbit-git.md'] }],
  ['AGENTS.md', 'DOC, an agent file', { ...docs, files: ['.orbit/AGENTS.md'] }],
  ['orbit.go', 'DOC, product code', { ...docs, files: ['.orbit/docs/README.md', 'pkg/orbit/orbit.go'] }],
  ['entry.ts', 'DES, product code', { files: ['.orbit/design/project/X.dc.html', 'public/app/orbit/entry.ts'] }],
  ['orbit-structure.md', 'DES, a rule file', { files: ['.claude/rules/orbit-structure.md'] }],
  ['open decision', 'DES, open decision', { labels: ['DES', 'OD'] }],
  ['not an open DES', 'a BUG task', { labels: ['BUG'] }],
  ['a draft', 'a draft', { pr: { draft: true } }],
  ['not open', 'already closed', { pr: { state: 'closed' } }],
  ['into orbit', 'into a hotfix branch', { pr: { base: { ref: 'hotfix/13.3.1' } } }],
  ['into orbit', 'from another repository', { from: 'someone/orbit' }],
  ['newest commit', 'a newer commit', { sha: 'b'.repeat(40) }],
  ['names no task', 'a Grafana update', { type: 'update', name: 'v13.4.1' }],
  ['(behind)', 'behind orbit', { pr: { mergeable_state: 'behind' } }],
  ['green (backend)', 'a red check', { checks: [{ name: 'backend', status: 'completed', conclusion: 'failure' }] }],
  ['green (backend)', 'a running check', { checks: [{ name: 'backend', status: 'in_progress', conclusion: null }] }],
  ['read in full', 'files missing from the list', { pr: { changed_files: 2 } }],
];
merges.forEach(([, , options], i) => pull(20 + i, options));

const cases = [
  // [expected, tool, input, branch, note, text the reason must contain]
  ['deny', 'Bash', { command: 'git push --force origin orbit-feat/1-x' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin +orbit-feat/1-x' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push --force-with-lease' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push upstream orbit-feat/1-x' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin orbit' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin orbit/13.3.1' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin hotfix/13.3.1' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin HEAD:main' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push' }, 'orbit'],
  ['allow', 'Bash', { command: 'git push -u origin orbit-feat/1-x' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'git push' }, 'orbit-design/12-menu-flow'],
  // AI-156: no push once the branch's pull request is merged or closed.
  ['allow', 'Bash', { command: 'git push origin orbit-feat/1-pr-open' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin orbit-feat/1-pr-merged' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-merged'],
  ['deny', 'Bash', { command: 'git push -u origin HEAD' }, 'orbit-feat/1-pr-closed'],
  ['allow', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-reopened'],
  ['ask', 'Bash', { command: 'git push' }, 'orbit-feat/1-pr-unreadable'],
  // OPS-105: work branches carry the orbit- prefix; commits and pushes on other branches are blocked with a rename hint.
  ['deny', 'Bash', { command: 'git push origin claude/some-session' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push -u origin feat/x' }, 'feat/x'],
  ['deny', 'Bash', { command: 'git push' }, 'worktree-quiet-river'],
  ['deny', 'Bash', { command: 'git push -u origin HEAD' }, 'claude/quiet-river'],
  ['allow', 'Bash', { command: 'git push -u origin HEAD' }, 'orbit-ci/91-govulncheck'],
  ['allow', 'Bash', { command: 'git push -u origin orbit-update/111-v13.4.1' }, 'orbit-update/111-v13.4.1'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'docs/x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'worktree-quiet-river'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'orbit-misc/1-x'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(ci): add govulncheck"' }, 'orbit-ci/91-govulncheck'],
  ['allow', 'Bash', { command: 'git branch -m orbit-ci/91-govulncheck' }, 'worktree-quiet-river'],
  ['ask', 'Bash', { command: 'git push myfork orbit-feat/1-x' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'git push origin v13.3.1+orbit.1' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'git push origin v13.3.1+orbit.2.rc.1' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin v13.3.1-orbit.1' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin --tags' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git push origin orbit/feat-x' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(shell): add dock bookmarks"' }, 'my-branch'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(update): merge Grafana v13.3.2"' }, 'orbit-update/111-v13.3.2'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(shell): add dock"' }, 'orbit'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(fix): x y z"' }, 'hotfix/13.3.1'],
  ['deny', 'Bash', { command: 'git commit -m "add dock"' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git commit -m "orbit(seam): swap import"' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'git commit -m "orbit(seam): SM01 swap AppChrome import"' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'git add -A && git commit -m "orbit(shell): add dock bookmarks"' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git commit --no-verify -m "orbit(docs): x y z"' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git merge v13.3.2' }, 'orbit'],
  ['allow', 'Bash', { command: 'git merge v13.3.2' }, 'orbit-update/111-v13.3.2'],
  ...merges.map(([why, name], i) => [why ? 'deny' : 'allow', 'Bash', merge(20 + i), 'orbit-feat/1-x', name, why || 'every condition']),
  ['deny', 'Bash', merge(99), 'orbit-feat/1-x', 'GitHub has no such pull request', 'could not be checked'],
  ['deny', 'Bash', { command: 'gh pr merge 20 --squash' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: `${merge(20).command} --admin` }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: merge(20).command.replace('--squash', '--merge') }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: `${merge(20).command} && git push --force` }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: `GH_REPO=x gh pr merge 20 --squash` }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'echo "$(gh pr merge 20 --squash)"' }, 'orbit-feat/1-x'],
  // AI-182: reads of the GitHub API run without a prompt, every kind of write asks.
  ['allow', 'Bash', { command: "gh api 'repos/a/b/pulls?state=open&per_page=5' --jq '.[] | .title'" }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'gh api -X GET search/issues -f q=orbit' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: "gh api graphql -f query='query { viewer { login } }'" }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: "gh api graphql -f query='mutation { x }'" }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'gh api repos/a/b/issues/1/labels -f labels[]=x' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'gh api repos/a/b/issues --input body.json' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'gh api -XDELETE repos/a/b/issues/1/labels/x' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: "gh api --jq '.a | .b' --method=PUT repos/a/b/pulls/1/merge" }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'n=$(gh api -X POST repos/a/b/issues -f title=x)' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'GH_TOKEN=x gh api -X "PATCH" repos/a/b' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'gh workflow list --all' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'gh workflow run orbit-ci.yml' }, 'orbit-feat/1-x'],
  // AI-182: a work branch always has an issue number; only the automatic design sync has none.
  ['deny', 'Bash', { command: 'git commit -m "orbit(docs): x y z"' }, 'orbit-docs/x'],
  ['deny', 'Bash', { command: 'git push' }, 'orbit-update/v13.4.1'],
  ['allow', 'Bash', { command: 'git push' }, 'orbit-design/sync-2026-12-26'],
  ['deny', 'Bash', { command: 'X=1 git push --force' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'git worktree remove .claude/worktrees/w1' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'git worktree list' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'gh pr create --base orbit --title "orbit(docs): x y z" --body-file b.md' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'gh pr create --base main --title "orbit(docs): x y z"' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'gh pr create --base orbit --title "fix stuff"' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'gh pr view 12' }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'git tag -d v13.3.1+orbit.1' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'git reset --hard HEAD~1' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'git read-tree --reset -u v13.3.2' }, 'orbit-update/111-v13.3.2'],
  ['deny', 'Bash', { command: "sed -i 's/a/b/' public/app/core/x.ts" }, 'orbit-feat/1-x'],
  ['deny', 'Bash', { command: 'echo hi > conf/defaults.ini' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'echo hi > public/app/orbit/x.ts' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'yarn typecheck 2>&1 | tail -5' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'pip install playwright' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: '~/.venvs/orbit-design/bin/python -m pip install pillow' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'uv pip install playwright==1.63.0' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'python -m playwright install chromium' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'brew install python@3.13' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'yarn add left-pad' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'yarn install --immutable' }, 'orbit-feat/1-x'],
  ['allow', 'Bash', { command: 'sh .orbit/design/tools/py --check' }, 'orbit-feat/1-x'],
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
  ['allow', 'Bash', { command: 'cd .orbit/design && echo x > project/A.dc.html' }, 'orbit-design/12-x'],
  ['deny', 'Bash', { command: 'cd public/app && echo x > core/a.tsx' }, 'orbit-design/12-x'],
  ['deny', 'Bash', { command: 'cd .orbit && cd .. && echo x > project/a.txt' }, 'orbit-design/12-x'],
  ['allow', 'Bash', { command: 'node .orbit/scripts/clean-worktrees.mjs' }, 'orbit-feat/1-x'],
  ['ask', 'Bash', { command: 'node .orbit/scripts/clean-worktrees.mjs --apply' }, 'orbit-feat/1-x'],
  ['allow', 'Write', { file_path: join(wt, '.orbit/design/tools/s22/logic.js') }, null],
  ['deny', 'Write', { file_path: join(wt, 'public/app/core/components/AppChrome/AppChrome.tsx') }, null],
  ['ask', 'Edit', { file_path: join(wt, '.orbit/seams.json') }, null],
  ['deny', 'Edit', { file_path: join(wt, 'AGENTS.md') }, null],
];
let fail = 0;
for (const [exp, tool, input, branch, name, reason] of cases) {
  const { got, why } = run(tool, input, branch);
  const ok = got === exp && (!reason || why.includes(reason));
  fail += ok ? 0 : 1;
  console.log(`${ok ? '✔' : '✘'} ${exp.padEnd(5)} ${tool} ${input.command || input.file_path.replace(repo, '<repo>')}${branch ? `  [on ${branch}]` : ''}${name ? `  (${name})` : ''}${ok ? '' : `  -> got ${got}: ${why}`}`);
}
console.log(`\nResult: ${cases.length - fail} ✔ · ${fail} ✘`);
process.exit(fail ? 1 : 0);
