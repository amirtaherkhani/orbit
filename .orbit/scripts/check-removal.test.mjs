#!/usr/bin/env node
// Tests check-removal.mjs on a made-up Grafana and Orbit in a throw-away repository. Run: node .orbit/scripts/check-removal.test.mjs
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const scripts = dirname(fileURLToPath(import.meta.url));
const repo = mkdtempSync(join(tmpdir(), 'orbit-removal-test-'));
process.on('exit', () => rmSync(repo, { recursive: true, force: true }));
const g = (...a) => execFileSync('git', a, { cwd: repo, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
const write = (files) => {
  for (const [path, text] of Object.entries(files)) {
    const p = join(repo, path);
    mkdirSync(dirname(p), { recursive: true });
    writeFileSync(p, text);
  }
};
const commit = (message, files) => {
  write(files);
  g('add', '-A', '-f');
  g('commit', '-q', '-m', message);
};
const run = (script, ...args) => {
  const r = spawnSync('node', [join(scripts, script), ...args], { cwd: repo, encoding: 'utf8' });
  return { code: r.status, out: r.stdout + r.stderr };
};

// Grafana: the "generator" copies the names in set.go into gen.go.
const routes = "import { Chrome } from '../core/Chrome';\nimport { List } from '../core/List';\nimport { Query } from '../explore/Query';\n\nrender(Chrome);\n";
const set = 'package wire\n\nvar set = []any{\n\tquery.Provide,\n\tquota.Provide,\n}\n';
g('init', '-q');
g('config', 'user.email', 't@example.com');
g('config', 'user.name', 't');
commit('grafana', {
  'routes.tsx': routes,
  'set.go': set,
  'gen.go': '\tquery.Provide,\n\tquota.Provide,\n',
  'other.go': 'package other\n',
  Makefile: 'gen-go:\n\t@grep Provide set.go > gen.go\n',
});
g('tag', 'v1.0.0');

// Orbit: our files, an import that lint moved down (SM01), an added line (SM13) and a generated file.
const orbitRoutes = "import { List } from '../core/List';\nimport { Query } from '../explore/Query';\nimport { Chrome } from '../orbit/entry';\n\nrender(Chrome);\n";
const orbitSet = set.replace('\tquota', '\torbit.Provide,\n\tquota');
const orbitGen = '\tquery.Provide,\n\torbit.Provide,\n\tquota.Provide,\n';
commit('orbit', {
  '.orbit/seams.json': JSON.stringify({
    base: 'v1.0.0',
    edits: [
      { id: 'SM01', file: 'routes.tsx', maxChangedLines: 3 },
      { id: 'SM13', file: 'set.go', maxChangedLines: 3 },
    ],
    generated: ['gen.go'],
  }),
  '.claude/launch.json': '{ "args": "main.version=1.0.0" }',
  '.claude/settings.json': '{}',
  'pkg/orbit/service.go': 'package orbit\n',
  'routes.tsx': orbitRoutes,
  'set.go': orbitSet,
  'gen.go': orbitGen,
});
g('tag', 'orbit');

let count = 0;
const ok = (name, result, code, ...patterns) => {
  assert.equal(result.code, code, `${name}\n${result.out}`);
  patterns.forEach((p) => assert.match(result.out, p, name));
  count++;
  console.log(`✔ ${name}`);
};
// What check-removal says after one more change on top of Orbit.
const after = (files, ...args) => {
  g('reset', '-q', '--hard', 'orbit');
  commit('change', files);
  return run('check-removal.mjs', ...args);
};

const status = () => g('status', '--porcelain') + g('worktree', 'list');
const before = status();
ok('Orbit comes out cleanly', run('check-removal.mjs'), 0, /4 file\(s\) of ours/, /✔ SM01/, /✔ SM13/, /○ gen\.go/, /3 ✔ · 0 ✘ .*generated files not compared/);
ok('Orbit comes out cleanly, generated files included', run('check-removal.mjs', '--generate'), 0, /3 ✔ · 0 ✘ \(the copy equals v1\.0\.0\)/);
assert.equal(status(), before, 'the check changes nothing in the work tree');

// Both pass check-seams.mjs, because the number of changed lines is within the limit.
const stray = { 'set.go': orbitSet.replace('\tquota', '\textra.Provide,\n\tquota') };
ok("a line in a seam file that is not Orbit's", after(stray), 1, /✘ left behind, changed: set\.go\n {4}\+\textra\.Provide,\n/, /✔ SM01/, /Result: 1 ✔ · 1 ✘/);
ok('  (check-seams alone lets it pass)', run('check-seams.mjs'), 0);
const deleted = { 'routes.tsx': orbitRoutes.replace("import { List } from '../core/List';\n", '') };
ok('a deleted Grafana line in a seam file', after(deleted), 1, /✘ left behind, changed: routes\.tsx\n {4}-import \{ List \}/);
ok('  (check-seams alone lets it pass)', run('check-seams.mjs'), 0);

ok('a changed Grafana line in a seam file', after({ 'set.go': orbitSet.replace('query.', 'query2.') }), 1, /-\tquery\.Provide,\n {4}\+\tquery2\.Provide,/);
ok('a changed Grafana file that is no seam, even if it names orbit', after({ 'other.go': 'package other // orbit\n' }), 1, /✘ left behind, changed: other\.go/);
ok('a new file outside our folders', after({ 'extra.go': 'package extra\n' }), 1, /✘ left behind, not in Grafana: extra\.go/);
g('reset', '-q', '--hard', 'orbit');
g('rm', '-q', 'other.go');
g('commit', '-q', '-m', 'delete');
ok('a deleted Grafana file', run('check-removal.mjs'), 1, /✘ left behind, missing: other\.go/);

// The generator runs on the copy: what it writes without Orbit must be Grafana's file.
ok('a generator that still writes something of ours', after({ Makefile: 'gen-go:\n\t@(grep Provide set.go; echo ours) > gen.go\n' }, '--generate'), 1, /✘ left behind, changed: gen\.go\n {4}\+ours/);
ok('a generator that needs Orbit', after({ Makefile: 'gen-go:\n\t@test -d pkg/orbit\n' }, '--generate'), 1, /✘ make gen-go fails without Orbit/);

ok('an unknown base', run('check-removal.mjs', '--base', 'v9.9.9'), 2, /v9\.9\.9 not found/);
console.log(`\nResult: ${count} ✔ · 0 ✘`);
