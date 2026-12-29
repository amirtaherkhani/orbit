import os as _os; ROOT=_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))+'/'  # .orbit/design/
# Component catalog (owner, 2026-11-20): components.json is the one source for every shared component's contract.
# It renders R12 and R13 · Component catalog (two boards: the live canvas holds a board to 8000px), the "Components on this board"
# section on R06-R11 and the naming table on R03. It also moves the second half of R10 to R14, for the same limit.
# Run after lc_s22 and before lc_ids and lc_fit. Agents read components.json; people read R12 and R13.
import json,re
P=ROOT+'project/'
C=json.load(open(ROOT+'components.json'))
BY={c['name']:c for c in C['components']}
CAT={c['name']:g['board'] for g in C['groups'] for c in C['components'] if c['group']==g['name']}  # name -> R12 or R13
TAG={'Specified':'tc','Proposal':'ti','Decided':'tv'}
T13='R13 · Component catalog: parts, views, state, templates'; T14='R14 · Apps and bookmarks: anatomy and rules'
L6='<p style="margin-top:6px">'
FIELDS=[('parts','Parts'),('props','Props'),('states','States'),('events','Events and keys'),('data','Data'),('uses','Uses'),('open','Open')]
assert sorted(C['order'])==sorted(BY) and all(n in BY for b in C['boards'].values() for n in b)
def chip(c): return f'<span class="rtg {TAG[c["status"]]}">{c["status"]}</span>'

def card(c):
    o=(f'<div class="cd2" id="c-{c["name"]}"><div class="hd2"><h3 style="margin:0">{c["name"]}</h3>{chip(c)}</div><p>{c["summary"]}</p>'
       f'{L6}<small>Code</small> {"" if c["code"].startswith("None") else "public/app/orbit/"}{c["code"]} <small>Spec</small> {c["spec"]} <small>Screens</small> {c["screens"]} <small>Replaces</small> {c["replaces"]}</p>')
    for k,lab in FIELDS:
        if k not in c: continue
        o+=f'{L6}<small>Events and keys</small></p><ul>'+''.join(f'<li>{e}</li>' for e in c[k])+'</ul>' if k=='events' else f'{L6}<small>{lab}</small> '+' · '.join(c[k])+'</p>'
    return o+'</div>'

# 1. R12 and R13, from their base snapshot (head and styles) and components.json (all content)
s=open(ROOT+'pre_lifecycle/RefComponents.dc.html').read()
a=s.index('<div class="pg"'); b=s.index('</div>\n</x-dc>')+6
name=lambda n: f'<a href="#c-{n}" style="color:#6ccfdc">{n}</a>' if CAT[n]=='R12' else f'{n} <small>R13</small>'
def cards(bid): return ''.join(f'<h2>{g["name"]}</h2><p class="lead" style="margin:0 0 12px">{g["lead"]}</p><div class="g2">'+''.join(card(c) for c in C['components'] if c['group']==g['name'])+'</div>' for g in C['groups'] if g['board']==bid)
mh=re.match(r'<div class="pg" style="min-height:(\d+)px">',s[a:]).group(1)
pg=(f'<div class="pg" style="min-height:{mh}px"><h1>{C["title"]}</h1><p class="lead">{C["intro"]}</p><h2>How they fit together</h2><p class="lead" style="margin:0 0 10px">{C["fit"]}</p>'
    '<table class="mt fx"><colgroup><col style="width:17%"><col style="width:10%"><col style="width:27%"><col style="width:12%"><col style="width:22%"><col style="width:12%"></colgroup>'
    '<thead><tr><th>Component</th><th>Group</th><th>Code (public/app/orbit/)</th><th>Spec</th><th>Screens today</th><th>Status</th></tr></thead><tbody>'
    +''.join(f'<tr><td>{name(n)}</td><td>{BY[n]["group"]}</td><td>{BY[n]["code"]}</td><td>{BY[n]["spec"]}</td><td>{BY[n]["screens"]}</td><td>{chip(BY[n])}</td></tr>' for n in C['order'])
    +'</tbody></table>')
open(P+'RefComponents.dc.html','w').write(s[:a]+pg+cards('R12')+'</div>'+s[b:])
pg2=f'<div class="pg" style="min-height:{mh}px"><h1>{C["title2"]}</h1><p class="lead">{C["intro2"]}</p>'+cards('R13')
assert s.count('<title>R12 · Component catalog</title>')==1
open(P+'RefComponents2.dc.html','w').write(s[:a].replace('<title>R12 · Component catalog</title>',f'<title>{T13}</title>')+pg2+'</div>'+s[b:])

# R14: Anatomy, Rules and Bookmark details of R10, on a board of their own
t=open(P+'RefApps.dc.html').read()
a=t.index('<div class="pg"'); b=t.index('</div>\n</x-dc>'); i=t.index('<h2>Anatomy</h2>'); h1=t.index('<h1>',a)
low=t[i:b]
for x,y in [('(table above)','(table on R10)'),('(Lifecycle action buttons, above)','(Lifecycle action buttons, R10)'),('(section “After an update”)','(“After an update”, R10)')]:
    assert low.count(x)==1,('R14',x); low=low.replace(x,y)
