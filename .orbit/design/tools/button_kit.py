"""The action button (C27 · Button, DES-18): one source for its kinds, sizes and states.

It follows Grafana's <Button> and <LinkButton> (packages/grafana-ui/src/components/Button, v13.4.1): the same sizes, and every
kind here is a variant and a fill there. Only the colours are Orbit's, and they come from the theme. lc_button_board.py draws C27
from this file and lc_button.py mounts it on every board; lc_header.py, which writes its board from nothing, calls mount() itself.
"""
import html, re
from lifecycle_kit import ACT

F = "'Inter','Helvetica','Arial',sans-serif"
# Grafana's ComponentSize: height, text and icon px, and the padding with the 1px border in it (getPropertiesForButtonSize)
SIZES = {
    'sm': (24, 12, 14, 8, 'Grafana’s small size. No board uses it'),
    'md': (32, 14, 16, 12, 'Every button (owner, 2026-12-30)'),
    'lg': (48, 18, 18, 16, 'Grafana’s large size. No board uses it'),
}
LINE, STRONG, WEAK, HOVER = 'rgba(204,204,220,.2)', 'rgba(204,204,220,.3)', 'rgba(204,204,220,.12)', 'rgba(204,204,220,.08)'  # border.medium, .strong, .weak, a light fill
OFF = 'rgba(204,204,220,.61)'  # text.disabled
# kind: (text, fill, border), the same on hover, the same when disabled, in code, when to use it
KINDS = {
    'primary': (('#111', '#f2f2f2', '#f2f2f2'), ('#111', '#d5d7dc', '#d5d7dc'), (OFF, 'rgba(204,204,220,.04)', 'transparent'),
                'variant="primary"', 'The main action. One per zone at most.'),
    'secondary': (('#e2e4e8', '#23262c', LINE), ('#fff', '#2e323a', STRONG), (OFF, 'rgba(204,204,220,.04)', 'transparent'),
                  'variant="secondary"', 'Other actions of a page: its header, its forms and a dialog.'),
    'ghost': (('#e2e4e8', 'transparent', LINE), ('#fff', HOVER, STRONG), (OFF, 'transparent', WEAK),
              'variant="secondary" fill="outline"', 'Other actions inside a card, a step, a panel or the menu.'),
    'text': (('#9fa7b3', 'transparent', 'transparent'), ('#e2e4e8', HOVER, 'transparent'), (OFF, 'transparent', 'transparent'),
             'variant="secondary" fill="text"', 'A quiet action after a gap, such as Reset to default.'),
    'destructive': (('#ff5286', 'transparent', 'rgba(255,82,134,.55)'), ('#ff5286', 'rgba(255,82,134,.12)', '#ff5286'), (OFF, 'transparent', WEAK),
                    'variant="destructive" fill="outline"', 'Uninstall, Disable, Remove, Delete, Disconnect.'),
    'lifecycle': (('rgb(var(--olc))', 'rgba(var(--olc),.10)', 'rgba(var(--olc),.45)'), ('rgb(var(--olc))', 'rgba(var(--olc),.20)', 'rgb(var(--olc))'),
                  ('rgba(var(--olc),.7)', 'transparent', 'rgba(var(--olc),.25)'),
                  'LifecycleActionButton', 'A lifecycle step, in the colour of its action. Mounted through C16.'),
}
RGB = {k: ','.join(str(int(v[0][i:i + 2], 16)) for i in (1, 3, 5)) for k, v in ACT.items()}  # the lifecycle colours, from lifecycle_kit
VARS = ('--ob-fg', '--ob-bg', '--ob-bd')
FOCUS = 'outline:2px solid #6e9fff;outline-offset:2px'
# The look is written on the button itself, so it holds on every board; the stylesheet only changes the three variables on hover.
CSS = ('.obt:focus-visible{' + FOCUS + '}'
       + ''.join(f'.obt.k-{k}:hover:not([disabled]){{' + ';'.join(f'{v}:{c}' for v, c in zip(VARS, KINDS[k][1])) + '}' for k in KINDS)
       + '@media (prefers-reduced-motion:no-preference){.obt{transition:background-color .15s,border-color .15s,color .15s}}')

HELMET = ('<helmet>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&display=swap" rel="stylesheet">'
          f'<style>body{{margin:0}}html,body{{background:#050609}}*{{box-sizing:border-box}}{CSS}</style>\n</helmet>')

def mount(label, kind='secondary', icon='', icon_end='', click='', more='', full=False, **props):
    """The button as a board mounts it. The wrapper only places it; every style is in C27. A value may be one {{ hole }},
    never text with a hole in it: no board mounts a component that way. props: href, disabled, busy, expanded, button_id, tip, aria."""
    a = {'label': label, 'kind': kind, 'icon': icon, 'icon-end': icon_end, 'full': 'true' if full else '', 'on-click': click,
         **{k.replace('_', '-'): v for k, v in props.items()}}
    for k, v in a.items(): assert '{{' not in v or re.fullmatch(r'\{\{ [\w.]+ \}\}', v), ('button_kit: text with a hole in it', k, v)
    text = html.unescape(re.sub(r'\{\{.*?\}\}', 'xxxxxxxxxx', label)); w = '100%' if full else f'{round(len(text) * 7.6) + 24 + (24 if icon else 0) + (24 if icon_end else 0)}px'
    return (f'<span style="display:{"flex" if full else "inline-flex;flex:none"}{more}"><dc-import name="CmpButton"'
            + ''.join(f' {k}="{v}"' for k, v in a.items() if v) + f' hint-size="{w},{SIZES["md"][0]}px"></dc-import></span>')
