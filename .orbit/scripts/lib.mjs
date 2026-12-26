// Shared rules for the Orbit guards (agent hook, CI checks). Plain Node, no dependencies.
// Source of truth: .orbit/docs/ARCHITECTURE.md sections 6 (seams), 13.1 (branches), 13.4 (namespace), 13.6 (AI files).
import { execFileSync } from 'node:child_process';
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';

// Paths that are ours. Everything else in the repository is Grafana's and read-only, except seam files.
export const OURS = [
  'public/app/orbit/',
  'pkg/orbit/',
  '.orbit/',
  '.claude/skills/orbit-',
  '.claude/rules/orbit-',
  '.claude/launch.json',
  '.github/workflows/orbit-',
];
// Files of ours that only change with the owner's approval (they define the rules themselves).
export const OURS_GUARDED = [
  '.claude/settings.json',
  '.claude/launch.json',
  '.claude/rules/',
  '.orbit/scripts/',
  '.orbit/seams.json',
  '.github/workflows/orbit-',
];
// Grafana's agent files: never edited (OD35).
export const GRAFANA_AI_FILES = ['CLAUDE.md', 'AGENTS.md', 'AI_POLICY.md', '.gitignore'];

// main mirrors Grafana's main; orbit is the one product branch (decided 2026-11-19, revision 85); hotfix/<version> is made by the owner
// from an old release tag only when an old release needs a fix. orbit/<version> stays protected for the old per-release lines.
export const PROTECTED_BRANCH = /^(main|orbit(\/.+)?|hotfix\/.+)$/;
// Short-lived work branches, one PR each (decided 2026-11-19): orbit-<type>/<issue>-<topic>, always with a GitHub issue number. The one
// exception is orbit-design/sync-<date>, the automatic design sync, which has no task (AI-182). The orbit- prefix keeps them apart from
// Grafana's branches (OPS-105); orbit/ can't be used, since the branch orbit exists.
export const WORK_TYPES = ['feat', 'fix', 'seam', 'design', 'docs', 'update', 'release', 'ci', 'tooling'];
export const WORK_BRANCH = new RegExp(`^orbit-(?:(?:${WORK_TYPES.join('|')})/\\d+-[a-z0-9][a-z0-9.+-]*|design/sync-\\d[\\d-]*)$`);
// Bot branches that may open pull requests into orbit without the prefix.
export const BOT_BRANCH = /^(dependabot|renovate)\//;
// The name a branch should get: <type>/<topic> keeps its type and topic, and gets <issue> where the number is missing. Anything else gets the template.
export function workBranchFor(branch) {
  const m = new RegExp(`^(?:orbit-)?(${WORK_TYPES.join('|')})/(.+)$`).exec(branch || '');
  const topic = m?.[2].toLowerCase().replace(/[^a-z0-9.+-]+/g, '-').replace(/^[^a-z0-9]+/, '');
  return topic ? `orbit-${m[1]}/${/^\d+-[a-z0-9]/.test(topic) ? '' : '<issue>-'}${topic}` : 'orbit-<type>/<issue>-<topic>';
}
// Problem with a pull request's head branch, or null. Protected branches (hotfix/* into orbit) and bot branches pass.
export function checkBranch(branch) {
  const b = (branch ?? '').trim();
  if (WORK_BRANCH.test(b) || PROTECTED_BRANCH.test(b) || BOT_BRANCH.test(b)) {
    return null;
  }
  return `branch "${b}" does not follow orbit-<type>/<issue>-<topic>, with a GitHub issue number (types: ${WORK_TYPES.join(', ')}; lowercase, hyphens). Rename it: git branch -m ${workBranchFor(b)}`;
}
// Release tags (ARCHITECTURE.md 13.5): v<grafana>+orbit.<n>, release candidates v<grafana>+orbit.<n>.rc.<m>.
export const RELEASE_TAG = /^v(\d+\.\d+\.\d+)\+orbit\.(\d+)(?:\.rc\.(\d+))?$/;
export function dockerTag(tag) {
  const m = RELEASE_TAG.exec(tag);
  return m ? `${m[1]}-orbit.${m[2]}${m[3] ? `-rc.${m[3]}` : ''}` : null;
}
export const TITLE_SCOPES = ['seam', 'shell', 'apps', 'pages', 'acl', 'backend', 'design', 'docs', 'ci', 'release', 'update', 'tooling'];
export const TITLE_RE = new RegExp(`^orbit\\((${TITLE_SCOPES.join('|')})\\): \\S.{2,90}$`);

export function git(args, cwd) {
  try {
    // Grafana's file list alone is over Node's default limit of 1 MB; past the limit this would return null.
    return execFileSync('git', args, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 256 * 1024 * 1024 }).trim();
  } catch {
    return null;
  }
}

export function repoRoot(cwd) {
  return git(['rev-parse', '--show-toplevel'], cwd) ?? cwd;
}

export function loadSeams(root) {
  const p = join(root, '.orbit', 'seams.json');
  if (!existsSync(p)) {
    return { base: null, edits: [], generated: [] };
  }
  return JSON.parse(readFileSync(p, 'utf8'));
}

// Artifact files at a commit that differ from .orbit/published/, the exact copy of what is live on claude.ai.
export function unpublishedArtifacts(root, ref) {
  const id = (p) => git(['rev-parse', '--verify', '--quiet', `${ref}:${p}`], root);
  const canvas = git(['diff', '--name-only', '--no-renames', `${ref}:.orbit/published/design/project`, `${ref}:.orbit/design/project`], root);
  const files = (canvas ?? '').split('\n').filter(Boolean).map((f) => `design/project/${f}`);
  if (id('.orbit/map/map.html') !== id('.orbit/published/map/index.html')) {
    files.push('map/map.html');
  }
  return files;
}

export function isOurs(rel) {
  return OURS.some((p) => rel === p.replace(/\/$/, '') || rel.startsWith(p));
}

export function isGuarded(rel) {
  return OURS_GUARDED.some((p) => rel === p || rel.startsWith(p));
}

// Grafana's own agent files, wherever they are: root files, its skills, and any AGENTS.md/CLAUDE.md outside our folders.
export function isGrafanaAiFile(rel) {
  if (GRAFANA_AI_FILES.includes(rel)) {
    return true;
  }
  if (rel.startsWith('.claude/skills/') && !rel.startsWith('.claude/skills/orbit-')) {
    return true;
  }
  const base = rel.split('/').pop();
  return (base === 'AGENTS.md' || base === 'CLAUDE.md') && !isOurs(rel);
}

export function checkTitle(title) {
  const t = (title ?? '').trim();
  if (!TITLE_RE.test(t)) {
    return `"${t}" does not follow orbit(<scope>): <summary>. Scopes: ${TITLE_SCOPES.join(', ')}.`;
  }
  if (t.startsWith('orbit(seam):') && !/\bSM\d{2}\b/.test(t)) {
    return `"${t}": a seam commit must name its seam ID, for example "orbit(seam): SM01 swap AppChrome import".`;
  }
  return null;
}
