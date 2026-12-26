"""DES-63 (OD5 point 2): Grafana's assistant in Orbit's frame.

C28 CmpAssistant   the assistant page, the page tabs with their pane, and the chat panel
S23 Prototype      a switch turns the assistant on; it is off by default, and off is the board as before
S24, S25           the Prototype started on the assistant page, and on a dashboard with page tabs and the chat
R06                the row for Grafana's PageCanvasFrame

Runs after lc_new and before lc_fit: it changes the finished Prototype, which lc_proto rebuilds on every build.
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
FONT = "'Inter','Helvetica','Arial',sans-serif"


def ic(name, size='md', px=16, css=''):
    return (f'<span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0;{css}" aria-hidden="true">'
            f'<dc-import name="CmpIcon" icon="{name}" size="{size}" hint-size="{px}px,{px}px"></dc-import></span>')


def when(v, body, hint='false'): return f'<sc-if value="{{{{ {v} }}}}" hint-placeholder-val="{{{{ {hint} }}}}">{body}</sc-if>'


def each(v, name, body, n=2): return f'<sc-for list="{{{{ {v} }}}}" as="{name}" hint-placeholder-count="{n}">{body}</sc-for>'


def ibtn(label, icon, on): return f'<button type="button" class="ga-aib" aria-label="{label}" title="{label}" onClick="{{{{ {on} }}}}">{ic(icon)}</button>'


# ---- 1. C28 ---------------------------------------------------------------------------------------------
CANVAS = (
    '<div class="ga-acv"><div class="ga-asb"><div class="ga-atl" role="tablist" aria-label="Page tabs">'
    + each('tabs', 't', '<span class="{{ t.cls }}"><button type="button" role="tab" class="ga-atb" aria-selected="{{ t.sel }}" onClick="{{ t.pick }}">'
           + ic('{{ t.ic }}') + '{{ t.n }}' + when('t.hasCount', '<span class="ga-act">{{ t.count }}</span>')
           + '</button><button type="button" class="ga-acx" aria-label="{{ t.closeLabel }}" onClick="{{ t.close }}">' + ic('times', 'sm', 14) + '</button></span>', 3)
    + '</div><span class="ga-asa">' + when('canPage', ibtn('Open as a Grafana page', 'external-link-alt', 'asPage'))
    + ibtn('Close canvas', 'times', 'closeCanvas') + '</span></div>'
    + when('vReport', '<div class="ga-apn" role="tabpanel" aria-label="Memory report"><h3>Memory limits are above 100%</h3>'
           '<p>The limits of all pods add up to 112% of the memory the cluster can give. Usage is 61.7%, so nothing fails now. '
           'Three workloads set limits far above what they use.</p><table class="ga-atx"><thead><tr><th>Workload</th><th>Limit</th><th>Used</th></tr></thead><tbody>'
           '<tr><td>prometheus</td><td>8.0 GiB</td><td>3.1 GiB</td></tr><tr><td>loki</td><td>6.0 GiB</td><td>1.9 GiB</td></tr>'
           '<tr><td>tempo</td><td>4.0 GiB</td><td>1.2 GiB</td></tr></tbody></table><h4>Next step</h4>'
           '<p>Lower the three limits to about twice the use. The total goes down to 84%.</p></div>')
    + when('vQueries', '<div class="ga-apn" role="tabpanel" aria-label="Queries"><h3>Queries</h3>'
           + ''.join(f'<p style="margin:0 0 4px">{t}</p><pre>{q}</pre>' for t, q in [
               ('Memory limits, share of the cluster', 'sum(kube_pod_container_resource_limits{resource="memory"})\n  / sum(kube_node_status_allocatable{resource="memory"})'),
               ('Memory in use by namespace', 'sum by (namespace) (container_memory_working_set_bytes)'),
               ('The three highest limits', 'topk(3, sum by (pod) (\n  kube_pod_container_resource_limits{resource="memory"}))')]) + '</div>')
    + when('vClosed', '<div class="ga-apn ga-aem"><h3>All tabs are closed</h3><p>Press Alt+Shift+T to reopen the last one, or reopen them all.</p>'
           '<button type="button" class="ga-abt" onClick="{{ reopen }}">Reopen all tabs</button></div>')
    + '</div>')

THREAD = ('<div class="ga-amg" role="log" aria-label="Conversation">'
          + when('isNew', '<div class="ga-aem"><h3>What do you want to know?</h3><p>Ask about your dashboards, alerts and data.</p></div>')
          + each('msgs', 'm', when('m.me', '<div class="ga-ame">{{ m.t }}</div>') + when('m.it', '<div class="ga-ait"><span class="ga-aia">' + ic('ai-sparkle') + '</span><div>{{ m.t }}'
                 + when('m.card', '<button type="button" class="ga-acd" onClick="{{ showReport }}">' + ic('file-alt')
                        + '<span><b>Memory report</b><small>Open in a tab</small></span></button>') + '</div></div>'), 2)
          + '</div><div class="ga-acp"><input type="text" aria-label="Message to the assistant" placeholder="Ask a question" value="{{ draft }}" onChange="{{ onDraft }}" onKeyDown="{{ onKey }}">'
          '<button type="button" class="ga-asn" aria-label="Send" title="Send" onClick="{{ send }}">' + ic('arrow-up') + '</button></div>')


def rows(v): return each(v, 'c', '<button type="button" class="{{ c.cls }}" aria-current="{{ c.cur }}" onClick="{{ c.pick }}">{{ c.n }}<small>{{ c.at }}</small></button>', 2)


def section(k, label): return (f'<button type="button" class="ga-ash" aria-expanded="{{{{ {k}Str }}}}" onClick="{{{{ {k}Go }}}}"><span class="ga-achv" style="{{{{ {k}Turn }}}}">'
                               + ic('angle-right') + f'</span>{label}<span class="ga-act">1</span></button>' + when(f'{k}On', rows(f'{k}Rows')))


LIST = ('<aside class="ga-als" aria-label="Conversations"><div class="ga-alt"><label class="ga-asr">' + ic('search')
        + '<input type="text" aria-label="Search conversations" placeholder="Search" value="{{ q }}" onChange="{{ onQ }}"></label>'
        '<button type="button" class="ga-abt" onClick="{{ fresh }}">' + ic('plus') + 'New</button></div>'
        '<div class="ga-ash" style="cursor:default">Open</div>' + rows('openRows') + section('working', 'Working') + section('done', 'Done') + '</aside>')

PAGE = ('<div class="ga-apg">' + when('listOn', LIST, 'true')
        + '<section class="ga-ach" aria-label="Chat"><header><button type="button" class="ga-aib" aria-label="{{ listLabel }}" title="{{ listLabel }}" onClick="{{ toggleList }}">'
        + ic('list-ul') + '</button><b>{{ title }}</b>' + when('canShow', '<button type="button" class="ga-abt" onClick="{{ showReport }}">Show canvas</button>') + '</header>' + THREAD + '</section>'
        + when('canvasOn', CANVAS, 'true') + '</div>')

CHAT = ('<section class="ga-ach ga-acs" aria-label="Assistant chat"><header><span class="ga-aia">' + ic('ai-sparkle') + '</span><b>{{ title }}</b>'
        + ibtn('New conversation', 'plus', 'fresh') + ibtn('Close chat', 'times', 'closeChat') + '</header>' + THREAD + '</section>')

RESET = 'body{margin:0}html,body{background:#050609}*{box-sizing:border-box}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;text-align:left}'
CSS = (f'.ast{{font:400 14px/22px {FONT};color:#ccccdc}}.ast h3{{margin:0 0 8px;font:500 18px/24px {FONT};color:#fff}}.ast h4{{margin:16px 0 4px;font:500 14px/22px {FONT};color:#fff}}.ast p{{margin:0 0 12px;max-width:70ch}}'
       '.ast b{font-weight:500;color:#fff}.ast small{display:block;font-size:12px;line-height:18px;color:#9fa7b3}'
       '.ast button:focus-visible,.ast input:focus-visible{outline:2px solid #6e9fff;outline-offset:1px}'
       '.ga-apg{display:flex;gap:12px;height:626px}'
       '.ga-als,.ga-ach,.ga-acv{background:#181b1f;border:1px solid rgba(204,204,220,.12);border-radius:6px;min-width:0;overflow:hidden}'
       '.ga-als{flex:none;width:256px;padding:12px 8px;overflow-y:auto}.ga-alt{display:flex;gap:8px;padding:0 4px 8px}'
       '.ga-asr{display:flex;align-items:center;gap:6px;flex:1;min-width:0;height:32px;padding:0 8px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#111217;color:#9fa7b3}'
       '.ast input{flex:1;min-width:0;width:100%;border:0;background:none;color:#eceef1;font:inherit;outline:0}.ast input::placeholder{color:#8d939c}'
       '.ga-abt{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border-radius:6px;background:rgba(204,204,220,.1);color:#eceef1;font-weight:500;white-space:nowrap;transition:background-color .12s}.ga-abt:hover{background:rgba(204,204,220,.18)}'
       '.ga-aib{display:grid;place-items:center;flex:none;width:28px;height:28px;padding:0;border-radius:6px;color:#9fa7b3;transition:background-color .12s,color .12s}.ga-aib:hover{background:rgba(204,204,220,.1);color:#fff}'
       '.ga-ash{display:flex;align-items:center;gap:6px;width:100%;padding:12px 8px 4px;font-size:12px;font-weight:500;color:#9fa7b3}.ga-achv{display:inline-grid;transition:transform .12s}'
       '.ga-acr{display:block;width:100%;padding:7px 8px;border-radius:6px;color:#ccccdc;transition:background-color .12s}.ga-acr:hover{background:rgba(204,204,220,.07)}.ga-acr.on{background:rgba(255,152,48,.12);color:#fff}'
       '.ga-act{display:inline-block;min-width:18px;padding:0 5px;border-radius:9px;background:rgba(204,204,220,.14);color:#ccccdc;font-size:11px;line-height:18px;text-align:center}'
       '.ga-ach{flex:1;display:flex;flex-direction:column}.ga-ach header{display:flex;align-items:center;gap:8px;flex:none;height:48px;padding:0 10px 0 12px;border-bottom:1px solid rgba(204,204,220,.12)}.ga-ach header b{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
       '.ga-acs{height:774px}.ga-aia{color:#ff9830;line-height:0;flex:none;padding-top:3px}header .ga-aia{padding:0}'
       '.ga-amg{flex:1;min-height:0;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:16px;scrollbar-width:thin}'
       '.ga-ame{align-self:flex-end;max-width:85%;padding:8px 12px;border-radius:10px;background:rgba(204,204,220,.1);color:#fff}.ga-ait{display:flex;gap:10px;max-width:70ch}'
       '.ga-acd{display:flex;align-items:center;gap:10px;margin-top:12px;padding:8px 14px 8px 12px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#22252b;transition:border-color .12s}.ga-acd:hover{border-color:#ff9830}'
       '.ga-acp{display:flex;align-items:center;gap:8px;flex:none;margin:0 12px 12px;padding:6px 6px 6px 12px;border-radius:10px;border:1px solid rgba(204,204,220,.2);background:#111217}'
       '.ga-asn{display:grid;place-items:center;flex:none;width:32px;height:32px;padding:0;border-radius:6px;background:#ff9830;color:#14161b}.ga-asn:hover{background:#ffad5c}'
       '.ga-acv{display:flex;flex-direction:column}.ga-apg .ga-acv{flex:none;width:460px}'
       '.ga-asb{display:flex;align-items:stretch;height:41px;flex:none;border-bottom:1px solid rgba(204,204,220,.12)}.ga-atl{display:flex;flex:1;min-width:0;overflow-x:auto;scrollbar-width:none}.ga-asa{display:flex;align-items:center;gap:2px;padding:0 6px}'
       '.ga-atp{position:relative;display:flex;align-items:center;flex:none;padding-right:6px;color:#9fa7b3;border-right:1px solid rgba(204,204,220,.08);transition:background-color .12s}.ga-atp:hover{background:rgba(204,204,220,.06);color:#fff}'
       '.ga-atp.on{color:#fff;background:rgba(204,204,220,.06)}.ga-atp.on::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;background:#ff9830}'
       '.ga-atb{display:flex;align-items:center;gap:8px;height:100%;padding:0 6px 0 12px;white-space:nowrap}.ga-acx{display:grid;place-items:center;width:22px;height:22px;padding:0;border-radius:4px;color:#9fa7b3}.ga-acx:hover{background:rgba(204,204,220,.14);color:#fff}'
       '.ga-apn{flex:1;min-height:0;overflow-y:auto;padding:20px}.canvas .ga-apn{min-height:583px}.ga-aem{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;flex:1}'
       '.ga-atx{width:100%;max-width:640px;border-collapse:collapse}.ga-atx th,.ga-atx td{padding:7px 0;text-align:left;border-bottom:1px solid rgba(204,204,220,.12);font-weight:400}.ga-atx th{color:#9fa7b3;font-size:12px}'
       ".ga-apn pre{margin:0 0 16px;padding:10px 12px;border-radius:6px;background:#111217;border:1px solid rgba(204,204,220,.12);font:400 12px/18px 'Roboto Mono',monospace;color:#ccccdc;white-space:pre-wrap;overflow-wrap:anywhere}"
       )
# a mounted board's CSS does not reach its host, so the hosts carry these rules too: every rule stays inside .ast
CSS = re.sub(r'([^{}]+)\{', lambda m: ','.join(x if x.startswith('.ast') else '.ast ' + x for x in m.group(1).split(',')) + '{', CSS)
CSS += '@media (prefers-reduced-motion:reduce){.ast *{transition:none!important}}'

LOGIC = r"""class Component extends DCLogic {
// Assistant (C28), DES-63: how Grafana's assistant sits in Orbit's frame. The strip, its actions and the empty state follow Grafana's
// PageCanvasFrame and PageCanvasTabs; the conversations, chat and canvas contents belong to Grafana's plugin and are samples here.
// part "page" is the assistant page, "canvas" the page tabs (pageName = the live page's tab), "chat" the panel beside a page.
constructor(props) { super(props); this.state = { talk: null, canvas: undefined, list: true, q: '', draft: '', working: false, done: false }; }
renderVals() {
const p = this.props; const s = this.state; const part = p.part || 'page';
const TALKS = [
{ id: 'mem', sec: 'open', n: 'Memory limits above 100%', at: 'Today, 09:12', msgs: [{ me: true, t: 'Why is Memory Limits Commitment at 112%?' }, { it: true, card: true, t: 'The limits of all pods add up to more memory than the cluster has. Usage is 61.7%, so nothing fails now. prometheus, loki and tempo set limits far above what they use.' }] },
{ id: 'disk', sec: 'open', n: 'Quiet the disk space alert', at: 'Yesterday', msgs: [{ me: true, t: 'The disk space alert fires every night. Can it wait longer?' }, { it: true, t: 'It fires during the nightly backup and ends after 12 minutes. A pending period of 15 minutes would keep it quiet.' }] },
{ id: 'slo', sec: 'working', n: 'Draft an SLO for Grafana', at: 'Working', msgs: [{ me: true, t: 'Draft an SLO for Grafana’s response time.' }, { it: true, t: 'Reading the last 30 days of request times.' }] },
{ id: 'pg', sec: 'done', n: 'Dashboard for PostgreSQL', at: '28 October', msgs: [{ me: true, t: 'Make a dashboard for the PostgreSQL server.' }, { it: true, t: 'The dashboard is saved in the Platform folder.' }] }];
const talk = p.talk || s.talk || { id: 'mem', sent: {} };
const setTalk = (t) => { if (typeof p.onTalk === 'function') p.onTalk(t); else this.setState({ talk: t }); };
const cur = TALKS.find((t) => t.id === talk.id); const sent = talk.sent[talk.id] || [];
const TABS = { page: { n: p.pageName, ic: 'apps' }, report: { n: 'Memory report', ic: 'file-alt' }, queries: { n: 'Queries', ic: 'search', count: 3 } };
const ALL = p.pageName ? ['page', 'report', 'queries'] : ['report', 'queries'];
const hosted = typeof p.onCanvas === 'function';
const canvas = p.canvas || (!hosted && s.canvas !== undefined ? s.canvas : { open: ALL, active: 'report' });
const setCanvas = (c) => { if (hosted) p.onCanvas(c); else this.setState({ canvas: c }); };
const open = canvas ? canvas.open.filter((k) => ALL.indexOf(k) >= 0) : []; const active = open.length ? canvas.active : '';
const close = (k) => { const i = open.indexOf(k); const left = open.filter((x) => x !== k); setCanvas({ open: left, active: active === k ? left[Math.min(i, left.length - 1)] || '' : active }); };
const canvasOn = part === 'canvas' || (part === 'page' && talk.id === 'mem' && !!canvas);
const has = (n) => n.toLowerCase().indexOf(s.q.trim().toLowerCase()) >= 0;
const rows = (sec) => TALKS.filter((t) => t.sec === sec && has(t.n)).map((t) => ({ n: t.n, at: t.at, cls: t.id === talk.id ? 'ga-acr on' : 'ga-acr', cur: t.id === talk.id ? 'true' : 'false', pick: () => setTalk({ id: t.id, sent: talk.sent }) }));
const send = () => { const t = s.draft.trim(); if (!t) return;
setTalk({ id: talk.id, sent: Object.assign({}, talk.sent, { [talk.id]: sent.concat([{ me: true, t }, { it: true, t: 'Sample answer: in Grafana, the assistant plugin answers here.' }]) }) }); this.setState({ draft: '' }); };
const msgs = (cur ? cur.msgs : []).concat(sent).map((m) => ({ t: m.t, me: !!m.me, it: !!m.it, card: !!m.card }));
const v = { isPage: part === 'page', isCanvas: part === 'canvas', isChat: part === 'chat', title: cur ? cur.n : 'New conversation', isNew: !msgs.length, msgs,
tabs: open.map((k) => ({ n: TABS[k].n, ic: TABS[k].ic, hasCount: !!TABS[k].count, count: TABS[k].count || '', cls: k === active ? 'ga-atp on' : 'ga-atp', sel: k === active ? 'true' : 'false', closeLabel: 'Close ' + TABS[k].n,
pick: () => setCanvas({ open, active: k }), close: () => close(k) })),
canvasOn, canShow: talk.id === 'mem' && !canvas, vReport: active === 'report', vQueries: active === 'queries', vClosed: !open.length, canPage: active === 'page',
asPage: () => setCanvas(null), closeCanvas: () => setCanvas(null), reopen: () => setCanvas({ open: ALL, active: ALL[0] }),
showReport: () => { if (typeof p.onReport === 'function') p.onReport(); else setCanvas({ open: open.indexOf('report') >= 0 ? open : ALL, active: 'report' }); },
fresh: () => setTalk({ id: 'new', sent: Object.assign({}, talk.sent, { new: [] }) }), closeChat: () => { if (typeof p.onClose === 'function') p.onClose(); },
listOn: s.list, listLabel: s.list ? 'Hide conversations' : 'Show conversations', toggleList: () => this.setState({ list: !s.list }),
q: s.q, onQ: (e) => this.setState({ q: e && e.target ? e.target.value : '' }), draft: s.draft, onDraft: (e) => this.setState({ draft: e && e.target ? e.target.value : '' }),
onKey: (e) => { if (e && e.key === 'Enter') send(); }, send, openRows: rows('open') };
['working', 'done'].forEach((k) => { const on = s[k] || !!s.q.trim(); v[k + 'On'] = on; v[k + 'Str'] = on ? 'true' : 'false'; v[k + 'Turn'] = on ? 'transform:rotate(90deg)' : ''; v[k + 'Rows'] = rows(k); v[k + 'Go'] = () => this.setState({ [k]: !s[k] }); });
return v;
}
}"""

PROPS = {'part': {'editor': 'enum', 'options': ['page', 'canvas', 'chat'], 'default': 'page'}, 'pageName': {'editor': 'text', 'default': ''},
         **{k: {'editor': None} for k in ('canvas', 'talk', 'onCanvas', 'onTalk', 'onReport', 'onClose')}, '$preview': {'width': 1376, 'height': 630}}
open(P + 'CmpAssistant.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Assistant</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=Roboto+Mono:wght@400&display=swap" rel="stylesheet"><style>\n' + RESET + CSS + '\n</style>\n</helmet>\n<div class="ast">'
    + when('isPage', PAGE, 'true') + when('isCanvas', '<div class="canvas">' + CANVAS + '</div>') + when('isChat', CHAT)
    + "</div>\n</x-dc>\n<script type=\"text/x-dc\" data-dc-script data-props='" + json.dumps(PROPS, separators=(',', ':')) + "'>\n" + LOGIC + '\n</script>\n</body>\n</html>\n')

# ---- 2. S23: the assistant in the Prototype, off by default -----------------------------------------------
s = open(P + 'Prototype.dc.html').read()


def one(a, b):
    global s
    assert s.count(a) == 1, ('lc_assistant', a[:90], s.count(a)); s = s.replace(a, b)


SWITCH = ('<button type="button" class="asw" role="switch" aria-checked="{{ astStr }}" title="Prototype only: shows how the assistant looks when it is on" onClick="{{ astToggle }}">'
          '<span class="{{ astDot }}"></span>{{ astLabel }}</button>')
one('hint-size="760px,36px"></dc-import></div>', 'hint-size="760px,36px"></dc-import>' + SWITCH + '</div>'
    + when('astTabs', '<div style="grid-column:span 12;min-width:0"><dc-import name="CmpAssistant" part="canvas" page-name="{{ astPage }}" canvas="{{ astCanvas }}" on-canvas="{{ astSetCanvas }}" hint-size="100%,626px"></dc-import></div>')
    + when('astView', '<div style="grid-column:span 12;min-width:0"><dc-import name="CmpAssistant" part="page" talk="{{ astTalk }}" on-talk="{{ astSetTalk }}" hint-size="100%,626px"></dc-import></div>'))
one('</main>', '</main>' + when('astChat', '<div class="acw" style="{{ mnStyle }}"><dc-import name="CmpAssistant" part="chat" talk="{{ astTalk }}" on-talk="{{ astSetTalk }}" on-report="{{ astReport }}" on-close="{{ astChatGo }}" hint-size="400px,774px"></dc-import></div>'))
one('<dc-import name="CmpTopBar" on-home="{{ goHome }}"', '<dc-import name="CmpTopBar" assistant="{{ astTop }}" chat-open="{{ astChat }}" on-chat="{{ astChatGo }}" on-exit="{{ astExit }}" on-home="{{ goHome }}"')
one('<div class="s23dk"><dc-import name="CmpDock"', '<div class="s23dk" style="{{ astDock }}"><dc-import name="CmpDock" assistant="{{ astOn }}"')
one('<div class="r">', '<div class="r" style="{{ astRow }}">')
k = s.index('</style>', s.index('<helmet>'))
s = s[:k] + ('/*DES-63 assistant*/.bcr{display:flex;align-items:center;justify-content:space-between;gap:12px}main.mn{min-width:0}.acw{flex:none;width:400px}'
             f'.asw{{display:inline-flex;align-items:center;gap:8px;flex:none;height:28px;padding:0 10px;border-radius:6px;border:1px dashed rgba(204,204,220,.3);color:#9fa7b3;font:400 12px/18px {FONT};white-space:nowrap}}.asw:hover,.asw:focus-visible{{color:#fff;border-color:#ff9830;outline:0}}'
             '.asd{width:8px;height:8px;border-radius:100%;border:1px solid #9fa7b3}.asd.on{background:#ff9830;border-color:#ff9830}' + CSS) + s[k:]
one('renderVals() {\n', r"""// DES-63: the assistant is off by default. ast.on is the Prototype's own switch, not a part of the product.
ast() { return Object.assign({ on: false, chat: false, canvas: null, talk: { id: 'mem', sent: {} } }, this.state.ast); }
setAst(o) { this.setState({ ast: Object.assign(this.ast(), o) }); }
renderVals() {
const v = this.pageVals(); const a = this.ast(); const { view } = this.state; const inView = a.on && view === 'assistant'; const tabs = a.on && !inView && !!a.canvas;
const exit = () => { const b = this.astBack || { view: 'home', opened: null }; this.go(b.view); this.setState({ opened: b.opened, viewApp: b.viewApp || this.state.viewApp, lcMode: b.lcMode || this.state.lcMode }); this.setAst({ chat: !!b.chat }); };
const enter = () => { if (inView) return; const { opened, viewApp, lcMode } = this.state; this.astBack = { view, opened, viewApp, lcMode, chat: a.chat }; this.go('assistant'); this.setAst({ chat: false }); };
Object.assign(v, { astOn: a.on, astStr: a.on ? 'true' : 'false', astDot: a.on ? 'asd on' : 'asd', astLabel: a.on ? 'Prototype: assistant on' : 'Prototype: assistant off',
astToggle: () => { if (inView) this.go('home'); this.setAst({ on: !a.on, chat: false, canvas: null }); },
astView: inView, astTabs: tabs, astCanvas: a.canvas, astPage: v.bc4 || v.bc3 || v.bc2 || v.bc1, astSetCanvas: (c) => this.setAst({ canvas: c }), astTalk: a.talk, astSetTalk: (t) => this.setAst({ talk: t }),
astChat: a.on && a.chat && !inView, astTop: !a.on ? 'off' : inView ? 'exit' : 'chat', astChatGo: () => this.setAst({ chat: !this.ast().chat }), astExit: exit,
astReport: () => this.setAst({ canvas: { open: ['page', 'report', 'queries'], active: 'report' } }), astDock: a.on && a.chat && !inView ? 'right:414px' : '', astRow: a.on && a.chat && !inView ? 'flex-direction:row' : '' });
const nav = v.navigate; v.navigate = (k, b) => (k === 'assistant' ? enter() : nav(k, b));
if (inView) Object.assign(v, { dockSel: 'assistant', bcApp: 'Assistant', bcIcon: 'letter', bcAc: '#ff9830', bcBg: '#3a2a16', bc1: 'Workspace', bc2: '', bc3: '', bc4: '', bcMenu: false, bcTargets: '', bcSibs: '', bcOpen: false, crumbGo: () => {} });
// a pane covers the page, as in Grafana's PageCanvasFrame; the page's own tab shows it again
if (tabs && a.canvas.active !== 'page') ['vHome', 'vDash', 'vApps', 'vManage', 'vLife', 'vBm', 'vPage'].forEach((k) => { v[k] = false; });
return v;
}
pageVals() {
""")
open(P + 'Prototype.dc.html', 'w').write(s)

# ---- 3. S24 and S25: the same board with another start, without the Prototype's switch --------------------
base = s.replace(SWITCH, ''); START = "Object.assign(this.state, { view: 'home', "
assert base != s and base.count(START) == 1
SCREENS = [
    ('AssistantPage', 'S24 · Assistant page in the frame (off by default)', "view: 'assistant', ast: { on: true }"),
    ('AssistantTabs', 'S25 · Page tabs below the breadcrumb, chat beside the page (off by default)',
     "view: 'dashboard', ast: { on: true, chat: true, canvas: { open: ['page', 'report', 'queries'], active: 'page' } }")]
for f, title, start in SCREENS:
    t = base.replace(START, START.replace("view: 'home'", start)).replace('<title>Prototype</title>', f'<title>{f}</title>')
    open(P + f + '.dc.html', 'w').write(t)

# ---- 4. canvas entries ------------------------------------------------------------------------------------
cj = json.load(open(P + 'canvas.json')); B = cj['boards']
B.setdefault('CmpAssistant.dc.html', {'h': 630, 'is_interactive': True, 'page': 'components', 'title': 'C28 · Assistant: component', 'w': 1376, 'x': 9496, 'y': B['CmpIcon.dc.html']['y']})
for i, (f, title, _) in enumerate(SCREENS):
    B.setdefault(f + '.dc.html', {'h': 900, 'is_interactive': True, 'page': 'screens', 'title': title, 'w': 1440, 'x': 1520 * (i + 1), 'y': B['AppsPin.dc.html']['y']})
for f in ['CmpAssistant'] + [x[0] for x in SCREENS]:
    if f + '.dc.html' not in cj['order']: cj['order'].append(f + '.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)

# ---- 5. R06: the place of Grafana's page tabs ---------------------------------------------------------------
r = open(P + 'RefFrame.dc.html').read(); ROW = '<tr><td>Page tabs of the assistant</td>'
if ROW not in r:
    a = r.index('<tr><td>Invite, sign in, assistant</td>'); b = r.index('</tr>', a) + 5
    r = r[:b] + (ROW + '<td>Directly below the breadcrumb row, above the page (S25, C28)</td><td><code>PageCanvasFrame, PageCanvasTabs</code></td>'
                 '<td><span class="rtg tv">Verified in v13.4.0</span></td><td><span class="rtg tv">Decided</span> Off in the current version; the place is kept for it (OD5). '
                 'The chat panel opens on the right only, Grafana’s default</td></tr>') + r[b:]
    open(P + 'RefFrame.dc.html', 'w').write(r)
print('assistant ok')
