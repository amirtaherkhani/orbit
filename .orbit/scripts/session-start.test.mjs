#!/usr/bin/env node
// Tests for session-start.mjs: what it fetches and which checkouts it moves after a merge. Run: node .orbit/scripts/session-start.test.mjs
import { execFileSync } from 'node:child_process';
import { cpSync, existsSync, mkdtempSync, mkdirSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const script = join(dirname(fileURLToPath(import.meta.url)), 'session-start.mjs');
const tmp = realpathSync(mkdtempSync(join(tmpdir(), 'orbit-start-')));
const g = (cwd, ...a) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...a], { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
const hub = join(tmp, 'hub');
mkdirSync(join(hub, '.orbit'), { recursive: true });
g(hub, 'init', '-q', '-b', 'orbit');
writeFileSync(join(hub, '.orbit', 'seams.json'), '{"base":"v1.0.0","edits":[]}');
writeFileSync(join(hub, 'f'), '0');
g(hub, 'add', '.');
g(hub, 'commit', '-q', '-m', 'init');
g(hub, 'branch', 'main');
const base = join(tmp, 'base');
g(tmp, 'clone', '-q', hub, base);
writeFileSync(join(hub, 'f'), '1');
g(hub, 'commit', '-q', '-am', 'a merge');
g(hub, 'branch', 'orbit-feat/9-other');
const newest = g(hub, 'rev-parse', 'orbit');

let fail = 0;
let n = 0;
// setup(repo) prepares a fresh clone that is one merge behind and returns the folder the session works in.
function test(name, setup, check) {
  const repo = join(tmp, `c${n++}`);
  cpSync(base, repo, { recursive: true });
  const cwd = setup(repo) || repo;
  const before = g(cwd, 'rev-parse', 'HEAD');
  const env = { ...process.env, CLAUDE_PROJECT_DIR: cwd };
  const text = execFileSync('node', [script], { cwd, env, encoding: 'utf8' });
  const ok = check({ repo, cwd, before, text, head: (d) => g(d, 'rev-parse', 'HEAD') });
  fail += ok ? 0 : 1;
  console.log(`${ok ? '✔' : '✘'} ${name}${ok ? '' : `\n${text}`}`);
}
const worktree = (repo, branch) => {
  const wt = join(repo, 'wt');
  g(repo, 'worktree', 'add', '-q', '-b', branch, wt);
  return wt;
};

test('after a merge, a clean orbit moves forward and only orbit is fetched', () => {}, ({ repo, head }) =>
  head(repo) === newest && !g(repo, 'for-each-ref', 'refs/remotes/origin/orbit-feat'));
test('nothing new: no fetch', (r) => { g(r, 'pull', '-q', '--ff-only', 'origin', 'orbit'); rmSync(join(r, '.git', 'FETCH_HEAD')); }, ({ repo, text }) =>
  !existsSync(join(repo, '.git', 'FETCH_HEAD')) && !/moved forward|!/.test(text));
test('a worktree without commits of its own moves forward, and so does the main checkout', (r) => worktree(r, 'orbit-feat/1-x'), ({ repo, cwd, head }) =>
  head(cwd) === newest && head(repo) === newest);
test('a work branch with its own commits stays, with advice', (r) => { const w = worktree(r, 'orbit-feat/1-x'); g(w, 'commit', '-q', '--allow-empty', '-m', 'own'); return w; }, ({ cwd, before, text, head }) =>
  head(cwd) === before && /lacks 1 from orbit/.test(text));
test('uncommitted changes stay', (r) => { writeFileSync(join(r, 'f'), 'mine'); }, ({ repo, before, text, head }) =>
  head(repo) === before && /uncommitted changes/.test(text) && g(repo, 'diff', '--name-only') === 'f');
test('main never moves to orbit', (r) => { g(r, 'switch', '-q', 'main'); }, ({ repo, before, text, head }) =>
  head(repo) === before && /is on main/.test(text));
test('a detached HEAD never moves', (r) => { g(r, 'switch', '-q', '--detach'); }, ({ repo, before, head }) => head(repo) === before);
test('local commits on orbit are reported', (r) => { g(r, 'commit', '-q', '--allow-empty', '-m', 'local'); }, ({ repo, before, text, head }) =>
  head(repo) === before && /not on GitHub/.test(text));
test('offline: says so and still starts', (r) => { g(r, 'remote', 'set-url', 'origin', join(tmp, 'gone')); }, ({ repo, before, text, head }) =>
  head(repo) === before && /Could not read orbit/.test(text) && /Orbit project/.test(text));

rmSync(tmp, { recursive: true, force: true });
console.log(`\nResult: ${n - fail} ✔ · ${fail} ✘`);
process.exit(fail ? 1 : 0);
