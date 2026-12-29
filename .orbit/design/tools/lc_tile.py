"""C25 IconTile (DES-16): one shared board for the square tile in an app's colour, mounted wherever a tile is drawn.

Before, 18 boards drew their own copy, in nine sizes and six corner radii, and one tile size could hold two icon sizes.
Now the look is only in CmpIconTile.dc.html and the sizes are in tile_kit.py. The icon is C26 · Icon, as in Grafana.
A tile takes its colours from ac and bg (the app's accent). Without them it is neutral, and the control around it can set
--tile-ac and --tile-bg for hover, focus and selection, as the menu's sub page tiles do.
Runs after lc_admin, on finished boards, and before lc_tag and lc_fit. A board that is already mounted is left alone.
"""
import json, os, re
from tile_kit import ICON, NEUTRAL, SIZES, mount

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'project') + '/'
F = "'Inter','Helvetica','Arial',sans-serif"
rd = lambda f: open(P + f + '.dc.html').read()


def wr(f, s):
    if s != rd(f): open(P + f + '.dc.html', 'w').write(s)


def end_of(s, i, tag):  # index after the element <tag> that opens at i
    d = 0
    for m in re.finditer(rf'<{tag}\b|</{tag}>', s[i:]):
        d += 1 if m.group(0)[1] != '/' else -1
        if d == 0: return i + m.end()
    raise SystemExit(f'lc_tile: unclosed <{tag}>')


# ---- 1. the component board ---------------------------------------------------------------------------------
# contrast of the letter or icon on its tile, WCAG
def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True); return (x + .05) / (y + .05)


APPS = [('Monitoring', 'mon', '#58cfec', '#1d353f'), ('Management', 'mgmt', '#e0b46a', '#2f2819'), ('Maintenance', 'mnt', '#5794f2', '#17233b'),
        ('Quality', 'quality', '#73bf69', '#1b2a1d'), ('Energy', 'energy', '#f2cc0c', '#2e2a14')]
_mock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 's22', 'mock.js')).read()
for n, _, ac, bg in APPS: assert re.search(rf"name: '{n}'[^\n]*ac: '{ac}', bg: '{bg}'", _mock), ('lc_tile: the colours of an app changed in mock.js', n)
low = min(contrast(ac, bg) for ac, bg in [a[2:] for a in APPS] + [NEUTRAL])
assert low >= 4.5, 'lc_tile: a tile is under 4.5:1'

LINE = '1px solid rgba(204,204,220,.12)'
CELL = f'padding:10px 16px;border-top:{LINE};display:flex;align-items:center;gap:12px;min-height:60px'
HEAD = f'padding:10px 16px;font:500 12px/18px {F};color:#9fa7b3'
H2 = f'margin:28px 0 8px 16px;font:500 16px/22px {F};color:#eceef1'
TILE = ('<span class="oit" style="{{ %sstyle }}" aria-hidden="true"><sc-if value="{{ %shasIcon }}" hint-placeholder-val="{{ true }}">'
        '<dc-import name="CmpIcon" icon="{{ %sicon }}" size="{{ %sisize }}" hint-size="16px,16px"></dc-import></sc-if>'
        '<sc-if value="{{ %shasLetter }}" hint-placeholder-val="{{ false }}">{{ %sletter }}</sc-if></span>')
