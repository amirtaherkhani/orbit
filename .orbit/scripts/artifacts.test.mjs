#!/usr/bin/env node
// Tests unpublishedArtifacts (lib.mjs) in a throw-away repository. Run: node .orbit/scripts/artifacts.test.mjs
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { unpublishedArtifacts } from './lib.mjs';

const repo = mkdtempSync(join(tmpdir(), 'orbit-artifacts-'));
const g = (...a) => execFileSync('git', a, { cwd: repo, stdio: 'ignore' });
const commit = (files) => {
  for (const [path, text] of Object.entries(files)) {
    const p = join(repo, '.orbit', path);
    mkdirSync(dirname(p), { recursive: true });
    writeFileSync(p, text);
  }
  g('add', '.');
  g('commit', '-q', '-m', 'x');
  return unpublishedArtifacts(repo, 'HEAD');
};
g('init', '-q');
g('config', 'user.email', 't@example.com');
g('config', 'user.name', 't');

const same = { 'design/project/A.dc.html': 'a', 'map/map.html': 'm', 'published/design/project/A.dc.html': 'a', 'published/map/index.html': 'm' };
assert.deepEqual(commit(same), []);
assert.deepEqual(commit({ 'design/project/A.dc.html': 'a2', 'design/project/B.dc.html': 'b' }), ['design/project/A.dc.html', 'design/project/B.dc.html']);
assert.deepEqual(commit({ 'published/design/project/A.dc.html': 'a2', 'published/design/project/B.dc.html': 'b', 'map/map.html': 'm2' }), ['map/map.html']);
assert.deepEqual(commit({ 'published/map/index.html': 'm2' }), []);
console.log('✔ unpublished artifacts');
