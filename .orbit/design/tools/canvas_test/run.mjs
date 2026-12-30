#!/usr/bin/env node
// Headless click test for design canvas boards (OPS-134). Loads a *.dc.html board in jsdom with the
// Design type's runtime, presses real buttons and compares what the screen shows. No network: only
// local files load. It checks wiring, not looks: the owner's look check in a real browser still applies.
//
// Usage (from the repository root):
//   node .orbit/design/tools/canvas_test/run.mjs sweep <board> [options]          report only, exit 0
//   node .orbit/design/tools/canvas_test/run.mjs flow <board> <flow.json> [options] exit 1 if a path breaks
// Options:
//   --runtime <file>  the Design type's artifact-type/dc-runtime.js (default: $ORBIT_DC_RUNTIME,
//                     then ~/.cache/orbit/dc-runtime.js). Never commit it: it is not ours to publish.
//   --dir <folder>    where the boards are (default: .orbit/published/design/project)
// Exit codes: 0 ok, 1 a flow path failed, 2 setup problem (missing runtime, board, jsdom or flow file).
import { readFileSync, existsSync } from 'node:fs';
import { join, resolve, dirname, basename, sep } from 'node:path';
import { homedir } from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, '../../../..');
const usage = 'Usage: run.mjs sweep <board> | flow <board> <flow.json>  [--runtime <file>] [--dir <folder>]';

function fail(msg) {
  console.error(`⊘ ${msg}`);
  process.exit(2);
}

function parseArgs(argv) {
  const opts = { runtime: process.env.ORBIT_DC_RUNTIME || join(homedir(), '.cache/orbit/dc-runtime.js'), dir: join(repo, '.orbit/published/design/project') };
  const pos = [];
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === '--runtime' || argv[i] === '--dir') {
      if (!argv[i + 1]) fail(`${argv[i]} needs a value. ${usage}`);
      opts[argv[i].slice(2)] = resolve(argv[++i]);
    } else pos.push(argv[i]);
  }
  const [mode, board, flow] = pos;
  if (!['sweep', 'flow'].includes(mode) || !board || (mode === 'flow' && !flow)) fail(usage);
  return { ...opts, mode, board, flow: flow && resolve(flow) };
}

const args = parseArgs(process.argv.slice(2));
const boardPath = args.board.includes('/') ? resolve(args.board) : join(args.dir, args.board);
const siteDir = dirname(boardPath);
if (!existsSync(args.runtime)) fail(`No runtime at ${args.runtime}. A Claude session reads artifact-type/dc-runtime.js from the canvas artifact (read_file) and saves it there, outside the repository.`);
if (!existsSync(boardPath)) fail(`No board at ${boardPath}`);
if (args.flow && !existsSync(args.flow)) fail(`No flow file at ${args.flow}`);

let JSDOM, ResourceLoader, VirtualConsole;
try {
  ({ JSDOM, ResourceLoader, VirtualConsole } = await import('jsdom'));
} catch {
  fail(`jsdom is not installed. Run once: npm ci --prefix ${join('.orbit', 'design', 'tools', 'canvas_test')}`);
}

const runtime = readFileSync(args.runtime);
const boardHtml = readFileSync(boardPath, 'utf8');
const errors = [];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// Local files inside the board's folder only; the board's ./support.js is the runtime.
function localFile(url) {
  const u = new URL(url);
  if (u.protocol !== 'file:') return null;
  const p = fileURLToPath(u);
  if (basename(p) === 'support.js') return runtime;
  if (!(p + sep).startsWith(siteDir + sep) || !existsSync(p)) return null;
  return readFileSync(p);
}

class Loader extends ResourceLoader {
  fetch(url) {
    return Promise.resolve(localFile(url) ?? Buffer.from(''));
  }
}

// What the person sees: text outside script/style/template, plus open/pressed/selected states.
function snapshot(doc) {
  const out = [];
  const walk = (node) => {
    for (const c of node.childNodes) {
      if (c.nodeType === 3) out.push(c.data);
      else if (c.nodeType === 1 && !['SCRIPT', 'STYLE', 'TEMPLATE'].includes(c.tagName)) {
        for (const a of ['aria-expanded', 'aria-pressed', 'aria-checked', 'aria-selected', 'aria-current']) {
          if (c.hasAttribute(a)) out.push(`[${a}=${c.getAttribute(a)}]`);
        }
        walk(c);
      }
    }
  };
  walk(doc.body);
  return out.join(' ').replace(/\s+/g, ' ').trim();
}