tile = lambda pre='': TILE % ((pre,) * 6)
BODY = (
    '<div style="display:contents"><sc-if value="{{ one }}" hint-placeholder-val="{{ true }}">' + tile() + '</sc-if>'
    '<sc-if value="{{ all }}" hint-placeholder-val="{{ false }}">'
    f'<div style="padding:16px 24px 24px;background:#111217;color:#ccccdc;font:400 14px/22px {F}">'
    '<div style="display:grid;grid-template-columns:110px 130px 230px minmax(0,1fr)">'
    + ''.join(f'<div style="{HEAD}">{h}</div>' for h in ('Icon', 'Letter', 'Size', 'Used for'))
    + '<sc-for list="{{ sizes }}" as="r" hint-placeholder-count="5">'
    f'<div style="{CELL}">' + tile('r.') + f'</div><div style="{CELL}">' + tile('r.l_') + '</div>'
    f'<div style="{CELL}">{{{{ r.text }}}}</div><div style="{CELL};color:#9fa7b3">{{{{ r.use }}}}</div></sc-for></div>'
    f'<h2 style="{H2}">Colour</h2><div style="display:flex;flex-wrap:wrap;gap:12px 28px;padding:4px 16px 0">'
    '<sc-for list="{{ colours }}" as="r" hint-placeholder-count="6"><span style="display:inline-flex;align-items:center;gap:10px">'
    + tile('r.') + '<span style="display:flex;flex-direction:column"><span style="color:#eceef1">{{ r.name }}</span>'
    f'<span style="font:400 12px/18px {F};color:#9fa7b3">{{{{ r.ratio }}}}</span></span></span></sc-for></div>'
    f'<h2 style="{H2}">States</h2><div style="display:flex;flex-wrap:wrap;gap:12px 28px;padding:4px 16px 0">'
    '<sc-for list="{{ states }}" as="r" hint-placeholder-count="4"><span style="{{ r.vars }}">' + tile('r.') + '<span>{{ r.name }}</span></span></sc-for></div>'
    f'<p style="margin:24px 16px 0;padding-top:16px;border-top:{LINE}">The tile shows the icon. Without an icon it shows the first letter of the name. '
    'It is decoration: the name always stands beside it, screen readers skip it, and a click belongs to the control around it.</p>'
    '<p style="margin:8px 16px 0;color:#9fa7b3">The colours come from the app’s accent. A tile without them is neutral, and the control around it sets '
    '<code>--tile-ac</code> and <code>--tile-bg</code> for hover, focus and selection. A lifecycle status is not a tile: it is C15 · StatusChip and AppStatus.</p>'
    '</div></sc-if></div>')
LOGIC = r"""class Component extends DCLogic {
// IconTile (C25), DES-16: icon = Grafana IconName, letter = the name to take the first letter from when there is no icon,
// size = xs | sm | md | lg | xl, ac and bg = the app's accent and its dark tint. Without a size the board shows every size.
renderVals() {
const p = this.props; const Z = SIZES_JSON;
const make = (size, icon, name, ac, bg) => { const z = Z[size] || Z.md; const letter = icon ? '' : String(name || '').trim().charAt(0).toUpperCase();
  return { icon: icon || '', isize: z[1], hasIcon: !!icon, hasLetter: !!letter, letter,
    style: 'display:inline-grid;place-items:center;flex:none;box-sizing:border-box;width:' + z[0] + 'px;height:' + z[0] + 'px;border-radius:' + z[3] + 'px;font:500 ' + z[2] + 'px/' + (icon ? 0 : 1) + ' FONT;color:' +  // 0: the runtime wraps the icon in a line of text, which would lift it by 1px
      (ac || 'var(--tile-ac,NEUTRAL_AC)') + ';background:' + (bg || 'var(--tile-bg,NEUTRAL_BG)') }; };
if (p.size) return Object.assign({ one: true, all: false, sizes: [], colours: [], states: [] }, make(p.size, p.icon, p.letter, p.ac, p.bg));
const A = APPS_JSON; const m = A[0];
const pre = (o) => { const q = {}; Object.keys(o).forEach((k) => { q['l_' + k] = o[k]; }); return q; };  // the canvas reads two levels in a loop, r.l_icon
return Object.assign(make('md', '', ''), { one: false, all: true,
  sizes: Object.keys(Z).map((k) => Object.assign(make(k, m.icon, '', m.ac, m.bg), pre(make(k, '', m.name, m.ac, m.bg)), { text: k + ' · ' + Z[k][0] + 'px, icon ' + Z[k][5] + 'px, radius ' + Z[k][3], use: Z[k][4] })),
  colours: A.map((a) => Object.assign(make('lg', a.icon, a.name, a.ac, a.bg), { name: a.name, ratio: a.ratio })),
  states: [['Neutral', ''], ['Hover or focus', '--tile-ac:#58cfec'], ['Selected', '--tile-ac:#58cfec;--tile-bg:#27505e'], ['No icon, no colour', '']].map((x, i) => Object.assign(
    i === 3 ? make('lg', '', 'Safety') : make('lg', 'presentation-play', ''), { name: x[0], vars: 'display:inline-flex;align-items:center;gap:10px;' + x[1] })) });
}
}"""
ICON_PX = {'xs': 12, 'sm': 14, 'md': 16, 'lg': 18, 'xl': 24}  # C26 · Icon, Grafana's getSvgSize
LOGIC = (LOGIC.replace('FONT', F.replace("'", "\\'")).replace('NEUTRAL_AC', NEUTRAL[0]).replace('NEUTRAL_BG', NEUTRAL[1])
         .replace('SIZES_JSON', json.dumps({k: [*v, ICON_PX[v[1]]] for k, v in SIZES.items()}))
         .replace('APPS_JSON', json.dumps([{'name': n, 'icon': ICON[i], 'ac': ac, 'bg': bg, 'ratio': f'{int(contrast(ac, bg) * 10) / 10}:1'} for n, i, ac, bg in APPS]
                                          + [{'name': 'Neutral', 'icon': ICON['safety'], 'ac': '', 'bg': '', 'ratio': f'{int(contrast(*NEUTRAL) * 10) / 10}:1'}])))
