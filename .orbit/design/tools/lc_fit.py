import os as _os; ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/'  # .orbit/design/
import sys
# Last build step: make every board's canvas height fit its rendered content (scrollHeight at the canvas height),
# then move later canvas rows down so rows keep an 80px gap. Screen boards that show a scrolling page are listed in SCROLLING.
import asyncio,base64,json,os,re,subprocess
from playwright.async_api import async_playwright
G=ROOT+''; P=G+'project/'
MAX=8000   # the live canvas holds a board to this height and hides the rest
SCROLLING={'DockDashboard.dc.html'}   # a 1440x900 screen; the dashboard scrolls under the dock by design
# the live canvas shows the boards in Inter; Grafana's own copy of it keeps the measure right and offline
FONTS=G+'../../public/fonts/'
FACES=[('Inter',400,'inter/Inter-Regular'),('Inter',500,'inter/Inter-Medium'),('Inter',600,'inter/Inter-SemiBold'),('Roboto Mono',400,'roboto/L0xTDF4xlVMF-BfR8bXMIhJHg45mwgGEFl0_3vrtSM1J-gEPT5Ese6hmHSh0mQ')]
def font_css():
    return ''.join(f"@font-face{{font-family:'{n}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(open(FONTS+f+'.woff2','rb').read()).decode()})}}" for n,w,f in FACES)
async def measure(names,c):
    css=font_css()
    async def route(q):
        u=q.request.url
        if u.startswith('https://fonts.googleapis.com/'): await q.fulfill(content_type='text/css',body=css)
        elif u.startswith(('file:','data:')): await q.continue_()
        else: await q.abort()
    out={}; six=asyncio.Semaphore(6)
    async with async_playwright() as p:
        b=await p.chromium.launch()
        async def one(f):
            async with six:
                r='/tmp/fit_'+f; q=await asyncio.create_subprocess_exec(sys.executable,G+'tools/dcrender.py',P+f,r,'{}',stdout=subprocess.DEVNULL)
                if await q.wait(): sys.exit(f'lc_fit: {f} did not render')
                pg=await b.new_page(viewport={"width":c[f]['w'],"height":c[f]['h']})
                await pg.route("**/*", route)
                await pg.goto("file://"+r); await pg.wait_for_timeout(250)
                if not await pg.evaluate("document.fonts.ready.then(()=>[...document.fonts].some(x=>x.family.includes('Inter')&&x.status==='loaded'))"): sys.exit(f'lc_fit: Inter did not load in {f}')
                # a builder's own default height is not content
                await pg.evaluate("document.querySelectorAll('.pg').forEach(e=>e.style.minHeight='0')")
                out[f]=await pg.evaluate("document.documentElement.scrollHeight"); await pg.close()
        await asyncio.gather(*map(one,names))
        await b.close()
    return {f:out[f] for f in names}
cj=json.load(open(P+'canvas.json')); c=cj['boards']
sh=asyncio.run(measure([f for f in c if f not in SCROLLING],c))
tall=[f'{c[f]["title"]} ({f}) is {h}px' for f,h in sh.items() if h>MAX]
if tall: sys.exit(f'lc_fit: over the {MAX}px limit of the live canvas, split or shorten: '+'; '.join(tall))
grow={}
for f,h in sh.items():
    old=c[f]['h']
    if h<=old: continue
    new=-(-h//10)*10; s=open(P+f).read()
    s=s.replace(f'"height":{old}',f'"height":{new}').replace(f'min-height:{old}px',f'min-height:{new}px').replace(f'min-height:{old-28}px',f'min-height:{new-28}px')
    open(P+f,'w').write(s); c[f]['h']=new; grow[f]=new-old; print('fit',f,old,'->',new)
# keep files in step with canvas.json (a builder may write its own default height)
for f,v in c.items():
    s=open(P+f).read(); m=re.search(r'"\$preview":\{"width":1440,"height":(\d+)\}',s)
    if m and int(m.group(1))!=v['h']:
        old=int(m.group(1)); new=v['h']
        s=s.replace(f'"height":{old}',f'"height":{new}').replace(f'min-height:{old}px',f'min-height:{new}px').replace(f'min-height:{old-28}px',f'min-height:{new-28}px')
        open(P+f,'w').write(s); print('sync',f,old,'->',new)
# keep an 80px gap between rows, page by page (lc_pages: each page has its own rows)
first=(cj.get('pages') or [{}])[0].get('id')
pg=lambda o: o.get('page') or first
for pid in {pg(v) for v in c.values()}:
    on=[v for v in c.values() if pg(v)==pid]; notes=[n for n in (cj.get('notes') or {}).values() if isinstance(n,dict) and pg(n)==pid]
    rows=sorted({v['y'] for v in on}); i=0
    while i < len(rows)-1:
        y=rows[i]; bottom=max(v['y']+v['h'] for v in on if v['y']==y); ny=rows[i+1]
        if bottom+80>ny:
            d=bottom+80-ny
            for v in on:
                if v['y']>=ny: v['y']+=d
            for n in notes:
                if n.get('y',-1)>=ny-300: n['y']+=d  # the row's title sits 300px above it
            print('row',pid,ny,'moved',d)
            rows=sorted({v['y'] for v in on})
        i+=1
open(P+'canvas.json','w').write(json.dumps(cj,indent=2,ensure_ascii=False)+'\n')  # the format claude.ai saves
