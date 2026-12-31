// Self-check of the S22 page logic and the C06 MenuSheet logic (decisions N6-N10 and the MenuSheet merge, 2026-11-20).
// Run by tools/lc_s22.py; exits non-zero on the first failure.
const assert = require('assert');
const fs = require('fs');
const timers = []; const focused = [];
global.setTimeout = (f) => { timers.push(f); return timers.length; };
global.clearTimeout = () => {};
global.document = { getElementById: (id) => ({ focus: () => focused.push(id) }), addEventListener: () => {}, removeEventListener: () => {}, querySelectorAll: () => [] };
class DCLogic { constructor(p) { this.props = p || {}; this.state = {}; } setState(x) { Object.assign(this.state, x); } }
const mock = fs.readFileSync(__dirname + '/mock.js', 'utf8').replace(/^\/\/.*$/gm, '');
const load = (f) => new Function('DCLogic', fs.readFileSync(__dirname + '/' + f, 'utf8').replace('/*MOCK*/', mock) + '\nreturn Component;')(DCLogic);
const Page = load('logic.js'); const Sheet = load('sheet.js');
const flush = () => { while (timers.length) timers.shift()(); };
const key = (k) => ({ key: k, stopped: false, preventDefault() {}, stopPropagation() { this.stopped = true; } });
// one key press that starts inside and goes outwards through the handlers, until one of them stops it
const press = (k, ...handlers) => { const e = key(k); handlers.forEach((h) => { if (!e.stopped) h(e); }); flush(); return e.stopped; };
const page = () => { timers.length = 0; focused.length = 0; const c = new Page({}); return { c, v: () => c.renderVals() }; };
// a sheet wired to a page, as S22 mounts it
const wired = (pg) => { const pv = pg.v(); return new Sheet({ app: pv.app, bm: pv.bm, loading: pv.loading, viewer: pv.viewer, appsOpen: pv.appsOpen,
  onPickApp: pv.pickApp, onToggle: pv.toggleBm, onOpen: pv.openPage, onClose: pv.closeMenu, onToggleApps: pv.toggleApps, anchored: true }); };

// page: Home, menu closed; Monitoring live on the shared bookmark set, never loading (N6, N7)
let t = page(); let v = t.v();
assert.ok(v.isHome && !v.menuOpen && !v.loading && v.mnStyle === '', 'starts on Home, menu closed, page sharp');
assert.deepEqual(v.dockBms.map((d) => d.label), ['Dashboards › Playlists', 'Dashboards › Library panels', 'Explore']);
t.c.pickApp('management'); assert.equal(t.v().loading, true, 'other apps show loading'); flush(); assert.equal(t.v().loading, false);
t.c.pickApp('monitoring'); assert.equal(t.v().loading, false, 'Monitoring never loads'); assert.equal(timers.length, 0);
t.v().toggleBm('monitoring/Dashboards/Snapshots'); assert.equal(t.v().dockBms.length, 4, 'one bookmark set for every app');

// N8: Esc (dock or sheet) and a click outside close the menu; focus returns to the Menu button
t = page(); t.v().toggleMenu(); assert.ok(t.v().menuOpen && t.v().dockOverlay === 'menu'); flush(); assert.equal(focused.pop(), 'ms-t0', 'focus enters the menu');
wired(t).renderVals().sheetKey(key('Escape')); flush(); assert.ok(!t.v().menuOpen); assert.equal(focused.pop(), 's22-menu');
t.v().toggleMenu(); t.v().sheetKey(key('Escape')); flush(); assert.ok(!t.v().menuOpen, 'Esc on the dock closes too'); assert.equal(focused.pop(), 's22-menu');
t.v().toggleMenu(); t.v().closeMenu(); flush(); assert.ok(!t.v().menuOpen); assert.equal(focused.pop(), 's22-menu');
t.v().toggleMenu(); wired(t).renderVals().sheetKey(key('a')); assert.ok(t.v().menuOpen, 'other keys do not close');