cj = json.load(open(P + 'canvas.json')); B = cj['boards']
left = B.get('CmpTag.dc.html') or B['CmpSectionNav.dc.html']  # right of C32. lc_fit fits the height, here and in "height":560 of the board
me = B.setdefault('CmpIconTile.dc.html', {'h': 560, 'page': 'components', 'title': 'C25 · IconTile: component', 'w': 1120, 'x': left['x'] + left['w'] + 80, 'y': left['y']})
if 'CmpIconTile.dc.html' not in cj['order']: cj['order'].append('CmpIconTile.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
PROPS = {'icon': {'editor': 'text', 'default': ''}, 'letter': {'editor': 'text', 'default': ''},
         'size': {'editor': 'enum', 'options': [''] + list(SIZES), 'default': ''},
         'ac': {'editor': 'color', 'default': ''}, 'bg': {'editor': 'color', 'default': ''}, '$preview': {'width': me['w'], 'height': me['h']}}
open(P + 'CmpIconTile.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>IconTile</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">'
    '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>\n' + BODY + '\n</x-dc>\n'
    f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{LOGIC}\n</script>\n</body>\n</html>\n")

# ---- 2. component boards: each hand-drawn tile, by the start tag it has -------------------------------------
EDGE = ';margin:-1px'  # a tile that was 30 or 38px is 32 or 40 now: the extra pixel lies over the space around it, so nothing moves
H = lambda pre='', size='', letter='', ac='tac', bg='tbg', icon='tic', more='': mount(
    size, f'{{{{ {pre}{icon} }}}}', f'{{{{ {pre}{letter} }}}}' if letter else '', f'{{{{ {pre}{ac} }}}}' if ac else '', f'{{{{ {pre}{bg} }}}}' if bg else '', more)
SPAN = lambda style, cls='tl': f'<span class="{cls}" style="{style}">'
BOX = 'display:grid;place-items:center;flex:none;width:{0}px;height:{0}px;border-radius:6px;'
PAIR = lambda flag: f'<sc-if value="{{{{ {flag} }}}}" hint-placeholder-val="{{{{ true }}}}"><span class="tl"'  # the icon tile, then the letter tile
CMP = {
    'CmpAppCard': [(SPAN('{{ tile }}'), H(size='xl', letter='name'))],
    'CmpAppPreview': [(SPAN('{{ tile }}'), H(size='xl', letter='name')), ('<span class="{{ r.tcls }}">', H('r.', 'lg', 'name'))],
    'CmpAppManage': [(SPAN('{{ tile32 }}'), H(size='lg', letter='name', ac='ac', bg='bg')), (SPAN('{{ tile22 }}'), H(size='xs', letter='name', ac='ac', bg='bg'))]
                    + [(SPAN('{{ p%d.tile }}' % i), mount('md', '{{ p%d.tic }}' % i, '{{ p%d.name }}' % i, '{{ ac }}', '{{ bg }}')) for i in range(3)],
    'CmpPageCard': [(SPAN('{{ c.tile }}'), H('c.', 'lg', 'name')), (SPAN('{{ r.tile }}'), H('r.', 'xs', 'name'))],
    'CmpPagePanel': [(SPAN('{{ p.tileS }}'), H('p.', 'xs', 'name')), (SPAN('{{ p.tile }}'), H('p.', 'xl', 'name'))],
    'CmpDockPreview': [(SPAN('{{ m.tile }}'), H('m.', 'xs', 'label'))],
    'CmpDockPages': [('<span class="agt">', H('c.', 'sm', 'name'))],
    'CmpLifecycle': [(SPAN('{{ tileStyle }}'), H(size='xl', ac='suAc', bg='suBg', icon='lookIcon'))],
    'CmpBookmarkAdd': [(SPAN('{{ tileStyle }}', 'mtl'), H(size='lg', letter='appName', more=EDGE)), ('<span class="brt">', H('r.', '{{ r.tsize }}', 'label', ac='', bg=''))],
    'CmpDock': [(PAIR('glyph'), H(size='lg', letter='appName', more=EDGE))],
    'CmpMenuSheet': [(PAIR('hasIcon'), H(size='lg', letter='appName', more=EDGE)), (PAIR('ap.hasIcon'), H('ap.', 'md', 'name')),
                     ('<span class="tl"><sc-if value="{{ t.', H('t.', 'xl', 'label', ac='', bg='', more=EDGE)),
                     ('<span class="tl"><sc-if value="{{ pi_', H(size='xl', letter='pageName', ac='', bg='', icon='pgTic', more=EDGE))],
    'CmpAppSwitcher': [(SPAN('{{ t_energy }}'), mount('md', ICON['energy'], '', '{{ e_ac }}', '{{ e_bg }}'))],
}
# the two boards whose logic is not in tools/s22: (old, new), once
LOGIC_EDITS = {
    'CmpDock': [("initial: app.name[0], glyph: !!ic, noGlyph: !ic, i_mon: ic === 'mon', i_mgmt: ic === 'mgmt', i_mnt: ic === 'mnt', tileStyle: 'background:' + app.bg + ';color:' + app.ac,",
                 f"tic: ({json.dumps({k: ICON[k] for k in ('mon', 'mgmt', 'mnt')})})[ic] || '', tac: app.ac, tbg: app.bg,")],
    'CmpAppSwitcher': [("t_energy: vars + ';display:grid;place-items:center;flex:none;width:28px;height:28px;border-radius:6px;background:var(--bg);color:var(--ac)',",
                        "e_ac: look.ac || '#f2cc0c', e_bg: look.bg || '#2e2a14',")],
}
NAMES = '|'.join(('tl', 'mtl', 'mtl2', 'agt', 'apt', 'brt'))
DRAWN = re.compile(rf'<span class="(?:{NAMES})(?: (?:mtl2?|sub))?"[^>]*>')
SIZE_OF = {20: 'xs', 22: 'xs', 24: 'sm', 26: 'sm', 28: 'md', 30: 'lg', 32: 'lg', 38: 'xl', 40: 'xl'}


def checked_icons(f, old):  # the icons a hand-drawn tile could show are the ones tileIcon() gives for the same keys
    for key, icon in re.findall(r'<sc-if value="\{\{ (?:\w+\.)?p?i_(\w+) \}\}"[^>]*><span class="oic[^>]*><dc-import name="CmpIcon" icon="([^"]+)"', old):
        assert ICON.get(key) == icon, ('lc_tile: tileIcon() in mock.js does not match the tile', f, key, icon, ICON.get(key))


def static(tag, inner):  # a tile a reference board draws with fixed values
    m = re.search(r'name="CmpIcon" icon="([^"]+)"', inner); st = (re.search(r'style="([^"]*)"', tag) or [0, ''])[1]
    get = lambda k: (re.search(rf'(?<![-\w]){k}:([^;"]+)', st) or [0, ''])[1]
    px = int((get('width') or '38px')[:-2])  # no size of its own: the menu's sub page tile, 38px in the stylesheet
    ac, bg = get('color'), get('background')
    return mount(SIZE_OF[px], m.group(1), '', *(('', '') if (ac, bg) == NEUTRAL else (ac, bg)), EDGE if px in (30, 38) else '')


# ---- 3. the styles: a rule for a state sets the two variables, the rest goes ---------------------------------
RULE = re.compile(r'([^{}]+)\{([^{}]*)\}')
ON = re.compile(rf'\.(?:{NAMES})(?![\w-])')
STATE = re.compile(r'(\.(?:mzt|brw)(?:[.:][^\s]*))\s+\.(?:tl|brt)$')


def split(sel):  # at commas outside brackets
    out, d, cur = [], 0, ''
    for c in sel:
        d += (c == '(') - (c == ')')
        if c == ',' and d == 0: out.append(cur); cur = ''
        else: cur += c
    return out + [cur]


def restyle(css):
    def one(m):
        sels = split(m.group(1)); mine = [x for x in sels if ON.search(x)]
        if not mine: return m.group(0)
        rest = [x for x in sels if x not in mine]; out = ','.join(rest) + '{' + m.group(2) + '}' if rest else ''
        lead = re.match(r'\s*(?:/\*.*?\*/\s*)*', m.group(1), re.S).group(0) if not rest else ''  # a comment before the rule stays
        st = [STATE.search(x.strip()) for x in mine]; val = lambda k: (re.search(rf'(?<![-\w]){k}:([^;]+)', m.group(2)) or [0, ''])[1]
        ac, bg = val('color'), val('background')
        if all(st) and (ac or bg) and not re.search(r'width|height', m.group(2)):
            if (ac, bg) == ('#c9cdd3', '#2a2e35'): ac, bg = NEUTRAL
            v = ';'.join(f'{k}:{x}' for k, x in (('--tile-ac', ac), ('--tile-bg', bg)) if x)
            out += ','.join(x.group(1) for x in st) + '{' + v + '}'
        return lead + out
    return RULE.sub(one, css)


boards = tiles = 0
for g in sorted(os.listdir(P)):
    f = g[:-8]
    if not g.endswith('.dc.html') or f in ('CmpIconTile', 'CmpIcon'): continue
    s = rd(f); a, b = s.index('</helmet>'), s.index('</x-dc>'); body = s[a:b]; n = 0
    for start, new in CMP.get(f, []):
        i = body.find(start)
        if i < 0:
            if new not in body: raise SystemExit(f'lc_tile: {f} neither draws nor mounts the tile {start[:70]}')
            continue
        while i >= 0:
            if start.startswith('<sc-if'):  # the icon tile and the letter tile are two branches of one place
                j = end_of(body, i, 'sc-if'); assert re.match(r'<sc-if value="\{\{ (?:ap\.)?no(?:Icon|Glyph) \}\}"', body[j:]), f; j = end_of(body, j, 'sc-if')
            else: j = end_of(body, i, 'span')
            checked_icons(f, body[i:j]); body = body[:i] + new + body[j:]; n += 1; i = body.find(start)
    while True:
        m = DRAWN.search(body)
        if not m: break
        j = end_of(body, m.start(), 'span'); assert '{{' not in body[m.start():j], ('lc_tile: a tile with logic that CMP does not list', f, m.group(0))
        body = body[:m.start()] + static(m.group(0), body[m.start():j]) + body[j:]; n += 1
    if not n: continue
    head = re.sub(r'<style>(.*?)</style>', lambda m: '<style>' + restyle(m.group(1)) + '</style>', s[:a], flags=re.S); tail = s[b:]
    for old, new in LOGIC_EDITS.get(f, []):
        assert tail.count(old) == 1, ('lc_tile: the logic changed', f); tail = tail.replace(old, new)
    wr(f, head + body + tail); boards += 1; tiles += n
left = [(g, m.group(0)) for g in os.listdir(P) if g.endswith('.dc.html') for m in DRAWN.finditer(open(P + g).read())]
assert not left, left[:3]
print('lc_tile: C25 drawn;', tiles, 'tiles on', boards, 'boards')
