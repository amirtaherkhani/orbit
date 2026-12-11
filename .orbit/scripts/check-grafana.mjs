#!/usr/bin/env node
// What does a Grafana version change for Orbit? Checks Grafana's files at a tag against .orbit/contracts.json.
// Usage: node .orbit/scripts/check-grafana.mjs [--from <tag>] [--to <tag>] [--plan]
//   no flags          the version orbit is on now (CI)
//   --to v13.4.1      a newer version, before it is merged
//   --from v13.3.1    what came in since an older version, after a merge
//   --plan            the steps to take, as Markdown
// ✔ holds (files under it changed nearby) · ! changed in Grafana, read it again · ✘ gone, Orbit must change (exit 1)
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { git, repoRoot, loadSeams } from './lib.mjs';

const arg = (k) => {
  const i = process.argv.indexOf(k);
  return i > 0 ? process.argv[i + 1] : undefined;
};
const root = repoRoot(process.cwd());
const { docsCheckedAt, contracts } = JSON.parse(readFileSync(join(root, '.orbit/contracts.json'), 'utf8'));
const base = loadSeams(root).base;
const from = arg('--from') || base;
const to = arg('--to') || base;
const plan = process.argv.includes('--plan');

for (const tag of new Set([from, to])) {
  if (!tag || git(['rev-parse', '--verify', '--quiet', `${tag}^{commit}`], root) === null) {
    console.error(`✘ ${tag} not found. Fetch it: git fetch upstream tag ${tag} --no-tags`);
    process.exit(2);
  }
}

const flat = (s) => s.replace(/\s+/g, ' ');
const cache = new Map();
const read = (tag, file) => {
  const key = `${tag}:${file}`;
  if (!cache.has(key)) {
    cache.set(key, git(['show', key], root));
  }
  return cache.get(key);
};
const diff = (option, paths) => (from === to || !paths.length ? '' : git(['diff', option, '--no-renames', from, to, '--', ...paths], root) ?? '').split('\n').filter(Boolean);
const sizes = (paths) => diff('--numstat', paths).map((l) => l.split('\t')).filter(([, , f]) => !/[._]test\.(tsx?|go)$/.test(f)).map(([a, d, f]) => `${f} (+${a} -${d})`);
const importsOf =(tag, file) => new Set([...(read(tag, file) ?? '').matchAll(/from '([^']+)'|import\('([^']+)'\)/g)].map((m) => m[1] || m[2]));
// A flag's stage and default, as written in Grafana's registry.
const flagOf = (tag, name) => {
  const text = read(tag, 'pkg/services/featuremgmt/registry.go') ?? '';
  const at = text.search(new RegExp(`Name:\\s*"${name.replace(/\./g, '\\.')}"`));
  if (at < 0) {
    return 'removed';
  }
  const entry = text.slice(at, text.indexOf('\n\t\t}', at));
  return `${/Stage:\s*FeatureStage(\w+)/.exec(entry)?.[1]}, default ${/Expression:\s*"([^"]*)"/.exec(entry)?.[1]}`;
};

function check(c) {
  const broken = [];
  const changed = [];
  for (const [file, needs] of Object.entries(c.needs || {})) {
    const text = read(to, file);
    if (text === null) {
      broken.push(`file is gone: ${file}`);
      continue;
    }
    needs.filter((n) => !flat(text).includes(flat(n))).forEach((n) => broken.push(`no longer in ${file}: ${n}`));
  }
  // What Orbit needs is still in these files, so a change there is only worth a look.
  const watched = sizes([...(c.watch || []), ...(c.imports || [])]);
  const notes = sizes(Object.keys(c.needs || {})).filter((x) => !watched.includes(x));
  changed.push(...(watched.length > 6 ? [`${watched.length} files changed in ${c.watch.join(', ')}`] : watched));
  for (const file of from === to ? [] : c.imports || []) {
    const [was, now] = [importsOf(from, file), importsOf(to, file)];
    const name = file.split('/').pop();
    [...now].filter((x) => !was.has(x)).forEach((x) => changed.push(`new in ${name}: ${x}`));
    [...was].filter((x) => !now.has(x)).forEach((x) => changed.push(`removed from ${name}: ${x}`));
  }
  for (const flag of from === to ? [] : c.flags || []) {
    const [was, now] = [flagOf(from, flag), flagOf(to, flag)];
    if (was !== now) {
      changed.push(`flag ${flag}: ${was === 'removed' ? 'not there' : was} -> ${now}`);
    }
  }
  if (c.added) {
    const added = diff('--name-status', [c.added]).filter((l) => l.startsWith('A\t')).map((l) => l.split('/').pop());
    if (added.length) {
      changed.push(`${added.length} new: ${added.join(', ')}`);
    }
  }
  return { ...c, broken, changed, notes, mark: broken.length ? '✘' : changed.length ? '!' : '✔' };
}

