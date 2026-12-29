"""DES-168: Grafana's Administration side panel in Orbit's frame (OD39). Runs after lc_assistant, on finished boards.

C29 CmpSectionNav  the panel (SectionNav) and its small-screen menu (SectionNavMenu), Grafana v13.4.0
C06 MenuSheet      with the panel on, Administration is one row that opens its first page
S23 Prototype      a second switch turns the panel on; it is off by default, and off is the board as before
S30, S31           the Prototype started on Administration, Users: wide, and below 769px
S32                the menu with Administration as a single row
Order, groups, names and icons are Grafana's own (pkg/services/navtree, navTweaks.ts). OD39: they stay as Grafana has them,
and people see only the pages they can open; the boards show an admin who can open all of them.
"""
import json, os

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
FONT = "'Inter','Helvetica','Arial',sans-serif"
LINE = 'rgba(204,204,220,.12)'

GROUPS = [
    ['General', [
        ['Default preferences', 'sliders-v-alt', 'Manage preferences across an organization'],
        ['Migrate to Grafana Cloud', 'cloud-upload', 'Copy resources from your self-managed installation to a cloud stack'],
        ['Provisioning', 'code-branch', 'View and manage your provisioning connections'],
        ['Stats and license', 'unlock', ''],
        ['Settings', 'sliders-v-alt', 'View the settings defined in your Grafana config'],
        ['Organizations', 'building', 'Isolated instances of Grafana running on the same server'],
        ['Authentication', 'key-skeleton-alt', 'Manage your auth settings and configure single sign-on'],
        ['Advisor', 'heart', 'Run checks and get suggestions to fix issues']]],
    ['Plugins and data', [
        ['Plugins', 'plug', 'Extend the Grafana experience with plugins'],
        ['Correlations', 'gf-glue', 'Add and configure correlations']]],
    ['Users and access', [
        ['Users', 'user', 'Manage users in Grafana'],
        ['Teams', 'users-alt', 'Groups of users that have common dashboard and permission needs'],
        ['Service accounts', 'gf-service-account', 'Use service accounts to run automated workloads in Grafana']]]]
NAV = json.dumps(GROUPS, ensure_ascii=False)


def ic(name, size='md', px=16):
    return ('<span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0" aria-hidden="true">'
            f'<dc-import name="CmpIcon" icon="{name}" size="{size}" hint-size="{px}px,{px}px"></dc-import></span>')


def when(v, body, hint='false'): return f'<sc-if value="{{{{ {v} }}}}" hint-placeholder-val="{{{{ {hint} }}}}">{body}</sc-if>'


def each(v, name, body, n=3): return f'<sc-for list="{{{{ {v} }}}}" as="{name}" hint-placeholder-count="{n}">{body}</sc-for>'


def page(title, style, body, props, logic):
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' f'<title>{title}</title>\n'
            '<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
            '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
            f'<style>{style}</style>\n</helmet>\n{body}\n</x-dc>\n'
            f'<script type="text/x-dc" data-dc-script data-props=\'{json.dumps(props)}\'>\n{logic}\n</script>\n</body>\n</html>\n')


