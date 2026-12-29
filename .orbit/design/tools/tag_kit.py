"""The tags that mark a claim on the reference boards: Verified, Inferred, Custom, Grafana and so on (C32, DES-30).

One source for the kinds, their colours and what they mean. lc_tag.py draws C32 · Tag from it and mounts it on every
board; R03 points to C32. Builders keep writing the short form <span class="rtg tv">Verified in v13.4.1</span>; lc_tag.py
turns it into a mount, and the label decides the kind.
"""
import html, re

# tone: (text, background); the ring marks what still waits for an answer
TONES = {'green': ('#6ccf8e', '#1c2b20'), 'amber': ('#fbad37', '#2e2417'), 'cyan': ('#58cfec', '#14313a'),
         'grey': ('#c9cdd3', '#262a31'), 'purple': ('#d4a0ff', '#2a1f3d'), 'pink': ('#ff5286', '#3a1c27')}
RING = 'inset 0 0 0 1px #5a4326'

# kind, tone, ring, default label, what it means, other labels of the same kind: [(label, when)]
KINDS = [
    ('verified', 'green', False, 'Verified', 'Read in the source of the Grafana version it names. The claim gives a file and line.',
     [('Exact', 'on R04, the same value as Grafana’s'), ('Passes 4.5:1', 'colour contrast checked against WCAG AA for normal text')]),
    ('decided', 'green', False, 'Decided', 'The owner’s decision, recorded with its date.', []),
    ('inferred', 'amber', False, 'Inferred', 'Deduced from the source, not run.',
     [('Near, off by n', 'on R04, close to Grafana’s value'), ('Differs', 'on R04, not Grafana’s value')]),
    ('proposal', 'amber', False, 'Proposal', 'Proposed. It waits for the owner.', []),
    ('decision', 'amber', True, 'Decision needed', 'Open. The decision has an OD number.', [('To define', 'a detail still to be written')]),
    ('custom', 'cyan', False, 'Custom', 'Ours: new in the fork.', [('In the design', 'on R01, drawn on the boards')]),
    ('specified', 'cyan', False, 'Specified', 'The contract is written, not built yet.', []),
    ('built', 'green', False, 'Built', 'In the app and tested. The step after Specified.', []),
    ('grafana', 'grey', False, 'Grafana', 'Grafana as shipped.', [('Grafana sample', 'a stock page, shown only to check the shell around it')]),
    ('experimental', 'amber', False, 'Experimental', 'It may still change or go away. Grafana’s own word for this stage.', []),
    ('off', 'grey', False, 'Off by default', 'It exists, but someone has to switch it on.', []),
    ('later', 'purple', False, 'Later', 'Planned, not part of the current version. It promises no version and no date.', []),
    ('reference', 'purple', False, 'Reference page', 'A reference board (R), not a screen.', []),
    ('unverified', 'pink', False, 'Not verified', 'Unknown. A risk (RK) names the check that settles it.', []),
]
DEFAULT = {k[0]: k[3] for k in KINDS}
OLD = {'tv': 'green', 'ti': 'amber', 'td': 'amber', 'tc': 'cyan', 'ts': 'grey', 'tr': 'purple', 'tu': 'pink'}  # the short form's classes


def kind_of(label):
    """The kind a label belongs to. A label no kind knows stops the build, so a new tag is added here first."""
    if re.fullmatch(r'Verified in v\d+\.\d+\.\d+', label): return 'verified'
    if re.fullmatch(r'Near, off by \d+', label): return 'inferred'
    for k in KINDS:
        if label == k[3] or label in [x[0] for x in k[5]]: return k[0]
    raise SystemExit(f'tag_kit: no kind for the tag "{label}". Add it to KINDS.')


def short(label):
    """The short form builders write; lc_tag.py turns it into a mount."""
    kind = kind_of(label); tone = next(k[1] for k in KINDS if k[0] == kind)
    return f'<span class="rtg {"td" if kind == "decision" else next(c for c, t in OLD.items() if t == tone)}">{label}</span>'


def mount(label):
    """The tag as a board mounts it. The wrapper only places it on the text line; every style is in C32."""
    kind = kind_of(label); own = '' if label == DEFAULT[kind] else f' label="{html.escape(label)}"'
    return ('<span style="display:inline-flex;line-height:0">'
            f'<dc-import name="CmpTag" kind="{kind}"{own} hint-size="{round(len(label) * 6.4) + 16}px,20px"></dc-import></span>')


def to_short(s):
    """Undo mount() on a whole board, so that the builders find the short form again."""
    pat = r'<span style="display:inline-flex;line-height:0"><dc-import name="CmpTag" kind="(\w+)"(?: label="([^"]*)")? hint-size="[^"]*"></dc-import></span>'
    s = re.sub(pat, lambda m: short(html.unescape(m.group(2)) if m.group(2) else DEFAULT[m.group(1)]), s)
    assert '"CmpTag"' not in s, 'tag_kit: a mounted tag that mount() did not write'
    return s
