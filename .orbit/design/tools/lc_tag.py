"""C32 Tag (DES-30): one shared board for the tags that mark a claim, mounted by every reference board and page template.

Before, 21 boards carried their own copy of the tag's stylesheet, and the same word could have two colours.
Now the look is only in CmpTag.dc.html, and the label decides the kind and so the colour (tag_kit.py).
It behaves like Grafana's <Tag> without onClick (packages/grafana-ui/src/components/Tags/Tag.tsx, v13.4.1): a plain
<span> with one line of text on a tonal background. In Grafana the colour comes from the name; here it comes from the kind.
Runs after lc_admin, on finished boards, and before lc_fit. lc_tag_short.py undoes the mounts at the start of a build.
"""
import json, os, re
from tag_kit import DEFAULT, KINDS, OLD, RING, TONES, kind_of, mount, short

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
F = "'Inter','Helvetica','Arial',sans-serif"

# ---- 1. the component board ---------------------------------------------------------------------------------
CELL = 'padding:10px 16px;border-top:1px solid rgba(204,204,220,.12);display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px'
HEAD = f'padding:10px 16px;font:500 12px/18px {F};color:#9fa7b3'
TAG = '<span class="otg" style="{{ %s }}">{{ %s }}</span>'
BODY = (
    '<div style="display:contents"><sc-if value="{{ one }}" hint-placeholder-val="{{ true }}">' + TAG % ('style', 'label') + '</sc-if>'
    '<sc-if value="{{ all }}" hint-placeholder-val="{{ false }}">'
    f'<div style="padding:16px 24px 24px;background:#111217;color:#ccccdc;font:400 14px/22px {F}">'
    '<div style="display:grid;grid-template-columns:150px 110px minmax(0,1fr) minmax(0,1.1fr)">'
    + ''.join(f'<div style="{HEAD}">{h}</div>' for h in ('Tag', 'Kind', 'Means', 'Other labels of this kind'))
    + '<sc-for list="{{ rows }}" as="r" hint-placeholder-count="' + str(len(KINDS)) + '">'
    f'<div style="{CELL}">' + TAG % ('r.style', 'r.label') + f'</div><div style="{CELL};color:#9fa7b3">{{{{ r.kind }}}}</div><div style="{CELL}">{{{{ r.means }}}}</div>'
    f'<div style="{CELL}"><sc-for list="{{{{ r.more }}}}" as="m" hint-placeholder-count="1"><span style="display:inline-flex;align-items:center;gap:8px;flex-basis:100%">'
    + TAG % ('r.style', 'm.label') + '<span style="color:#9fa7b3">{{ m.when }}</span></span></sc-for></div></sc-for></div>'
    f'<p style="margin:16px 16px 0;padding-top:16px;border-top:1px solid rgba(204,204,220,.12)">In a line of text: <span style="{{{{ demo }}}}" class="otg">Verified in v13.4.1</span> '
    'the tag sits on the text line and stays on one line. The word carries the meaning and the colour only supports it. A tag is a label, not a button: no hover, click or close.</p>'
    '<p style="margin:8px 16px 0;color:#9fa7b3">For the design boards only. A tag in the product is Grafana’s own Tag or Badge; an app’s status is C15 · StatusChip.</p>'
    '</div></sc-if></div>')
LOGIC = r"""class Component extends DCLogic {
// Tag (C32), DES-30. kind decides the colour, label the text (default: the kind's own name). Without a kind the board shows every kind.
renderVals() {
const p = this.props; const K = KINDS_JSON; const T = TONES_JSON; const F = "FONT";
const css = (k) => 'display:inline-block;flex:none;padding:1px 8px;border-radius:4px;font:500 12px/18px ' + F + ';white-space:nowrap;color:' + T[k.tone][0] + ';background:' + T[k.tone][1] + (k.ring ? ';box-shadow:RING' : '');
const k = K.find((x) => x.kind === p.kind); const one = !!k;
const rows = one ? [] : K.map((x) => ({ kind: x.kind, label: x.label, means: x.means, style: css(x), more: x.more.map((m) => ({ label: m[0], when: m[1] })) }));
return { one, all: !one, style: one ? css(k) : '', label: one ? p.label || k.label : '', rows, demo: css(K[0]) };
}
}""".replace('FONT', F).replace('RING', RING)
LOGIC = (LOGIC.replace('KINDS_JSON', json.dumps([dict(zip(('kind', 'tone', 'ring', 'label', 'means', 'more'), k)) for k in KINDS], ensure_ascii=False))
         .replace('TONES_JSON', json.dumps(TONES)))