assert t.count('<title>R10 · Apps, app lifecycle and bookmarks</title>')==1
LEAD='<h1>Apps and bookmarks: anatomy and rules</h1><p class="lead">The second part of R10 · Apps, app lifecycle and bookmarks: the size and content of each part, the rules, and the bookmark details. The lifecycle, statuses, buttons and cards are on R10.</p>'
open(P+'RefApps2.dc.html','w').write(t[:a].replace('<title>R10 · Apps, app lifecycle and bookmarks</title>',f'<title>{T14}</title>')+t[a:h1]+LEAD+low+t[b:])
j=t.index('</p>',h1)
open(P+'RefApps.dc.html','w').write(t[:j]+' Anatomy, rules and bookmark details are on R14.'+t[j:i]+t[b:])

# R01 and R02 point to the moved sections on R14
OLD='R10 · Apps, app lifecycle and bookmarks'
for f,pairs in {'RefChanges':[('<td>S11 · DockPagesView, R10</td>','<td>S11 · DockPagesView, R14</td>'),('icons in the meta row</td><td>'+OLD,'icons in the meta row</td><td>'+T14),('<td>R10 (Checks list)</td>','<td>R14 (Checks list)</td>')],
                'RefNew':[(OLD+', S11 · ',T14+', S11 · '),('R10 (Checks list)','R14 (Checks list)'),('(proposal, see R10)','(proposal, see R14)')]}.items():
    r=open(P+f+'.dc.html').read()
    for x,y in pairs:
        assert x in r,(f,x); r=r.replace(x,y)
    open(P+f+'.dc.html','w').write(r)

# their places on the canvas: right of R10 in the specs row; the owner may move them later
cj=json.load(open(P+'canvas.json'))
for f,title,x,h in [('RefApps2.dc.html',T14,10640,4620),('RefComponents2.dc.html',T13,12160,6660)]:
    cj['boards'].setdefault(f,{'h':h,'title':title,'w':1440,'x':x,'y':0,'page':'components'})
    if f not in cj['order']: cj['order'].append(f)
json.dump(cj,open(P+'canvas.json','w'),indent=1)

# 2. R06-R11: the components each board specifies, right after the board's first lead paragraph
SEC=('<h2 id="components">Components on this board</h2><p class="lead" style="margin:0 0 10px">Their full contracts (props, states, events, keys, data) are on {cat} · Component catalog and in <code>.orbit/design/components.json</code>.</p>'
     '<table class="mt fx"><colgroup><col style="width:16%"><col style="width:50%"><col style="width:22%"><col style="width:12%"></colgroup><thead><tr><th>Component</th><th>What it is</th><th>Code (public/app/orbit/)</th><th>Status</th></tr></thead><tbody>')
for f,bid in [('RefFrame','R06'),('RefDock','R07'),('RefSheet','R08'),('RefOverlays','R09'),('RefApps','R10'),('RefBreadcrumb','R11')]:
    t=open(P+f+'.dc.html').read()
    if '<h2 id="components">' in t:  # boards no builder rewrites keep an older copy: replace it
        i=t.index('<h2 id="components">'); t=t[:i]+t[t.index('</table>',i)+8:]
    i=t.index('</p>',t.index('</h1>'))+4
    rows=''.join(f'<tr><td><b style="font-weight:500;color:#eceef1">{n}</b></td><td>{BY[n]["summary"]}</td><td>{BY[n]["code"]}</td><td>{chip(BY[n])}</td></tr>' for n in C['boards'][bid])
    open(P+f+'.dc.html','w').write(t[:i]+SEC.replace('{cat}',' and '.join(sorted({CAT[n] for n in C['boards'][bid]})))+rows+'</tbody></table>'+t[i:])

# 3. R03: the naming table comes from the catalog, and R12-R14 join the board list. Column widths and 6px rows keep the board under 8000px
t=open(P+'RefScope.dc.html').read()
i=t.index('>AppShell<'); a=t.rfind('<table',0,i); b=t.index('</table>',i)+8
NAMES=('<table class="mt fx" id="c-names"><colgroup><col style="width:14%"><col style="width:57%"><col style="width:16%"><col style="width:13%"></colgroup>'
       '<thead><tr><th>Component (code name)</th><th>What it is</th><th>Replaces in Grafana</th><th>Spec</th></tr></thead><tbody>'
       +''.join(f'<tr><td><b style="font-weight:500;color:#eceef1">{n}</b></td><td>{BY[n]["summary"]}</td><td>{BY[n]["replaces"]}</td><td>{BY[n]["spec"]}, {CAT[n]}</td></tr>' for n in C['order'])+'</tbody></table>')
t=t[:a]+NAMES+t[b:]
if '<tr><td>R12</td>' not in t:
    i=t.index('</tr>',t.index('<code>RefBreadcrumb.dc.html</code>'))+5
    t=t[:i]+''.join(f'<tr><td>{x[:3]}</td><td>{x}</td><td><code>{f}.dc.html</code></td></tr>' for x,f in [('R12 · Component catalog','RefComponents'),(T13,'RefComponents2'),(T14,'RefApps2')])+t[i:]
k=t.index('<table class="mt">',t.index('<h2>Board by board</h2>'))+len('<table class="mt')
t=t[:k]+' fx"><colgroup><col style="width:28%"><col style="width:11%"><col style="width:41%"><col style="width:20%"></colgroup>'+t[k+2:]
k=t.index('</style>'); t=t[:k]+'.pg .mt td{padding-top:6px;padding-bottom:6px}'+t[k:]
open(P+'RefScope.dc.html','w').write(t)
print('components ok')
