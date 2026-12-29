"""The owner's frame decisions of 2026-12-18 on the reference boards: OD5 places of the stock top-bar parts,
OD6 header height, OD7 bottom space for the dock, OD36 breadcrumb collapse (ARCHITECTURE.md section 20).

Boards: R01, R06, R11, P01. Runs after lc_crumb. R06 and R11 are not rebuilt from a snapshot, so every step
leaves a board alone that already has the new text.
"""
import os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
DEC = '<span class="rtg tv">Decided</span>'
TOPBAR = 'Top bar, icon group before Add'


class Board:
    def __init__(self, name):
        self.f = P + name + '.dc.html'
        self.s = open(self.f).read()

    def rep(self, a, b):
        if b in self.s: return
        assert self.s.count(a) == 1, (self.f, a[:80], self.s.count(a))
        self.s = self.s.replace(a, b)

    def row(self, first, cells):
        """Replace cells of the row whose first cell is `first`: {index: new content}."""
        i = self.s.index(f'<tr><td>{first}</td>'); j = self.s.index('</tr>', i)
        tds = re.findall(r'<td>.*?</td>', self.s[i:j], re.S)
        for k, v in cells.items(): tds[k] = f'<td>{v}</td>'
        self.s = self.s[:i] + '<tr>' + ''.join(tds) + self.s[j:]

    def after(self, first, rows):
        """Add rows after the row whose first cell is `first`."""
        if rows in self.s: return
        i = self.s.index('</tr>', self.s.index(f'<tr><td>{first}</td>')) + 5
        self.s = self.s[:i] + rows + self.s[i:]

    def save(self): open(self.f, 'w').write(self.s)


# ---- R01 Change list --------------------------------------------------------------------
d = Board('RefChanges')
d.rep('search trigger, add, user menu. 63px', 'search trigger, app-wide tools, add, user menu. 64px')
d.row('Header border and 40/48px height', {2: '64px top bar + 48px breadcrumb row, 112px in total. Orbit reports this height to Grafana', 3: DEC})
d.rep('By the rule they are not removed; each needs a place in the custom chrome.',
      'By the rule they are not removed. Their places were decided on 2026-12-18. The section side panel stays off, as in Grafana; S30 to S32 show it switched on (OD39).')
d.row('Help', {2: f'{DEC} {TOPBAR}'})
d.row('Page actions', {2: f'{DEC} Breadcrumb row, right'})
d.row('Scopes selector', {2: f'{DEC} Breadcrumb row, left, before the breadcrumb'})
d.row('Extensions and toolbar items', {2: f'{DEC} {TOPBAR}'})
d.row('Invite, sign in, assistant, feature control', {2: f'{DEC} {TOPBAR}; feature control in development builds only. Sign in takes the avatar’s place when the user is signed out'})
d.row('Second header level', {2: f'{DEC} <code>SingleTopBarActions</code>: breadcrumb row, right, with the page actions'})
d.save()

# ---- R06 Frame --------------------------------------------------------------------------
d = Board('RefFrame')
T = 'position:absolute;font:500 22px/26px Inter,sans-serif;'


def slot(left, width, text, new=False):
    c = '#73bf69' if new else '#58cfec'
    return (f'<div style="position:absolute;left:{left}px;top:6px;bottom:6px;width:{width}px;border:2px solid {c};border-radius:6px;box-sizing:border-box;display:flex;'
            f'align-items:center;justify-content:center;white-space:nowrap;font:500 20px/24px Inter,sans-serif;color:{c}">{text}</div>')