// DES-26: one Esc closes only the top layer. The app list first, then the menu; with nothing open the key goes on to Grafana
const esc = (pg) => { const pv = pg.v(); return pv.menuOpen ? press('Escape', wired(pg).renderVals().sheetKey, pv.sheetKey) : press('Escape', pv.sheetKey); };
t = page(); t.v().toggleMenu(); t.v().toggleApps(); flush(); assert.ok(t.v().menuOpen && t.v().appsOpen, 'the app list is open in the menu');
assert.ok(esc(t)); assert.ok(t.v().menuOpen && !t.v().appsOpen, 'the first Esc closes only the app list'); assert.equal(focused.pop(), 'ms-rsw');
assert.ok(esc(t)); assert.ok(!t.v().menuOpen, 'the second Esc closes the menu'); assert.equal(focused.pop(), 's22-menu');
assert.ok(!esc(t), 'with nothing open Esc is not stopped');
t = page(); t.v().toggleMenu(); t.v().toggleApps(); flush(); press('Escape', t.v().sheetKey); assert.ok(t.v().menuOpen && !t.v().appsOpen, 'the same order from the dock');
t = page(); t.v().toggleMenu(); t.v().toggleApps(); wired(t).renderVals().apps[1].pick(); flush(); assert.ok(t.v().menuOpen && !t.v().appsOpen && t.v().app === 'management'); assert.ok(focused.includes('ms-rsw'), 'picking an app keeps the focus in the menu');
// a layer is drawn a little after it opens: the focus waits for its element, gives up in the end, and never enters a layer that closed meanwhile
{ const byId = document.getElementById; let tries = 0; const late = (n) => { tries = 0; document.getElementById = (id) => { if (/^(ms-t0|bk-q)$/.test(id)) tries++; return /^(ms-t0|ms-rsw|bk-q)$/.test(id) && tries <= n ? null : byId(id); }; };
  late(5); t = page(); t.v().toggleMenu(); flush(); assert.equal(focused.pop(), 'ms-t0', 'focus enters a menu that is drawn late');
  late(5); t = page(); t.v().toggleAdd(); flush(); assert.equal(focused.pop(), 'bk-q', 'focus enters a popover that is drawn late');
  late(Infinity); t = page(); t.v().toggleMenu(); flush(); assert.equal(focused.length, 0, 'it stops looking when nothing is drawn');
  late(1); t = page(); t.v().toggleMenu(); timers.shift()(); t.c.setState({ menu: false }); flush(); assert.equal(focused.length, 0, 'a menu closed meanwhile gets no focus');
  document.getElementById = byId; }
t = page(); t.v().toggleSwitcher(); flush(); assert.ok(esc(t)); assert.equal(t.v().dockOverlay, 'none'); assert.equal(focused.pop(), 'dock-app');
{ const own = new Sheet({ appsOpen: true }); assert.ok(press('Escape', own.renderVals().sheetKey)); assert.ok(!own.renderVals().open, 'C06 on its own board closes its list'); assert.ok(!press('Escape', own.renderVals().sheetKey), 'and leaves the next Esc alone'); }

// N9: in the sheet, arrows only move the highlight and focus; a tile click opens the page, closes the menu, returns focus
t = page(); t.v().toggleMenu(); let s = wired(t); focused.length = 0;
s.renderVals().gridKey(key('ArrowRight')); flush(); assert.equal(s.state.focus, 1); assert.equal(focused.pop(), 'ms-t1');
s.renderVals().gridKey(key('ArrowLeft')); s.renderVals().gridKey(key('ArrowLeft')); assert.equal(s.state.focus, 0, 'clamped at the first tile');
assert.equal(t.c.state.opened, null, 'arrows never open a page');
s.renderVals().tiles[1].open(); flush(); v = t.v();
assert.ok(!v.menuOpen && v.isPage && v.crumbPage === 'Dashboards' && v.crumbSub === 'Snapshots', 'opening closes the menu'); assert.equal(focused.pop(), 's22-menu');

