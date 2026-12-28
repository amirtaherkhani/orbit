"""C26 Icon: one shared board that draws every icon of the design, as Grafana's <Icon name size type> does.

The paths are read from Grafana's own files (public/img/icons/<unicons|solid|mono|custom>/<name>.svg), so no board
keeps a copy that can drift. Names are Grafana's IconName, written grafana:<name> in the docs (ARCHITECTURE 10.12);
sizes are Grafana's IconSize. The thin-line Lucide icons some boards drew were replaced by their Grafana
equivalents (owner, 2026-12-17); 'circle' stands for the "Not initialized" status.
Mounted as <dc-import name="CmpIcon" icon="home-alt" size="md">; on its own the board shows the catalog.
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
G = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'public', 'img', 'icons') + '/'

# every icon the design uses, by Grafana name
ICONS = sorted(set('''gf-glue gf-service-account heart key-skeleton-alt unlock user users-alt angle-up adjust-circle ai-sparkle archive at angle-double-left angle-double-right angle-down angle-right apps arrow-circle-up arrow-to-right
arrow-up bars bell bolt bookmark building camera chart-line check check-circle circle clock-nine cloud-upload code-branch cog
comment-alt compass compress-alt cube database download-alt drilldown ellipsis-v exchange-alt exclamation exclamation-triangle external-link-alt eye file-alt filter graph-bar
heart-rate home-alt import layer-group library-panel link list-ui-alt list-ul lock message message-sparkles monitor palette paperclip pause-circle pen plug plus power
presentation-play question-circle rss search search-minus share-alt shield signout sliders-v-alt spinner star sync times trash-alt web-section web-section-alt window wrench'''.split()))
SOLID = ['bookmark', 'star']  # also drawn filled: bookmark on, starred
GRADIENT = ['ai-sparkle', 'message-sparkles']  # the assistant's Chat and Workspace icons, orange to purple (AssistantToolbarButtons.tsx, AssistantIconGradientDefs)
MONO = ['heart', 'library-panel']  # Grafana's alwaysMonoIcons (packages/grafana-ui/src/components/Icon/utils.ts)
SIZES = {'xs': 12, 'sm': 14, 'md': 16, 'lg': 18, 'xl': 24, 'xxl': 36, 'xxxl': 48}  # getSvgSize, same file


def key(name, typ): return re.sub(r'\W', '_', name) + ('' if typ == 'default' else '__' + typ)


def path(name, typ): return G + (typ if typ in ('mono', 'solid') else 'custom' if name.startswith('gf-') else 'unicons') + f'/{name}.svg'


def svg(name, typ):
    t = open(path(name, typ)).read()
    vb = (re.search(r'viewBox="([^"]+)"', t) or [None, '0 0 16 16' if typ == 'mono' else '0 0 24 24'])[1]
    inner = re.sub(r'\s+', ' ', re.search(r'<svg[^>]*>(.*)</svg>', t, re.S).group(1)).strip()
    if typ == 'gradient':
        n = vb.split()[2]; gid = f'orbit-spark-{n}'  # the gradient spans the icon's own box, 32 or 24
        inner = (f'<defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{n}" y2="{n}"><stop offset="0%" stop-color="#FF9830"></stop>'
                 '<stop offset="80%" stop-color="#8F3BB8"></stop></linearGradient></defs>' + inner.replace('currentColor', f'url(#{gid})'))
    return f'<svg viewBox="{vb}" fill="currentColor" stroke="none" aria-hidden="true" style="{{{{ it.px }}}}">{inner}</svg>'


ALL = [(n, 'default') for n in ICONS if n not in MONO] + [(n, 'solid') for n in SOLID] + [(n, 'gradient') for n in GRADIENT] + [(n, 'mono') for n in MONO]
KEYS = [key(n, t) for n, t in ALL]
assert len(set(KEYS)) == len(KEYS)
F = "'Inter','Helvetica','Arial',sans-serif"
BODY = (
    '<div style="{{ wrap }}"><sc-for list="{{ items }}" as="it" hint-placeholder-count="1"><span style="{{ it.cell }}" title="{{ it.title }}">'
    + ''.join(f'<sc-if value="{{{{ it.{k} }}}}" hint-placeholder-val="{{{{ false }}}}">{svg(n, t)}</sc-if>' for (n, t), k in zip(ALL, KEYS))
    + '<sc-if value="{{ it.cap }}" hint-placeholder-val="{{ false }}"><span style="{{ it.capStyle }}">{{ it.title }}</span></sc-if></span></sc-for></div>')

JS = r"""class Component extends DCLogic {
// Icon (C26), as Grafana's <Icon>: icon = Grafana IconName, size = IconSize, type = default | solid | gradient | mono.
// Without an icon the board shows the catalog: every icon at 24px, then one icon at every size.
renderVals() {
const p = this.props; const F = "FONT"; const ALL = ALL_JSON; const KEYS = KEYS_JSON; const SIZES = SIZES_JSON;
const flags = (k) => { const o = {}; KEYS.forEach((x) => { o[x] = x === k; }); return o; };
const kOf = (n, t) => n.replace(/\W/g, '_') + (t && t !== 'default' ? '__' + t : '');
if (p.icon) {
  const mono = ALL.some((a) => a[0] === p.icon && a[1] === 'mono');
  const px = SIZES[p.size] || 16; const k = kOf(p.icon, mono ? 'mono' : p.type);
  return { wrap: 'display:inline-flex;line-height:0', items: [Object.assign(flags(k), { px: 'width:' + px + 'px;height:' + px + 'px;flex:none;display:block',
    cell: 'display:inline-flex', title: 'grafana:' + p.icon, cap: false, capStyle: '' })] };
}
const cell = 'display:flex;flex-direction:column;align-items:center;gap:8px;width:118px;height:84px;padding:14px 4px 0;border-radius:6px;background:#181b1f;color:#c9cdd3';
const capStyle = 'font:400 11px/16px ' + F + ';color:#8d939c;text-align:center;word-break:break-all';
const items = ALL.map((a) => Object.assign(flags(kOf(a[0], a[1])), { px: 'width:24px;height:24px', cell, cap: true, capStyle,
  title: 'grafana:' + a[0] + (a[1] === 'default' ? '' : ' · ' + a[1]) }));
items.push(Object.assign(flags(''), { px: '', cell: 'flex-basis:100%;padding:16px 4px 0;font:500 14px/22px ' + F + ';color:#eceef1',
  cap: true, capStyle: '', title: 'Sizes (IconSize)' }));
Object.keys(SIZES).forEach((s) => items.push(Object.assign(flags('home_alt'), { px: 'width:' + SIZES[s] + 'px;height:' + SIZES[s] + 'px',
  cell: cell.replace('height:84px;padding:14px 4px 0', 'height:104px;padding:0 4px 14px;justify-content:flex-end') + ';color:#58cfec', cap: true, capStyle, title: s + ' · ' + SIZES[s] + 'px' })));
return { wrap: 'display:flex;flex-wrap:wrap;gap:8px;padding:16px 24px;background:#111217;font-family:' + F, items };
}
}"""
JS = (JS.replace('FONT', F).replace('ALL_JSON', json.dumps(ALL)).replace('KEYS_JSON', json.dumps(KEYS))
      .replace('SIZES_JSON', json.dumps(SIZES)))
PROPS = {
    'icon': {'editor': 'enum', 'options': [''] + ICONS, 'default': ''},
    'size': {'editor': 'enum', 'options': list(SIZES), 'default': 'md'},
    'type': {'editor': 'enum', 'options': ['default', 'solid', 'gradient', 'mono'], 'default': 'default'},
    '$preview': {'width': 1440, 'height': 920},
}
HELMET = ('<helmet>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">'
          '<style>body{margin:0}html,body{background:#050609}*{box-sizing:border-box}</style>\n</helmet>')
board = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Icon</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
         f'{HELMET}\n{BODY}\n</x-dc>\n'
         f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(PROPS, separators=(',', ':'))}'>\n{JS}\n</script>\n</body>\n</html>\n")
if not os.path.exists(P + 'CmpIcon.dc.html') or open(P + 'CmpIcon.dc.html').read() != board:
    open(P + 'CmpIcon.dc.html', 'w').write(board)

cj = json.load(open(P + 'canvas.json'))
if 'CmpIcon.dc.html' not in cj['boards']:
    cj['boards']['CmpIcon.dc.html'] = {'h': 900, 'title': 'C26 · Icon: component', 'w': 1440, 'x': 7976, 'y': 12070, 'page': 'components'}
    cj['order'].append('CmpIcon.dc.html')
    json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)

# ---- 2. every board mounts C26 instead of drawing its own icon -----------------------------------------
# An icon <svg> becomes <span class="oic <its classes>" style="<its style>"><dc-import name="CmpIcon" …></span>.
# The span keeps the svg's classes and box, so the board's own size, colour, margin and rotation rules still apply;
# the icon inside takes the nearest Grafana size to the size the board drew (measured in Chromium).
import subprocess, sys
LUCIDE = [  # thin-line icons some boards drew, by a part of their markup -> the Grafana icon that replaces them
    ('rect x="4" y="4" width="7"', 'apps'), ('rect x="6.5" y="14" width="11"', 'window'), ('M9 6h11M9 12h11M9 18h11', 'list-ul'),
    ('M21 4h-7M10 4H3', 'sliders-v-alt'), ('M4 6h8M16 6h4', 'sliders-v-alt'), ('M20 6 9 17l-5-5', 'check'), ('M5 12.5l4.5 4.5L19 7.5', 'check'),
    ('M12 7v6', 'exclamation'), ('M17 3H7a2 2 0 0 0-2 2v16l7-4', 'bookmark'), ('M21 12a9 9 0 1 1-2.64-6.36', 'sync'),
    ('M12 7v5l3 2', 'clock-nine'), ('M6 8a6 6 0 0 1 12 0c0 7', 'bell'), ('M18 6 6 18', 'times'), ('M8 11V8a4 4 0 0 1 8 0v3', 'lock'),
    ('m16 12-4-4-4 4', 'arrow-circle-up'), ('m5 12 7-7 7 7', 'arrow-up'), ('M12.22 2h-.44', 'cog'), ('stroke-dasharray="3 3.6"', 'circle'),
    ('M21 12a9 9 0 1 1-6.2-8.56', 'spinner'), ('M2 12s3.6-7 10-7', 'eye'), ('M16.5 3.5a2.1 2.1', 'pen'), ('ellipse cx="12" cy="5"', 'database'),
    ('M6.3 6.3a8 8 0 1 0 11.4 0', 'power'), ('M10 9v6M14 9v6', 'pause-circle'), ('M12 4 2.8 19.5h18.4z', 'exclamation-triangle')]
ICON = re.compile(r'<svg\b[^>]*viewBox="(?:0 0 16 16|0 0 48 49|-?[\d.]+ -?[\d.]+ 24 24)"[^>]*>.*?</svg>', re.S)
norm = lambda d: re.sub(r'\s+', ' ', d.strip())
PATHS = {}
for n, t in ALL:
    for d in re.findall(r'\sd="([^"]+)"', open(path(n, t)).read()):
        PATHS.setdefault(norm(d), (n, t))


def name_of(sv):
    for d in re.findall(r'\sd="([^"]+)"', sv):
        if norm(d) in PATHS: return PATHS[norm(d)]
    for part, n in LUCIDE:
        if part in sv:  # a thin-line icon drawn filled (bookmark on) takes Grafana's solid one
            return n, 'solid' if n in SOLID and 'fill="currentColor"' in sv[:sv.index('>')] else 'default'
    raise SystemExit('lc_icon: an icon that is neither a Grafana icon nor a known Lucide one: ' + sv[:160])


def snap(px): return min(SIZES, key=lambda s: (abs(SIZES[s] - px), SIZES[s]))  # ties go to the smaller size


def body(s): a = s.index('<x-dc>'); return a, s.index('</x-dc>')


def measure(files):  # px per icon, in file order: the board as it renders, then every branch shown for the ones it hides
    from playwright.sync_api import sync_playwright
    import tempfile, shutil
    T = tempfile.mkdtemp() + '/'; cj = json.load(open(P + 'canvas.json'))['boards']; px = {}
    for f in os.listdir(P):
        s = open(P + f).read()
        if f in files:
            n = iter(range(10 ** 6)); a, b = body(s)
            s = s[:a] + ICON.sub(lambda m: m.group(0).replace('<svg', f'<svg data-oix="{f}#{next(n)}"', 1), s[a:b]) + s[b:]
        open(T + f, 'w').write(s)
    with sync_playwright() as p:
        br = p.chromium.launch()
        for f in files:
            s = open(T + f).read(); a, b = body(s)
            flat = re.sub(r'<dc-import\b[^>]*></dc-import>', '', re.sub(r'\{\{.*?\}\}', '', re.sub(r'</?sc-(if|for)\b[^>]*>', '', s[a:b])))
            open(T + '_f_' + f, 'w').write(s[:a] + flat + s[b:])
            subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'dcrender.py'), T + f, T + '_r_' + f, '{}'], check=True, capture_output=True)
            got = {}
            for path in (T + '_f_' + f, T + '_r_' + f):  # the real render wins
                pg = br.new_page(viewport={'width': cj[f]['w'], 'height': cj[f]['h']})
                pg.route('**/*', lambda q: q.abort() if not q.request.url.startswith('file:') else q.continue_())
                pg.goto('file://' + path); pg.wait_for_timeout(150)
                # only this file's icons: a mounted board's icons are measured on that board
                js = "[...document.querySelectorAll('svg[data-oix]')].map(e=>[e.dataset.oix,e.getBoundingClientRect().width])"
                for k, w in pg.evaluate(js):
                    if w > 0 and k.startswith(f + '#'): got[int(k.split('#')[1])] = w
                pg.close()
            px[f] = got
        br.close()
    shutil.rmtree(T)
    return px


def wrap(sv, w):
    n, t = name_of(sv); tag = sv[:sv.index('>') + 1]
    cls = (re.search(r'\bclass="([^"]*)"', tag) or [None, ''])[1]
    st = (re.search(r'\bstyle="([^"]*)"', tag) or [None, ''])[1].strip().rstrip(';')
    for a in ('width', 'height'):  # a size given as an attribute moves into the span's style
        m = re.search(rf'\s{a}="(\d+)"', tag)
        if m and a + ':' not in st: st += (';' if st else '') + f'{a}:{m.group(1)}px'
    aria = ''.join(re.findall(r'\s(?:aria-[\w-]+|role|title)="[^"]*"', tag))
    size = snap(w); extra = f' type="{t}"' if t != 'default' else ''
    st = 'display:inline-grid;place-items:center;flex:none;line-height:0' + (';' + st if st else '')
    return (f'<span class="oic{" " + cls if cls else ""}" style="{st}"{aria}><dc-import name="CmpIcon" icon="{n}" size="{size}"{extra} '
            f'hint-size="{SIZES[size]}px,{SIZES[size]}px"></dc-import></span>')


todo = [f for f in sorted(os.listdir(P)) if f.endswith('.dc.html') and f != 'CmpIcon.dc.html' and ICON.search(open(P + f).read()[slice(*body(open(P + f).read()))])]
px = measure(todo) if todo else {}
for f in todo:
    s = open(P + f).read(); a, b = body(s); n = iter(range(10 ** 6))
    inner = ICON.sub(lambda m: wrap(m.group(0), px[f].get(next(n), 16)), s[a:b])
    inner = re.sub(r'<style>(.*?)</style>', lambda m: '<style>' + re.sub(r'(?<=[\s>])svg\b', '.oic', m.group(1)) + '</style>', inner, flags=re.S)
    open(P + f, 'w').write(s[:a] + inner + s[b:])
print('lc_icon: mounted C26 on', len(todo), 'boards')

# ---- 3. R05 Foundations: the Icons section names C26 and the icons the Lucide ones became --------------
f = P + 'RefFoundations.dc.html'; s = open(f).read()
a = s.index('<h2>Icons</h2><p class="lead" style="margin:0 0 10px">') + len('<h2>Icons</h2><p class="lead" style="margin:0 0 10px">')
s = s[:a] + ('Every icon is drawn by C26 · Icon, which reads Grafana’s own files in <code>public/img/icons</code> (unicons, solid, mono, custom): '
             'no board keeps its own copy. Names are Grafana’s <code>IconName</code>, written <code>grafana:&lt;name&gt;</code>; sizes are '
             'Grafana’s <code>IconSize</code> (xs 12, sm 14, md 16, lg 18, xl 24, xxl 36, xxxl 48). Only the Grafana logo is separate. '
             'For sections and pages the design uses the same icon the nav tree sends, so the fork can render <code>navItem.icon</code> '
             'with <code>&lt;Icon /&gt;</code>.') + s[s.index('</p>', a):]
ROW = ('<tr><td>App lifecycle</td><td>Not initialized <code>circle</code> · in progress <code>spinner</code> · Review <code>eye</code> · '
       'Setup <code>sliders-v-alt</code> · Setup in progress <code>pen</code> · Migration <code>database</code> · Ready <code>power</code> · '
       'Enabled <code>check</code> · Disabled <code>pause-circle</code> · Failed <code>exclamation-triangle</code> · Updated <code>arrow-up</code></td></tr>'
       '<tr><td>Cards, lists and checks</td><td><code>list-ul</code> · <code>window</code> · <code>clock-nine</code> · <code>bell</code> · '
       '<code>times</code> · <code>lock</code> · <code>sync</code> · <code>cog</code> · <code>arrow-circle-up</code> · <code>exclamation</code></td></tr>')
if '<td>App lifecycle</td>' in s:  # rewrite the rows this builder owns
    i = s.index('<tr><td>App lifecycle</td>'); s = s[:i] + s[s.index('</tbody>', i):]
i = s.index('</tbody>', s.index('<h2>Icons</h2>')); s = s[:i] + ROW + s[i:]
open(f, 'w').write(s)
