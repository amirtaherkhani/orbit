class Component extends DCLogic {
// AppLifecycleView (R10, R12): one page per app (/apps/<id>/setup) from Not initialized to Enabled in six steps. One component in three
// modes (owner, 2026-11-21): 'review' (S18, Quality's review), 'setup' (S16, Energy's setup), 'update' (S21, Maintenance after an update
// to 0.4.0). The step list (LifecycleStepper) is part of it: the current step's content sits inside the list, which a child component
// cannot hold. It mounts C15 StatusChip, C16 LifecycleActionButton and C18 ChecksList.
// Setup walks setup > validating > failed or ready > migrating > done; update walks review > setup > validating > failed or migrating >
// done (DES-145). onEnable(id, { ac, bg }) tells the page that the app is on.
// shortcut: Accept in review mode opens Energy's setup, also for Quality. Data-driven text comes when a second app needs the walk.
/*MOCK*/
later(next, then) { clearTimeout(this.lcTimer); this.lcTimer = setTimeout(() => { this.setState(next); if (then) then(); }, 900); }
renderVals() {
const p = this.props; const s = this.state; const A = this.apps(); const given = ['review', 'setup', 'update'].indexOf(p.mode) >= 0 ? p.mode : 'review';
// Accept moves on to Setup; a new mode from the page starts over
const mode = s.from === given ? s.mode : given; const stage = s.stage || 'setup'; const us = s.us || 'review'; const val = s.val || {};
// class names spelled out, so the board keeps their rules
const CLS = { done: 'sp done', cur: 'sp cur', lock: 'sp lock' }; const PILL = { done: 'pill sd', cur: 'pill sp2', lock: 'pill sw2', fail: 'pill sf', todo: 'pill st2' };
const step = (st, txt, tone) => ({ cls: CLS[st], done: st === 'done', num: st !== 'done', lock: st === 'lock', pill: PILL[tone || st], txt });
const focus = (k) => { if (typeof document !== 'undefined') { const el = document.getElementById(k === 'ds' ? 'su-ds' : 'lc-' + k); if (el && el.focus) el.focus(); } };
const pick = (k, name, dflt, opts, hint) => ({ name, val: val[k] || dflt || hint, isOpen: s.open === k, exp: s.open === k ? 'true' : 'false', valStyle: val[k] || dflt ? '' : 'color:#8d939c',
toggle: () => this.setState({ open: s.open === k ? '' : k }), key: (e) => { if (e && e.key === 'Escape' && s.open === k) { this.setState({ open: '' }); focus(k); } },
opts: opts.map((o) => { const on = (val[k] || dflt) === o; return { label: o, sel: on ? 'true' : 'false',
style: 'display:block;width:100%;padding:6px 10px;border:0;border-radius:4px;text-align:left;white-space:nowrap;color:#eceef1;font:400 14px/20px Inter,Helvetica,Arial,sans-serif;background:' + (on ? '#262a31' : 'transparent'),
pick: () => { this.setState({ val: Object.assign({}, val, { [k]: o }), open: '', saved: false, conn: k === 'ds' ? '' : s.conn }); focus(k); } }; }) });
const ROLE = ['No access', 'View', 'Edit', 'Admin']; const WHO = ['Viewer and above', 'Editor and above', 'Energy leads', 'Admin only']; const DS = ['Prometheus', 'PostgreSQL', 'InfluxDB'];
const ds = pick('ds', 'Meter data source', '', DS, 'Choose a data source'); const has = !!val.ds; ds.cls = has ? 'fi sel' : 'fi sel bad'; ds.bad = has ? 'false' : 'true';
const COL = [['#58cfec', '#1d353f'], ['#e0b46a', '#2f2819'], ['#5794f2', '#17233b'], ['#b877d9', '#2a1d33'], ['#f2cc0c', '#2b2710'], ['#73bf69', '#1b2a1d'], ['#ff9830', '#2e2417']];
const ci = s.col === undefined ? 4 : s.col; const [ac, bg] = COL[ci]; const ICON = [['bolt', 'Bolt'], ['graph-bar', 'Bar chart'], ['building', 'Building'], ['monitor', 'Monitor']]; const ii = s.icon || 0;
const sw = {}; COL.forEach((c, n) => { sw['c' + n] = { on: n === ci ? 'true' : 'false', cls: n === ci ? 'swb on' : 'swb', pick: () => this.setState({ col: n, saved: false }) }; });
// setup: the six steps
const busy = stage === 'validating'; const past = ['ready', 'migrating', 'done'].indexOf(stage) >= 0; const bad = stage === 'failed' && !has;
const run = { validating: 'Running…', ready: 'Passed.', migrating: 'Passed.', done: 'Passed.' };
const suChecks = A.energy.lc.setup.checks.map((c) => (stage === 'setup' ? c : busy ? Object.assign({}, c, { d: run.validating })
: c.t === 'Connections' && !past ? Object.assign({}, c, { st: 'fail', d: 'Meter data source is not set.' }) : Object.assign({}, c, { st: 'ok', d: 'Passed.' })));
const N = { setup: 3, validating: 4, failed: 3, ready: 5, migrating: 6 }; const T = { 3: 'Setup', 4: 'Validate setup', 5: 'Enable', 6: 'Migrate' };
// update: the steps the update opens again
const uBusy = us === 'validating'; const uPast = us === 'migrating' || us === 'done'; const UN = { review: 2, setup: 3, failed: 3, validating: 4, migrating: 6 };
const uds = pick('uds', 'Spare parts data source', '', DS, 'Choose a data source');
return Object.assign(sw, { accept: () => (mode === 'update' ? this.setState({ us: 'setup' }) : this.setState({ from: given, mode: 'setup' })), isReview: mode === 'review', isSetup: mode === 'setup', isUpdate: mode === 'update',
review: A.quality.lc.review, setup: A.energy.lc.setup, update: A.maintenance.lc.update,
a0: pick('a0', 'Access for Viewer', 'View', ROLE), a1: pick('a1', 'Access for Editor', 'View', ROLE), a2: pick('a2', 'Access for Energy leads', 'Edit', ROLE), a3: pick('a3', 'Access for Admin', 'Admin', ROLE), a4: pick('a4', 'Access for the added team', 'View', ROLE),
p0: pick('p0', 'Who can open Usage by site', WHO[0], WHO), p1: pick('p1', 'Who can open By machine', WHO[0], WHO), p2: pick('p2', 'Who can open Shift usage', WHO[1], WHO), p3: pick('p3', 'Who can open Top users', WHO[2], WHO),
tm: pick('tm', 'Teams', '', ['Operators', 'Maintenance crew'], ''), tmLabel: val.tm ? 'Change the added team' : 'Add a team or user', teamRow: val.tm ? '' : 'display:none',
ds, dsBad: !has, dsOk: has, dsPill: has ? PILL.done : PILL.fail, dsTxt: has ? 'Done' : '1 problem', connBusy: s.conn === 'busy' ? 'true' : 'false', connTxt: { busy: 'Testing…', ok: 'Connected.' }[s.conn] || 'Not tested yet.',
testConn: () => { this.setState({ conn: 'busy' }); clearTimeout(this.connTimer); this.connTimer = setTimeout(() => this.setState({ conn: 'ok' }), 900); },
tileStyle: 'display:grid;place-items:center;flex:none;width:40px;height:40px;border-radius:12px;background:' + bg + ';color:' + ac, lookIcon: ICON[ii][0], iconTxt: s.icon === undefined ? '' : ICON[ii][1], nextIcon: () => this.setState({ icon: (ii + 1) % ICON.length, saved: false }),
showCfg: !past, save: () => this.setState({ saved: true }), savedTxt: (s.saved ? 'Saved. ' : '') + (has ? '6 of 6 sections are complete.' : '5 of 6 sections are complete.'),
valLabel: busy ? 'Validating…' : 'Save and validate', validate: () => { if (busy) return; this.setState({ stage: 'validating', saved: true, open: '' }); this.later({ stage: has ? 'ready' : 'failed' }); },
enOff: stage !== 'ready', enable: () => { if (stage !== 'ready') return; this.setState({ stage: 'migrating' }); this.later({ stage: 'done' }, () => { if (p.onEnable) p.onEnable('energy', { ac, bg }); }); },
s3: past ? step('done', 'Done') : step('cur', 'In progress'), s4: past ? step('done', 'Passed') : busy ? step('cur', 'Running') : bad ? step('cur', '1 problem', 'fail') : step('lock', 'After setup'),
s5: stage === 'ready' ? step('cur', 'Ready') : past ? step('done', 'Enabled') : step('lock', 'After validation'), s6: stage === 'done' ? step('done', 'Passed') : stage === 'migrating' ? step('cur', 'Running') : step('lock', '1 pending'),
suChecks, suAc: ac, suBg: bg, suDone: stage === 'done', suSt: { ready: 'ready', migrating: 'migrate', done: 'enabled' }[stage] || 'setupwip', suSub2: stage === 'done' ? '· All six steps are done' : '· Step ' + N[stage] + ' of 6: ' + T[N[stage]],
suNote: { ready: 'Setup is valid. Enable the app to run its migration.', migrating: 'Maintenance mode: only Org Admins can open the app until the migration passes.', done: 'The app is enabled. Users with access can open it.' }[stage]
|| (has ? 'Setup has started. Every section is complete.' : 'Setup has started. One section still needs input before validation can pass.'),
uReview: us === 'review', uSetup: us === 'setup' || us === 'failed' || uBusy, ucal: pick('ucal', 'Who can open Calendar', 'Viewer and above', ['Viewer and above', 'Editor and above', 'Admin only']), uds,
uValLabel: uBusy ? 'Validating…' : 'Save and validate', uTxt: us === 'failed' && !val.uds ? 'Choose the Spare parts data source first.' : val.uds ? 'Both new items are set.' : '1 of 2 new items is set.',
uValidate: () => { if (uBusy) return; this.setState({ us: 'validating', open: '' }); this.later({ us: val.uds ? 'migrating' : 'failed' }, () => { if (val.uds) this.later({ us: 'done' }); }); },
u2: us === 'review' ? step('cur', 'Review required', 'todo') : step('done', 'Accepted'), u3: us === 'review' ? step('lock', 'After review') : uPast ? step('done', 'Done') : step('cur', 'In progress'),
u4: uPast ? step('done', 'Passed') : uBusy ? step('cur', 'Running') : us === 'failed' ? step('cur', '1 problem', 'fail') : step('lock', 'After setup'), u5txt: us === 'done' ? 'Enabled' : 'Enabled · maintenance',
u6: us === 'done' ? step('done', 'Schema 4') : us === 'migrating' ? step('cur', 'Running') : step('lock', 'Schema 3 → 4'),
upSt: { review: 'review', migrating: 'migrate', done: 'enabled' }[us] || 'setupwip', upSub2: us === 'done' ? '· All six steps are done' : '· Step ' + UN[us] + ' of 6: ' + (us === 'review' ? 'Review' : T[UN[us]]),
upNote: us === 'done' ? 'The update is finished. Maintenance mode has ended.' : 'The update needs an administrator. The app is in maintenance mode until the update is accepted, set up and migrated.',
upWho: us === 'done' ? 'Everyone with access to the app.' : 'Org Admins only. Other users do not see it in the menu, the dock or the app switcher until maintenance mode ends.',
rootStyle: 'display:flex;flex-direction:column;gap:12px;min-width:0' + (p.embedded ? '' : ";padding:24px;color:#eceef1;font:400 14px/22px 'Inter','Helvetica','Arial',sans-serif") });
}
}
