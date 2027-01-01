"""M02 Dashboard sample (DES-25, #46): one shared copy of the stock Grafana dashboard that some boards show inside the shell.

It is mock content, not a component: nothing in public/app/orbit builds it (ARCHITECTURE 9.3), so it has no contract in
components.json and no C number. Before, S03 drew it, lc_proto copied it into the Prototype, and the Prototype's copies
(S24, S25, S27 to S31) carried it too: nine equal copies. P04 only had empty panel boxes.
Now the panels are only in SampleDashboard.dc.html. rows="all" shows every row (S03, the Prototype), rows="short" the first two
(P04). Without rows the board shows a line about itself and every row.
The look is written on the elements, so it does not depend on the stylesheet of the board around it.
Runs after lc_admin, so that the boards made from the Prototype are there, and before lc_tile, lc_button, lc_tag and lc_fit.
A board that is already mounted is left alone: no builder redraws S03, so from the second build on lc_proto copies the mount.
"""
import json, os, re
from tag_kit import short

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'project') + '/'
NAME, FILE = 'SampleDashboard', 'SampleDashboard.dc.html'
rd = lambda f: open(P + f).read()

# ---- 1. the content: change a number, a panel or a colour here, and every board follows ----------------------
F = "'Inter','Helvetica','Arial',sans-serif"
GREEN, YELLOW, BLUE, ORANGE = '#73bf69', '#f2cc0c', '#5794f2', '#ff9830'  # Grafana's green, yellow, blue and orange
STATS = [('CPU Utilisation', '38.2%', GREEN), ('CPU Requests Commitment', '74.5%', GREEN), ('CPU Limits Commitment', '91.0%', ORANGE),
         ('Memory Utilisation', '61.7%', GREEN), ('Memory Requests Commitment', '68.3%', GREEN), ('Memory Limits Commitment', '112%', ORANGE)]
SERIES = [('default', BLUE, 'M0 60C60 55 120 70 180 50S300 40 400 45'), ('kube-system', YELLOW, 'M0 85C60 82 120 92 180 78S300 70 400 72'),
          ('monitoring', GREEN, 'M0 120C60 118 120 124 180 112S300 108 400 110')]  # drawn back to front; the legend lists them front first
COLS = ['Namespace', 'Pods', 'Workloads', 'CPU Usage', 'CPU Requests', 'CPU Requests %', 'CPU Limits', 'CPU Limits %']
QUOTA = [('monitoring', '14', '6', '0.84', '1.20', '70.0%', '2.00', '42.0%'), ('kube-system', '22', '9', '0.31', '0.65', '47.7%', '1.10', '28.2%'),
         ('default', '5', '3', '0.12', '0.30', '40.0%', '0.60', '20.0%')]
CLOSED = ['Memory', 'Network']  # rows shown collapsed

# ---- 2. the look ---------------------------------------------------------------------------------------------
LINE, GAP = '1px solid rgba(204,204,220,.12)', 12
PANEL = f'min-width:0;padding:14px;border:{LINE};border-radius:6px;background:#181b1f;color:#ccccdc;font:400 14px/22px {F}'
TITLE = 'margin-bottom:10px;font-size:14px;font-weight:500;color:#fff'
ONE_ROW = 800  # px: a narrower page stacks the six stats, as Grafana stacks every panel below its md breakpoint (769px, SceneGridLayout)


def row(name, open_=True):
    icon = 'angle-down' if open_ else 'angle-right'
    return (f'<div style="padding:6px 2px;font:500 16px/22px {F};color:#fff"><span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0;'
            f'width:14px;height:14px;vertical-align:-3px" aria-hidden="true"><dc-import name="CmpIcon" icon="{icon}" size="sm" hint-size="14px,14px"></dc-import></span> {name}</div>')


def panel(title, body, more=''): return f'<section style="{PANEL}{more}"><div style="{TITLE}">{title}</div>{body}</section>'


stats = (f'<div style="display:flex;flex-wrap:wrap;gap:{GAP}px">' + ''.join(
    panel(t, f'<div style="margin-top:auto;font-size:38px;font-weight:500;line-height:1.2;text-align:center;color:{c}">{v}</div>',
          f';box-sizing:border-box;flex:1 1 calc(({ONE_ROW}px - 100%)*999);min-height:112px;display:flex;flex-direction:column') for t, v, c in STATS) + '</div>')
chart = panel('CPU Usage', '<svg viewBox="0 0 400 150" preserveAspectRatio="none" style="{{ chart }}" aria-hidden="true">'
              '<path d="M0 37H400M0 75H400M0 112H400" stroke="#2a2d33" stroke-width="1"></path>'
              + ''.join(f'<path d="{d} L400 150L0 150Z" fill="{c}" fill-opacity=".35" stroke="{c}" stroke-width="1.5"></path>' for _, c, d in SERIES)
              + '</svg><div style="display:flex;gap:16px;margin-top:8px;font-size:12px">' + ''.join(
                  f'<span><i style="display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle;background:{c}"></i>{n}</span>'
                  for n, c, _ in reversed(SERIES)) + '</div>')
