#!/usr/bin/env node
// Checks a pull request's head branch: orbit-<type>/<issue>-<topic>, or orbit-design/sync-<date> (OPS-105, AI-182).
// Usage: node .orbit/scripts/check-branch.mjs "<branch>"   (orbit-ci runs it on every pull request)
import { checkBranch } from './lib.mjs';

const branch = process.argv.slice(2).join(' ');
const err = checkBranch(branch);
console.log(err ? `✘ ${err}` : `✔ ${branch}`);
process.exit(err ? 1 : 0);
