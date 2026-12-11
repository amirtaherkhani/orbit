import os as _os; ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/'  # .orbit/design/
# C21 AppShell frame (owner, 2026-12-09): one source for the frame of every screen.
# Board components cannot wrap other content, so the frame is two shared parts made here:
#   1. the banner, drawn by the component board CmpAppShell (C21) and mounted by every board that has the frame;
#   2. the frame rules (.a outer, .s shell, .r container), written into those boards between /*C21*/ markers.
# The top bar, breadcrumb, page and Dock keep their own styles. Radii are Grafana's (createShape.ts: lg 10 for containers).
# Screens are 1440x900 like a laptop viewport; a longer page scrolls inside the container, as in Grafana.
# Runs after lc_proto (the last builder that writes a framed board) and before lc_pages and lc_fit. Safe to run twice.
import json,re
P=ROOT+'project/'
MARK='/*C21 AppShell frame, tools/lc_frame.py*/'
FRAME_CSS=(MARK+
 '.a{position:relative!important;height:900px!important;min-height:0!important;padding:0!important;background:#0a0b0e!important;overflow:hidden}'
 '.s{position:relative;z-index:1;height:900px!important;min-height:0!important;padding:12px 16px 16px!important;border-radius:0!important;'
 'background:transparent!important;border:0!important;box-shadow:none!important}'
 '.r{flex:1 1 0!important;min-height:0!important;overflow:auto;scrollbar-width:none;border-radius:10px!important;background:rgba(10,11,14,.45)!important;'
 '-webkit-backdrop-filter:blur(40px) saturate(140%);backdrop-filter:blur(40px) saturate(140%);border:1px solid rgba(255,255,255,.10)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.06),0 24px 60px rgba(0,0,0,.55)!important}')
BANNER=('<div aria-hidden="true" style="position:absolute;left:0;right:0;top:0;height:260px;pointer-events:none;z-index:0;background:'
 'linear-gradient(180deg,rgba(10,11,14,0) 46%,#0a0b0e 100%),'
 'radial-gradient(520px 300px at 10% 30%,rgba(30,64,150,.85),transparent 70%),'
 'radial-gradient(640px 320px at 55% -10%,rgba(23,52,130,.8),transparent 70%),'
 'radial-gradient(520px 300px at 95% 40%,rgba(18,62,140,.7),transparent 70%)"></div>')
MOUNT='<dc-import name="CmpAppShell" part="banner" hint-size="1440px,260px"></dc-import>'
STYLE_RE=re.compile(r'<style>'+re.escape(MARK)+r'.*?</style>',re.S)

def with_frame(s):
    s=STYLE_RE.sub('',s)
    s=s.replace('</helmet>',f'<style>{FRAME_CSS}</style></helmet>',1)
    if MOUNT not in s: s=s.replace('<div class="a">','<div class="a">'+MOUNT,1)
    return s

cj=json.load(open(P+'canvas.json')); B=cj['boards']
framed=[f for f in sorted(B) if f!='CmpAppShell.dc.html' and '<div class="a">' in open(P+f).read()]
assert len(framed)>=24,('lc_frame: fewer framed boards than expected',framed)
for f in framed:
    s=open(P+f).read(); n=with_frame(s)
    if n!=s: open(P+f,'w').write(n)
    if B[f]['page'] in ('screens','prototype'): B[f]['h']=900  # page templates (P) keep their notes below the frame

# the component board, from S01's styles so the TopBar and Dock it shows look as they do on every screen
home=open(P+'DockHome.dc.html').read()
helmet=STYLE_RE.sub('',home[home.index('<helmet>'):home.index('</helmet>')+9])
PAGE=('<main class="mn" style="display:flex;flex:1"><div style="flex:1;min-height:600px;display:grid;place-items:center;'
      'border:1px dashed rgba(204,204,220,.25);border-radius:6px;color:#9fa7b3;text-align:center">'
      '<div><b style="color:#eceef1;font-weight:500">Page content (children)</b><br>Scrolls inside the container; the Dock stays at the bottom</div></div></main>')
body=(f'<sc-if value="{{{{ full }}}}"><div class="a">{BANNER}<div class="s"><dc-import name="CmpTopBar" hint-size="1412px,64px"></dc-import>'
      f'<div class="r">{PAGE}<div class="dkh"><dc-import name="CmpDock" selected="home" hint-size="760px,58px"></dc-import></div></div></div></div></sc-if>'
      f'<sc-if value="{{{{ bannerOnly }}}}">{BANNER}</sc-if>')
props=json.dumps({"part":{"editor":"enum","options":["frame","banner"],"default":"frame"},"$preview":{"width":1440,"height":900}},separators=(',',':'))
board=('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>AppShell</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
       f'{helmet}\n{body}\n</x-dc>\n'
       f"<script type=\"text/x-dc\" data-dc-script data-props='{props}'>\n"
       'class Component extends DCLogic {\n'
       '// AppShell (C21, R06, R12): part "frame" shows the whole frame; screens mount part "banner" and get the frame rules from tools/lc_frame.py.\n'
       'renderVals() { const part = this.props.part || \'frame\'; return { full: part === \'frame\', bannerOnly: part === \'banner\' }; }\n'
       '}\n</script>\n</body>\n</html>\n')
board=board.replace('</helmet>',f'<style>{FRAME_CSS}</style></helmet>',1)
if not _os.path.exists(P+'CmpAppShell.dc.html') or open(P+'CmpAppShell.dc.html').read()!=board: open(P+'CmpAppShell.dc.html','w').write(board)
B.setdefault('CmpAppShell.dc.html',{'h':900,'title':'C21 · AppShell: component','w':1440,'x':5476,'y':11840,'page':'components'})
if 'CmpAppShell.dc.html' not in cj['order']: cj['order'].append('CmpAppShell.dc.html')  # the canvas page lists every board here
json.dump(cj,open(P+'canvas.json','w'),indent=1)
print('frame ok',len(framed))
