#!/usr/bin/env node
// Tests for board.mjs. Run: node .orbit/scripts/board.test.mjs  (CI runs it in orbit-ci.yml)
import assert from 'node:assert/strict';
import { plan, select } from './board.mjs';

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
const watch = { author: 'app/github-actions', title: 'UPD-1: Bring Grafana v13.4.1 into Orbit' };
assert.equal(to(null, issue(1, watch)), 'Proposed', "the upstream watch's UPD issue is added as Proposed");
assert.equal(to(null, issue(1, { ...watch, title: 'BUG-1: spam' })), undefined, 'any other issue from a workflow is not added');
assert.equal(to('Approved', issue(1, { state: 'CLOSED', stateReason: 'NOT_PLANNED' })), undefined);
assert.equal(to('Done', issue(1), [pr(1)]), undefined, 'a Done task that is open is only reported');
const started = { labels: ['OPS', 'in progress'] };
assert.equal(to('Approved', issue(1, started)), 'In progress', 'a session labeled it when it started');
assert.equal(to(null, issue(1, started)), 'In progress');
assert.equal(to('In progress', issue(1, started)), undefined);
assert.equal(to('In progress', issue(1, started), [pr(1)]), 'Waiting for PR', 'a ready pull request wins over the label');
assert.equal(to('Approved', issue(1, started), [pr(1, { isDraft: true })]), 'In progress', 'a draft pull request is still work');
assert.equal(to('In progress', issue(1, { ...started, ...closed })), 'Done');
assert.equal(to('Done', issue(1, started)), undefined, 'a Done task that is open is only reported, label or not');
assert.equal(to(null, issue(1, { ...started, author: 'stranger' })), undefined, "a stranger's issue is never moved, label or not");
const unlabeled = plan({ items: [{ number: 1, status: 'In progress' }], issues: [issue(1, { labels: ['OPS'] })], prs: [] });
assert.equal(unlabeled.moves.length, 0, 'without the label sync never sets Approved: the owner decides');
assert.match(unlabeled.notes[0], /#1 is In progress on the board without the "in progress" label/);
const data = {
  items: [{ number: 46, status: 'Proposed' }, { number: 30, status: 'Waiting for PR' }, { number: 56, status: 'Done' }],
  issues: [
    issue(46, { title: 'DES-25: a' }),
    issue(30, { title: 'BUG-09: b' }),
    issue(56, { title: 'OPS-56: c', ...closed }),
    issue(80, { title: 'BUG-80: spam', author: 'stranger' }),
  ],
};
const ids = (q) => select(data, q).map((t) => t.id).join();
assert.equal(ids(), 'BUG-09,DES-25');
assert.equal(ids('bug'), 'BUG-09');
assert.equal(ids('pr'), 'BUG-09');
assert.equal(ids('waiting for pr'), 'BUG-09');
assert.equal(ids('done'), 'OPS-56');
assert.equal(ids('#46'), 'DES-25');
assert.equal(ids('des-25'), 'DES-25');
assert.equal(ids('56'), 'OPS-56');
assert.equal(ids('zzz'), '');
console.log('✔ board: all cases pass');
