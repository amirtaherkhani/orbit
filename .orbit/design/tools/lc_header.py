"""C23 PageHeader + PageTabs: one shared board for the top of every page, mounted by the page templates.

Follows Grafana's Page (public/app/core/components/Page/): PageHeader shows the title with its logo or icon,
the info items next to the title (label over value, split by a thin line), the subtitle under it and the
actions on the right; PageTabs draws a TabsBar from pageNav.children, only when there are children, each tab
with an optional counter. In Grafana every tab is a link (child.url) or an onClick, so the page behind a tab
loads by its route; the board only reports which tab was picked (onTab) and which action was pressed (onAction).
Runs after lc_crumb and swaps the hand-drawn header and tabs regions of the page templates for one mount, and the
headers inside the view components (Manage, Lifecycle, Apps, Bookmarks), which the app screens and the Prototype mount.
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
N = 5  # actions and tabs

# ---- 1. the component board -------------------------------------------------------------
def svg(inner):
    return ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true" style="width:16px;height:16px;flex:none">{inner}</svg>')


# the app icons are drawn once, on C13 AppCard; sized here for the 32px tile
ICONS = re.search(r'(?:<sc-if value="\{\{ i_\w+ \}\}"[^>]*>(?:<svg.*?</svg>|<span class="oic.*?</span>)</sc-if>)+', open(P + 'CmpAppCard.dc.html').read(), re.S).group(0)
ICONS = ICONS.replace('class="i gf"', 'style="width:20px;height:20px;fill:currentColor"').replace('class="i"', 'style="width:20px;height:20px"')
ICONS = re.sub(r'<span class="oic[^"]*" style="[^"]*"', '<span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0;width:20px;height:20px"', ICONS)  # C26 mounts (lc_icon)
APPS = re.findall(r'i_(\w+)', ICONS)
COG = svg('<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>')
REFRESH = svg('<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/>')
UP = svg('<path d="M12 19V5"/><path d="m5 12 7-7 7 7"/>').replace('16px', '14px')
BODY = (
    '<div style="display:flex;flex-direction:column;gap:16px;font-family:\'Inter\',\'Helvetica\',\'Arial\',sans-serif">'
    '<header style="display:flex;flex-wrap:wrap;gap:8px 24px;align-items:flex-start">'
    '<div style="display:flex;flex-direction:column;gap:6px;flex:1;min-width:200px">'
    '<div style="display:flex;flex-wrap:wrap;gap:8px 32px;justify-content:space-between;align-items:center">'
    '<div style="display:flex;align-items:center;gap:12px;min-width:0">'
    '<sc-if value="{{ hasTile }}" hint-placeholder-val="{{ false }}"><span aria-hidden="true" style="{{ tileStyle }}">{{ tile }}' + ICONS + '</span></sc-if>'
    '<h1 style="margin:0;font:400 28px/32px \'Inter\',\'Helvetica\',\'Arial\',sans-serif;color:#eceef1">{{ title }}</h1></div>'
    '<sc-if value="{{ hasInfo }}" hint-placeholder-val="{{ false }}"><div style="display:flex;gap:12px">'
    '<sc-for list="{{ info }}" as="f" hint-placeholder-count="2">'
    '<sc-if value="{{ f.sep }}" hint-placeholder-val="{{ false }}"><span style="border-left:1px solid rgba(204,204,220,.12)"></span></sc-if>'
    '<div style="display:flex;flex-direction:column;gap:4px;font:400 12px/18px \'Inter\',\'Helvetica\',\'Arial\',sans-serif;color:#c9cdd3">'
    '<span style="color:#8d939c">{{ f.label }}</span>{{ f.value }}</div></sc-for></div></sc-if></div>'
    '<sc-if value="{{ hasSub }}" hint-placeholder-val="{{ true }}"><div style="color:#9fa7b3;font:400 14px/22px \'Inter\',\'Helvetica\',\'Arial\',sans-serif;display:flex;align-items:center;gap:8px;flex-wrap:wrap">{{ sub }}'
    '<sc-if value="{{ hasStatus }}" hint-placeholder-val="{{ false }}"><dc-import name="CmpStatusChip" kind="chip" status="{{ status }}" hint-size="130px,22px"></dc-import></sc-if>'
    '<sc-if value="{{ hasUpd }}" hint-placeholder-val="{{ false }}"><span style="display:inline-flex;align-items:center;gap:4px;color:#6e9fff">' + UP + '{{ upd }}</span></sc-if>'
    '<sc-if value="{{ hasSub2 }}" hint-placeholder-val="{{ false }}"><span>{{ sub2 }}</span></sc-if></div></sc-if></div>'
    '<div style="display:flex;gap:8px;flex-wrap:wrap">'
    '<sc-for list="{{ acts }}" as="a" hint-placeholder-count="2">'
    '<sc-if value="{{ a.btn }}" hint-placeholder-val="{{ true }}"><button type="button" onClick="{{ a.go }}" style="{{ a.style }}">'
    '<sc-if value="{{ a.cog }}" hint-placeholder-val="{{ false }}">' + COG + '</sc-if><sc-if value="{{ a.refresh }}" hint-placeholder-val="{{ false }}">' + REFRESH + '</sc-if>{{ a.label }}</button></sc-if>'
    '<sc-if value="{{ a.lc }}" hint-placeholder-val="{{ false }}"><dc-import name="CmpLcButton" action="setup" label="{{ a.label }}" href="{{ a.href }}" on-click="{{ a.lcGo }}" large="true" hint-size="110px,36px"></dc-import></sc-if></sc-for>'
    '</div></header>'
    '<sc-if value="{{ hasTabs }}" hint-placeholder-val="{{ true }}"><nav role="tablist" style="display:flex;gap:4px;border-bottom:1px solid rgba(204,204,220,.12)">'
    '<sc-for list="{{ tabs }}" as="t" hint-placeholder-count="3"><button type="button" role="tab" aria-selected="{{ t.on }}" onClick="{{ t.go }}" style="{{ t.style }}">{{ t.label }}'
    '<sc-if value="{{ t.hasN }}" hint-placeholder-val="{{ false }}"><span style="{{ t.nStyle }}">{{ t.n }}</span></sc-if>'
    '</button></sc-for></nav></sc-if></div>')

JS = r"""class Component extends DCLogic {
// PageHeader + PageTabs (C23), as Grafana's Page draws them: title, info, subtitle, actions; tabs only when given.
// A tab click is kept here too, so the board can be tried on its own; a screen listens with on-tab.
constructor(props) { super(props); this.state = { sel: null }; }
renderVals() {
const p = this.props.title === undefined ? Object.assign({}, DEMO_JSON, this.props) : this.props; const F = "'Inter','Helvetica','Arial',sans-serif";
const btn = 'display:inline-flex;align-items:center;gap:6px;height:36px;padding:0 14px;border-radius:6px;cursor:pointer;font:500 14px/22px ' + F + ';';
const KIND = { secondary: 'border:1px solid rgba(204,204,220,.2);background:#23262c;color:#e2e4e8',
  primary: 'border:1px solid #f2f2f2;background:#f2f2f2;color:#111',  // white: section 10.11
  destructive: 'border:1px solid rgba(255,82,134,.55);background:transparent;color:#ff5286' };
const ids = [1, 2, 3, 4, 5];
const acts = ids.filter((i) => p['a' + i]).map((i) => ({ label: p['a' + i], lc: p['k' + i] === 'lifecycle', btn: p['k' + i] !== 'lifecycle', href: p['h' + i] || '',
  cog: p['x' + i] === 'cog', refresh: p['x' + i] === 'refresh', lcGo: p.onAction ? () => p.onAction(i) : undefined, style: btn + (KIND[p['k' + i]] || KIND.secondary),
  go: () => { if (typeof p.onAction === 'function') p.onAction(i); } }));
const info = [1, 2, 3].filter((i) => p['i' + i + 'l']).map((i, k) => ({ label: p['i' + i + 'l'], value: p['i' + i + 'v'] || '', sep: k > 0 }));
const cur = (!p.onTab && this.state.sel) || Number(p.tab) || 1;  // a screen that listens decides the tab
const tabs = ids.filter((i) => p['t' + i]).map((i) => ({ label: p['t' + i], n: p['n' + i] || '', hasN: !!p['n' + i], on: i === cur,
  nStyle: 'margin-left:8px;padding:0 6px;border-radius:9px;font:500 12px/18px ' + F + ';' + (String(p.warn) === String(i) ? 'background:#2e2417;color:#fbad37' : 'background:rgba(204,204,220,.12);color:#c9cdd3'),
  style: 'display:inline-flex;align-items:center;padding:8px 14px;border:0;border-bottom:2px solid ' + (i === cur ? '#ff9830' : 'transparent') +
    ';background:none;cursor:pointer;font:400 14px/22px ' + F + ';color:' + (i === cur ? '#eceef1' : '#9fa7b3'),
  go: () => { this.setState({ sel: i }); if (typeof p.onTab === 'function') p.onTab(i); } }));
const app = APPS_JSON.indexOf(p.icon) >= 0 ? p.icon : '';
const v = { title: p.title || 'Page title', sub: p.sub || '', hasSub: !!(p.sub || p.status || p.sub2), status: p.status || '', hasStatus: !!p.status, upd: p.upd || '', hasUpd: !!p.upd, sub2: p.sub2 || '', hasSub2: !!p.sub2, acts, info, hasInfo: info.length > 0, tabs, hasTabs: tabs.length > 0,
  tile: app ? '' : (p.tile || '').charAt(0), hasTile: !!(app || p.tile),
  tileStyle: 'display:grid;place-items:center;width:32px;height:32px;border-radius:6px;font:600 16px/1 ' + F + ';background:' + (p.bg || '#2a2e35') + ';color:' + (p.ac || '#eceef1') };
APPS_JSON.forEach((k) => { v['i_' + k] = k === app; });
return v;
}
}"""
KINDS = ['secondary', 'primary', 'destructive', 'lifecycle']
DEMO = {'title': 'Users', 'sub': 'Manage users in Grafana.', 'a1': 'Invite', 'a2': 'New user', 'k2': 'primary',
        't1': 'All users', 'n1': '12', 't2': 'Organization users', 'n2': '8', 't3': 'Teams', 't4': 'Service accounts'}  # the board on its own
KEYS = (['title', 'sub', 'sub2', 'upd', 'status', 'icon', 'tile', 'warn'] + [f'i{i}{x}' for i in (1, 2, 3) for x in 'lv'] + [f'{c}{i}' for c in 'akhxtn' for i in range(1, N + 1)])
PROPS = {
    **{k: {'editor': 'enum', 'options': KINDS, 'default': DEMO.get(k, 'secondary')} if k[0] == 'k' and k[1:].isdigit()
       else {'editor': 'text', 'default': DEMO.get(k, '')} for k in KEYS},
    'ac': {'editor': 'color', 'default': '#eceef1'}, 'bg': {'editor': 'color', 'default': '#2a2e35'},
    'tab': {'editor': 'enum', 'options': [str(i) for i in range(1, N + 1)], 'default': '1'},
    'onAction': {'editor': None}, 'onTab': {'editor': None},
    '$preview': {'width': 1200, 'height': 130},
}
HELMET = ('<helmet>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'
          '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>')
JS = JS.replace('APPS_JSON', json.dumps(APPS)).replace('DEMO_JSON', json.dumps(DEMO, ensure_ascii=False))  # the board on its own shows the example
board = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>PageHeader</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
         f'{HELMET}\n{BODY}\n</x-dc>\n'
         f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{JS}\n</script>\n</body>\n</html>\n")
if not os.path.exists(P + 'CmpPageHeader.dc.html') or open(P + 'CmpPageHeader.dc.html').read() != board:
    open(P + 'CmpPageHeader.dc.html', 'w').write(board)

# ---- 2. the page templates --------------------------------------------------------------
PR, DG, LC = 'primary', 'destructive', 'lifecycle'
HEADS = {
    'PageShell': dict(title='Page title', sub='Subtitle explains the page in one line',
                      acts=[('Destructive', DG), ('Secondary', ''), ('Primary action', PR)], tabs=['Overview', 'Settings', 'Access']),
    'PageList': dict(title='Items', sub='All items in this workspace', acts=[('New item', PR)]),
    'PageDetail': dict(title='Object name', sub='id · version · status',
                       info=[('Version', '1.4.0'), ('Status', 'Active'), ('Updated', '2 days ago')],
                       acts=[('Uninstall', DG), ('Disable', DG), ('Lifecycle step', LC), ('Settings', ''), ('Open', PR)],
                       tabs=['Overview', ('Pages', '6'), 'Health']),
    'PageSettings': dict(title='Settings', sub='Change how this workspace behaves', tabs=['General', 'Access', 'Plugins']),
}


def mount(h, extra=''):
    a = {k: 'secondary' if k[0] == 'k' and k[1:].isdigit() else '' for k in KEYS}  # every prop is given, so no default fills a slot
    a.update({k: h[k] for k in KEYS + ['ac', 'bg'] if k in h})
    for i, (l, v) in enumerate(h.get('info', []), 1): a.update({f'i{i}l': l, f'i{i}v': v})
    for i, (l, k, *more) in enumerate(h.get('acts', []), 1):  # label, kind, icon, link
        icon, href = (*more, '', '')[:2]
        a.update({f'a{i}': l, f'k{i}': k or 'secondary', f'x{i}': icon, f'h{i}': href})
    for i, t in enumerate(h.get('tabs', []), 1):
        a[f't{i}'], a[f'n{i}'] = t if isinstance(t, tuple) else (t, '')
    hgt = 60 + (56 if h.get('tabs') else 0)
    return '<dc-import name="CmpPageHeader"' + ''.join(f' {k}="{v}"' for k, v in a.items()) + extra + f' hint-size="100%,{hgt}px"></dc-import>'


def block(s, i):  # end of the <div> that opens at i
    d = 0
    for m in re.finditer(r'<(/?)div\b', s[i:]):
        d += -1 if m.group(1) else 1
        if d == 0: return s.index('>', i + m.start()) + 1


# ---- 3. the view components ---------------------------------------------------------------
def put(b, pat, *mounts, wrap='{}'):  # swaps each hand-drawn header, or the mount of an earlier build, in order
    f = P + b + '.dc.html'; s = open(f).read(); it = iter(mounts)
    n, k = re.subn(r'<dc-import name="CmpPageHeader"[^>]*></dc-import>', lambda m: next(it), s)
    if not k: n, k = re.subn(pat, lambda m: wrap.format(next(it)), s, flags=re.S)
    assert k == len(mounts), ('lc_header: expected', len(mounts), 'headers, found', k, b)
    n = re.sub(r'<div class="gtb" role="tablist" aria-label="Manage .*?</div>', '', n, flags=re.S)  # Manage: C23 draws the tabs, over the full width as Grafana does
    if n != s: open(f, 'w').write(n)


UNI, DIS, SET, OPEN = ('Uninstall', DG), ('Disable', DG), ('Plugin settings', '', 'cog'), ('Open app', PR)
SECTION = r'<section style="grid-column:span 12;display:flex;align-items:center;justify-content:space-between.*?</section>'
put('CmpAppManage', SECTION, mount(dict(
    title='{{ name }}', sub='{{ hdSub }}', status='{{ st }}', sub2='{{ hdSince }}', icon='{{ id }}', ac='{{ ac }}', bg='{{ bg }}', warn='5',
    acts=[UNI, DIS, ('Open setup', LC, '', 'AppSetup.dc.html'), SET, OPEN],
    tabs=['Overview', ('Pages', '{{ nPages }}'), 'Access', ('Data sources', '2'), ('Health', '{{ nWarn }}')]),
    ' tab="{{ hdTab }}" on-tab="{{ hdGo }}"'))
put('CmpLifecycle', SECTION,
    mount(dict(title='Quality', sub='acme-quality-app · v1.0.1 ·', status='review', sub2='· Step 2 of 6: Review', icon='quality', ac='#73bf69', bg='#1b2a1d', acts=[UNI, SET])),
    mount(dict(title='Energy', sub='acme-energy-app · v0.2.0 ·', status='setupwip', sub2='· Step 3 of 6: Setup', icon='energy', ac='#f2cc0c', bg='#2b2710', acts=[UNI, SET])),
    mount(dict(title='Maintenance', sub='acme-maintenance-app · v0.4.0 ·', status='review', upd='from v0.3.2', sub2='· Step 2 of 6: Review', icon='maintenance', ac='#5794f2', bg='#17233b', acts=[UNI, DIS, SET, OPEN])))
put('CmpAppsView', r'<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:16px;width:100%"><div><h2.*?</div><div.*?</div></div>',
    mount(dict(title='Apps', sub='Apps installed in this Grafana, for Main Org. An app is initialized, reviewed, set up, validated and migrated before it is enabled. You see the actions you are allowed to take.',
               acts=[('Check for updates', '', 'refresh')])), wrap='<div style="width:100%">{}</div>')
put('CmpDockPages', r'<div><h2 .*?</div>',
    mount(dict(title='Bookmarks', sub='Bookmark the pages and sub pages you use most. The dock shows the bookmarks of the active app; the Bookmarks button lists all of them. The app home is always in the dock, so it is not a bookmark.')),
    wrap='<div style="width:100%">{}</div>')

# ---- 4. the page templates' regions -------------------------------------------------------
HEAD = re.compile(r'<div class="rg pgph"[^>]*><span class="pgl">(Page header|C23 · )')
TABS = re.compile(r'<div class="rg pgph"[^>]*><span class="pgl">Tabs · ')
for b, h in HEADS.items():
    f = P + b + '.dc.html'; s = open(f).read()
    m = HEAD.search(s); assert m, ('lc_header: no page header region in', b)
    e = block(s, m.start())
    if TABS.match(s, e): e = block(s, e)
    n = (s[:m.start()] + '<div class="rg pgph" style="padding:16px 16px 0"><span class="pgl">C23 · PageHeader + PageTabs (tabs only when pageNav.children)</span>'
         + mount(h) + '</div>' + s[e:])
    assert not TABS.search(n), ('lc_header: a hand-drawn tabs row is left in', b)
    if n != s: open(f, 'w').write(n)

# ---- 5. the canvas entry ----------------------------------------------------------------
cj = json.load(open(P + 'canvas.json'))
cj['boards'].setdefault('CmpPageHeader.dc.html', {'h': 130, 'title': 'C23 · PageHeader + PageTabs: component', 'w': 1200, 'x': 6996, 'y': 11956, 'page': 'components'})
if 'CmpPageHeader.dc.html' not in cj['order']: cj['order'].append('CmpPageHeader.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
print('header ok', len(HEADS))
