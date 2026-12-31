class Component extends DCLogic {
// MenuSheet (R08, R09, R12). The shared state comes from props: app (useActiveApp), bm (useBookmarks), loading, appsOpen, viewer.
// The sheet itself keeps only the current page and the highlighted tile. Without the callbacks (on its own board or on a static
// screen) it keeps the shared state too, so every board works on its own.
constructor(props) { super(props); this.state = {}; }
/*MOCK*/
focusEl(id) {
if (typeof document === 'undefined') return;
setTimeout(() => { const el = document.getElementById(id); if (el) el.focus(); }, 0);
}
renderVals() {
const p = this.props; const A = this.liveApps(p.live);
const app = (p.onPickApp ? p.app : this.state.app || p.app) || 'monitoring';
const bm = (p.onToggle ? p.bm : this.state.bm || p.bm) || this.mockBookmarks();
const appsOpen = p.onToggleApps ? !!p.appsOpen : (this.state.apps === undefined ? !!p.appsOpen : this.state.apps);
const viewer = !!p.viewer; const loading = !!p.loading; const cur = A[app];
const shown = cur.pages.filter((x) => !(viewer && x.adm));
if (this.seenApp !== app) {  // a new app starts on its first page, or on the page a static screen names
this.seenApp = app; const ix = shown.findIndex((x) => x.n === p.page);
this.state.page = ix < 0 ? 0 : ix; this.state.group = 0; this.state.focus = p.focus ? +p.focus : 0;
}
const { page, group, focus } = this.state;
const ICONS = ['chart', 'doc', 'cube', 'list', 'clock', 'bell', 'r0', 'r1', 'r2', 'r3', 'r4', 'r5', 't0', 't1', 't2', 't3', 't4', 'a0', 'a1', 'a2', 'a3', 'a4', 'a5'];
const icon = (o, ic) => { ICONS.forEach((k) => { o['i_' + k] = ic === k; }); o.tic = this.tileIcon(ic); return o; };  // i_*: the rail; tic: C25 IconTile
const pg = shown[page];
const cnt = (x) => (x.subs ? x.subs.length : x.count);
const total = (x) => (x.groups ? x.groups.reduce((n, g) => n + cnt(g), 0) : cnt(x));
const src = pg && pg.groups ? pg.groups[group] : pg;  // tiles come from the open group tab (S10), or from the page itself
const vars = '--ac:' + cur.ac + ';--bg:' + cur.bg;
const flip = (k) => { if (p.onToggle) p.onToggle(k); else this.setState({ bm: Object.assign({}, bm, { [k]: !bm[k] }) }); };
const pickApp = (id) => { if (p.onPickApp) p.onPickApp(id); else this.setState({ app: id, apps: false }); this.focusEl('ms-rsw'); };
const toggleApps = () => { if (p.onToggleApps) p.onToggleApps(); else this.setState({ apps: !appsOpen }); };
const open = (sub) => { if (pg && p.onOpen) p.onOpen(app, pg.n, sub); };
const pages = shown.map((x, i) => icon({ label: x.n, count: total(x), hasSubs: !!x.groups || x.subs === null || x.subs.length > 0, vars,
cur: i === page ? 'true' : 'false', cls: i === page ? 'rn on acx' : 'rn', pick: () => this.setState({ page: i, group: 0, focus: 0 }) }, x.ic));
const isPage = !!pg && !pg.groups && pg.subs !== null && pg.subs.length === 0;
const subs = !src || src.subs === null || isPage ? [] : src.subs;
const pageKey = pg ? app + '/' + pg.n : ''; const pgOn = !!bm[pageKey];
const tiles = subs.map(({ n: label, ic, d: desc }, i) => { const k = pageKey + '/' + label; const on = !!bm[k];
return icon({ id: 'ms-t' + i, label, desc, vars, canBk: true, cls: i === focus ? 'mzt on acx' : 'mzt', cur: i === focus ? 'page' : 'false',
bk: on, notBk: !on, bkCls: on ? 'mzbk on' : 'mzbk', bkPressed: on ? 'true' : 'false', bkLabel: (on ? 'Remove ' : 'Add ') + label + (on ? ' from bookmarks' : ' to bookmarks'),
focus: () => { if (focus !== i) this.setState({ focus: i }); }, open: () => open(label), toggleBk: () => flip(k) }, ic); });
const appList = Object.keys(A).filter((id) => A[id].inSelector !== false && !(p.appOff || {})['menu/' + id]).map((id) => ({ name: A[id].name, sub: A[id].sub, tic: this.tileIcon(A[id].icon), tac: A[id].ac, tbg: A[id].bg, isNew: !!A[id].isNew, isSel: id === app,
cls: id === app ? 'mzo cur' : 'mzo', vars: '--bg:' + A[id].bg + ';--ac:' + A[id].ac, ckStyle: 'color:' + A[id].ac, pick: () => pickApp(id) }));
const ft = subs[focus];
const hasPages = cur.pages.length > 0;
const note = src && src.subs === null ? cnt(src) + ' sub pages. They are not drawn on this board.' : '';
const keyOf = (e) => (e && e.key) || '';
const stop = (e) => { if (e && e.preventDefault) e.preventDefault(); };
const groups = pg && pg.groups ? pg.groups.map((g, i) => ({ id: 'ms-g' + i, label: g.n, count: cnt(g), cls: i === group ? 'mzb on' : 'mzb',
sel: i === group ? 'true' : 'false', pick: () => this.setState({ group: i, focus: 0 }) })) : [];
return {
pos: p.anchored ? '' : 'position:relative;left:auto;bottom:auto;transform:none;margin:16px',
hasGroups: groups.length > 0, groups, selCount: appList.length, noticePage: isPage, apps: appList, pages, tiles, loading, ready: !loading,
open: appsOpen, openStr: appsOpen ? 'true' : 'false', toggle: toggleApps,
// Esc closes only the top layer (DES-26): the app list first, then the menu. It stops the key only when it closed something.
sheetKey: (e) => { if (keyOf(e) !== 'Escape' || !(appsOpen || p.onClose)) return; stop(e); if (e.stopPropagation) e.stopPropagation();
if (appsOpen) { toggleApps(); this.focusEl('ms-rsw'); } else p.onClose(); },
// arrows only move the highlight and the focus; opening is a click or Enter on the tile (N9)
gridKey: (e) => { const n = tiles.length; const k = keyOf(e); if (!n) return; let f = focus;
if (k === 'ArrowRight' || k === 'ArrowDown') f = Math.min(n - 1, focus + 1);
else if (k === 'ArrowLeft' || k === 'ArrowUp') f = Math.max(0, focus - 1);
else if (k === 'b' || k === 'B') { stop(e); tiles[focus].toggleBk(); return; }
else return;
stop(e); this.setState({ focus: f }); this.focusEl('ms-t' + f); },
// tablist: the arrows move between the group tabs
tabKey: (e) => { const k = keyOf(e); const n = groups.length; if (!n || (k !== 'ArrowRight' && k !== 'ArrowLeft')) return;
stop(e); const g = (group + (k === 'ArrowRight' ? 1 : n - 1)) % n; this.setState({ group: g, focus: 0 }); this.focusEl('ms-g' + g); },
canSetup: !viewer, cantSetup: viewer, tilesNote: note,
empty: !hasPages, hasPages, appName: cur.name, tic: this.tileIcon(cur.icon), tac: cur.ac, tbg: cur.bg, pgTic: pg ? this.tileIcon(pg.ic) : '',
pgBk: pgOn, pgNotBk: !pgOn, pgBkCls: pgOn ? 'mzpb on' : 'mzpb', pgBkStr: pgOn ? 'true' : 'false', pgBkText: pgOn ? 'Page bookmarked' : 'Bookmark page',
pgBkAria: pg ? (pgOn ? 'Remove the bookmark of ' + pg.n : 'Bookmark the page ' + pg.n) : '', togglePg: () => { if (pg) flip(pageKey); },
openPg: () => open(null), openLabel: 'Open ' + (pg ? pg.n : cur.name),
pageName: pg ? pg.n : cur.name, subLabel: !pg ? 'no pages yet' : total(pg) ? 'sub pages' : 'no sub pages', subCount: pg ? (total(pg) || '') : '',
bmCount: Object.keys(bm).filter((k) => bm[k] && k.indexOf(app + '/') === 0).length,
footName: ft ? ft.n : (pg ? pg.n : cur.name), footDesc: ft ? ft.d : (pg ? (isPage ? (pg.d || 'It opens straight away') : note) : 'Its pages show here once setup is done'), footHere: ft ? 'You are here' : ''
};
}
}