# ---- 1. C29 ---------------------------------------------------------------------------------------------
# a mounted component's styles do not reach its host, so the hosts below get SN too
RESET = 'body{margin:0}html,body{background:#050609}*{box-sizing:border-box}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;text-align:left}'
SN = (f'.sn{{font:400 14px/22px {FONT};color:#ccccdc}}.sn ul{{list-style:none;margin:0;padding:0}}'
      f'.sn-g+.sn-g{{margin-top:16px}}.sn-h{{margin:0 8px 8px;font:400 12px/18px {FONT};color:#9fa7b3}}'
      '.sn-l{display:flex;align-items:center;gap:8px;width:100%;padding:6px 8px;border-radius:6px;color:#9fa7b3;transition:background-color .12s,color .12s}'
      '.sn-l:hover{background:rgba(204,204,220,.1);color:#fff}.sn-l:focus-visible,.sn-b:focus-visible,.sn-mi:focus-visible{outline:2px solid #6e9fff;outline-offset:-2px}'
      '.sn-l[aria-current="page"]{background:#1d353f;color:#fff;border-radius:0 6px 6px 0;box-shadow:inset 2px 0 0 #58cfec}'
      '.sn-t{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
      '.sn-c{position:relative}.sn-b{display:flex;align-items:center;gap:8px;width:100%;padding:8px 12px;border-radius:6px;border:1px solid rgba(204,204,220,.12);background:#181b1f;color:#ccccdc}'
      '.sn-b:hover{border-color:rgba(204,204,220,.2);color:#fff}.sn-b b{font-weight:500;color:#fff}.sn-b .sn-t{flex:1;color:#9fa7b3}'
      '.sn-bk{position:fixed;inset:0;z-index:30}.sn-m{position:absolute;top:calc(100% + 4px);left:0;z-index:31;min-width:256px;max-height:420px;overflow-y:auto;scrollbar-width:thin;padding:4px;border-radius:10px;border:1px solid rgba(204,204,220,.12);'
      'background:rgba(30,33,39,.62);-webkit-backdrop-filter:blur(20px) saturate(140%);backdrop-filter:blur(20px) saturate(140%);box-shadow:0 24px 60px rgba(0,0,0,.8)}'
      '.sn-m.flow{position:static;margin-top:4px;max-height:none;background:#1e2127}'
      f'.sn-mg+.sn-mg{{margin-top:4px;padding-top:4px;border-top:1px solid {LINE}}}.sn-mh{{padding:6px 8px 2px;font-size:12px;line-height:18px;color:#9fa7b3}}'
      '.sn-mi{display:flex;align-items:center;gap:8px;width:100%;min-height:32px;padding:5px 8px;border-radius:6px;color:#ccccdc}.sn-mi:hover,.sn-mi:focus-visible{background:rgba(204,204,220,.1);color:#fff}.sn-mi.on{background:#1d353f;color:#fff;border-radius:0 6px 6px 0;box-shadow:inset 2px 0 0 #58cfec}'
      '@media (prefers-reduced-motion:reduce){.sn *{transition:none!important}}')
FULL = ('<nav class="sn-n" aria-label="Administration">' + each('groups', 'g', '<div class="sn-g"><h2 class="sn-h">{{ g.n }}</h2><ul>'
        + each('g.items', 'it', '<li><button type="button" class="sn-l" aria-current="{{ it.cur }}" onClick="{{ it.go }}">' + ic('{{ it.ic }}') + '<span class="sn-t">{{ it.n }}</span></button></li>', 4)
        + '</ul></div>') + '</nav>')
COMPACT = ('<div class="sn-c" onKeyDown="{{ key }}"><button type="button" id="sn-btn" class="sn-b" aria-haspopup="menu" aria-expanded="{{ openStr }}" onClick="{{ toggle }}"><b>Administration</b><span class="sn-t">{{ curName }}</span>'
           + when('open', ic('angle-up')) + when('shut', ic('angle-down'), 'true') + '</button>'
           + when('open', when('floats', '<div class="sn-bk" aria-hidden="true" onClick="{{ close }}"></div>') + '<div class="{{ menuCls }}" role="menu" aria-label="Administration">'
                  + each('groups', 'g', '<div class="sn-mg" role="group" aria-label="{{ g.n }}"><div class="sn-mh">{{ g.n }}</div>'
                         + each('g.items', 'it', '<button type="button" role="menuitem" class="{{ it.mcls }}" onClick="{{ it.go }}">' + ic('{{ it.ic }}') + '<span class="sn-t">{{ it.n }}</span></button>', 4) + '</div>') + '</div>') + '</div>')
