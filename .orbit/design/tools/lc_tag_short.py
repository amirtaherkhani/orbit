"""C32 Tag (DES-30), first step of the build: boards that no builder rewrites from a snapshot (R04, R05, R06, P02) still
hold the mounted tags of the last build. Put the short form back, so that every builder finds the text it wrote before;
lc_tag.py mounts C32 again at the end."""
import os
from docpage_kit import plain
from tag_kit import to_short

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
for f in sorted(os.listdir(P)):
    if not f.endswith('.dc.html') or f in ('CmpTag.dc.html', 'CmpDocPage.dc.html'): continue
    s = open(P + f).read(); t = plain(to_short(s))
    if t != s: open(P + f, 'w').write(t)
print('tag short form ok')
