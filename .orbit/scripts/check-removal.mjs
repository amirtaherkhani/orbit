#!/usr/bin/env node
// Removal check (ARCHITECTURE.md 13.3, "Deletable check"): without Orbit, this repository is stock Grafana again.
// Usage: node .orbit/scripts/check-removal.mjs [--base <ref>] [--head <ref>] [--generate]
// Works on a copy in a separate Git index, never on your files: deletes our files, takes Orbit's lines out of the
// files in .orbit/seams.json, and compares every file with the base Grafana tag. Whatever still differs was left behind.
// What check-seams.mjs can't see: it counts the changed lines in a seam file, this reads them. An added line must name
// orbit; a deleted Grafana line must come back as an Orbit line that differs only in its quoted path (SM01).
// --generate also runs `make gen-go` on the copy (needs Go). Without it the generated files are not compared.
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { git, repoRoot, loadSeams, isOurs } from './lib.mjs';

const arg = (k) => {
  const i = process.argv.indexOf(k);
  return i > 0 ? process.argv[i + 1] : undefined;
};
const root = repoRoot(process.cwd());
const seams = loadSeams(root);
const base = arg('--base') || seams.base;
const head = arg('--head') || 'HEAD';
const generate = process.argv.includes('--generate');
for (const ref of [base, head]) {
  if (!ref || git(['rev-parse', '--verify', '--quiet', `${ref}^{commit}`], root) === null) {
    console.error(`✘ ${ref} not found. Fetch a Grafana tag with: git fetch upstream tag <tag> --no-tags`);
    process.exit(2);
  }
}

const tmp = mkdtempSync(join(tmpdir(), 'orbit-removal-'));
process.on('exit', () => rmSync(tmp, { recursive: true, force: true }));
const env = { ...process.env, GIT_INDEX_FILE: join(tmp, 'index') };
// Unlike git() in lib.mjs: uses the copy's index, keeps the output as it is, and stops on an error.
const run = (args, options = {}) =>
  execFileSync('git', args, { cwd: root, env, encoding: 'utf8', maxBuffer: 256 * 1024 * 1024, ...options });
const setFile = (mode, id, path) => run(['update-index', '--add', '--cacheinfo', `${mode},${id},${path}`]);
const dropFiles = (paths) => run(['update-index', '-z', '--force-remove', '--stdin'], { input: paths.join('\0') });
const entry = (ref, path) => run(['ls-tree', ref, '--', path]).split(/\s/); // mode, type, id, path

const namesOrbit = (line) => /orbit/i.test(line);
const withoutPaths = (line) => line.replace(/'[^']*'|"[^"]*"/g, "''");

// The text of a seam file without Orbit's lines. A change that is not Orbit's stays in, so the comparison finds it.
function withoutOrbit(path) {
  const text = run(['show', `${head}:${path}`]).split('\n');
  const hunks = [];
  for (const l of run(['diff', '--no-color', '--no-ext-diff', '-U0', base, head, '--', path]).split('\n')) {
    const at = /^@@ -\S+ \+(\d+)(?:,(\d+))? @@/.exec(l);
    if (at) {
      hunks.push({ start: +at[1], count: at[2] === undefined ? 1 : +at[2], removed: [], added: [] });
    } else if (hunks.length && l.startsWith('-')) {
      hunks.at(-1).removed.push(l.slice(1));
    } else if (hunks.length && l.startsWith('+')) {
      hunks.at(-1).added.push(l.slice(1));
    }
  }
  // Each Orbit line can stand in for one deleted Grafana line, wherever lint moved it in the file.
  const swaps = hunks.flatMap((h) => h.added.filter(namesOrbit).map(withoutPaths));
  const comesBack = (line) => {
    const i = swaps.indexOf(withoutPaths(line));
    return i >= 0 && swaps.splice(i, 1).length > 0;
  };
  // From the last hunk to the first, so the line numbers of the others stay right.
  for (const h of hunks.reverse()) {
    const lines = [...h.removed.filter(comesBack), ...h.added.filter((l) => !namesOrbit(l))];
    text.splice(h.count ? h.start - 1 : h.start, h.count, ...lines);
  }
  return text.join('\n');
}

run(['read-tree', head]);
const ours = run(['ls-files', '-z'])
  .split('\0')
  .filter((f) => f && (isOurs(f) || f === '.claude/settings.json'));
dropFiles(ours);
console.log(`Removal check against ${base}: ${ours.length} file(s) of ours deleted from a copy`);

const changed = new Set(run(['diff', '--name-only', '--no-renames', '--diff-filter=M', '-z', base, head]).split('\0'));
let passed = 0;
for (const { id, file } of seams.edits || []) {
  if (changed.has(file)) {
    const blob = run(['hash-object', '-w', '--stdin'], { input: withoutOrbit(file) }).trim();
    setFile(entry(head, file)[0], blob, file);
  }
}

const generated = (seams.generated || []).filter((f) => changed.has(f));
if (generate) {
  const copy = join(tmp, 'grafana');
  mkdirSync(copy);
  const inCopy = { cwd: copy, env: { ...env, GIT_DIR: git(['rev-parse', '--absolute-git-dir'], root), GIT_WORK_TREE: copy } };
  run(['checkout-index', '--all', '--index', '--quiet'], inCopy);
  try {
    execFileSync('make', ['gen-go'], { cwd: copy, stdio: ['ignore', 'ignore', 'inherit'] });
  } catch {
    console.log('✘ make gen-go fails without Orbit');
    process.exit(1);
  }
  run(['add', '--update'], inCopy);
} else {
  for (const f of generated) {
    const [mode, , id] = entry(base, f);
    setFile(mode, id, f);
    console.log(`○ ${f} not compared, needs --generate`);
  }
}

const left = run(['diff', '--cached', '--name-status', '--no-renames', base]).split('\n').filter(Boolean);
// No colon after a file name: setup-go's log matcher would show "x.go: text" as an error on GitHub.
for (const { id, file } of seams.edits || []) {
  if (changed.has(file) && !left.some((l) => l.endsWith(`\t${file}`))) {
    console.log(`✔ ${id} ${file} equals Grafana's without Orbit's lines`);
    passed++;
  }
}
const what = { A: 'not in Grafana', D: 'missing', M: 'changed' };
for (const l of left) {
  const [status, file] = l.split('\t');
  console.log(`✘ left behind, ${what[status] ?? status}: ${file}`);
  if (status === 'M') {
    const diff = run(['diff', '--cached', '--no-color', '--no-ext-diff', '-U0', base, '--', file]).split('\n');
    diff.filter((d) => /^[-+](?!--|\+\+)/.test(d)).slice(0, 10).forEach((d) => console.log(`    ${d}`));
  }
}
if (left.length) {
  console.log("Give Grafana's line back, or move the change into our folders and call it from a line that names orbit.");
}
const equals = generate || !generated.length ? `the copy equals ${base}` : `the copy equals ${base}, generated files not compared`;
console.log(`Result: ${passed + (left.length ? 0 : 1)} ✔ · ${left.length} ✘${left.length ? '' : ` (${equals})`}`);
process.exit(left.length ? 1 : 0);
