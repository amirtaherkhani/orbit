#!/usr/bin/env node
// Tests for board.mjs. Run: node .orbit/scripts/board.test.mjs  (CI runs it in orbit-ci.yml)
import assert from 'node:assert/strict';
import { plan } from './board.mjs';

const issue = (number, over = {}) => ({ number, title: `T${number}`, state: 'OPEN', stateReason: '', author: 'amirtaherkhani', ...over });
const pr = (n, over = {}) => ({ isCrossRepository: false, isDraft: false, closes: [n], ...over });
const closed = { state: 'CLOSED', stateReason: 'COMPLETED' };
const to = (from, iss, prs = []) => plan({ items: from ? [{ number: 1, status: from }] : [], issues: [iss], prs }).moves[0]?.to;

assert.equal(to('Proposed', issue(1, closed)), 'Done');
assert.equal(to(null, issue(1, closed)), 'Done');
assert.equal(to('Done', issue(1, closed)), undefined);
assert.equal(to(null, issue(1)), 'Proposed');
assert.equal(to('Approved', issue(1)), undefined);
assert.equal(to('In progress', issue(1), [pr(1)]), 'Waiting for PR');
assert.equal(to('In progress', issue(1), [pr(1, { isDraft: true })]), undefined);
assert.equal(to('Proposed', issue(1), [pr(1, { isCrossRepository: true })]), undefined, "a stranger's pull request moves nothing");
assert.equal(to(null, issue(1, { author: 'stranger' })), undefined, "a stranger's issue is not added");
assert.equal(to('Approved', issue(1, { state: 'CLOSED', stateReason: 'NOT_PLANNED' })), undefined);
assert.equal(to('Done', issue(1), [pr(1)]), undefined, 'a Done task that is open is only reported');
console.log('✔ board: all cases pass');
