"""C22 AppBreadcrumb: one shared breadcrumb board, mounted by every screen and page template.

Runs after the builders that draw the breadcrumb row (lc_flow, lc_s22, tpl_build, lc_proto) and swaps
each hand-drawn chevron row for a mount of CmpBreadcrumb. The trails follow Grafana (G2): buildBreadcrumbs
stops at Home, so Home is the first crumb after the app chip, and app management sits under
Administration › Plugins and data, as Grafana's plugin pages do.
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
ROOT = os.path.join(os.path.dirname(__file__), '..', '..', '..') + '/'


def icon(d):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true" style="width:14px;height:14px;fill:currentColor"><path d="{d}"/></svg>'


MON = icon('M21,11H17.06a.78.78,0,0,0-.21,0l-.17,0a1.3,1.3,0,0,0-.15.1,1.67,1.67,0,0,0-.16.12,1,1,0,0,0-.09.13,1.32,1.32,0,0,0-.12.2v0l-1.6,4.41L10.39,4.66a1,1,0,0,0-1.88,0L6.2,11H3a1,1,0,0,0,0,2H6.92L7.15,13l.15,0a.86.86,0,0,0,.16-.1,1.67,1.67,0,0,0,.16-.12l.09-.13a1,1,0,0,0,.12-.2v0L9.45,7.92l4.16,11.42a1,1,0,0,0,.94.66h0a1,1,0,0,0,.94-.66L17.79,13H21a1,1,0,0,0,0-2Z')
# Administration uses Grafana's own cog icon (Unicons), read from the repo so the path is exact
COG = icon(re.search(r'd="([^"]+)"', open(ROOT + 'public/img/icons/unicons/cog.svg').read()).group(1))
CARET = icon('M17,9.17a1,1,0,0,0-1.41,0L12,12.71,8.46,9.17a1,1,0,0,0-1.41,0,1,1,0,0,0,0,1.42l4.24,4.24a1,1,0,0,0,1.42,0L17,10.59A1,1,0,0,0,17,9.17Z')
CHECK = icon(re.search(r'd="([^"]+)"', open(ROOT + 'public/img/icons/unicons/check.svg').read()).group(1))

# ---- 1. the component board -------------------------------------------------------------
CHIP = (f'<sc-if value="{{{{ isMon }}}}" hint-placeholder-val="{{{{ true }}}}">{MON}</sc-if>'
        f'<sc-if value="{{{{ isAdmin }}}}" hint-placeholder-val="{{{{ false }}}}">{COG}</sc-if>'
        '<sc-if value="{{ isLetter }}" hint-placeholder-val="{{ false }}"><span style="{{ tileStyle }}">{{ letter }}</span></sc-if>'
        '{{ appLabel }}')
# A crumb or chip with no target is plain text, as Grafana draws a crumb with no page (BUG-143)
# the shared OverlaySurface glass (R09, R12), as in the add-bookmark popover
GLASS = ('border-radius:10px;background:rgba(30,33,39,.62);-webkit-backdrop-filter:blur(20px) saturate(140%);backdrop-filter:blur(20px) saturate(140%);'
         'border:1px solid rgba(204,204,220,.14);box-shadow:inset 0 1px 0 rgba(255,255,255,.07),0 24px 60px #000c')

BODY = (
    '<nav aria-label="Breadcrumb" style="position:relative;display:inline-flex;align-items:stretch;vertical-align:top;max-width:100%">'
    f'<sc-if value="{{{{ chipBtn }}}}" hint-placeholder-val="{{{{ true }}}}"><button type="button" onClick="{{{{ goApp }}}}" style="{{{{ chipStyle }}}}">{CHIP}</button></sc-if>'
    f'<sc-if value="{{{{ chipPlain }}}}" hint-placeholder-val="{{{{ false }}}}"><span style="{{{{ chipPlainStyle }}}}">{CHIP}</span></sc-if>'
    # OD36, narrow screens: the middle levels fold into one "..." button with a menu of the hidden levels. In code this
    # is a small component of its own that plugs into AppBreadcrumb.
    '<sc-if value="{{ folded }}" hint-placeholder-val="{{ false }}"><span style="position:relative;display:inline-flex;flex:none">'
    '<button type="button" class="c22-more" aria-label="Show hidden levels" aria-haspopup="menu" aria-expanded="{{ moreExp }}" onClick="{{ moreToggle }}" style="{{ moreStyle }}">…</button>'
    '<sc-if value="{{ moreOpen }}" hint-placeholder-val="{{ false }}"><div role="menu" class="c22-menu" aria-label="Hidden levels" onKeyDown="{{ moreKey }}" '
    f'style="position:absolute;left:0;top:calc(100% + 8px);width:230px;padding:8px;{GLASS};z-index:20;color:#eceef1">'
    '<sc-for list="{{ hidden }}" as="h" hint-placeholder-count="2"><button type="button" role="menuitem" class="c22-hid" aria-disabled="{{ h.off }}" onClick="{{ h.pick }}" style="{{ h.style }}">{{ h.label }}</button></sc-for>'
    '</div></sc-if></span></sc-if>'
    '<sc-for list="{{ crumbs }}" as="c" hint-placeholder-count="2">'
    '<sc-if value="{{ c.btn }}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{ c.go }}" title="{{ c.label }}" style="{{ c.style }}"><span style="{{ lab }}">{{ c.label }}</span></button></sc-if>'
    '<sc-if value="{{ c.plain }}" hint-placeholder-val="{{ false }}"><span title="{{ c.label }}" style="{{ c.style }}"><span style="{{ lab }}">{{ c.label }}</span></span></sc-if>'
    '<sc-if value="{{ c.link }}" hint-placeholder-val="{{ false }}"><a href="{{ c.href }}" title="{{ c.label }}" style="{{ c.style }}"><span style="{{ lab }}">{{ c.label }}</span></a></sc-if>'
    '<sc-if value="{{ c.cur }}" hint-placeholder-val="{{ false }}"><span aria-current="page" title="{{ c.label }}" style="{{ c.style }}"><span style="{{ lab }}">{{ c.label }}</span>'
    '<sc-if value="{{ c.caret }}" hint-placeholder-val="{{ false }}"><button type="button" class="c22-caret" aria-label="Pages next to this one" aria-haspopup="menu" aria-expanded="{{ expanded }}" onClick="{{ toggle }}" '
    f'style="display:grid;place-items:center;width:20px;height:20px;margin-right:-6px;border:0;padding:0;flex:none;background:none;color:#666;cursor:pointer">{CARET}</button></sc-if>'
    '</span></sc-if></sc-for>'
    # R11 "Sibling pages menu": 230 wide, padding 8, radius 10; the current item has a check
    '<sc-if value="{{ open }}" hint-placeholder-val="{{ false }}"><div role="menu" class="c22-menu" aria-label="Pages next to this one" onKeyDown="{{ menuKey }}" '
    f'style="position:absolute;right:0;top:calc(100% + 8px);width:230px;padding:8px;{GLASS};z-index:20;color:#eceef1">'
    '<sc-for list="{{ sibItems }}" as="s" hint-placeholder-count="3"><button type="button" role="menuitem" class="c22-item" onClick="{{ s.pick }}" style="{{ s.style }}">{{ s.label }}'
    f'<sc-if value="{{{{ s.on }}}}" hint-placeholder-val="{{{{ false }}}}"><span style="margin-left:auto;display:inline-flex">{CHECK}</span></sc-if></button></sc-for>'
    '</div></sc-if></nav>')

JS = r"""class Component extends DCLogic {
// AppBreadcrumb (C22, R11, R12): the app chip, then up to four crumbs; the last one is the current page.
// OD36: wide, long names shrink with an ellipsis (title = the full name); narrow, the middle levels fold into "...".
// Every part is styled inline, so the row looks the same on its own board and inside any screen.
constructor(props) { super(props); this.state = { more: null }; }
renderVals() {
const p = this.props; const F = "'Inter','Helvetica','Arial',sans-serif";
const go = (i) => () => { if (typeof p.onNavigate === 'function') p.onNavigate(i); };
const cs = [1, 2, 3, 4].map((i) => ({ i, t: i === 1 && p.c1 === undefined ? 'Home' : p['c' + i], l: p['l' + i] })).filter((c) => c.t);
const menu = p.menu === true || p.menu === 'true';  // a static mount passes the text "false"
// targets: levels that have a page ("0,2"); left out on a static board, where every crumb stays a button
const tg = p.targets === undefined || p.targets === null ? null : String(p.targets).split(',').filter((x) => x !== '').map(Number);
const can = (i) => !tg || tg.indexOf(i) >= 0;
const open = p.open === true || p.open === 'true';
const sibs = String(p.siblings || '').split('|').filter(Boolean);
const caretFocus = () => { if (typeof document !== 'undefined') setTimeout(() => { const el = document.querySelector('.c22-caret'); if (el) el.focus(); }, 0); };
const setOpen = (o) => { if (typeof p.onMenu === 'function') p.onMenu(o); };
if (open && typeof document !== 'undefined') setTimeout(() => { const el = document.querySelector('.c22-item'); if (el && !el.closest('[role=menu]').contains(document.activeElement)) el.focus(); }, 0);
const base = 'display:flex;align-items:center;gap:8px;min-height:36px;margin-left:-8px;border:0;text-decoration:none;white-space:nowrap;min-width:64px;flex:0 1 auto;font:500 14px/22px ' + F + ';';
const mid = base + 'padding:0 22px 0 24px;background:#1d2026;color:#c9cdd3;cursor:pointer;clip-path:polygon(0 0,calc(100% - 10px) 0,100% 50%,calc(100% - 10px) 100%,0 100%,10px 50%)';
const last = base + 'padding:0 14px 0 24px;background:#f2f2f2;color:#111;border-radius:0 6px 6px 0;clip-path:polygon(0 0,100% 0,100% 100%,0 100%,10px 50%)';
const narrow = p.narrow === true || p.narrow === 'true'; const folded = narrow && cs.length > 1;
const all = cs.map((c, k) => { const cur = k === cs.length - 1;
  return { label: c.t, cur, link: !cur && !!c.l, btn: !cur && !c.l && can(c.i), plain: !cur && !c.l && !can(c.i), href: c.l || '', go: go(c.i),
    style: (cur ? last : (can(c.i) || c.l ? mid : mid.replace('cursor:pointer', 'cursor:default'))) + ';flex-shrink:' + (c.t.length > 14 ? 100 : 1), caret: cur && menu }; });
const crumbs = folded ? all.slice(-1) : all;
const here = cs.length ? cs[cs.length - 1].t : '';
const item = 'display:flex;align-items:center;gap:12px;width:100%;padding:9px 10px;border:0;border-radius:6px;color:#eceef1;text-align:left;cursor:pointer;font:400 14px/20px ' + F + ';background:';
const sibItems = sibs.map((n) => ({ label: n, on: n === here, style: item + (n === here ? '#262a31' : 'transparent'),
  pick: () => { setOpen(false); caretFocus(); if (n !== here && typeof p.onPick === 'function') p.onPick(n); } }));
// a page that gives onMore owns the menu (one overlay at a time); without it the board opens it by itself
const moreP = p.moreOpen === true || p.moreOpen === 'true'; const own = typeof p.onMore !== 'function';
const moreOpen = folded && (own && this.state.more !== null ? this.state.more : moreP);
const setMore = (o) => { if (own) this.setState({ more: o }); else p.onMore(o); };
const focusOn = (q) => { if (typeof document !== 'undefined') setTimeout(() => { const el = document.querySelector(q); if (el) el.focus(); }, 0); };
const hidden = folded ? all.slice(0, -1).map((c, k) => { const ok = c.btn || c.link; return { label: c.label, off: ok ? 'false' : 'true', style: item + 'transparent' + (ok ? '' : ';opacity:.6;cursor:default'),
  pick: () => { if (!ok) return; setMore(false); if (c.link && typeof window !== 'undefined') window.location.href = c.href; else go(cs[k].i)(); } }; }) : [];
const icon = p.icon || 'monitoring'; const ac = p.ac || '#eceef1';
const chipStyle = base + 'flex:none;margin-left:0;padding:0 22px 0 14px;border-radius:6px 0 0 6px;cursor:pointer;clip-path:polygon(0 0,calc(100% - 10px) 0,100% 50%,calc(100% - 10px) 100%,0 100%);background:' + (p.bg || '#2a2e35') + ';color:' + ac;
return { crumbs, folded, hidden, moreOpen, moreExp: moreOpen ? 'true' : 'false', lab: 'overflow:hidden;text-overflow:ellipsis;min-width:0',
  moreStyle: mid.replace('min-width:64px;', ''), moreToggle: () => { setMore(!moreOpen); if (!moreOpen) focusOn('.c22-hid'); },
  moreKey: (e) => { if (e && e.key === 'Escape') { if (e.preventDefault) e.preventDefault(); setMore(false); focusOn('.c22-more'); } },
  appLabel: p.app || 'Monitoring', goApp: go(0), chipBtn: can(0), chipPlain: !can(0), chipPlainStyle: chipStyle.replace('cursor:pointer', 'cursor:default'),
  open: open && sibs.length > 0, expanded: open ? 'true' : 'false', sibItems, toggle: () => setOpen(!open),
  menuKey: (e) => { if (e && e.key === 'Escape') { if (e.preventDefault) e.preventDefault(); setOpen(false); caretFocus(); } },
  chipStyle,
  isMon: icon === 'monitoring', isAdmin: icon === 'administration', isLetter: icon === 'letter', letter: (p.app || 'M').charAt(0),
  tileStyle: 'display:grid;place-items:center;width:20px;height:20px;border-radius:4px;font:600 11px/1 ' + F + ';background:rgba(0,0,0,.28);color:' + ac };
}
}"""
PROPS = {
    'app': {'editor': 'text', 'default': 'Monitoring'},
    'icon': {'editor': 'enum', 'options': ['monitoring', 'administration', 'letter'], 'default': 'monitoring'},
    'ac': {'editor': 'color', 'default': '#eceef1'}, 'bg': {'editor': 'color', 'default': '#2a2e35'},
    'c1': {'editor': 'text', 'default': 'Home'}, 'c2': {'editor': 'text', 'default': ''},
    'c3': {'editor': 'text', 'default': ''}, 'c4': {'editor': 'text', 'default': ''},
    'l1': {'editor': 'text', 'default': ''}, 'l2': {'editor': 'text', 'default': ''}, 'l3': {'editor': 'text', 'default': ''}, 'l4': {'editor': 'text', 'default': ''},
    'menu': {'editor': 'boolean', 'default': True},
    'targets': {'editor': None}, 'siblings': {'editor': 'text', 'default': ''}, 'open': {'editor': 'boolean', 'default': False},
    'narrow': {'editor': 'boolean', 'default': False}, 'moreOpen': {'editor': 'boolean', 'default': False}, 'onMore': {'editor': None},
    'onNavigate': {'editor': None}, 'onMenu': {'editor': None}, 'onPick': {'editor': None},
    '$preview': {'width': 900, 'height': 36},
}
HELMET = ('<helmet>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
          '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}'
          '.c22-item:hover,.c22-item:focus-visible,.c22-hid:not([aria-disabled="true"]):hover,.c22-hid:not([aria-disabled="true"]):focus-visible{background:rgba(204,204,220,.08)!important;outline:0}'
          '@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.c22-menu{background:#1e2127!important}}</style>\n</helmet>')
board = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>AppBreadcrumb</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
         f'{HELMET}\n{BODY}\n</x-dc>\n'
         f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{JS}\n</script>\n</body>\n</html>\n")
if not os.path.exists(P + 'CmpBreadcrumb.dc.html') or open(P + 'CmpBreadcrumb.dc.html').read() != board:
    open(P + 'CmpBreadcrumb.dc.html', 'w').write(board)

# ---- 2. static trails, one per board (G2) -------------------------------------------------
MONA = {'app': 'Monitoring', 'icon': 'monitoring'}
ADM = {'app': 'Administration', 'icon': 'administration'}
APPS = dict(ADM, c1='Plugins and data', c2='Apps', l2='AppsAdd.dc.html')
HOME = dict(MONA, c1='Home')
TRAILS = {
    **{b: HOME for b in ('DockHome', 'DockMenu', 'DockUser', 'DockAppPages', 'ExtAdd', 'ExtSheet', 'ExtSheetAdmin', 'ExtSheetSwitch', 'ExtSwitch')},
    'DockDashboard': dict(MONA, c1='Dashboards', c2='Platform', c3='Kubernetes / Compute Resources / Cluster'),
    'AppsAdd': dict(ADM, c1='Plugins and data', c2='Apps'),
    'AppManage': dict(APPS, c3='Management'),
    'AppSetup': dict(APPS, c3='Energy', c4='Setup'),
    'AddAppFlow': dict(APPS, c3='Quality', c4='Review'),
    'AppUpdate': dict(APPS, c3='Maintenance', c4='Update review'),
    'AppsPin': dict(MONA, c1='Bookmarks'),
    'DockBookmarkAdd': {'app': 'Management', 'icon': 'letter', 'ac': '#e0b46a', 'bg': '#3a3223', 'c1': 'Overview', 'c2': 'Shifts'},
    'PageDashboard': dict(MONA, c1='Dashboards', c2='Dashboard title'),
    'PageDetail': dict(MONA, c1='Section', c2='Object name'),
    'PageList': dict(MONA, c1='Dashboards', c2='Items'),
    'PageSettings': dict(ADM, c1='Settings', c2='General'),
    'PageShell': dict(MONA, c1='Section', c2='Page title'),
}
# a hand-drawn row (boards a builder redraws each time) or the mount of an earlier build
NAV = re.compile(r'<nav aria-label="Breadcrumb" class="cb">.*?</nav>|<dc-import name="CmpBreadcrumb"[^>]*></dc-import>', re.S)


def width(t):  # shortcut: about 8px a character; the hint only sizes the placeholder before the board loads
    return sum(len(t.get(k, '')) * 8 + 46 for k in ('app', 'c1', 'c2', 'c3', 'c4') if t.get(k))


def mount(t, menu):
    t = dict({f'c{i}': '' for i in range(1, 5)}, **t)  # every crumb is given, so no default fills a level the board leaves out
    a = ''.join(f' {k}="{v}"' for k, v in t.items())
    return f'<dc-import name="CmpBreadcrumb"{a} menu="{"true" if menu else "false"}" hint-size="{width(t)}px,36px"></dc-import>'


for b, t in TRAILS.items():
    f = P + b + '.dc.html'; s = open(f).read()
    m = NAV.search(s, s.index('class="bcr"'))
    assert m, ('lc_crumb: no breadcrumb row in', b)
    n = s[:m.start()] + mount(t, 'aria-haspopup' in m.group(0) or 'menu="true"' in m.group(0)) + s[m.end():]
    assert 'class="cb"' not in n, ('lc_crumb: a second hand-drawn breadcrumb in', b)
    if n != s: open(f, 'w').write(n)

# ---- 3. the boards with state: one mount, its trail from the view ----------------------------
CRUMBS_JS = r"""// C22 AppBreadcrumb: the trail follows the view, as Grafana's buildBreadcrumbs follows the URL (G2)
crumbs(A) {
const { view, opened, viewApp, lcMode } = this.state;
const mon = { bcApp: 'Monitoring', bcIcon: 'monitoring', bcAc: '#eceef1', bcBg: '#2a2e35' };
const adm = { bcApp: 'Administration', bcIcon: 'administration', bcAc: '#eceef1', bcBg: '#2a2e35' };
// Every level has a page or is plain text (BUG-143); the caret lists the pages next to the current one (R11), and
// its menu is one more overlay of the page, so opening it closes the others (sib).
const t = (who, c, go, sibs, pick) => Object.assign({ bc1: '', bc2: '', bc3: '', bc4: '', bcMenu: !!sibs }, who, c, {
  crumbGo: (i) => { if (go[i]) go[i](); }, bcTargets: Object.keys(go).filter((k) => go[k]).join(','), bcSibs: (sibs || []).join('|'), bcOpen: !!(sibs && this.state.sib),
  bcMenuSet: (o) => this.setState({ sib: o, menu: false, apps: false, adding: false, switcher: false }), bcPick: pick || (() => {}) });
const home = () => this.go('home'); const apps = () => this.go('apps');
const names = (ps) => ps.reduce((r, x) => r.concat(x.groups ? x.groups.reduce((g, y) => g.concat(y.subs), []) : [x]), []).map((x) => x.n);
if (view === 'page' && opened) { const a = A[opened.app]; const isMon = opened.app === 'monitoring';
  const pg = a.pages.find((x) => x.n === opened.page); const subs = opened.sub && pg ? names(pg.subs || pg.groups || []) : null;
  return t(isMon ? mon : { bcApp: a.name, bcIcon: 'letter', bcAc: a.ac, bcBg: a.bg }, { bc1: opened.page, bc2: opened.sub || '' },
    { 0: isMon ? home : () => this.openPage(opened.app, a.pages[0].n), 1: opened.sub ? () => this.openPage(opened.app, opened.page) : null },
    subs || a.pages.map((x) => x.n), (n) => (subs ? this.openPage(opened.app, opened.page, n) : this.openPage(opened.app, n))); }
if (view === 'dashboard') return t(mon, { bc1: 'Dashboards', bc2: 'Platform', bc3: 'Kubernetes / Compute Resources / Cluster' }, { 0: home, 1: () => this.openPage('monitoring', 'Dashboards') });
if (view === 'bookmarks') return t(mon, { bc1: 'Bookmarks' }, { 0: home });
if (view === 'apps') return t(adm, { bc1: 'Plugins and data', bc2: 'Apps' }, {});
if (view === 'manage' || view === 'lifecycle') { const n = A[viewApp] ? A[viewApp].name : '';
  return t(adm, { bc1: 'Plugins and data', bc2: 'Apps', bc3: n, bc4: view === 'lifecycle' ? (lcMode === 'setup' ? 'Setup' : 'Review') : '' },
    { 2: apps, 3: view === 'lifecycle' ? () => this.go('manage', viewApp) : null }); }
return t(mon, { bc1: 'Home' }, {}, ['Home'].concat(A.monitoring.pages.map((x) => x.n)), (n) => this.openPage('monitoring', n));
}
"""
LIVE = ('<dc-import name="CmpBreadcrumb" app="{{ bcApp }}" icon="{{ bcIcon }}" ac="{{ bcAc }}" bg="{{ bcBg }}" c1="{{ bc1 }}" c2="{{ bc2 }}" '
        'c3="{{ bc3 }}" c4="{{ bc4 }}" menu="{{ bcMenu }}" targets="{{ bcTargets }}" siblings="{{ bcSibs }}" open="{{ bcOpen }}" '
        'on-navigate="{{ crumbGo }}" on-menu="{{ bcMenuSet }}" on-pick="{{ bcPick }}" hint-size="760px,36px"></dc-import>')


def bcr_inner(s):
    i = s.index('<div class="bcr">') + len('<div class="bcr">'); d = 1
    for m in re.finditer(r'<(/?)div\b', s[i:]):
        d += -1 if m.group(1) else 1
        if d == 0: return i, i + m.start()


for b in ('Prototype', 'DockMenuFlow'):
    f = P + b + '.dc.html'; s = open(f).read()
    a, e = bcr_inner(s)
    s = s[:a] + LIVE + s[e:]
    if 'crumbs(A) {' in s:  # replace an earlier build's trail code, so a change here always lands
        c = s.index('// C22 AppBreadcrumb: the trail follows the view'); s = s[:c] + CRUMBS_JS + s[s.index('renderVals() {', c):]
    else:
        r = s.index('renderVals() {')
        s = s[:r] + CRUMBS_JS + s[r:]
        k = s.index('const cur = A[app];', r) + len('const cur = A[app];')
        s = s[:k] + ' const bc = this.crumbs(A);' + s[k:]
        k = s.index('return {', k) + len('return {')
        s = s[:k] + ' ...bc,' + s[k:]
    assert 'class="cb"' not in s, ('lc_crumb: a hand-drawn breadcrumb is left in', b)
    open(f, 'w').write(s)

# ---- 4. the canvas entry ----------------------------------------------------------------
cj = json.load(open(P + 'canvas.json'))
cj['boards'].setdefault('CmpBreadcrumb.dc.html', {'h': 36, 'title': 'C22 · AppBreadcrumb: component', 'w': 900, 'x': 6996, 'y': 11840, 'page': 'components'})
if 'CmpBreadcrumb.dc.html' not in cj['order']: cj['order'].append('CmpBreadcrumb.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
print('crumb ok', len(TRAILS) + 2)