// B and the tile toggle write the page's bookmark set
t = page(); s = wired(t); s.renderVals().tiles[0].toggleBk(); assert.ok(!t.c.state.bm['monitoring/Dashboards/Playlists']);
s = wired(t); s.renderVals().gridKey(key('b')); assert.ok(t.c.state.bm['monitoring/Dashboards/Playlists'], 'B toggles the highlighted tile');

// merge decisions: a page without sub pages shows a notice; the app list holds the selector apps; apps show their icon
s = new Sheet({}); s.renderVals().pages[1].pick(); v = s.renderVals();
assert.ok(v.noticePage && v.tiles.length === 0, 'Explore shows a notice'); assert.equal(v.footDesc, 'Query and inspect your data without a dashboard');
v.togglePg(); assert.ok(!s.state.bm['monitoring/Explore'], 'the page bookmark still works');
assert.deepEqual(v.apps.map((a) => a.name), ['Monitoring', 'Management', 'Maintenance']); assert.equal(v.selCount, 3);
assert.ok(v.tic === 'heart-rate' && v.apps.every((a) => a.tic), 'apps with an icon show it');
v = new Sheet({ page: 'Drilldown' }).renderVals(); assert.ok(v.tiles.length === 4 && !v.tilesNote, 'a static screen can name the page; every sub page is drawn');
assert.ok(new Sheet({ appsOpen: true }).renderVals().open, 'a static screen can open the app list');

// N10: an app with no pages yet says so; a viewer (mock role) gets no Continue setup and no Administration
// BUG-144: C17's menu switch takes the app out of the menu's Apps list, and back
{ const q = page(); const names = () => new Sheet({ appsOpen: true, appOff: q.v().appOff }).renderVals().apps.map((x) => x.name);
  assert.ok(names().includes('Management')); q.v().toggleAppOff('menu/management'); assert.ok(!names().includes('Management'));
  q.v().toggleAppOff('menu/management'); assert.ok(names().includes('Management')); }
v = new Sheet({ app: 'energy' }).renderVals(); assert.ok(v.empty && !v.hasPages && v.canSetup && v.tic === '' && v.appName === 'Energy', 'Energy: no pages yet, letter tile');
v = new Sheet({ app: 'energy', viewer: true }).renderVals(); assert.ok(v.cantSetup && !v.canSetup, 'Viewer: no Continue setup');
v = new Sheet({ viewer: true }).renderVals(); assert.ok(!v.pages.some((x) => x.label === 'Administration'), 'Viewer: Administration is hidden');
// S10: Administration's group tabs; tiles come from the open group, a group not drawn shows the note
s = new Sheet({ page: 'Administration' }); v = s.renderVals();
assert.deepEqual(v.groups.map((g) => g.label + ' ' + g.count), ['General 6', 'Plugins and data 2', 'Access 4']); assert.equal(v.subCount, 12);
assert.equal(v.tiles.length, 6); v.groups[2].pick(); v = s.renderVals(); assert.deepEqual(v.tiles.map((x) => x.label), ['Users', 'Teams', 'Service accounts', 'Authentication']);
v.tabKey(key('ArrowRight')); assert.equal(s.state.group, 0, 'arrows wrap around the tabs');