cj = json.load(open(P + 'canvas.json')); B = cj['boards']
nav = B['CmpSectionNav.dc.html']  # right of C29. lc_fit fits the height here and in the board, where it looks for "height":400 without a space
me = B.setdefault('CmpTag.dc.html', {'h': 400, 'page': 'components', 'title': 'C32 · Tag: component', 'w': 1120, 'x': nav['x'] + nav['w'] + 80, 'y': nav['y']})
if 'CmpTag.dc.html' not in cj['order']: cj['order'].append('CmpTag.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
PROPS = {'kind': {'editor': 'enum', 'options': [''] + list(DEFAULT), 'default': ''}, 'label': {'editor': 'text', 'default': ''},
         '$preview': {'width': me['w'], 'height': me['h']}}
open(P + 'CmpTag.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Tag</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">'
    '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>\n' + BODY + '\n</x-dc>\n'
    f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{LOGIC}\n</script>\n</body>\n</html>\n")

# ---- 2. status said in plain text becomes a tag -------------------------------------------------------------
EXP, OFF, LATER, BUILT = (short(x) for x in ('Experimental', 'Off by default', 'Later', 'Built'))
NEST = '<code>grafana.pluginPathNesting</code>'
SAY = [  # (text a builder writes, the same with tags, how many places say it with tags in the end)
    (' Off by default, as in Grafana.', f' {EXP} {OFF} As in Grafana.', 4),
    (' beside it. Off by default. Only what', f' beside it. {OFF} Only what', 3),
    ('(<code>SectionSidePanel</code>, off by default).', f'(<code>SectionSidePanel</code>). {EXP} {OFF}', 1),
    ('Kept by the rule; off by default. Left', f'Kept by the rule. {EXP} {OFF} Left', 1),
    (f'({NEST}, experimental, off by default)', f'({NEST}) {EXP} {OFF}', 2),
    (f'{NEST} (experimental, off by default; ', f'{NEST} {EXP} {OFF} (', 1),
    (f'({NEST}, experimental)', f'({NEST}) {EXP} {OFF}', 2),
    ('; a global audit feature comes later (OD30)', f'. A global audit feature (OD30): {LATER}', 2),
    ('The lifecycle status of an app (13 statuses, R10) and where it is stored; it is separate from Grafana’s <code>enabled</code> plugin setting',
     'The lifecycle status of an app (13 statuses, R10); it is separate from Grafana’s <code>enabled</code> plugin setting. '
     f'Its table and API in <code>pkg/orbit</code>: {BUILT} {EXP} {OFF}', 1),
]
docs = {f: open(P + f).read() for f in sorted(os.listdir(P)) if f.endswith('.dc.html') and re.match('Ref|Page', f)}
for plain, tagged, _ in SAY: docs = {f: s.replace(plain, tagged) for f, s in docs.items()}
for plain, tagged, places in SAY: assert sum(s.count(tagged) for s in docs.values()) == places, ('lc_tag: the text changed', plain)
for f, s in docs.items(): open(P + f, 'w').write(s)

# ---- 3. every board mounts it, and no board keeps the tag's styles ------------------------------------------
SPAN = re.compile(r'<span class="rtg (t\w)">([^<]*)</span>')
RULE = re.compile(r'\.rtg[^{}]*\{[^{}]*\}\n?')
TONE = {k[0]: k[1] for k in KINDS}
WAS = {('tc', 'Decided'), ('tc', 'Proposal')}  # drawn in the colour of Custom on five places; every other tag keeps its colour
boards = tags = 0
for f in sorted(os.listdir(P)):
    if not f.endswith('.dc.html') or f == 'CmpTag.dc.html': continue
    s = open(P + f).read()
    if 'rtg' not in s: continue
    for cls, label in SPAN.findall(s):
        assert OLD[cls] == TONE[kind_of(label)] or (cls, label) in WAS, ('lc_tag', f, cls, label)
    t, n = SPAN.subn(lambda m: mount(m.group(2)), s); t = RULE.sub('', t)
    assert 'rtg' not in t, ('lc_tag: a tag drawn in another way', f, t[t.index('rtg') - 80:][:200])
    open(P + f, 'w').write(t); boards += 1; tags += n
print('lc_tag: C32 drawn;', tags, 'tags on', boards, 'boards')
