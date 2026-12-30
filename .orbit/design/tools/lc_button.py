"""C27 Button (DES-18): one shared board for the action button, mounted wherever a button is drawn.

Before, 21 boards drew their own copy: four stylesheets, heights of 28, 30, 32 and 36px, and a primary that was white, blue or
orange. Now the look is only in CmpButton.dc.html, and the kinds, sizes and states are in button_kit.py. It behaves like Grafana's
<Button>, or <LinkButton> with an href. C16 · LifecycleActionButton keeps its rules and mounts C27 for its look.
Not a Button, as in Grafana: an icon alone (IconButton), the dashboard's toolbar (ToolbarButton), a toggle, a tab, a menu row and
a link in a text. lc_button_board.py draws C27 itself. This one runs after lc_tile, on finished boards, and before lc_tag and lc_fit.
A board that is already mounted is left alone.
"""
import os, re
from button_kit import CSS, F, HELMET, mount
from tag_kit import short

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'project') + '/'
rd = lambda f: open(P + f + '.dc.html').read()


def wr(f, s):
    if s != rd(f): open(P + f + '.dc.html', 'w').write(s)


# ---- 1. C16 mounts C27 -------------------------------------------------------------------------------------
# C16 keeps its logic (tools/s22/lcbutton.js: which step, which label, link or button) and mounts C27 for the look
s = rd('CmpLcButton'); a, b = s.index('<helmet>'), s.index('</x-dc>')
s = s[:a] + HELMET.replace(CSS, '') + ('\n<div style="display:contents"><dc-import name="CmpButton" kind="lifecycle" action="{{ action }}" label="{{ label }}" href="{{ href }}" disabled="{{ off }}" '
                                       'on-click="{{ click }}" hint-size="120px,32px"></dc-import></div>\n') + s[b:]
wr('CmpLcButton', s.replace(',"large":{"editor":null}', ''))


# ---- 2. every hand-drawn button becomes a mount -------------------------------------------------------------
def step(action, label, href='', click='', more='', disabled=''):  # a lifecycle step, through C16
    a = {'action': action, 'label': label, 'href': href, 'on-click': click, 'disabled': disabled}
    return (f'<span style="display:inline-flex;flex:none{more}"><dc-import name="CmpLcButton"' + ''.join(f' {k}="{v}"' for k, v in a.items() if v or k == 'href')
            + f' hint-size="{round(len(label) * 7.6) + 24}px,32px"></dc-import></span>')


# the search field of S11 and S12 borrowed the button's stylesheet; it is an input, so it keeps its look, written on itself
FIELD = f'display:inline-flex;align-items:center;gap:8px;min-height:36px;padding:0 14px;border-radius:6px;border:1px solid rgba(204,204,220,.12);background:#1f2227;font:500 14px/22px {F}'
KIND = {'p w': 'primary', 'p gh2': 'ghost', 'p gh2 sm': 'ghost', 'p gh2 rs': 'text', 'p': 'primary', 'aop': 'ghost',  # a plain .p on P02 is Grafana's primary, drawn blue
        'ga-abt': 'secondary', 'ga-abt ga-pr': 'primary', 'ga-abt ga-w': 'primary', 'ga-abt ga-rd': 'destructive',
        'pgph-btn': 'secondary', 'pgph-btn pr': 'primary', 'pgph-btn dg': 'destructive', 'pgph-btn sm': 'secondary', 'pgph-btn sm pr': 'primary', 'pgph-btn sm dg': 'destructive'}
OLD = re.compile(r'<(button|a|span)\b(?=[^>]*\bclass="(?:p|p [^"]*|pgph-btn[^"]*|ga-abt[^"]*|aop)")([^>]*)>(.*?)</\1>', re.S)
GLYPH = re.compile(r'<span class="oic[^>]*><dc-import name="CmpIcon" icon="([^"]+)"[^>]*></dc-import></span>')
LOOK = {'flex', 'height', 'min-height', 'padding', 'gap', 'white-space', 'text-decoration', 'background', 'border-color', 'color'}  # what C27 decides now
# text with a hole in it, and an icon that can be missing, come from the board's logic (tools/s22): {what is drawn: one hole}
HOLES = {'Open {{ pageName }}': '{{ openLabel }}', 'Open {{ c.name }}': '{{ c.openLabel }}', 'Opens {{ c.home }}, the home page of {{ c.name }}': '{{ c.openTip }}',
         'Open {{ c.name }} at its home page, {{ c.home }}': '{{ c.openAria }}'}
RUN = re.compile(r'<sc-if value="\{\{ runIcon \}\}"[^>]*>(.*?)</sc-if>', re.S)


def swap(m, f):
    tag, attrs, inner = m.groups(); at = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs)); cls = at.pop('class'); st = {}
    for d in filter(None, at.pop('style', '').split(';')): k, v = d.split(':', 1); st[k.strip()] = v.strip()
    left = lambda n: ('lc_button', f, n, m.group(0)[:300])
    icon = end = ''
    r = RUN.match(inner.strip())
    if r: assert GLYPH.fullmatch(r.group(1)).group(1) == 'sync', left('run icon'); icon = '{{ runIc }}'; inner = inner.strip()[r.end():]
    g = GLYPH.match(inner.strip())
    if g: icon = g.group(1); inner = inner.strip()[g.end():]
    g = GLYPH.search(inner)
    if g: assert not inner[g.end():].strip(), left('icon'); end = g.group(1); inner = inner[:g.start()]
    label = inner.strip(); assert '<' not in label and label, left('text')
    label = HOLES.get(label, label)
    more = ''.join(f';{k}:{st.pop(k)}' for k in ('margin-left', 'margin-top') if k in st)
    full = st.pop('justify-content', '') == 'center'; assert not set(st) - LOOK, left(st)
    off = at.pop('disabled', 'true' if re.search(r'\sdisabled(?=\s|$)', attrs) else '')
    at.pop('type', ''); at.pop('aria-haspopup', ''); href, click = at.pop('href', ''), at.pop('onClick', '')
    if ' lca ' in cls or cls.endswith(' lc'):
        assert not at and not icon and not end, left(at); a = re.search(r' a-(\w+)', cls)
        return step(a.group(1) if a else 'setup', label, href, click, more, off)
    extra = {k: HOLES.get(v, v) for k, v in (('busy', at.pop('aria-busy', '')), ('expanded', at.pop('aria-expanded', '')), ('button_id', at.pop('id', '')),
                                             ('tip', at.pop('title', '')), ('aria', at.pop('aria-label', '')))}
    assert not at and cls in KIND, left(at)
    return mount(label, KIND[cls], icon, end, click, more, full, href=href, disabled=off, **extra)