// `path:line` references in ARCHITECTURE.md (not its history in section 17) that no longer name the same line.
function staleReferences() {
  if (docsCheckedAt === to) {
    return [];
  }
  if (git(['rev-parse', '--verify', '--quiet', `${docsCheckedAt}^{commit}`], root) === null) {
    return [`docs were last checked at ${docsCheckedAt}, which is not fetched here`];
  }
  const doc = readFileSync(join(root, '.orbit/docs/ARCHITECTURE.md'), 'utf8').replace(/^## 17\.[\s\S]*?(?=^## 18\.)/m, (s) => s.replace(/[^\n]/g, ''));
  const tree = new Set(`${git(['ls-tree', '-r', '--name-only', docsCheckedAt], root)}`.split('\n'));
  const out = [];
  doc.split('\n').forEach((line, i) => {
    for (const m of line.matchAll(/`([\w@./-]+\.(?:tsx?|go|cue|ini|js)):(\d[\d,\s-]*)`/g)) {
      const where = `ARCHITECTURE.md:${i + 1} ${m[1]}`;
      const hits = tree.has(m[1]) ? [m[1]] : [...tree].filter((p) => p.endsWith(`/${m[1]}`));
      if (hits.length !== 1) {
        out.push(`${where}:${m[2]}: ${hits.length ? `${hits.length} files have this name` : 'no such file'}`);
        continue;
      }
      const now = read(to, hits[0])?.split('\n');
      if (!now) {
        out.push(`${where}: file is gone`);
        continue;
      }
      const was = read(docsCheckedAt, hits[0]).split('\n');
      for (const n of m[2].match(/\d+/g).map(Number)) {
        const text = was[n - 1];
        if (text === now[n - 1]) {
          continue;
        }
        const at = now.flatMap((l, j) => (l === text ? [j + 1] : []));
        out.push(`${where}:${n} ${at.length === 1 ? `-> ${at[0]}` : `read again: ${(text ?? 'no such line').trim().slice(0, 60)}`}`);
      }
    }
  });
  return out;
}

const results = contracts.map(check);
const stale = staleReferences();

if (plan) {
  const out = [`# Grafana ${from} → ${to}: what changes in Orbit`, ''];
  for (const area of ['frontend', 'backend', 'infrastructure']) {
    out.push(`## ${area[0].toUpperCase()}${area.slice(1)}`, '');
    const mine = results.filter((r) => r.area === area);
    for (const r of mine.filter((x) => x.mark !== '✔')) {
      const steps = [r.do, r.code && `Code: \`${r.code}\``, `Docs: ${r.docs}${r.boards ? `. Boards: ${r.boards}` : ''}`].filter(Boolean);
      out.push(`### ${r.mark} ${r.concept}`, '', ...[...r.broken, ...r.changed, ...r.notes].map((x) => `- ${x}`), '', ...steps.map((s, i) => `${i + 1}. ${s}`), '');
    }
    out.push(`✔ Holds: ${mine.filter((x) => x.mark === '✔').map((x) => x.concept).join(', ') || 'none'}`, '');
  }
  out.push('## Docs', '', ...(stale.length ? stale.map((s) => `- ${s}`) : ['✔ No change']));
  console.log(out.join('\n'));
} else {
  console.log(`Grafana ${from === to ? to : `${from} -> ${to}`}`);
  for (const r of results) {
    console.log(`${r.mark} ${r.area}: ${r.concept}`);
    [...r.broken, ...r.changed, ...r.notes].forEach((x) => console.log(`    ${x}`));
  }
  if (stale.length) {
    console.log(`! docs: ${stale.length} reference(s) to check`);
    stale.forEach((s) => console.log(`    ${s}`));
  }
  const n = (m) => results.filter((r) => r.mark === m).length;
  console.log(`Result: ${n('✔')} ✔ · ${n('!')} ! · ${n('✘')} ✘`);
}
process.exitCode = results.some((r) => r.mark === '✘') ? 1 : 0;