// C07 DockBookmarkAdd and the '+' overlay (S20): one overlay at a time, toggles write the page's set, a new bookmark lands in the dock
const Bk = load('bookmark.js');
t = page(); t.v().toggleAdd(); assert.equal(t.v().dockOverlay, 'bookmark'); t.v().toggleMenu(); assert.ok(t.v().menuOpen && t.v().dockOverlay === 'menu', 'the menu closes the popover');
t = page(); t.c.pickApp('management'); flush(); t.v().toggleAdd();
const bk = () => { const pv = t.v(); return new Bk({ app: pv.dockApp.id, bm: pv.bm, onToggle: pv.toggleBm, onClose: pv.toggleAdd, anchored: true }); };
v = bk().renderVals(); assert.equal(v.count, 2); assert.deepEqual(v.rows.map((r) => r.label), ['Overview', 'Line status', 'Shifts', 'Alarms', 'Reports', '3D view']);
v.rows[2].toggle(); assert.ok(t.c.state.bm['management/Overview/Shifts']); assert.ok(t.v().dockBms.some((d) => d.label === 'Overview › Shifts' && d.fresh), 'lands in the dock');
flush(); assert.ok(!t.v().dockBms.some((d) => d.fresh), 'the landing mark clears');
v = bk().renderVals(); focused.length = 0; assert.ok(press('Escape', v.key, t.v().sheetKey)); assert.equal(t.v().dockOverlay, 'none', 'Esc closes the popover'); assert.deepEqual(focused, ['dock-add'], 'focus returns to the + slot');
t.v().toggleAdd(); flush(); assert.equal(focused.pop(), 'bk-q', 'opening it puts the focus in the search field'); t.v().toggleAdd();
assert.ok(!press('Escape', new Bk({}).renderVals().key), 'C07 on its own board has nothing to close');
{ const Pages = load('dockpages.js'); global.window = global.window || {}; const dp = new Pages({}); dp.renderVals().toggleApp(); assert.ok(dp.renderVals().appOpen); focused.length = 0;
  assert.ok(press('Escape', dp.renderVals().appKey)); assert.ok(!dp.renderVals().appOpen, 'C08: Esc closes the app filter'); assert.equal(focused.pop(), 'dp-app'); assert.ok(!press('Escape', dp.renderVals().appKey)); }
['management/Overview', 'management/Reports', 'management/3D view'].forEach((k) => t.v().toggleBm(k));
v = bk().renderVals(); assert.ok(v.full && v.count === 6); assert.equal(v.rows[3].label, 'Alarms'); v.rows[3].toggle(); assert.ok(!t.c.state.bm['management/Overview/Alarms'], 'a full dock adds nothing');
const b = new Bk({}); b.setState({ q: 'week' }); v = b.renderVals(); assert.deepEqual(v.rows.map((r) => r.ctx + '|' + r.label), ['Reports|Weekly'], 'search is flat with the page name');
// one mock for every board (S11 merged): Settings is bookmarked but kept out of the dock; Quality is outside the selector
t = page(); v = t.v(); assert.ok(t.c.state.bm['monitoring/Administration/Settings'] && !v.dockBms.some((d) => /Settings/.test(d.label)), 'a hidden bookmark stays out of the dock');
assert.equal(new Sheet({}).renderVals().bmCount, 4, 'the menu counts every bookmark of the app');
v = new Bk({ app: 'monitoring' }).renderVals(); assert.equal(v.count, 3, 'the popover counts dock places, not hidden bookmarks');
// S11 bookmarks page: C08 view, C09 card, C10 panel, C11 preview on the shared mock; S11 wires them to the page's bookmark state
global.window = {};
const View = load('dockpages.js'); const Card = load('pagecard.js'); const Panel = load('pagepanel.js'); const Prev = load('dockpreview.js');
v = new View({}).renderVals(); assert.deepEqual(v.segs.map((x) => x.label), ['All 52', 'Bookmarked 8', 'Available 44']);
assert.deepEqual(v.items.filter((x) => x.isHead).map((x) => x.name), ['Monitoring', 'Management', 'Maintenance'], 'apps that are not enabled have no pages (Quality: review required)');
assert.ok(/4 bookmarked · 3 of 6 in the dock$/.test(v.items[0].meta), 'Settings is bookmarked, not in the dock');
v = new Card({}).renderVals().c; assert.ok(v.subsOpen && v.subsList.length === 5 && v.subText === '5 sub pages · 2 bookmarked');
v = new Card({ page: 'monitoring/Administration', expanded: true }).renderVals().c;
assert.deepEqual(v.subsList.filter((x) => x.isGrp).map((x) => x.name), ['General', 'Plugins and data', 'Access'], 'group names head their rows');
const pn = new Panel({ sel: 'monitoring/Administration/Settings' }); v = pn.renderVals().p;
assert.ok(v.bkStr === 'true' && v.dockStr === 'false' && v.menuPath === 'Monitoring › Administration › General › Settings');
v.toggleDock(); assert.equal(pn.renderVals().p.dockStr, 'true', 'Show in the dock works on its own board');
assert.deepEqual(new Prev({}).renderVals().dpGroups.map((g) => g.name + ' ' + g.count), ['Monitoring 3 in the dock', 'Management 2 in the dock', 'Maintenance 2 in the dock']);
t = page(); t.v().toggleHidden('monitoring/Administration/Settings'); assert.ok(t.v().dockBms.some((d) => d.label === 'Administration › Settings'), 'S11: Show in the dock reaches the dock');
// S12 Apps page: C12 view, C13 card, C14 panel, C15 status chip, C16 lifecycle button (the status table as lc_compose.py injects it)
const ST = { notinit: { label: 'Not initialized', icon: 'notinit', tone: 'n', desc: 'd' }, review: { label: 'Review required', icon: 'review', tone: 'a', desc: 'd' },
  setupwip: { label: 'Setup in progress', icon: 'setupwip', tone: 'v', desc: 'd' }, enabled: { label: 'Enabled', icon: 'enabled', tone: 'k', desc: 'The app is available.' } };
