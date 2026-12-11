#!/usr/bin/env node
// Tests check-grafana.mjs on two made-up Grafana versions in a throw-away repository. Run: node .orbit/scripts/check-grafana.test.mjs
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const script = join(dirname(fileURLToPath(import.meta.url)), 'check-grafana.mjs');
const repo = mkdtempSync(join(tmpdir(), 'orbit-grafana-'));
const g = (...a) => execFileSync('git', a, { cwd: repo, stdio: 'ignore' });
const write = (files) => {
  for (const [path, text] of Object.entries(files)) {
    const p = join(repo, path);
    mkdirSync(dirname(p), { recursive: true });
    writeFileSync(p, text);
  }
};
const release = (tag, files) => {
  write(files);
  g('add', '-A');
  g('commit', '-q', '-m', tag);
  g('tag', tag);
};
const run = (...args) => {
  const r = spawnSync('node', [script, ...args], { cwd: repo, encoding: 'utf8' });
  return { code: r.status, out: r.stdout + r.stderr };
};
const flag = (stage, value) => `\t\t{\n\t\t\tName: "x.flag",\n\t\t\tStage: FeatureStage${stage},\n\t\t\tExpression: "${value}",\n\t\t},\n`;

g('init', '-q');
g('config', 'user.email', 't@example.com');
g('config', 'user.name', 't');
release('v1.0.0', {
  '.orbit/seams.json': JSON.stringify({ base: 'v1.0.0', edits: [] }),
  '.orbit/contracts.json': JSON.stringify({
    docsCheckedAt: 'v1.0.0',
    contracts: [
      { area: 'frontend', concept: 'Kept', needs: { 'kept.ts': ['function keep('] }, do: 'x', docs: '1' },
      { area: 'frontend', concept: 'Lost', needs: { 'lost.ts': ['a  b'], 'gone.ts': ['x'] }, do: 'fix lost', docs: '1' },
      { area: 'frontend', concept: 'Parts', imports: ['frame.tsx'], flags: ['x.flag'], do: 'place it', docs: '1' },
      { area: 'infrastructure', concept: 'Workflows', added: '.github/workflows/', do: 'switch off', docs: '1' },
    ],
  }),
  '.orbit/docs/ARCHITECTURE.md': '## 1. A\n`kept.ts:1`\n## 17. History\n`kept.ts:1`\n## 18. B\n`gone.ts:1`\n',
  'kept.ts': 'function keep() {}\n',
  'lost.ts': 'a\n  b\n',
  'gone.ts': 'x\n',
  'frame.tsx': "import { A } from './A';\nimport { B } from './B';\n",
  'pkg/services/featuremgmt/registry.go': flag('Experimental', 'false'),
});
rmSync(join(repo, 'gone.ts'));
release('v1.1.0', {
  'kept.ts': '// moved\nfunction keep() {}\n',
  'lost.ts': 'c\n',
  'frame.tsx': "import { A } from './A';\nimport { C } from './C';\n",
  'pkg/services/featuremgmt/registry.go': flag('GeneralAvailability', 'true'),
  '.github/workflows/new.yml': 'on: push\n',
});

// The version orbit is on: everything holds. Text that Grafana only re-wrapped ("a\n  b") still counts as there.
const same = run();
assert.equal(same.code, 0, same.out);
assert.match(same.out, /Result: 4 ✔ · 0 ! · 0 ✘/);

// A newer version.
const next = run('--to', 'v1.1.0');
assert.equal(next.code, 1, next.out);
assert.match(next.out, /✔ frontend: Kept\n {4}kept\.ts \(\+1 -0\)/);
assert.match(next.out, /✘ frontend: Lost/);
assert.match(next.out, /no longer in lost\.ts: a {2}b/);
assert.match(next.out, /file is gone: gone\.ts/);
assert.match(next.out, /new in frame\.tsx: \.\/C\n {4}removed from frame\.tsx: \.\/B/);
assert.match(next.out, /flag x\.flag: Experimental, default false -> GeneralAvailability, default true/);
assert.match(next.out, /1 new: new\.yml/);
// Documentation references: moved and gone are reported, the history in section 17 is not.
assert.match(next.out, /docs: 2 reference/);
assert.match(next.out, /ARCHITECTURE\.md:2 kept\.ts:1 -> 2/);
assert.match(next.out, /ARCHITECTURE\.md:6 gone\.ts: file is gone/);

// The plan names the step for what changed, and leaves out what holds.
const steps = run('--to', 'v1.1.0', '--plan').out;
assert.match(steps, /### ✘ Lost[\s\S]*1\. fix lost/);
assert.match(steps, /✔ Holds: Kept/);

assert.equal(run('--to', 'v9.9.9').code, 2);
console.log('✔ check-grafana');