async function boot() {
  const vc = new VirtualConsole();
  vc.on('error', (...a) => errors.push(a.map(String).join(' ').slice(0, 300)));
  vc.on('jsdomError', (e) => errors.push(String(e.message || e).slice(0, 300)));
  const dom = new JSDOM(boardHtml, {
    url: pathToFileURL(boardPath).href,
    runScripts: 'dangerously',
    resources: new Loader(),
    pretendToBeVisual: true,
    virtualConsole: vc,
    beforeParse(w) {
      w.fetch = async (u) => {
        const body = localFile(new URL(String(u), w.location.href).href);
        const text = body ? body.toString('utf8') : '';
        return { ok: !!body, status: body ? 200 : 404, text: async () => text, json: async () => JSON.parse(text) };
      };
      w.matchMedia ??= () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
      w.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} };
      w.IntersectionObserver ??= class { observe() {} unobserve() {} disconnect() {} };
    },
  });
  // Ready when there is a control and the screen has not changed for 300 ms (at most 6 s).
  let last = '';
  let stable = 0;
  for (let i = 0; i < 60 && stable < 3; i++) {
    await wait(100);
    const now = snapshot(dom.window.document);
    stable = now === last && dom.window.document.querySelector('button,[role=button],a[href]') ? stable + 1 : 0;
    last = now;
  }
  return dom;
}

const CONTROLS = 'button,[role=button],a[href],input[type=search]';
const label = (el) => (el.getAttribute('aria-label') || el.getAttribute('title') || el.textContent).replace(/\s+/g, ' ').trim();

// Controls by name; a repeated name gets "#2", "#3" in page order.
function controls(doc) {
  const seen = {};
  return [...doc.querySelectorAll(CONTROLS)].map((el) => {
    const l = label(el) || '(no name)';
    seen[l] = (seen[l] || 0) + 1;
    return { el, name: seen[l] > 1 ? `${l} #${seen[l]}` : l };
  });
}

function find(doc, step) {
  if (typeof step === 'string') return controls(doc).find((c) => c.name === step)?.el;
  if (step.css) return doc.querySelector(step.css);
  return null;
}

// Typing: the native setter plus an input event, so that the runtime sees the change as it does from a person.
async function type(el, dom, text) {
  Object.getOwnPropertyDescriptor(dom.window.HTMLInputElement.prototype, 'value').set.call(el, text);
  el.dispatchEvent(new dom.window.Event('input', { bubbles: true }));
  await wait(150);
}

// jsdom cannot open another page, so a followed link is checked instead: its board must exist. Returns the target, or null.
async function click(el, dom) {
  let target = null;
  const follow = (e) => {
    const a = e.target.closest('a[href]');
    if (!a || e.defaultPrevented || a.href.split('#')[0] === dom.window.location.href.split('#')[0]) return;
    e.preventDefault();
    target = a.getAttribute('href');
    if (a.protocol === 'file:' && !localFile(a.href)) errors.push(`Link to a missing file: ${target}`);
  };
  // added last on the window, so the board's own handlers run first
  dom.window.addEventListener('click', follow);
  el.dispatchEvent(new dom.window.MouseEvent('click', { bubbles: true, cancelable: true }));
  dom.window.removeEventListener('click', follow);
  await wait(150);
  return target;
}