LOGIC = r"""class Component extends DCLogic {
// SectionNav (C29), DES-168: Grafana's Administration navigation. part = both (this board) | full (SectionNav) | compact (SectionNavMenu).
// The page decides the current link with active; without on-navigate the board keeps it itself, so it can be tried alone.
constructor(props) { super(props); this.state = { active: null, open: null }; }
renderVals() {
const p = this.props; const s = this.state; const part = p.part || 'both'; const both = part === 'both';
const cur = (!p.onNavigate && s.active) || (p.active === undefined ? 'Users' : p.active);
const open = s.open === null ? both : s.open;
const close = () => { this.setState({ open: false }); if (typeof document !== 'undefined') setTimeout(() => { const el = document.getElementById('sn-btn'); if (el) el.focus(); }, 0); };
const go = (n) => { if (!both) this.setState({ open: false }); if (p.onNavigate) p.onNavigate(n); else this.setState({ active: n }); };
const groups = NAV_JSON.map((g) => ({ n: g[0], items: g[1].map((x) => ({ n: x[0], ic: x[1], cur: x[0] === cur ? 'page' : 'false', mcls: x[0] === cur ? 'sn-mi on' : 'sn-mi', go: () => go(x[0]) })) }));
return { groups, full: part !== 'compact', compact: part !== 'full', open, shut: !open, openStr: open ? 'true' : 'false', curName: cur, floats: !both, menuCls: both ? 'sn-m flow' : 'sn-m', close,
wrap: both ? 'display:flex;gap:40px;padding:24px' : '', fullBox: both ? 'width:240px;flex:none;padding-right:12px;border-right:1px solid rgba(204,204,220,.12)' : '', compactBox: both ? 'width:360px;flex:none' : '',
toggle: () => (open ? close() : this.setState({ open: true })), key: (e) => { if (e && e.key === 'Escape' && open) { if (e.stopPropagation) e.stopPropagation(); close(); } } };
}
}""".replace('NAV_JSON', NAV)
PROPS = {'part': {'editor': 'enum', 'options': ['both', 'full', 'compact'], 'default': 'both'}, 'active': {'editor': 'text', 'default': 'Users'},
         'onNavigate': {'editor': None}, '$preview': {'width': 688, 'height': 660}}
open(P + 'CmpSectionNav.dc.html', 'w').write(page('SectionNav', RESET + SN,
    '<div class="sn" style="{{ wrap }}">' + when('full', '<div style="{{ fullBox }}">' + FULL + '</div>', 'true')
    + when('compact', '<div style="{{ compactBox }}">' + COMPACT + '</div>', 'true') + '</div>', PROPS, LOGIC))


# ---- 2. C06: with the panel on, Administration is one row ---------------------------------------------------
def one(s, a, b):
    assert s.count(a) == 1, ('lc_admin', a[:90], s.count(a)); return s.replace(a, b)


m = open(P + 'CmpMenuSheet.dc.html').read()
if 'adminPanel' not in m:  # lc_compose rewrites the logic on every build; this guards a rerun of this step alone
    m = one(m, '"$preview":{"width":1112', '"adminPanel":{"editor":"enum","options":["off","on"],"default":"off"},"$preview":{"width":1112')
    m = one(m, 'const shown = cur.pages.filter((x) => !(viewer && x.adm));',
            "const shown = cur.pages.filter((x) => !(viewer && x.adm)).map((x) => (x.adm && p.adminPanel === 'on' ? Object.assign({}, x, { groups: null, subs: [] }) : x));  // Grafana's foldAdministration")
    m = one(m, "const straight = (x) => ['plain', 'full'].indexOf(p.assistant) >= 0 && ", "const straight = (x) => (['plain', 'full'].indexOf(p.assistant) >= 0 || (x.adm && p.adminPanel === 'on')) && ")
    open(P + 'CmpMenuSheet.dc.html', 'w').write(m)

# ---- 3. S23: the panel in the Prototype, off by default -----------------------------------------------------
s = open(P + 'Prototype.dc.html').read()
SWITCH = ('<button type="button" class="asw asn" role="switch" aria-checked="{{ snStr }}" title="Prototype only: shows Grafana’s Administration side panel, which is off by default" onClick="{{ snGo }}">'
          '<span class="{{ snDot }}"></span>{{ snLabel }}</button>')
