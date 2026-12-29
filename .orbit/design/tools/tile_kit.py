"""The square tile in an app's colour, with an icon or a letter (C25 · IconTile, DES-16).

One source for its sizes and icon names. lc_tile.py draws C25 from it and mounts it on every board; lc_crumb.py and
lc_header.py, which write their boards from nothing, call mount() themselves. The icon names are in tools/s22/mock.js.
"""
import json, os, re

# size: tile px, icon (Grafana's IconSize), letter px, radius (theme.shape.radius: sm 4, default 6, lg 10), where it is used.
# A size has the name of the icon it holds, so <IconTile size="lg"> draws <Icon size="lg">. Tiles sit on Grafana's 4px steps.
SIZES = {
    'xs': (20, 'xs', 11, 4, 'Breadcrumb chip, sub page rows, small previews'),
    'sm': (24, 'sm', 12, 6, 'App headings on the bookmarks page, sub pages in the bookmark popover'),
    'md': (28, 'md', 13, 6, 'App lists and tables'),
    'lg': (32, 'lg', 14, 6, 'Dock, menu header, page header, page cards and page rows'),
    'xl': (40, 'xl', 18, 10, 'App cards, app and page panels, sub page tiles in the menu'),
}
NEUTRAL = ('#c9cdd3', '#262a31')  # icon or letter, background: a tile without an app colour
_mock = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 's22', 'mock.js')).read()
ICON = json.loads(re.search(r'tileIcon\(k\) \{ return \((\{.*?\})\)\[k\]', _mock, re.S).group(1))  # key -> Grafana icon name


def mount(size, icon='', letter='', ac='', bg='', more=''):
    """The tile as a board mounts it. The wrapper only places it; every style is in C25. A value may be one {{ hole }}."""
    px = SIZES[size][0] if size in SIZES else SIZES['lg'][0]
    attrs = ''.join(f' {k}="{v}"' for k, v in (('icon', icon), ('letter', letter), ('ac', ac), ('bg', bg)) if v)
    return (f'<span style="display:inline-flex;flex:none;line-height:0{more}">'
            f'<dc-import name="CmpIconTile" size="{size}"{attrs} hint-size="{px}px,{px}px"></dc-import></span>')
