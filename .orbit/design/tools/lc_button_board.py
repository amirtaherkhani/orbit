"""C27 Button, the board itself (DES-18): every kind, size and state, drawn from button_kit.py.

Runs before lc_header, which mounts C27 on C23: lc_icon renders every board after that, so C27 has to be there by then, also in a
first build. lc_button.py mounts C27 on the other boards.
"""
import json, os
from button_kit import F, FOCUS, HELMET, KINDS, RGB, SIZES, VARS
from lifecycle_kit import ACT

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'project') + '/'
LINE = '1px solid rgba(204,204,220,.12)'
CELL = f'padding:10px 16px;border-top:{LINE};display:flex;align-items:center;min-height:56px;min-width:0'
HEAD = f'padding:10px 16px;font:500 12px/18px {F};color:#9fa7b3'
H2 = f'margin:28px 0 8px 16px;font:500 16px/22px {F};color:#eceef1'
ROW = 'display:flex;flex-wrap:wrap;align-items:center;gap:12px 28px;padding:4px 16px 0'
SMALL = f'font:400 12px/18px {F};color:#9fa7b3'
ICON = ('<sc-if value="{{ %s%s }}" hint-placeholder-val="{{ false }}"><span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0" aria-hidden="true">'
        '<dc-import name="CmpIcon" icon="{{ %s%s }}" size="{{ %ssize }}" hint-size="16px,16px"></dc-import></span></sc-if>')
INNER = lambda pre='': (ICON % (pre, 'hasIcon', pre, 'icon', pre) + '<span style="overflow:hidden;text-overflow:ellipsis">{{ %slabel }}</span>' % pre
                        + ICON % (pre, 'hasEnd', pre, 'iconEnd', pre))
WAY = lambda flag, tag, attrs, ph='false': (f'<sc-if value="{{{{ {flag} }}}}" hint-placeholder-val="{{{{ {ph} }}}}"><{tag} class="{{{{ cls }}}}" style="{{{{ style }}}}" '
                                            f'title="{{{{ tip }}}}" aria-label="{{{{ aria }}}}" {attrs}>' + INNER() + f'</{tag}></sc-if>')
SAMPLE = lambda pre: '<button type="button" class="{{ %scls }}" style="{{ %sstyle }}" aria-disabled="{{ %soff }}" aria-label="{{ %saria }}">' % ((pre,) * 4) + INNER(pre) + '</button>'
STATES = ('Default', 'Hover', 'Keyboard focus', 'Disabled')
BODY = (
    '<div style="display:contents">'
    + WAY('isBtn', 'button', 'type="button" aria-busy="{{ busy }}" onClick="{{ click }}"', 'true')
    + WAY('isLink', 'a', 'href="{{ href }}" onClick="{{ click }}"')
    + WAY('isMenu', 'button', 'type="button" id="{{ buttonId }}" aria-haspopup="listbox" aria-expanded="{{ expanded }}" onClick="{{ click }}"')
    + WAY('isOff', 'button', 'type="button" disabled')
    + '<sc-if value="{{ all }}" hint-placeholder-val="{{ false }}">'
    f'<div style="padding:16px 24px 24px;background:#111217;color:#ccccdc;font:400 14px/22px {F}">'
    '<div style="display:grid;grid-template-columns:minmax(0,1.5fr) repeat(4,146px) minmax(0,1.3fr)">'
    + ''.join(f'<div style="{HEAD}">{h}</div>' for h in ('Kind and code', *STATES, 'Used for'))
    + '<sc-for list="{{ kinds }}" as="r" hint-placeholder-count="6">'
    f'<div style="{CELL}"><span style="display:flex;flex-direction:column;min-width:0"><span style="color:#eceef1">{{{{ r.name }}}}</span><span style="{SMALL}">{{{{ r.code }}}}</span></span></div>'
    + ''.join(f'<div style="{CELL}">' + SAMPLE(f'r.{k}_') + '</div>' for k in 'dhfo')
    + f'<div style="{CELL};color:#9fa7b3">{{{{ r.use }}}}</div></sc-for></div>'
    + ''.join(f'<h2 style="{H2}">{t}</h2><div style="{ROW}"><sc-for list="{{{{ {v} }}}}" as="r" hint-placeholder-count="{n}">'
              '<span style="display:inline-flex;align-items:center;gap:12px">' + SAMPLE('r.s_') + f'<span style="{SMALL}">{{{{ r.text }}}}</span></span></sc-for></div>'
              for t, v, n in (('Sizes', 'sizes', 3), ('Content', 'content', 4), ('Lifecycle colours', 'steps', 6)))
    + f'<p style="margin:24px 16px 0;padding-top:16px;border-top:{LINE}">Where a button goes and in which order: the button zones on P01. A button somebody may not use is hidden. '
    'It is disabled only while something else on the page has to be done first, and the text beside it says what.</p>'
    '<p style="margin:8px 16px 0;color:#9fa7b3">Not this component: an icon alone (Grafana’s IconButton), the dashboard’s toolbar (ToolbarButton), a switch or a toggle, a tab, a row of a menu, '
    'and a link in a text.</p></div></sc-if></div>')