const loadS = (f) => new Function('DCLogic', fs.readFileSync(__dirname + '/' + f, 'utf8').replace('/*MOCK*/', mock).replace('/*STATUS*/', 'const S = ' + JSON.stringify(ST) + ';') + '\nreturn Component;')(DCLogic);
const AV = loadS('appsview.js'); const AC = loadS('appcard.js'); const AP = loadS('apppanel.js'); const SC = loadS('statuschip.js'); const LB = loadS('lcbutton.js');
const av = new AV({}); v = av.renderVals(); assert.deepEqual(v.segs.map((x) => x.label), ['All 5', 'Enabled 2', 'Needs action 3']);
assert.deepEqual(v.cards.map((c) => c.id), ['management', 'maintenance', 'quality', 'energy', 'safety']); v.segs[2].pick(); assert.equal(av.renderVals().cards.length, 3, 'Needs action filters');
v.cards[0].select('quality'); assert.equal(av.renderVals().sel, 'quality', 'a card click selects it');
v = new AC({ app: 'energy' }).renderVals(); assert.ok(v.notEnabled && v.st === 'setupwip' && v.step === 3 && v.pages === '2 pages' && v.sub === 'v0.2.0 · discovered 08:52');
v = new AC({ app: 'management' }).renderVals(); assert.ok(v.enabled && v.hasUpd && v.places && v.pages === '3 pages');
v = new AP({}).renderVals(); assert.ok(v.hasTree && v.pagesMeta === '2 pages · 5 sub pages' && v.segs.every((x) => x.cls === 'lcd') && v.isNew);
assert.deepEqual(v.rows.map((r) => r.name), ['Work orders', 'Open', 'Planned', 'Closed', 'Downtime'], 'the first page with sub pages starts open');
v = new AP({ app: 'quality' }).renderVals(); assert.ok(v.noTree && v.segs[1].cls === 'lcc' && v.segs[0].cls === 'lcd' && v.status === 'Review required');
v = new SC({ kind: 'icon', status: 'review' }).renderVals(); assert.ok(v.isIcon && v.cls === 'lst g-a' && v.i_review && !v.i_enabled);
v = new LB({ status: 'setupwip' }).renderVals(); assert.ok(v.href === 'AppSetup.dc.html' && v.action === 'setup' && v.label === 'Continue setup' && !v.off);
v = new LB({ status: 'notinit' }).renderVals(); assert.ok(v.href === '' && v.action === 'init');
// S15 manage page: C17 view (shared bookmarks, owner 2026-11-21), C18 checks list, C19 version info
const MV = load('manageview.js'); const CL = load('checks.js'); const VI = load('versioninfo.js');
const mv = new MV({}); v = mv.renderVals(); assert.ok(v.name === 'Management' && v.bmText === '0 of 3 bookmarked' && v.p2.drStyle === '' && v.p0.drStyle === 'display:none');
assert.deepEqual([v.p0.who, v.p1.subs, v.p2.subs, v.p2.check], ['Viewer', 4, 'None', 'Warning']); v.p0.toggle(); assert.equal(mv.renderVals().bmText, '1 of 3 bookmarked', 'the table toggles the bookmark');
assert.deepEqual([v.nPages, v.nWarn, v.hdTab, v.hdSub], [3, 1, '1', 'acme-management-app · v0.1.0 ·']);  // C23 PageHeader draws the tabs
{ const m2 = new MV({}); m2.renderVals().hdGo(5); const h = m2.renderVals(); assert.ok(h.hdTab === '5' && h.show_check && !h.show_overview, 'a C23 tab opens its panel'); }
t = page(); const mw = new MV({ bm: t.v().bm, onToggle: t.v().toggleBm }); mw.renderVals().p2.toggle(); assert.ok(t.c.state.bm['management/3D view'], 'S15 writes the shared bookmarks');
v = new CL({}).renderVals(); assert.deepEqual(v.sums.map((x) => x.text), ['4 passed', '1 warning', '0 failed']); assert.ok(v.summary && !v.rows[4].hasFix && v.rows[4].fixText && v.rows[4].cls === 'ck warn' && v.lastRun === 'Last run today 09:14' && v.runIcon);
// BUG-144: a fix is a button only where the host can open it
{ let got = ''; const w = new CL({ fixes: 'Show', onFix: (x) => { got = x; } }).renderVals().rows[4]; assert.ok(w.hasFix && !w.fixText); w.doFix(); assert.equal(got, 'Show'); }
v = new CL({ checks: [{ st: 'fail', t: 'x', d: 'y' }] }).renderVals(); assert.ok(!v.summary && v.rows[0].icls === 'ci fail' && !v.rows[0].hasSrc);
v = new VI({}).renderVals(); assert.ok(v.hasUpd && v.upd === '0.1.1' && v.prev === '0.0.9 → 0.1.0' && v.needs === '>=13.0.0 <14');
// C20 AppLifecycleView in three modes; their check lists through C18 (S18 shows only the states that occur, with not-run rows)
const LV = load('lifecycle.js'); v = new LV({ mode: 'update' }).renderVals(); assert.ok(v.isUpdate && !v.isReview && v.update.checks.length === 6 && v.update.last === 'Rechecked 07:05');
v = new LV({}).renderVals(); assert.ok(v.isReview && v.review.run === 'Run again');
v = new CL({ checks: v.review.checks, summary: true, lastRun: v.review.last, runLabel: v.review.run }).renderVals();
assert.deepEqual(v.sums.map((x) => x.text), ['6 passed', '1 warning', '1 not available']); assert.ok(!v.runIcon && v.rows[5].icls === 'ci idle' && v.rows[5].label === 'Not run');
assert.equal(new LV({ mode: 'setup' }).renderVals().setup.checks.filter((c) => c.st === 'idle').length, 4);
// DES-145: Energy from setup to Enabled, then in the cards, the menu and the dock
{ const tick = () => { const q = timers.splice(0); q.forEach((f) => f()); }; let on = null;
  const c = new LV({ mode: 'setup', onEnable: (id, look) => { on = { [id]: look }; } }); const r = () => c.renderVals();
  assert.ok(r().dsBad && r().enOff && r().s3.num && r().s5.lock); r().enable(); assert.ok(r().s5.lock, 'Enable waits for validation');
  r().validate(); assert.equal(r().s4.txt, 'Running'); tick(); assert.ok(r().s4.txt === '1 problem' && r().suChecks.find((x) => x.t === 'Connections').st === 'fail' && r().enOff, 'no data source: validation fails');
  r().ds.toggle(); assert.equal(r().ds.exp, 'true'); r().ds.opts[0].pick(); assert.ok(r().dsOk && r().ds.exp === 'false'); r().c0.pick();
  r().validate(); tick(); assert.ok(r().s3.done && r().s4.done && !r().enOff && !r().showCfg); r().enable(); assert.ok(!on && r().s6.txt === 'Running'); tick();
  assert.ok(r().suDone && r().suSt === 'enabled' && on.energy.ac === '#58cfec');
  const ac = new AC({ app: 'energy', live: on }).renderVals(); assert.ok(ac.enabled && ac.pages === '2 pages' && ac.st === 'enabled');
  assert.ok(new Sheet({ appsOpen: true, live: on }).renderVals().apps.some((x) => x.name === 'Energy') && !new Sheet({ appsOpen: true }).renderVals().apps.some((x) => x.name === 'Energy'));
  const g = page(); g.v().enableApp('energy', on.energy); g.v().pickApp('energy'); assert.equal(g.v().dockApp.ac, '#58cfec');
  const u = new LV({ mode: 'update' }); const ur = () => u.renderVals(); ur().accept(); assert.ok(ur().uSetup && ur().isUpdate); ur().uValidate(); tick(); assert.equal(ur().u4.txt, '1 problem');
  ur().uds.opts[1].pick(); ur().uValidate(); tick(); assert.equal(ur().u6.txt, 'Running'); tick(); assert.equal(ur().upSt, 'enabled'); }
