"""C30 DocPage (DES-28, #49): one shared frame for the document boards, instead of a copy on each of the 22.

Before, R01-R14, P01-P07 and S13 each had their own rules for the surface and the text, and typed their own title, so the title
on a board and the board's name on the canvas had drifted apart. Now the head is a mount of C30 with the ID and the name from
canvas.json, and the rules come from docpage_kit.py. For the design boards only: no product screen uses it.
Runs after lc_button, on finished boards, and before lc_tag and lc_fit. lc_tag_short.py puts the plain heading back at the start.
"""
import json, os, re
from docpage_kit import BLOCK, CSS, F, RULES, TITLE, mount
from tag_kit import DEFAULT

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'project') + '/'
rd = lambda f: open(P + f).read()

# ---- 1. the component board ---------------------------------------------------------------------------------
LINE = '1px solid rgba(204,204,220,.12)'
CELL = f'padding:10px 16px;border-top:{LINE}'
HEAD_CELL = f'padding:10px 16px;font:500 12px/18px {F};color:#9fa7b3'
SMALL = f'font:400 12px/18px {F};color:#9fa7b3'


def head(p, tag):  # the head once, for a mount (no prefix) and for the two samples
    t, css = TITLE['page' if tag == 'h1' else 'notes']
    return (f'<header style="display:flex;flex-direction:column;gap:8px"><div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;min-height:20px">'
            f'<span style="font:500 12px/18px \'Roboto Mono\',monospace;color:#9fa7b3">{{{{ {p}board }}}}</span>'
            f'<sc-if value="{{{{ {p}hasTag }}}}" hint-placeholder-val="{{{{ true }}}}"><span style="display:inline-flex;line-height:0">'
            f'<dc-import name="CmpTag" kind="{{{{ {p}tag }}}}" hint-size="104px,20px"></dc-import></span></sc-if></div>'
            f'<{t} style="margin:0;{css}">{{{{ {p}title }}}}</{t}></header>')


SAMPLE = lambda label, p, tag, pad: (f'<div style="min-width:0"><div style="{SMALL};margin:0 0 8px">{label}</div><div style="padding:{pad};background:#050609;border:{LINE};border-radius:6px">'
                                     + head(p, tag) + f'<p style="margin:{"10px 0 0" if tag == "h1" else "6px 0 0"};color:#aeb4bd">The intro says what the board is for, in one to three sentences.</p></div></div>')
BODY = ('<div style="display:contents">'
        '<sc-if value="{{ isPage }}" hint-placeholder-val="{{ true }}">' + head('', 'h1') + '</sc-if>'
        '<sc-if value="{{ isNotes }}" hint-placeholder-val="{{ false }}">' + head('', 'h2') + '</sc-if>'
        '<sc-if value="{{ all }}" hint-placeholder-val="{{ false }}">'
        f'<div style="padding:24px;background:#111217;color:#ccccdc;font:400 14px/22px {F}">'
        '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px">'
        + SAMPLE('Page: a whole document board', 's.', 'h1', '48px 56px 56px') + SAMPLE('Notes: the text under a drawn screen', 'n.', 'h2', '40px 56px 56px') + '</div>'
        '<div style="display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);margin-top:24px">'
        f'<div style="{HEAD_CELL}">Rule</div><div style="{HEAD_CELL}">What it sets</div>'
        '<sc-for list="{{ rules }}" as="r" hint-placeholder-count="' + str(len(RULES)) + '">'
        f'<div style="{CELL};font-family:\'Roboto Mono\',monospace;font-size:12px">{{{{ r.name }}}}</div><div style="{CELL}">{{{{ r.what }}}}</div></sc-for></div>'
        f'<p style="margin:0;padding:16px 16px 0;border-top:{LINE}">The ID and the title are the board’s own name on the canvas, so a board, its name strip and a link to it always say the same.</p>'
        '<p style="margin:8px 16px 0;color:#9fa7b3">For the design boards only. The top of a page in the product is C23 · PageHeader. Not in this frame: the spec table, the note, the specimen and the cards.</p>'
        '</div></sc-if></div>')
