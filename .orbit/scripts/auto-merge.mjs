// The auto-merge exception (.claude/rules/orbit-git.md, Push and pull requests): may this pull request be merged without
// the owner? agent-guard.mjs asks it before every `gh pr merge`. Tests: node .orbit/scripts/agent-guard.test.mjs
import { execFileSync } from 'node:child_process';
import { WORK_BRANCH } from './lib.mjs';

const REPO = 'amirtaherkhani/orbit';
export const MERGE_COMMAND = `gh pr merge <number> --squash --match-head-commit <full SHA> --repo ${REPO}`;
const MAX_LINES = 30; // OPS and DOC: fewer changed lines than this

// Agent files (.claude/, AGENTS.md, CLAUDE.md) are in neither list, so a rule change always waits for the owner.
const isAgentFile = (f) => /(^|\/)(AGENTS|CLAUDE)\.md$/.test(f);
const isDocOrCi = (f) => /^\.orbit\/(docs\/|[^/]+\.md$)/.test(f) || /^\.github\/workflows\/orbit-[^/]+\.ya?ml$/.test(f);
const isDesign = (f) => /^\.orbit\/(design\/|map\/|published\/|docs\/|artifacts\.json$|CHANGELOG\.md$)/.test(f);

// The pull request number and commit of a merge command, or null when it is not exactly MERGE_COMMAND (in any order).
export function parseMerge(words) {
  const args = words.slice(3).map((x) => x.replace(/^["']|["']$/g, ''));
  const found = { squash: false };
  while (args.length) {
    const a = args.shift();
    if (a === '--squash' || a === '-s') {
      found.squash = true;
    } else if (a === '--match-head-commit' && /^[0-9a-f]{40}$/.test(args[0] || '')) {
      found.sha = args.shift();
    } else if ((a === '--repo' || a === '-R') && args[0] === REPO) {
      found.repo = args.shift();
    } else if (/^\d+$/.test(a) && !found.number) {
      found.number = a;
    } else {
      return null;
    }
  }
  return found.squash && found.sha && found.repo && found.number ? found : null;
}

// Why the owner has to merge this pull request, or null when every condition of the exception holds.
export function mergeProblem({ number, sha }, cwd) {
  const api = (path) =>
    JSON.parse(execFileSync('gh', ['api', `repos/${REPO}/${path}`], { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 15000, maxBuffer: 64 * 1024 * 1024 }));
  try {
    const pr = api(`pulls/${number}`);
    if (pr.state !== 'open' || pr.draft) {
      return pr.draft ? 'it is a draft.' : 'it is not open.';
    }
    if (pr.base.ref !== 'orbit' || pr.head.repo?.full_name !== REPO) {
      return `it is not a pull request from ${REPO} into orbit.`;
    }
    if (pr.head.sha !== sha) {
      return `its newest commit is ${pr.head.sha}, not ${sha}.`;
    }
    const issueNumber = /^orbit-[a-z]+\/(\d+)-/.exec(pr.head.ref)?.[1];
    if (!WORK_BRANCH.test(pr.head.ref) || !issueNumber || pr.head.ref.startsWith('orbit-update/')) {
      return `its branch ${pr.head.ref} names no task that may be merged this way.`;
    }
    const issue = api(`issues/${issueNumber}`);
    const labels = issue.labels.map((l) => l.name);
    const design = labels.includes('DES');
    if (issue.pull_request || issue.state !== 'open' || !(design || labels.includes('OPS') || labels.includes('DOC'))) {
      return `#${issueNumber} is not an open DES, OPS or DOC task.`;
    }
    if (labels.includes('OD')) {
      return `#${issueNumber} waits on an open decision (label OD).`;
    }
    const files = [];
    for (let page = 1; files.length < pr.changed_files && page <= 30; page++) {
      files.push(...api(`pulls/${number}/files?per_page=100&page=${page}`));
    }
    if (files.length !== pr.changed_files) {
      return 'its list of changed files could not be read in full.';
    }
    const allowed = design ? isDesign : isDocOrCi;
    const other = files.flatMap((f) => [f.filename, f.previous_filename]).find((f) => f && (isAgentFile(f) || !allowed(f)));
    if (other) {
      return `it changes ${other}, which is not ${design ? 'a design or docs' : 'a docs or Orbit CI'} file.`;
    }
    if (!design && pr.additions + pr.deletions >= MAX_LINES) {
      return `it changes ${pr.additions + pr.deletions} lines; the limit is under ${MAX_LINES}.`;
    }
    const { total_count: total, check_runs: checks } = api(`commits/${sha}/check-runs?per_page=100`);
    const notGreen = checks.find((c) => c.status !== 'completed' || !['success', 'neutral', 'skipped'].includes(c.conclusion));
    if (total > checks.length || notGreen || !checks.some((c) => c.name === 'guards' && c.conclusion === 'success')) {
      return `its checks are not all green${notGreen ? ` (${notGreen.name})` : ''}.`;
    }
    // GitHub's own verdict: "behind" lacks the newest orbit commit, "unknown" is still being worked out.
    return pr.mergeable_state === 'clean' ? null : `GitHub does not call it ready to merge (${pr.mergeable_state}).`;
  } catch {
    return 'it could not be checked on GitHub.';
  }
}
