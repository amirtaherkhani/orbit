#!/usr/bin/env node
// Tests for checkBranch and workBranchFor (lib.mjs), used by check-branch.mjs in CI and by agent-guard.mjs.
// Run: node .orbit/scripts/check-branch.test.mjs  (CI runs it in orbit-ci.yml)
import { checkBranch, workBranchFor } from './lib.mjs';

const cases = [
  // [branch, passes, rename hint]
  ['orbit-ci/91-govulncheck', true],
  ['orbit-update/v13.4.1', true],
  ['orbit-release/v13.3.1-orbit.1', true],
  ['orbit-tooling/105-branch-prefix', true],
  ['hotfix/13.3.1', true], // a hotfix branch into orbit
  ['dependabot/npm_and_yarn/left-pad-1.3.0', true],
  ['renovate/react-19.x', true],
  ['feat/dock-bookmarks', false, 'orbit-feat/dock-bookmarks'],
  ['update/v13.4.1', false, 'orbit-update/v13.4.1'],
  ['claude/quiet-river', false, 'orbit-<type>/<issue>-<topic>'],
  ['worktree-quiet-river', false, 'orbit-<type>/<issue>-<topic>'],
  ['orbit-misc/x', false, 'orbit-<type>/<issue>-<topic>'],
  ['orbit-feat/Dock Bar', false, 'orbit-feat/dock-bar'],
  ['orbit-feat/', false, 'orbit-<type>/<issue>-<topic>'],
  ['', false, 'orbit-<type>/<issue>-<topic>'],
];
let fail = 0;
for (const [branch, passes, hint] of cases) {
  const err = checkBranch(branch);
  const ok = (err === null) === passes && (passes || (workBranchFor(branch) === hint && err.includes(`git branch -m ${hint}`)));
  fail += ok ? 0 : 1;
  console.log(`${ok ? '✔' : '✘'} ${passes ? 'pass' : 'fail'} ${JSON.stringify(branch)}${ok ? '' : `  -> got ${err ?? 'pass'} / ${workBranchFor(branch)}`}`);
}
console.log(`\nResult: ${cases.length - fail} ✔ · ${fail} ✘`);
process.exit(fail ? 1 : 0);