if 'Top bar · 64px' not in d.s:
    a = d.s.index('<div style="height:63px;border:2px dashed #58cfec'); e = 'Dock · 803×58 · 17px from the bottom</div>'
    b = d.s.index(e, a) + len(e)
    d.s = (d.s[:a]
           + '<div style="height:64px;border:2px dashed #58cfec;border-radius:6px;box-sizing:border-box;position:relative">'
           + f'<span style="{T}left:14px;top:17px;color:#58cfec">Top bar · 64px</span>'
           + slot(190, 250, 'Logo · Clock') + slot(570, 230, 'Search') + slot(880, 250, 'App-wide tools', True) + slot(1140, 80, 'Add') + slot(1230, 138, 'Avatar')
           + '</div><div style="height:768px;margin-top:14px;background:#090a0d;border-radius:32px;padding:16px;border:1px solid #14161b;box-sizing:border-box;position:relative">'
           + '<div style="height:48px;border:2px dashed #58cfec;border-radius:6px;box-sizing:border-box;position:relative">'
           + slot(8, 200, 'Scopes', True) + slot(218, 560, 'Breadcrumb row · 48px') + slot(1060, 278, 'Page actions', True)
           + '</div><div class="rf-pat" style="margin-top:14px;height:672px;border:1px dashed rgba(204,204,220,.3);border-radius:6px;box-sizing:border-box;position:relative">'
           + f'<span style="{T}left:14px;top:8px;color:#c9cdd3">Grafana content slot: the main scroll area</span></div>'
           + '<div style="position:absolute;left:16px;right:16px;bottom:0;height:83px;border-top:2px dashed #73bf69;background:rgba(115,191,105,.10)">'
           + f'<span style="{T}left:12px;top:8px;color:#73bf69">Bottom space</span><span style="{T}left:12px;top:38px;color:#73bf69">75px + small gap</span></div>'
           + f'<div style="{T}left:50%;bottom:17px;transform:translateX(-50%);width:803px;height:58px;border-radius:10px;background:#1b1e24;border:1px solid rgba(204,204,220,.12);'
           + 'display:flex;align-items:center;justify-content:center;color:#6e9fff">Dock · 803×58 · 17px from the bottom</div>'
           + d.s[b:])
d.rep('Half size. Outer frame 1440×900', 'Half size. Green: decided 2026-12-18. Outer frame 1440×900')
d.rep('<td>1382×769</td>', '<td>1382×768</td>')
d.after('Inner panel',
        f'<tr><td>Top bar</td><td>—</td><td>64 high</td><td>—</td><td>—</td><td>{DEC}</td><td>With the breadcrumb row 112px: the header height Orbit reports to Grafana</td></tr>'
        f'<tr><td>Breadcrumb row</td><td>—</td><td>48 high</td><td>—</td><td>—</td><td>{DEC}</td><td>Scopes left, breadcrumb, page actions right. 48px is Grafana’s own header-level height</td></tr>'
        f'<tr><td>Bottom space for the dock</td><td>—</td><td>about 75 plus a small gap</td><td>—</td><td>—</td><td>{DEC}</td><td>The shell owns it: dock 58 + 17 from the bottom. The same on every page, never set per page. The exact gap is open</td></tr>')
d.row('Help', {1: 'Icon group before Add', 4: f'{DEC} Reused from Grafana'})
d.row('Page actions', {1: 'Breadcrumb row, right', 4: f'{DEC} With <code>SingleTopBarActions</code>. Dashboards push their toolbar here through the chrome'})
d.row('Extensions', {1: 'Icon group before Add', 4: f'{DEC} Reused from Grafana. The chrome extension points only render one plugin (see Scope map)'})
d.row('Invite, sign in, assistant', {1: 'Icon group before Add; sign in in the avatar’s place', 4: f'{DEC} Conditional in Grafana. <code>SignInLink</code> shows when the user is signed out. <code>LazyFeatureControlButton</code> joins the group in development builds only'})
d.after('Page actions', f'<tr><td>Scopes selector</td><td>Breadcrumb row, left, before the breadcrumb</td><td><code>ScopesSelector</code></td><td><span class="rtg tv">Verified in v13.3.0</span></td><td>{DEC} Reused from Grafana, when scopes are enabled</td></tr>')
if '<b>Height, resolved.</b>' not in d.s:
    a = d.s.index('<b>Height conflict.</b>'); b = d.s.index('63 + 36.', a) + len('63 + 36.')
    d.s = (d.s[:a] + '<b>Height, resolved.</b> Decided 2026-12-18: top bar 64px and breadcrumb row 48px, 112px in total. Orbit reports the real header height to Grafana '
           '(<code>useChromeHeaderHeight</code>), so that Grafana’s sticky toolbars do not hide behind the header. Open: if the page scrolls inside the inner panel, '
           'below the header, 112px may push those toolbars too low; check in the first build.' + d.s[b:])