LOGIC = r"""class Component extends DCLogic {
// DocPage (C30), DES-28: the head of a document board. board = its ID, title = its name, tag = one kind of C32, variant = page | notes.
// The surface and the text styles are rules that tools/lc_docpage.py writes into each board. Without a title the board shows both variants.
renderVals() {
const p = this.props; const T = TAGS_JSON; const one = !!p.title; const notes = p.variant === 'notes';
const make = (o) => ({ board: o.board || '', title: o.title || '', tag: T.indexOf(o.tag) >= 0 ? o.tag : '', hasTag: T.indexOf(o.tag) >= 0 });
return Object.assign(make(p), { all: !one, isPage: one && !notes, isNotes: one && notes, rules: one ? [] : RULES_JSON,
  s: make({ board: 'R04', title: 'Tokens', tag: 'reference' }), n: make({ board: 'P03', title: 'Page template: Standard' }) });
}
}""".replace('TAGS_JSON', json.dumps(list(DEFAULT))).replace('RULES_JSON', json.dumps([{'name': s, 'what': w} for s, _, w in RULES], ensure_ascii=False))

cj = json.load(open(P + 'canvas.json')); B = cj['boards']
left = B['CmpButton.dc.html']  # right of C27. lc_fit fits the height here and in the board
me = B.setdefault('CmpDocPage.dc.html', {'h': 600, 'page': 'components', 'title': 'C30 · DocPage: component', 'w': 1120, 'x': left['x'] + left['w'] + 80, 'y': left['y']})
assert not [f for f, v in B.items() if v['title'].startswith('C30 ') and f != 'CmpDocPage.dc.html'], 'lc_docpage: C30 is taken'
if 'CmpDocPage.dc.html' not in cj['order']: cj['order'].append('CmpDocPage.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
text = {'editor': 'text', 'default': ''}
PROPS = {'board': text, 'title': text, 'tag': {'editor': 'enum', 'options': [''] + list(DEFAULT), 'default': ''},
         'variant': {'editor': 'enum', 'options': list(TITLE), 'default': 'page'}, '$preview': {'width': me['w'], 'height': me['h']}}
open(P + 'CmpDocPage.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>DocPage</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">'
    '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>\n' + BODY + '\n</x-dc>\n'
    f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{LOGIC}\n</script>\n</body>\n</html>\n")

# ---- 2. every document board gets it ------------------------------------------------------------------------
FRAME = re.compile(r'<div class="pg( pgdocs)?"([^>]*)>')
OLD = re.compile(r'\.pg(?:docs)?(?: (?:h1|h2|h3|p|small|\.lead))?\{[^{}]*\}\n?')  # the copies: .pg .mt td belongs to the spec table and stays
INLINE = re.compile(r'<(h2|p class="lead") style="[^"]*">')
boards = 0
for f in sorted(B):
    s = rd(f); m = FRAME.search(s)
    if not m or f == 'CmpDocPage.dc.html': continue
    notes = bool(m.group(1)); board, title = B[f]['title'].split(' · ', 1); h = TITLE['notes' if notes else 'page'][0]
    a, b, e = m.start(), m.end(), s.index('</x-dc>'); css, body = s[:a], s[b:e]
    tall = re.search(r'\.pg\{min-height:(\d+)px', css)  # S13 had its height in the rule; lc_fit reads it on the board
    if BLOCK.search(css): css = BLOCK.sub(lambda _: CSS, css)
    else:
        i = OLD.search(css).start(); css = css[:i] + '\x00' + css[i:]; css = OLD.sub('', css).replace(',.pg p code,', ',').replace('\x00', CSS + '\n')
    assert not re.search(r'\.pg(?:docs)?(?: (?:h[1-3]|p|small|\.lead))?\{', BLOCK.sub('', css)), ('lc_docpage: a copy of the frame is left', f)
    if notes: body = INLINE.sub(r'<\1>', body)  # P03-P07 wrote the notes variant by hand on every heading
    body, n = re.subn(rf'^\s*<{h}>[^<]*</{h}>', lambda _: mount(board, title, '' if board[0] == 'P' else 'reference', 'notes' if notes else 'page'), body)
    assert n == 1 and '<h1' not in body, ('lc_docpage: the board does not start with one plain title', f)
    open(P + f, 'w').write(css + f'<div class="pg{m.group(1) or ""}"' + (f' style="min-height:{tall.group(1)}px"' if tall else m.group(2)) + '>' + body + s[e:]); boards += 1
assert boards >= 22, ('lc_docpage: fewer document boards than expected', boards)
print('lc_docpage: C30 drawn, on', boards, 'boards')