CSS = ('/*DES-168 admin panel*/.snw,.snc{display:contents}.snk{display:none}'
       'main.mn.sna{overflow:hidden;padding-bottom:0;margin-bottom:-16px;grid-template-rows:auto minmax(0,1fr);align-content:stretch}'
       f'.sna .snw{{display:flex;grid-column:1/-1;min-width:0;min-height:0}}.snp{{flex:none;width:240px;padding:4px 12px 96px 0;overflow-y:auto;scrollbar-width:thin;border-right:1px solid {LINE}}}'
       '.sna .snc{display:grid;grid-template-columns:repeat(12,1fr);gap:12px;align-content:start;flex:1;min-width:0;overflow-y:auto;scrollbar-width:thin;padding:4px 0 96px 16px}'
       '.snx{grid-column:span 12;min-width:0;display:flex;flex-direction:column;gap:16px}.snx .tb{min-width:640px}'
       f'.snf{{display:grid;gap:16px;max-width:520px}}.snf h3{{margin:0;font:500 16px/22px {FONT};color:#fff}}.snf label{{display:grid;gap:4px;font-weight:500;color:#eceef1}}.snf label>span{{display:flex;max-width:600px;align-items:center;justify-content:space-between;height:32px;padding:0 8px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#111217;font-weight:400;color:#ccccdc}}'
       '.snf button{justify-self:start;height:32px;padding:0 12px;border-radius:6px;border:1px solid #f2f2f2;background:#f2f2f2;color:#111;font-weight:500}'
       '@media(max-width:900px){.snc>*{grid-column:1/-1!important}}'
       '@media(max-width:768px){.snp{display:none}.snk{display:block;grid-column:1/-1}.sna .snc{padding-left:0}}')
s = one(s, '</style></helmet>', CSS + SN + '</style></helmet>')
s = one(s, '<main class="mn" ', '<main class="{{ mnCls }}" ')
a = s.index('<sc-if value="{{ astTabs }}"'); b = s.index('</main>')
i = s.rindex('</span></div>', 0, a)
assert s[i + 13:a].strip() == '', s[i + 13:a][:80]


def nav(cls, part): return f'<div class="{cls}"><dc-import name="CmpSectionNav" part="{part}" active="{{{{ snCur }}}}" on-navigate="{{{{ snPick }}}}" hint-size="100%,40px"></dc-import></div>'


def head(more): return f'<dc-import name="CmpPageHeader" {more} hint-size="100%,96px"></dc-import>'


def field(label, value): return f'<label>{label}<span>{value}{ic("angle-down")}</span></label>'