CELL = f'padding:8px 10px;border-bottom:{LINE}'
quota = panel('CPU Quota', '<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse"><tbody><tr>'
              + ''.join(f'<th style="{CELL};font-weight:500;color:#fff;text-align:left;white-space:nowrap">{c}</th>' for c in COLS) + '</tr>'
              + ''.join('<tr>' + ''.join(f'<td style="{CELL}">' + (f'<span style="color:#6ccfdc;font-size:14px">{v}</span>' if i == 0 else v) + '</td>'
                                         for i, v in enumerate(r)) + '</tr>' for r in QUOTA) + '</tbody></table></div>')
ROWS = [row('Headlines'), stats, row('CPU'), chart]
MORE = [row('CPU Quota'), quota] + [row(n, False) for n in CLOSED]
hold = lambda parts, more='': f'<div style="display:grid;grid-template-columns:minmax(0,1fr);gap:{GAP}px;align-content:start{more}">' + ''.join(parts) + '</div>'
BODY = ('<div style="{{ page }}"><sc-if value="{{ board }}" hint-placeholder-val="{{ false }}">'
        f'<p style="margin:0 0 16px;max-width:900px;font:400 14px/22px {F};color:#aeb4bd">' + short('Grafana sample') + ' A stock Grafana dashboard with made-up numbers. '
        'S03, P04 and the Prototype show it inside the shell, to check what is around it. Nothing here is built in Orbit.</p></sc-if>'
        + hold(ROWS) + '<sc-if value="{{ more }}" hint-placeholder-val="{{ true }}">' + hold(MORE, f';margin-top:{GAP}px') + '</sc-if></div>')
LOGIC = """class Component extends DCLogic {
// Dashboard sample (M02), DES-25: mock content, not a component of Orbit. rows = all | short (Headlines and CPU only, a lower chart).
renderVals() {
const r = this.props.rows; const board = r !== 'all' && r !== 'short';
return { board, more: r !== 'short', chart: 'width:100%;height:' + (r === 'short' ? 120 : 220) + 'px', page: board ? 'padding:24px;background:#0a0b0e' : 'min-width:0' };
}
}"""

cj = json.load(open(P + 'canvas.json')); B = cj['boards']
p7 = B['PageDetail.dc.html']  # page 4, right of P07: Grafana content inside the shell. lc_fit fits the height, here and in "height":600 of the board
me = B.setdefault(FILE, {'h': 600, 'page': p7['page'], 'title': 'M02 · Dashboard sample: mock content', 'w': 1400, 'x': p7['x'] + p7['w'] + 80, 'y': p7['y']})
if FILE not in cj['order']: cj['order'].append(FILE)
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
PROPS = {'rows': {'editor': 'enum', 'options': ['', 'all', 'short'], 'default': ''}, '$preview': {'width': me['w'], 'height': me['h']}}
open(P + FILE, 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Dashboard sample</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">'
    '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>\n' + BODY + '\n</x-dc>\n'
    f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{LOGIC}\n</script>\n</body>\n</html>\n")


# ---- 3. every drawn copy becomes a mount ---------------------------------------------------------------------
def mount(rows, h): return f'<div style="grid-column:span 12;min-width:0"><dc-import name="{NAME}" rows="{rows}" hint-size="100%,{h}px"></dc-import></div>'


# the drawn sample: from its first row header, right after main or the Prototype's view flag opens, to its last one
DRAWN = re.compile(r'<div class="rh">(?:(?!<div class="rh">).)*? Headlines</div>.*? Network</div>', re.S)
boards = 0
for g in sorted(os.listdir(P)):
    if not g.endswith('.dc.html') or g == FILE: continue
    s = rd(g); t, n = DRAWN.subn(lambda m: mount('all', 990), s); assert n < 2, ('lc_sample: two samples on one board', g)
    if n: open(P + g, 'w').write(t); boards += 1

# P04: its panel grid shows the sample's first rows in place of four empty boxes. tpl_build writes this board new in every build.
f = 'PageDashboard.dc.html'; s = rd(f)
GRID = '<div class="rg pgph" style="padding:16px"><span class="pgl">Panel grid · DashboardScene</span>'
a = s.index(GRID); depth = 0
for m in re.finditer(r'<div\b|</div>', s[a:]):
    depth += 1 if m.group(0)[1] != '/' else -1
    if depth == 0: b = a + m.end(); break
assert s[a:b].count('Grafana panel') == 4, 'lc_sample: P04 draws another panel grid'
s = s[:a] + '<div class="rg" style="padding:16px"><span class="pgl">Panel grid · DashboardScene · sample M02</span>' + mount('short', 470) + '</div>' + s[b:]
OLD = 'Rendered by the dashboard scene. Left as a placeholder'; assert s.count(OLD) == 1, 'lc_sample: the text of P04 changed'
s = s.replace(OLD, 'Rendered by the dashboard scene. The panels are sample M02; the controls are a placeholder')
open(P + f, 'w').write(s)

# no board draws its own copy, and the three boards of #46 mount the shared one
for g in sorted(os.listdir(P)):
    if g.endswith('.dc.html') and g != FILE: assert 'CPU Requests Commitment' not in rd(g), ('lc_sample: a drawn sample is left', g)
for g in ('DockDashboard', 'PageDashboard', 'Prototype'): assert rd(g + '.dc.html').count(f'name="{NAME}"') == 1, ('lc_sample: not mounted', g)
print('lc_sample: M02 drawn; mounted on', sum(f'name="{NAME}"' in rd(g) for g in os.listdir(P) if g.endswith('.dc.html')), 'boards,', boards, 'drawn copies replaced')