// S23 prototype routing: the dock, the app switcher and the views' buttons open the views in place, one at a time
t = page(); v = t.v(); assert.ok(v.vHome && v.dockSel === 'home');
v.navigate('dashboards'); assert.ok(t.v().vDash && t.v().dockSel === 'dashboards'); t.v().navigate('bookmarks'); assert.ok(t.v().vBm);
t.v().toggleSwitcher(); assert.equal(t.v().dockOverlay, 'apps'); t.v().appsPage(); v = t.v(); assert.ok(v.vApps && v.dockOverlay === 'none' && v.viewCrumb === 'Apps');
v.manage('management'); v = t.v(); assert.ok(v.vManage && v.viewApp === 'management' && v.viewSub === 'Management');
v.step('energy'); assert.ok(t.v().vLife && t.v().lcMode === 'setup'); t.v().step('quality'); assert.equal(t.v().lcMode, 'review');
t.v().toggleMenu(); t.v().openPage('management', 'Reports', 'Daily'); flush(); assert.ok(t.v().vPage && !t.v().vLife && t.v().crumbSub === 'Daily');
// the switcher picks an app and the dock's bookmarks follow it; a dock bookmark opens its page from any view
t = page(); assert.deepEqual(t.v().dockBms.map((b) => b.icon), ['pl', 'lp', 'ex']); t.v().toggleSwitcher(); t.c.pickApp('maintenance'); flush(); v = t.v();
assert.ok(v.dockOverlay === 'none' && v.dockApp.id === 'maintenance' && v.dockBms.length && v.dockBms.every((b) => b.app === 'maintenance'));
v.appsPage(); t.v().navigate('bookmark', t.v().dockBms[0]); v = t.v(); assert.ok(v.vPage && v.crumbApp === 'Maintenance', 'bookmark opens its page');
t.v().navigate('alerting'); assert.ok(t.v().vPage && t.v().crumbPage === 'Alerting');
t.c.pickApp('monitoring'); t.v().toggleBm('monitoring/Drilldown'); assert.equal(t.v().dockBms.find((b) => b.page === 'Drilldown').icon, 'drill', 'Grafana pages keep their own icon');
// DES-131: the TopBar logo (Grafana's HomeLogo) opens Home from every view and closes every overlay
for (const open of [(x) => x.navigate('dashboards'), (x) => x.appsPage(), (x) => x.manage('maintenance'), (x) => x.step('maintenance'), (x) => x.navigate('bookmarks'), (x) => x.navigate('alerting')]) {
  for (const ov of [null, 'toggleMenu', 'toggleSwitcher', 'toggleAdd']) {
    t = page(); open(t.v()); if (ov) t.v()[ov](); t.v().goHome(); flush(); v = t.v();
    assert.ok(v.vHome && v.isHome && !v.vPage && !v.vDash && !v.vApps && !v.vManage && !v.vLife && !v.vBm, 'logo opens Home');
    assert.ok(!v.menuOpen && !v.appsOpen && v.dockOverlay === 'none' && v.dockSel === 'home' && v.viewCrumb === '' && !v.hasViewSub, 'Home, overlays closed');
  }
}
console.log('s22 logic ok');