# ---- 3. the styles of the old copies go ---------------------------------------------------------------------
RULE = re.compile(r'([^{}]+)\{([^{}]*)\}')
DEAD = re.compile(r'\.(?:p|pgph-btn|ga-abt|aop)(?![\w-])|^\s*\.snf button$')


def split(sel):  # at commas outside brackets
    out, d, cur = [], 0, ''
    for c in sel:
        d += (c == '(') - (c == ')')
        if c == ',' and d == 0: out.append(cur); cur = ''
        else: cur += c
    return out + [cur]


def restyle(css):
    def one(m):
        lead = re.match(r'\s*(?:/\*.*?\*/\s*)*', m.group(1), re.S).group(0); sels = split(m.group(1)[len(lead):]); rest = [x for x in sels if not DEAD.search(x.strip())]
        if len(rest) == len(sels): return m.group(0)
        return (lead + ','.join(rest) + '{' + m.group(2) + '}' if rest else lead.strip()).replace('/*lcbtn*/', '')
    return RULE.sub(one, css)


boards = buttons = 0
for g in sorted(os.listdir(P)):
    f = g[:-8]
    if not g.endswith('.dc.html') or f in ('CmpButton', 'CmpLcButton', 'CmpIcon'): continue
    s = rd(f); a, b = s.index('</helmet>'), s.index('</x-dc>'); body = s[a:b]
    body, n = OLD.subn(lambda m: swap(m, f), body)
    body, k = re.subn(r'(<section class="pn snf".*?)<button type="button">([^<{]+)</button>(</section>)', lambda m: m.group(1) + mount(m.group(2), 'primary') + m.group(3), body, flags=re.S)
    body = re.sub(r'(<dc-import name="CmpLcButton"[^>]*?) large="true"([^>]*?),3[06]px">', r'\1\2,32px">', body)
    body = re.sub(r'(<dc-import name="CmpLcButton"[^>]*?),3[06]px">', r'\1,32px">', body)
    body = body.replace('<label class="p" style="', f'<label style="{FIELD};')
    head = re.sub(r'<style>(.*?)</style>', lambda m: '<style>' + restyle(m.group(1)) + '</style>', s[:a], flags=re.S)
    wr(f, head + body + s[b:]); boards += n + k > 0; buttons += n + k

# The runtime does not promise that a mounted board's stylesheet reaches its host, so every board that shows a button, also through
# another component, carries the hover and focus rules in a <style> of its own.
STYLE = f'<style data-c27>{CSS}</style>'
docs = {g[:-8]: open(P + g).read() for g in sorted(os.listdir(P)) if g.endswith('.dc.html')}
uses = {f: set(re.findall(r'<dc-import name="(\w+)"', s)) for f, s in docs.items()}
shows = {'CmpButton'}
while True:
    more = {f for f, u in uses.items() if u & shows} - shows
    if not more: break
    shows |= more
for f, s in docs.items():
    if f == 'CmpButton': continue
    s = re.sub(r'<style data-c27>.*?</style>', '', s, flags=re.S); wr(f, s.replace('</helmet>', STYLE + '</helmet>', 1) if f in shows else s)
for g in sorted(os.listdir(P)):
    if not g.endswith('.dc.html') or g == 'CmpButton.dc.html': continue
    s = open(P + g).read(); assert not OLD.search(s), ('lc_button: a drawn button is left', g, OLD.search(s).group(0)[:200])
    assert not re.search(r'class="(?:[^"]* )?(?:p|aop|pgph-btn|ga-abt)[ "]', s), ('lc_button: an old button class is left', g)

# ---- 4. R05 Foundations names C27 ---------------------------------------------------------------------------
s = rd('RefFoundations'); i = s.index('<tr><td>Button, secondary</td>'); j = s.index('<tr><td>Icon button</td>')
row = lambda name, look, code, tag: f'<tr><td>Button, {name}</td><td>C27 · Button <code>{name}</code>: {look}</td><td>{code}</td><td>{short(tag)}</td></tr>'
s = s[:i] + (row('secondary', '32 high, radius 6, fill #23262c, border medium', '<code>Button variant="secondary"</code>, size md', 'Inferred')
             + row('primary', 'white #f2f2f2 with #111 text', '<code>Button variant="primary"</code> is blue. White is decided (P01); how the theme sets it is open (C27, R13)', 'To define')
             + row('ghost', 'transparent, border medium', '<code>Button variant="secondary" fill="outline"</code>', 'Inferred')
             + row('destructive', '#ff5286 text and border, transparent', '<code>Button variant="destructive" fill="outline"</code>', 'Inferred')) + s[j:]
wr('RefFoundations', s)
print('lc_button: C27 drawn;', buttons, 'buttons drawn by hand on', boards, 'boards replaced;', len(shows) - 1, 'boards show one')
