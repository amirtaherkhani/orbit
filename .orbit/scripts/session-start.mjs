#!/usr/bin/env node
// Claude Code SessionStart hook: prints where the session stands, so the agent starts from the right branch.
// Also run by hand right after a merge (orbit-git.md, After a merge). Tests: node .orbit/scripts/session-start.test.mjs
// Output goes into the agent's context. Keep it short.
import { execFileSync } from 'node:child_process';
import { git, repoRoot, loadSeams, unpublishedArtifacts, PROTECTED_BRANCH, WORK_BRANCH, workBranchFor } from './lib.mjs';

// main: the owner's checkout, always the first worktree Git lists. root: where this session works, the main checkout or a worktree.
const root = repoRoot(process.cwd()) || process.env.CLAUDE_PROJECT_DIR;
const main = (git(['worktree', 'list', '--porcelain'], root) || '').match(/^worktree (.+)$/m)?.[1] || root;
const notes = [...fetchIfMoved(), ...[...new Set([main, root])].flatMap(update)];
const branch = git(['rev-parse', '--abbrev-ref', 'HEAD'], root) || '?';
const seams = loadSeams(root);
const dirty = (git(['status', '--porcelain'], root) || '').split('\n').filter(Boolean).length;
const tags = (git(['tag', '--list', 'v[0-9]*', '--sort=-v:refname'], root) || '').split('\n').filter((t) => t && !t.includes('+orbit') && !/-/.test(t));
const newest = tags[0];
const lines = [
  'Orbit project (Grafana fork). Rules: .claude/rules/orbit-*.md. Skills: orbit-git-workflow, orbit-upstream-update, orbit-seam-change, orbit-release, orbit-artifacts-sync, orbit-task-board.',
  `Branch: ${branch}${dirty ? ` (${dirty} uncommitted change(s))` : ''}. Grafana base: ${seams.base ?? 'unknown'}.`,
];
if (PROTECTED_BRANCH.test(branch) || branch === 'HEAD') {
  lines.push(`${branch} is protected: do not commit here. Start work with: git switch -c orbit-<type>/<issue>-<topic> origin/orbit (feat, fix, seam, design, docs, update, release, ci, tooling)`);
} else if (!WORK_BRANCH.test(branch)) {
  // Desktop worktrees and claude --worktree start on their own branch names (OPS-105).
  lines.push(`Branch ${branch} has no orbit- prefix. Rename it before the first commit: git branch -m ${workBranchFor(branch)} (for example orbit-ci/91-govulncheck; <issue> is the task's GitHub issue number).`);
}
if (newest && seams.base && newest !== seams.base && git(['merge-base', '--is-ancestor', newest, 'HEAD'], root) === null) {
  lines.push(`Grafana tag ${newest} is newer than the base ${seams.base} and not merged yet. Tell the owner; use the orbit-upstream-update skill only when asked.`);
}
if (root !== main) {
  lines.push(`This session works in a worktree (${root}). It ends with: push the work branch, open a pull request into orbit. Never merge into orbit locally.`);
}
lines.push(...notes);
const unpublished = unpublishedArtifacts(main, 'origin/orbit');
if (unpublished.length) {
  const shown = unpublished.slice(0, 8).join(', ') + (unpublished.length > 8 ? ` and ${unpublished.length - 8} more` : '');
  lines.push(`claude.ai is behind orbit for ${unpublished.length} artifact file(s): ${shown}. Only the Design session syncs them ("Automatic sync" in the orbit-artifacts-sync skill). In any other session, tell the owner that it is due.`);
}
// Worktrees whose branch is gone on GitHub (auto-deleted after a merge) may be finished. Only a hint: the script checks for real.
const gone = (git(['worktree', 'list', '--porcelain'], main) || '').split('\n\n').slice(1)
  .map((b) => (b.match(/^branch refs\/heads\/(.+)$/m) || [])[1])
  .filter((br) => br && git(['config', `branch.${br}.merge`], main) && !git(['rev-parse', '--verify', '--quiet', `refs/remotes/origin/${br}`], main));
if (gone.length) {
  lines.push(`Worktrees whose branch is gone on GitHub (probably merged): ${gone.join(', ')}. Tell the owner: node .orbit/scripts/clean-worktrees.mjs lists what is safe to remove.`);
}
process.stdout.write(lines.join('\n') + '\n');

// Fetch orbit only when it moved on GitHub, which means a merge. ls-remote stores nothing (owner: no routine fetches, OPS-160).
function fetchIfMoved() {
  const run = (...args) => execFileSync('git', args, { cwd: main, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], timeout: 20000 });
  try {
    const newest = run('ls-remote', 'origin', 'refs/heads/orbit').split(/\s/)[0];
    if (newest && newest !== git(['rev-parse', '--verify', '--quiet', 'refs/remotes/origin/orbit'], main)) {
      run('fetch', '--quiet', '--no-tags', 'origin', 'orbit');
    }
    return [];
  } catch {
    return ['! Could not read orbit on GitHub (offline?), so the rules and code here may be old. Run git fetch origin orbit before starting a work branch.'];
  }
}

// Bring one checkout up to date with origin/orbit, so its code, guard, rules and skills are current after a merge.
// Only a fast-forward of a clean checkout without commits of its own: never a merge, never touching local work.
function update(dir) {
  const name = dir === main ? 'The main checkout' : 'This worktree';
  const on = git(['rev-parse', '--abbrev-ref', 'HEAD'], dir);
  const isAncestor = (a, b) => git(['merge-base', '--is-ancestor', a, b], dir) !== null;
  if (!git(['rev-parse', '--verify', '--quiet', 'refs/remotes/origin/orbit'], dir)) {
    return [];
  }
  if (on === 'orbit' && !isAncestor('HEAD', 'origin/orbit')) {
    return ['! Local orbit has commits that are not on GitHub (a local merge?). Tell the owner; the fix, after saving any work: git switch orbit && git reset --hard origin/orbit.'];
  }
  if (isAncestor('origin/orbit', 'HEAD')) {
    return [];
  }
  if (on !== 'orbit' && (on === 'HEAD' || PROTECTED_BRANCH.test(on))) {
    return [`${name} is on ${on === 'HEAD' ? 'a detached HEAD' : on}, so it was not updated to the newest orbit.`];
  }
  if (!isAncestor('HEAD', 'origin/orbit')) {
    return [`! ${name} is on ${on}, which has its own commits and lacks ${git(['rev-list', '--count', 'HEAD..origin/orbit'], dir)} from orbit. If its pull request is open or not made yet: git merge origin/orbit before the next change. If it is merged: start a new branch from origin/orbit.`];
  }
  if (git(['status', '--porcelain', '--untracked-files=no'], dir)) {
    return [`! ${name} has uncommitted changes, so it was not updated to the newest orbit. Commit them, then run: git merge origin/orbit.`];
  }
  try {
    execFileSync('git', ['merge', '--ff-only', '--quiet', 'origin/orbit'], { cwd: dir, stdio: 'ignore', timeout: 60000 });
    return [`${name} (${on}) moved forward to the newest orbit (${git(['rev-parse', '--short', 'HEAD'], dir)}). Read the rules again if they changed.`];
  } catch {
    return [`! ${name} could not move forward to the newest orbit. Tell the owner.`];
  }
}