LOGIC = r"""class Component extends DCLogic {
// Button (C27), DES-18, as Grafana's <Button> and <LinkButton>. label = its text; kind = KIND_NAMES; size = sm | md | lg (default md);
// icon and iconEnd = Grafana IconName, before and after the text; href makes it a link; full = as wide as its place; disabled; busy (aria-busy);
// expanded ('true' | 'false') and buttonId for a button that opens a list; tip = tooltip; aria = a longer name; action = the colour of a lifecycle step.
// Without a label or a kind the board shows every kind, size and state. A link with onClick runs it in place (the prototype).
renderVals() {
const p = this.props; const K = KINDS_JSON; const Z = SIZES_JSON; const LC = RGB_JSON;
const yes = (x) => x === true || x === 'true';
const make = (o) => { const k = K[o.kind] || K.secondary; const kind = K[o.kind] ? o.kind : 'secondary'; const z = Z[o.size] || Z.md; const off = yes(o.disabled); const c = off ? k.off : k.now;
  const v = (n, x) => (off ? x : 'var(' + n + ',' + x + ')');
  return { label: o.label || '', aria: o.aria || o.label || '', icon: o.icon || '', hasIcon: !!o.icon, iconEnd: o.iconEnd || '', hasEnd: !!o.iconEnd, size: Z[o.size] ? o.size : 'md', off: off ? 'true' : 'false',
    cls: 'obt k-' + kind + (kind === 'lifecycle' ? ' a-' + (LC[o.action] ? o.action : 'init') : ''),
    style: 'display:flex;align-items:center;justify-content:center;gap:8px;flex:none;box-sizing:border-box;margin:0;max-width:100%;' + (yes(o.full) ? 'width:100%;' : '') + 'height:' + z[0] + 'px;padding:0 ' + (z[3] - 1) +
      'px;border-radius:6px;cursor:' + (off ? 'not-allowed' : 'pointer') + ';text-decoration:none;white-space:nowrap;font:500 ' + z[1] + 'px/' + (z[0] - 2) + 'px FONT;' + (kind === 'lifecycle' ? '--olc:' + (LC[o.action] || LC.init) + ';' : '') +
      'color:' + v('--ob-fg', c[0]) + ';background:' + v('--ob-bg', c[1]) + ';border:1px solid ' + v('--ob-bd', c[2]) + (o.look || '') }; };
if (p.label || p.kind) {
  const off = yes(p.disabled); const link = !off && !!p.href; const menu = !off && !link && p.expanded !== undefined && p.expanded !== '';
  return Object.assign(make(p), { all: false, kinds: [], sizes: [], content: [], steps: [], isOff: off, isLink: link, isMenu: menu, isBtn: !off && !link && !menu,
    href: p.href || '', tip: p.tip || '', busy: yes(p.busy) ? 'true' : 'false', expanded: yes(p.expanded) ? 'true' : 'false', buttonId: p.buttonId || '',
    click: typeof p.onClick === 'function' ? (e) => { if (link && e && e.preventDefault) e.preventDefault(); p.onClick(e); } : undefined });
}
const pre = (x, o) => { const q = {}; Object.keys(o).forEach((k) => { q[x + '_' + k] = o[k]; }); return q; };  // the canvas reads two levels in a loop, r.d_label
const hover = (k) => ';VAR0:' + K[k].over[0] + ';VAR1:' + K[k].over[1] + ';VAR2:' + K[k].over[2];
const S = { primary: 'Open app', secondary: 'Settings', ghost: 'Manage', text: 'Reset', destructive: 'Uninstall', lifecycle: 'Continue' };
const one = (text, o) => Object.assign({ text }, pre('s', make(o)));
return Object.assign(make({ label: '' }), { all: true, isBtn: false, isLink: false, isMenu: false, isOff: false, href: '', tip: '', busy: 'false', expanded: 'false', buttonId: '', click: undefined,
  kinds: Object.keys(K).map((k) => { const o = { kind: k, label: S[k], action: 'setup' }; const w = (x) => make(Object.assign({}, o, x));
    return Object.assign({ name: k, code: K[k].code, use: K[k].use }, pre('d', w({})), pre('h', w({ look: hover(k), aria: S[k] + ', hover' })), pre('f', w({ look: ';FOCUS', aria: S[k] + ', focus' })),
      pre('o', w({ disabled: true, aria: S[k] + ', disabled' }))); }),
  sizes: Object.keys(Z).map((z) => one(z + ' · ' + Z[z][0] + 'px, text ' + Z[z][1] + ', icon ' + Z[z][2] + '. ' + Z[z][4], { kind: 'secondary', size: z, icon: 'cog', label: 'Settings', aria: 'Settings, size ' + z })),
  content: [one('Icon first', { kind: 'secondary', icon: 'sync', label: 'Check for updates' }), one('Icon last: it opens another place', { kind: 'ghost', iconEnd: 'external-link-alt', label: 'Open Dashboards' }),
    one('Busy: the text says so, aria-busy', { kind: 'ghost', icon: 'sync', label: 'Running…' }), one('A link looks the same', { kind: 'ghost', icon: 'sliders-v-alt', label: 'Manage' })],
  steps: STEPS_JSON.map((x) => one(x[1], { kind: 'lifecycle', action: x[0], label: x[2] })) });
}
}"""
LOGIC = (LOGIC.replace('KIND_NAMES', ' | '.join(KINDS)).replace('KINDS_JSON', json.dumps({k: dict(zip(('now', 'over', 'off', 'code', 'use'), v)) for k, v in KINDS.items()}, ensure_ascii=False))
         .replace('SIZES_JSON', json.dumps(SIZES, ensure_ascii=False)).replace('RGB_JSON', json.dumps(RGB)).replace('FONT', F.replace("'", "\\'")).replace('FOCUS', FOCUS)
         .replace('STEPS_JSON', json.dumps([(k, k, v[1].split(';')[0]) for k, v in ACT.items()])))