// A key press on the control that has the focus, as in a browser. Returns true when a board stopped it: otherwise the key
// reaches the window, where Grafana's own shortcuts listen.
async function press(dom, key) {
  const w = dom.window;
  let reached = false;
  const seen = () => { reached = true; };
  w.addEventListener('keydown', seen);
  const el = w.document.activeElement || w.document.body;
  el.dispatchEvent(new w.KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
  w.removeEventListener('keydown', seen);
  el.dispatchEvent(new w.KeyboardEvent('keyup', { key, bubbles: true, cancelable: true }));
  await wait(150);
  return !reached;
}

async function sweep() {
  const start = Date.now();
  const d0 = await boot();
  const names = controls(d0.window.document).map((c) => c.name);
  d0.window.close();
  const works = [];
  const dead = [];
  const links = [];
  for (const name of names) {
    const dom = await boot();
    const doc = dom.window.document;
    const before = snapshot(doc);
    const el = controls(doc).find((c) => c.name === name)?.el;
    // a search field works when text that matches nothing changes the screen
    const target = el && (await (el.matches('input[type=search]') ? type(el, dom, 'zzzz') : click(el, dom)));
    if (target) links.push(`${name} → ${target}`);
    else (el && snapshot(doc) !== before ? works : dead).push(name);
    dom.window.close();
  }
  console.log(`${basename(boardPath)}: ${names.length} controls on the first screen (${((Date.now() - start) / 1000).toFixed(1)} s)`);
  console.log(`✔ Works (${works.length}): ${works.join(' | ') || 'none'}`);
  if (links.length) console.log(`→ Links (${links.length}): ${links.join(' | ')}`);
  console.log(`? Does nothing (${dead.length}): ${dead.join(' | ') || 'none'}`);
  reportErrors();
}

// A flow file: { "paths": [ { "name": "...", "do": [ "Button name", { "css": "selector" }, { "css": "selector", "type": "text" }, { "wait": 1000 }, { "expect": "start" | "changed" },
//   { "key": "Escape", "stops": true }, { "focus": "selector" }, { "see": "selector" }, { "gone": "selector" } ] } ] }
// "key" goes to the focused control; "stops" (optional) says whether a board must stop it. "focus", "see" and "gone" only check.
// In a path that uses "key" or "focus", a click also moves the focus, as in a browser.
async function flow() {
  let spec;
  try {
    spec = JSON.parse(readFileSync(args.flow, 'utf8'));
  } catch (e) {
    fail(`Cannot read ${args.flow}: ${e.message}`);
  }
  if (!Array.isArray(spec.paths) || !spec.paths.length) fail(`${args.flow} has no "paths"`);
  let pass = 0;
  let failed = 0;
  for (const path of spec.paths) {
    const dom = await boot();
    const doc = dom.window.document;
    const startScreen = snapshot(doc);
    let problem = null;
    const keys = path.do.some((s) => s.key || s.focus);
    for (const [i, step] of path.do.entries()) {
      if (step && step.wait) await wait(step.wait);
      else if (step && step.expect) {
        const now = snapshot(doc);
        if (step.expect === 'start' && now !== startScreen) problem = `step ${i + 1}: expected the first screen, got another one`;
        else if (step.expect === 'changed' && now === startScreen) problem = `step ${i + 1}: expected the screen to change, it did not`;
        else if (!['start', 'changed'].includes(step.expect)) problem = `step ${i + 1}: unknown expect "${step.expect}"`;
      } else if (step && step.key) {
        const stopped = await press(dom, step.key);
        if (step.stops !== undefined && stopped !== step.stops) problem = `step ${i + 1}: ${step.key} was ${stopped ? '' : 'not '}stopped by the board`;
      } else if (step && step.focus) {
        if (!doc.activeElement?.matches(step.focus)) problem = `step ${i + 1}: expected the focus on ${step.focus}, it is on "${label(doc.activeElement || doc.body).slice(0, 60)}"`;
      } else if (step && (step.see || step.gone)) {
        if (!doc.querySelector(step.see || step.gone) === !!step.see) problem = `step ${i + 1}: ${step.see || step.gone} is ${step.see ? 'missing' : 'still there'}`;
      } else {
        const el = find(doc, step);
        if (el && keys) el.focus();
        if (el) await (step.type === undefined ? click(el, dom) : type(el, dom, step.type));
        else problem = `step ${i + 1}: cannot find ${JSON.stringify(step)}`;
      }
      if (problem) break;
    }
    problem ? failed++ : pass++;
    console.log(problem ? `✘ ${path.name}: ${problem}` : `✔ ${path.name}`);
    dom.window.close();
  }
  console.log(`Result: ${pass} ✔ · ${failed} ✘`);
  reportErrors();
  process.exit(failed ? 1 : 0);
}

function reportErrors() {
  const unique = [...new Set(errors)];
  console.log(`${unique.length ? '!!' : '✔'} Runtime errors: ${unique.length}`);
  unique.slice(0, 10).forEach((e) => console.log(`  ${e}`));
}

await (args.mode === 'sweep' ? sweep() : flow());
process.exit(0);