d.row('Truncation', {1: 'Wide: long names shrink with an ellipsis. Narrow: the middle levels fold into “…”', 4: f'{DEC} Wide follows Grafana. The “…” menu is Orbit’s own and lists the hidden levels (R11)'})
d.save()

# ---- R11 AppBreadcrumb ------------------------------------------------------------------
d = Board('RefBreadcrumb')
LONG = 'app="Monitoring" icon="monitoring" c1="Dashboards" c2="Platform" c3="Kubernetes / Compute Resources / Cluster" c4="" menu="true"'


def example(title, text, attrs='', height=36):
    return (f'<div class="bsr{" top" if height > 36 else ""}"><div class="bl"><b>{title}</b>{text}</div><div style="width:460px;height:{height}px">'
            f'<dc-import name="CmpBreadcrumb" {LONG} {attrs}hint-size="460px,36px"></dc-import></div></div>')


if '<b>Long path, collapsed</b>' in d.s:
    a = d.s.rindex('<div class="bsr">', 0, d.s.index('<b>Long path, collapsed</b>')); b = d.s.index('<div class="bsr top">', a)
    d.s = (d.s[:a] + example('Wide screen, long path', 'Every level stays; long names shrink, the tooltip has the full name')
           + example('Narrow screen', 'Middle levels fold into “…”', 'narrow="true" ')
           + example('Narrow screen, menu open', 'The hidden levels; each one opens its page', 'narrow="true" more-open="true" ', 148) + d.s[b:])
d.rep('.am{background:#1b1f27}.bst{', '.am{background:rgba(30,33,39,.62);border-color:rgba(204,204,220,.14);box-shadow:inset 0 1px 0 rgba(255,255,255,.07),0 24px 60px #000c}'
      '@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.am{background:#1e2127}}.bst{')
d.rep('Fill #1b1f27, border weak, shadow 0 24 60;', 'Shared glass (OverlaySurface, R09): <code>rgba(30,33,39,.62)</code>, blur 20, saturate 140%, solid #1e2127 without blur support;')
d.rep('sits on the 36px breadcrumb row of the inner panel (R06)', 'centred in the 48px breadcrumb row of the inner panel (R06)')
d.row('Collapsed levels', {1: '“…” button, 36 high; menu on the same glass as the sibling menu', 2: '<code>aria-label="Show hidden levels"</code>, <code>aria-haspopup="menu"</code>. A small component of its own that plugs into AppBreadcrumb'})
d.row('Collapse', {1: 'Wide: every level stays, long names shrink with an ellipsis and a tooltip. Narrow: the middle levels fold into “…”; the app chip and the current page always stay', 2: DEC,
                   3: 'Wide is Grafana’s rule; the “…” menu is Orbit’s own. Grafana’s breadcrumb code is never changed'})
d.row('Breakpoint', {1: 'Narrow below 769px, wide from 769px up', 2: DEC, 3: 'Grafana’s own <code>md</code>. Its theme breakpoints: sm 544, md 769, lg 992, xl 1200. Decided 2026-12-22'})
d.save()

# ---- P01 Page contract (tpl_build redraws it from its base on every build) ----------------
d = Board('PageSpec')
d.row('Dock', {2: 'Floats above the body. The shell keeps the space for it'})
d.row('Page padding inside the inner panel', {1: 'Grafana’s own: 16, 32 from md', 2: DEC, 3: 'The page owns its padding and knows nothing about the dock'})
d.row('Dock clearance', {1: 'About 75 (58 + 17) plus a small gap at the bottom edge', 2: DEC,
                         3: 'Owned by the shell: the main scroll area keeps it once, the same on every page, never set per page. The exact gap is open'})
d.save()
print('frame rules ok')