for i, v in enumerate(VARS): LOGIC = LOGIC.replace(f'VAR{i}', v)


def lum(h):  # contrast of the text on its button, WCAG; the page behind a button without a fill is #181b1f, a card
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


for k, v in KINDS.items():
    for fg, bg, _ in v[:2]:
        if fg[0] != '#': continue
        if len(fg) == 4: fg = '#' + ''.join(c * 2 for c in fg[1:])
        x, y = sorted((lum(fg), lum(bg if bg[0] == '#' else '#181b1f')), reverse=True); assert (x + .05) / (y + .05) >= 4.5, ('lc_button: text under 4.5:1', k)

cj = json.load(open(P + 'canvas.json')); B = cj['boards']
left = B['CmpIconTile.dc.html']  # right of C25. lc_fit fits the height, here and in "height":600 of the board
me = B.setdefault('CmpButton.dc.html', {'h': 600, 'page': 'components', 'title': 'C27 · Button: component', 'w': 1240, 'x': left['x'] + left['w'] + 80, 'y': left['y']})
if 'CmpButton.dc.html' not in cj['order']: cj['order'].append('CmpButton.dc.html')

json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)
text, no = {'editor': 'text', 'default': ''}, {'editor': 'boolean', 'default': False}
PROPS = {'label': text, 'kind': {'editor': 'enum', 'options': [''] + list(KINDS), 'default': ''}, 'size': {'editor': 'enum', 'options': list(SIZES), 'default': 'md'},
         'icon': text, 'iconEnd': text, 'href': text, 'full': no, 'disabled': no, 'busy': no, 'action': {'editor': 'enum', 'options': [''] + list(RGB), 'default': ''},
         'expanded': {'editor': None}, 'buttonId': {'editor': None}, 'tip': text, 'aria': text, 'onClick': {'editor': None}, '$preview': {'width': me['w'], 'height': me['h']}}
open(P + 'CmpButton.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Button</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n' + HELMET + '\n' + BODY + '\n</x-dc>\n'
    f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{LOGIC}\n</script>\n</body>\n</html>\n")
