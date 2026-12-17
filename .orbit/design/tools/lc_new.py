"""DES-19: the "New" badge is C15 StatusChip kind="new" on every board, not a hand-drawn <span class="nw">.

A mounted board's CSS does not reach its host, so each host also gets C15's own .nw2 rules, copied from
CmpStatusChip at build time (as CmpAppPreview carries them). Runs after lc_icon, before lc_fit.
"""
import os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
NW = re.compile(r'<span class="nw"(?: style="([^"]*)")?>New</span>')
CHIP = ('<span class="nwc" style="margin-left:auto;display:inline-flex;line-height:0{}">'
        '<dc-import name="CmpStatusChip" kind="new" hint-size="40px,22px"></dc-import></span>')
chip_css = ''.join(re.findall(r'<style>(.*?)</style>', open(P + 'CmpStatusChip.dc.html').read(), re.S))
NW2 = '/*DES-19 chip*/' + ''.join(re.sub(r'^/\*\w+\*/', '', r) for r in re.findall(r'[^{}]*\.nw2[^{}]*\{[^}]*\}', chip_css))

n = 0
for f in sorted(os.listdir(P)):
    if not f.endswith('.dc.html') or f == 'CmpStatusChip.dc.html':
        continue
    s = open(P + f).read()
    t = NW.sub(lambda m: CHIP.format(';' + m.group(1) if m.group(1) else ''), s)
    if t != s:
        k = t.index('</style>'); t = t[:k] + NW2 + t[k:]; n += 1
        open(P + f, 'w').write(t)
assert not any(NW.search(open(P + f).read()) for f in os.listdir(P) if f.endswith('.dc.html') and f != 'CmpStatusChip.dc.html')
print('lc_new: StatusChip "new" on', n, 'boards')