def table(cols, rows):
    return ('<section class="pn" style="overflow-x:auto"><table class="tb"><tr>' + ''.join(f'<th>{c}</th>' for c in cols) + '</tr>'
            + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table></section>')


USERS = [('admin', 'admin@example.com', 'Admin'), ('maria', 'maria@example.com', 'Maria Ortiz'), ('jonas', 'jonas@example.com', 'Jonas Berg'), ('lin', 'lin@example.com', 'Lin Chen')]
SEEN = ['1 minute ago', '2 hours ago', 'Yesterday', '3 days ago']
CONTENT = (
    when('vSnPrefs', '<div class="snx">' + head('title="Default preferences" sub="Manage preferences across an organization" t1="" a1="" a2=""')
         + '<section class="pn snf" style="max-width:none"><h3>Organization profile</h3><label>Organization name<span>Main Org.</span></label><button type="button">Update organization name</button></section>'
         '<section class="pn snf" style="max-width:none"><h3>Preferences</h3>' + field('Interface theme', 'Default') + field('Home Dashboard', 'Default dashboard')
         + field('Timezone', 'Default') + field('Week start', 'Default') + '<button type="button">Save</button></section></div>')
    + when('vSnUsers', '<div class="snx">' + head('title="Users" sub="Manage users in Grafana" a1="New user" k1="primary" a2="" t1="All users" n1="4" t2="Organization users" n2="3" t3="" t4="" tab="{{ snTab }}" on-tab="{{ snTabGo }}"')
           + when('snAll', table(['Login', 'Email', 'Name', 'Belongs to', 'Last active'], [(*u, 'Main Org.', t) for u, t in zip(USERS, SEEN)]))
           + when('snOrg', table(['Login', 'Email', 'Name', 'Last active', 'Role'], [(*u, t, r) for u, t, r in zip(USERS, SEEN, ['Admin', 'Editor', 'Viewer'])])) + '</div>')
    + when('vSnOther', '<div class="snx">' + head('title="{{ snCur }}" sub="{{ snSub }}" t1="" a1="" a2=""') + '<section class="pn"><div class="s22p"><span>Grafana content for Administration · {{ snCur }}</span></div></section></div>'))
s = s[:a] + '<div class="snw">' + when('snOn', nav('snp', 'full')) + '<div class="snc">' + when('snOn', nav('snk', 'compact')) + s[a:b] + CONTENT + '</div></div>' + s[b:]
s = s[:i] + SWITCH + s[i:]
s = one(s, 'on-pick-app="{{ pickApp }}" app-off="{{ appOff }}" on-toggle="{{ toggleBm }}" on-open="{{ openPage }}"', 'on-pick-app="{{ pickApp }}" admin-panel="{{ snFold }}" app-off="{{ appOff }}" on-toggle="{{ toggleBm }}" on-open="{{ openPage }}"')
s = one(s, "openPage(app, page, sub) { ", """// DES-168: Grafana's Administration panel. adm is the Prototype's own switch, not a part of the product. S10 names two pages differently,
// so the open page is renamed when the switch changes; Administration itself opens its first page, as Grafana's link does.
snav() { return NAV_JSON; }
snShows() { const { adm, view, opened } = this.state; return !!adm && (view === 'aplug' || (view === 'page' && !!opened && opened.page === 'Administration')); }
snName(on, sub) { const L = 'Stats and license'; const S = 'Statistics and licensing'; return on ? (sub === S ? L : sub || 'Default preferences') : (sub === L ? S : sub === 'Advisor' ? undefined : sub); }
snToggle() { const { adm, opened, view } = this.state; const o = { adm: !adm, sib: false };
if (view === 'page' && opened && opened.page === 'Administration') o.opened = Object.assign({}, opened, { sub: this.snName(!adm, opened.sub) }); this.setState(o); }
snVals(v) { const { adm, opened } = this.state; const on = this.snShows(); const cur = !on ? '' : opened ? opened.sub : 'Plugins'; const pg = v.vPage && on; const org = this.state.snTab === 2;
const it = [].concat(...this.snav().map((g) => g[1])).find((x) => x[0] === cur);
Object.assign(v, { snStr: adm ? 'true' : 'false', snDot: adm ? 'asd on' : 'asd', snLabel: adm ? 'Prototype: admin panel on' : 'Prototype: admin panel off', snGo: () => this.snToggle(), snFold: adm ? 'on' : 'off',
mnCls: on ? 'mn sna' : 'mn', snOn: on, snCur: cur, snSub: it ? it[2] : '', snPick: (n) => this.openPage('monitoring', 'Administration', n), snTab: org ? '2' : '1', snTabGo: (i) => this.setState({ snTab: i }), snAll: !org, snOrg: org,
vSnPrefs: pg && cur === 'Default preferences', vSnUsers: pg && cur === 'Users', vSnOther: pg && cur !== 'Default preferences' && cur !== 'Users', vPage: v.vPage && !on });
return v; }
openPage(app, page, sub) { if (this.state.adm && page === 'Administration') sub = this.snName(true, sub);
""".replace('NAV_JSON', NAV))
s = one(s, "if (view === 'page' && opened) { const a = A[opened.app];", """// with the panel on, the trail is Grafana's: General is left out, and Administration and the group are plain text
if (view === 'page' && this.snShows()) { const g = this.snav().find((x) => x[1].some((y) => y[0] === opened.sub)) || ['General', []]; const gen = g[0] === 'General';
  return t(adm, { bc1: gen ? opened.sub : g[0], bc2: gen ? '' : opened.sub }, {}, g[1].map((x) => x[0]), (n) => this.openPage('monitoring', 'Administration', n)); }
if (view === 'page' && opened) { const a = A[opened.app];""")
s = one(s, "return v;\n}\npageVals() {", "return this.snVals(v);\n}\npageVals() {")
open(P + 'Prototype.dc.html', 'w').write(s)

# ---- 4. S30, S31: the same board with another start, without the Prototype's switches ------------------------
x = s.index('<span class="asx">'); base = s[:x] + s[s.index(SWITCH, x) + len(SWITCH) + len('</span>'):]
START = "Object.assign(this.state, { view: 'home', "
assert base.count(START) == 1
W, H = 768, 1024
for f in ('AdminPanel', 'AdminPanelNarrow'):
    t = base.replace(START, "Object.assign(this.state, { view: 'page', adm: true, opened: { app: 'monitoring', page: 'Administration', sub: 'Users' }, ").replace('<title>Prototype</title>', f'<title>{f}</title>')
    if f == 'AdminPanelNarrow':
        t = one(t, '{"width":1440,"height":900}', f'{{"width":{W},"height":{H}}}')
        t = one(t, '</style></helmet>', # the narrow top bar has no design yet: at this width its clock would sit under the search box, so this board leaves the clock out
                f'.a,.s{{height:{H}px!important}}.t>div:first-child>:not(:first-child){{display:none!important}}</style></helmet>')
    open(P + f + '.dc.html', 'w').write(t)

# ---- 5. S32: the menu ---------------------------------------------------------------------------------------
c = base[base.index('<helmet>'):base.index('</helmet>')]
open(P + 'AdminMenu.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>AdminMenu</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n' + c
    + f'<style>.s32{{height:700px;padding:40px 0 0;background:#0a0b0e;color:#ccccdc;font:400 14px/22px {FONT}}}.s32 section{{width:1112px;margin:0 auto}}.s32 h2{{margin:0 16px 4px;font:500 18px/24px {FONT};color:#fff}}.s32 p{{margin:0 16px}}'
    '.s32m{height:480px}.s32d{display:flex;justify-content:center;height:72px}</style></helmet>\n<div class="s32"><section><h2>Administration as a single row</h2>'
    '<p>While the side panel is on, the menu shows Administration without a number, an arrow or sub pages. A click opens its first page, where the panel lists the rest.</p>'
    '<div class="s32m"><dc-import name="CmpMenuSheet" app="monitoring" page="Dashboards" admin-panel="on" hint-size="1080px,470px"></dc-import></div>'
    '<div class="s32d"><dc-import name="CmpDock" selected="none" open-overlay="menu" hint-size="820px,64px"></dc-import></div></section></div>\n</x-dc>\n'
    '<script type="text/x-dc" data-dc-script data-props=\'{"$preview":{"width":1440,"height":700}}\'>\nclass Component extends DCLogic {\n// S32, DES-168: shows only while the side panel is on. S10 is the menu without it.\nrenderVals() { return {}; }\n}\n</script>\n</body>\n</html>\n')

# ---- 6. canvas entries --------------------------------------------------------------------------------------
cj = json.load(open(P + 'canvas.json')); B = cj['boards']; y = B['AppsPin.dc.html']['y']
B.setdefault('CmpSectionNav.dc.html', {'h': 660, 'is_interactive': True, 'page': 'components', 'title': 'C29 · SectionNav: component', 'w': 688, 'x': 10952, 'y': B['CmpIcon.dc.html']['y']})
for f, title, left, w, h in [
        ('AdminPanel', 'S30 · Administration with the side panel (off by default)', 10640, 1440, 900),
        ('AdminPanelNarrow', 'S31 · Administration below 769px: the panel becomes a menu (off by default)', 12160, W, H),
        ('AdminMenu', 'S32 · Menu with Administration as a single row (off by default)', 13008, 1440, 700)]:
    B.setdefault(f + '.dc.html', {'h': h, 'is_interactive': True, 'page': 'screens', 'title': title, 'w': w, 'x': left, 'y': y})
for f in ['CmpSectionNav', 'AdminPanel', 'AdminPanelNarrow', 'AdminMenu']:
    if f + '.dc.html' not in cj['order']: cj['order'].append(f + '.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)

# ---- 7. R06: the place of the panel ---------------------------------------------------------------------------
r = open(P + 'RefFrame.dc.html').read(); ROW = '<tr><td>Administration side panel</td>'
if ROW in r:  # no builder rewrites R06, so this step replaces its own row
    a = r.index(ROW); r = r[:a] + r[r.index('</tr>', a) + 5:]
a = r.index('<tr><td>Page tabs of the assistant</td>'); b = r.index('</tr>', a) + 5
r = r[:b] + (ROW + '<td>Left edge of the page, below the breadcrumb row, 240px, with its own scroll; the assistant’s page tabs start to its right (S30, C29). Below 769px: an Administration button above the page (S31)</td>'
             '<td><code>SectionSidePanel, SectionNav, SectionNavMenu</code></td><td><span class="rtg tv">Verified in v13.4.0</span></td>'
             '<td><span class="rtg tv">Decided</span> Off by default, as in Grafana. The dock stays centred in the container. The pages keep Grafana’s groups and order, and people see only the pages they can open (owner, 2026-12-28, OD39)</td></tr>') + r[b:]
open(P + 'RefFrame.dc.html', 'w').write(r)
print('admin ok')
