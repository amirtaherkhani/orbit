"""The frame of a document board (C30 · DocPage, DES-28): its surface, its head (ID, title, tags) and its text styles.

One source. lc_docpage.py draws C30 from this file and gives it to every document board: R01-R14, P01-P07 and S13.
A mounted component cannot hold other content, so the frame has two parts, as C21 AppShell has:
  1. the head, a mount of CmpDocPage. ID and title come from the board's own name in canvas.json, never typed again;
  2. the rules of the surface and the text, written into the board between the C30 markers.
Not in the frame: the spec table (.mt, C31), the note (.rf-note), the specimen stage (.rf-stage) and the cards (.cd2).
"""
import html, re

F = "'Inter','Helvetica','Arial',sans-serif"
TITLE = {'page': ('h1', f'font:400 28px/32px {F};color:#eceef1'), 'notes': ('h2', f'font:500 16px/22px {F};color:#fff')}
# selector, declarations, what it is (C30 shows this list). .pgdocs is the notes variant: the text under a drawn screen (P03-P07)
RULES = [
    ('.pg', f'padding:48px 56px 56px;background:#050609;color:#eceef1;font:400 14px/22px {F}', 'Surface: padding 48, 56, 56; the canvas colour; body text 14/22'),
    ('.pg .lead', f'margin:10px 0 0;max-width:900px;color:#aeb4bd;font:400 14px/22px {F}', 'Intro under the title or a section: 14/22, at most 900 wide'),
    ('.pg h2', f'margin:40px 0 12px;font:500 16px/22px {F};color:#fff', 'Section: 16/22 500, 40 above and 12 below'),
    ('.pg section>h2:first-child', 'margin-top:0', 'Section in a column: no space above'),
    ('.pg h3', f'margin:0 0 4px;font:500 14px/22px {F};color:#fff', 'Part of a section: 14/22 500'),
    ('.pg p', 'margin:0;color:#aeb4bd', 'Paragraph'),
    ('.pg small', f'font:400 12px/18px {F};color:#8d939c', 'Small label: 12/18'),
    ('.pg p code', "font:500 12px/18px 'Roboto Mono',monospace;color:#e8eaed;background:#1d2026;padding:2px 6px;border-radius:4px;white-space:nowrap", 'Code in a text'),
    ('.pgdocs', 'padding-top:40px', 'Notes: 40 above'),
    ('.pgdocs .lead', 'margin:6px 0 14px', 'Notes: intro closer to its title'),
    ('.pgdocs h2', 'margin:28px 0 10px', 'Notes: section, 28 above and 10 below'),
]
MARK, END = '/*C30 DocPage, tools/docpage_kit.py*/', '/*C30 end*/'
CSS = MARK + ''.join(f'{s}{{{d}}}' for s, d, _ in RULES) + END
BLOCK = re.compile(re.escape(MARK) + '.*?' + re.escape(END), re.S)
HEAD = re.compile(r'<dc-import name="CmpDocPage" board="(\w+)" title="([^"]*)"(?: variant="(\w+)")?[^>]*></dc-import>')


def mount(board, title, tag='', variant='page'):
    """The head as a board mounts it. tag is one kind of C32 (tools/tag_kit.py), or nothing."""
    more = (f' variant="{variant}"' if variant != 'page' else '') + (f' tag="{tag}"' if tag else '')
    return f'<dc-import name="CmpDocPage" board="{board}" title="{html.escape(title)}"{more} hint-size="100%,{60 if variant == "page" else 50}px"></dc-import>'


def plain(s):
    """Undo mount(): the builders look for a plain <h1>, and R04, R05, R06 and P02 keep the last build's head."""
    return HEAD.sub(lambda m: '<{0}>{1}</{0}>'.format(TITLE[m.group(3) or 'page'][0], html.escape(html.unescape(m.group(2)), quote=False)), s)
