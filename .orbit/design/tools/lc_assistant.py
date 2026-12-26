"""DES-63 (OD5 point 2): Grafana's assistant in Orbit's frame.

C28 CmpAssistant   the assistant's pages (home, workspace, settings, connection), the page tabs with their pane, and the chat panel
S23 Prototype      a switch turns the assistant on; it is off by default, and off is the board as before
C06 CmpMenuSheet   the assistant as a section of the dock menu, without and with sub pages (prop assistant, default off)
S26 AssistantMenu  both states of the menu, with the dock
S24, S25           the Prototype started on the workspace, and on a dashboard with page tabs and the chat
S27, S28, S29      the Prototype started on the assistant's home page, its settings, and the workspace that is not configured
R06                the row for Grafana's PageCanvasFrame

Runs after lc_new and before lc_fit: it changes the finished Prototype, which lc_proto rebuilds on every build.
"""
import json, os, re

P = os.path.join(os.path.dirname(__file__), '..', 'project') + '/'
FONT = "'Inter','Helvetica','Arial',sans-serif"


def ic(name, size='md', px=16, css='', typ=''):
    t = f' type="{typ}"' if typ else ''
    return (f'<span class="oic" style="display:inline-grid;place-items:center;flex:none;line-height:0;{css}" aria-hidden="true">'
            f'<dc-import name="CmpIcon" icon="{name}" size="{size}"{t} hint-size="{px}px,{px}px"></dc-import></span>')


def when(v, body, hint='false'): return f'<sc-if value="{{{{ {v} }}}}" hint-placeholder-val="{{{{ {hint} }}}}">{body}</sc-if>'


def each(v, name, body, n=2): return f'<sc-for list="{{{{ {v} }}}}" as="{name}" hint-placeholder-count="{n}">{body}</sc-for>'


def ibtn(label, icon, on, more=''): return f'<button type="button" class="ga-aib" aria-label="{label}" title="{label}" {more}onClick="{{{{ {on} }}}}">{ic(icon)}</button>'


def mbtn(label, icon, key): return ibtn(label, icon, 'm_' + key, f'aria-haspopup="menu" aria-expanded="{{{{ x_{key} }}}}" ')


def pop(cond, body, pos, label, role='menu'):
    return when(cond, f'<div class="ga-bk" onClick="{{{{ shut }}}}"></div><div class="ga-mn" role="{role}" aria-label="{label}" style="{pos}">{body}</div>')


def menu(key, label, pos, cond=''):
    return pop(cond or 'o_' + key, each('items', 'i', when('i.lab', '<div class="ga-ml">{{ i.n }}</div>')
               + when('i.act', '<button type="button" class="{{ i.cls }}" role="{{ i.role }}" aria-checked="{{ i.ck }}" aria-disabled="{{ i.dis }}" onClick="{{ i.go }}">'
                      + when('i.hasIc', ic('{{ i.ic }}')) + '<span class="ga-mt">{{ i.n }}' + when('i.hasD', '<small>{{ i.d }}</small>') + '</span>'
                      + when('i.on', ic('check')) + '</button>'), 4), pos, label)


SPARK = '<span class="ga-aia">' + ic('ai-sparkle', typ='gradient') + '</span>'
NOTE = ('<div class="ga-nt" role="status"><span>{{ noteT }}</span>' + when('noteUndo', '<button type="button" class="ga-lk" onClick="{{ undo }}">Undo</button>')
        + ibtn('Close message', 'times', 'noNote') + '</div>')

# ---- 1. C28 ---------------------------------------------------------------------------------------------
CANVAS = (
    '<div class="ga-acv"><div class="ga-asb"><span class="ga-asa ga-ass">' + mbtn('Canvas summary', 'layer-group', 'sum') + '</span>'
    '<div class="ga-atl" role="tablist" aria-label="Page tabs">'
    + each('tabs', 't', '<span class="{{ t.cls }}"><button type="button" role="tab" class="ga-atb" aria-selected="{{ t.sel }}" onClick="{{ t.pick }}">'
           + ic('{{ t.ic }}') + '{{ t.n }}' + when('t.hasCount', '<span class="ga-act">{{ t.count }}</span>')
           + '</button><button type="button" class="ga-acx" aria-label="{{ t.closeLabel }}" onClick="{{ t.close }}">' + ic('times', 'sm', 14) + '</button></span>', 3)
    + '</div><span class="ga-asa">' + when('canDown', mbtn('Download', 'download-alt', 'down')) + when('canPage', ibtn('Open as a Grafana page', 'external-link-alt', 'asPage'))
    + when('isCanvas', ibtn('Close canvas', 'times', 'closeCanvas')) + when('isPage', ibtn('Close canvas', 'web-section', 'closeCanvas')) + '</span>'
    + menu('sum', 'Canvas summary', 'top:40px;left:6px') + menu('down', 'Download', 'top:40px;right:6px') + '</div>' + when('noteCv', NOTE)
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

# the message box: tags of the chosen context, the text, then the tools
BOX = ('<div class="ga-acp">' + when('hasTags', '<div class="ga-tgs">' + each('tags', 'g', '<span class="ga-tg">' + ic('{{ g.ic }}', 'sm', 14)
                                     + '<span>{{ g.n }}</span><button type="button" class="ga-acx" aria-label="{{ g.rm }}" onClick="{{ g.go }}">' + ic('times', 'sm', 14) + '</button></span>', 1) + '</div>')
       + '<textarea id="{{ boxId }}" rows="2" aria-label="Message to Assistant" placeholder="{{ ph }}" value="{{ draft }}" onChange="{{ onDraft }}" onKeyDown="{{ onKey }}"></textarea>'
       '<div class="ga-tb">' + mbtn('More actions for the message', 'plus', 'plus') + mbtn('Add context', 'at', 'at') + ibtn('Attach files', 'paperclip', 'attach')
       + '<button type="button" class="ga-ti" aria-haspopup="menu" aria-expanded="{{ x_mode }}" aria-label="{{ modeLabel }}" title="Mode" onClick="{{ m_mode }}">{{ mode }}' + ic('angle-down', 'sm', 14) + '</button>'
       + '<span class="ga-sp"></span><span class="ga-cx" tabindex="0" role="img" aria-label="{{ cxLabel }}" title="{{ cxLabel }}" style="{{ cxStyle }}"></span>'
       + when('hasTier', '<button type="button" class="ga-ti" aria-haspopup="menu" aria-expanded="{{ x_tier }}" aria-label="{{ tierLabel }}" title="Model size for the next reply. Optional: Grafana shows it only on some stacks" onClick="{{ m_tier }}">{{ tier }}' + ic('angle-down', 'sm', 14) + '</button>')
       + '<button type="button" class="{{ sendCls }}" aria-label="Send" title="Send" onClick="{{ send }}">' + ic('message') + '</button></div>'
       + menu('plus', 'More actions for the message', 'bottom:46px;left:8px') + menu('at', 'Add context', 'bottom:46px;left:8px') + menu('mode', 'Mode', 'bottom:46px;left:92px') + menu('tier', 'Model size', 'bottom:46px;right:8px') + '</div>')

THREAD = ('<div class="ga-amg" role="log" aria-label="Conversation">'
          + when('isNew', '<div class="ga-aem"><h3>What do you want to know?</h3><p>Ask about your dashboards, alerts and data.</p></div>')
          + each('msgs', 'm', when('m.me', '<div class="ga-ame">{{ m.t }}</div>') + when('m.div', '<div class="ga-dv">{{ m.t }}</div>') + when('m.it', '<div class="ga-ait">' + SPARK + '<div>{{ m.t }}'
                 + when('m.card', '<button type="button" class="ga-acd" onClick="{{ showReport }}">' + ic('file-alt')
                        + '<span><b>Memory report</b><small>Open report</small></span></button>') + '</div></div>'), 2)
          + '</div>' + when('noteCh', NOTE) + BOX)

ROW = ('<div class="{{ c.cls }}">' + when('c.edit', '<input id="ga-ren-row" type="text" class="ga-rn" aria-label="Name of the conversation" value="{{ renV }}" onChange="{{ onRen }}" onKeyDown="{{ renKey }}" onBlur="{{ renOk }}">')
       + when('c.show', '<button type="button" class="ga-rb" aria-current="{{ c.cur }}" title="{{ c.tip }}" onClick="{{ c.pick }}">' + ic('{{ c.ic }}', 'sm', 14)
              + '<span class="ga-rt">{{ c.n }}</span>' + when('c.pinned', ic('bookmark', 'xs', 12)) + when('c.unread', '<span class="ga-ud" role="img" aria-label="Unread"></span>')
              + when('c.hasSt', '<span class="{{ c.stCls }}" role="img" aria-label="{{ c.st }}">' + ic('{{ c.stIc }}', 'sm', 14) + '</span>') + '<small>{{ c.at }}</small></button>'
              '<span class="ga-ra"><button type="button" class="ga-aib ga-dn" aria-label="{{ c.doneLabel }}" title="{{ c.doneLabel }}" onClick="{{ c.done }}">' + ic('check') + '</button>'
              '<button type="button" class="ga-aib" aria-label="{{ c.moreLabel }}" title="More actions" aria-haspopup="menu" onClick="{{ c.more }}">' + ic('ellipsis-v') + '</button></span>')
       + menu('row', 'More actions', 'top:32px;right:4px', 'c.menuOn') + '</div>')


def rows(v): return each(v, 'c', ROW, 2)


def section(k, label): return when(f'{k}Has', f'<button type="button" class="ga-ash" aria-expanded="{{{{ {k}Str }}}}" onClick="{{{{ {k}Go }}}}"><span class="ga-achv" style="{{{{ {k}Turn }}}}">'
                                   + ic('angle-right') + f'</span>{label}<span class="ga-act">{{{{ {k}N }}}}</span></button>' + rows(f'{k}Rows'))


LIST = ('<aside class="ga-als" aria-label="Conversations"><div class="ga-lh"><b>Conversations</b>' + ibtn('Hide conversations', 'web-section-alt', 'toggleList') + '</div>'
        '<div class="ga-alt"><label class="ga-asr">' + ic('search')
        + '<input type="text" aria-label="Search conversations" placeholder="Search" value="{{ q }}" onChange="{{ onQ }}"></label>'
        '<button type="button" class="{{ fltCls }}" aria-label="{{ fltLabel }}" title="{{ fltLabel }}" aria-haspopup="menu" aria-expanded="{{ x_flt }}" onClick="{{ m_flt }}">' + ic('filter') + '</button>'
        '<button type="button" class="ga-aib ga-nw" aria-label="{{ newLabel }}" title="{{ newLabel }}" onClick="{{ fresh }}">' + ic('plus') + '</button>'
        + menu('flt', 'Filter conversations', 'top:36px;right:4px')
        + pop('o_all', '<b>{{ allQ }}</b><p>Pinned conversations stay.</p><span class="ga-bs"><button type="button" class="ga-abt" onClick="{{ shut }}">Cancel</button>'
              '<button type="button" class="ga-abt ga-pr" onClick="{{ allGo }}">Archive</button></span>', 'top:36px;right:4px;padding:12px;width:240px', 'Archive all', 'dialog') + '</div>'
        + when('hasF', '<div class="ga-ash" style="cursor:default">{{ fName }}</div>') + rows('openRows')
        + when('none', '<p class="ga-no">No conversations here.</p>') + section('working', 'Working') + section('done', 'Done') + '</aside>')

HEAD = (when('titleShow', '<b title="{{ title }}">{{ title }}</b>')
        + when('titleEdit', '<input id="ga-ren-head" type="text" class="ga-rn" aria-label="Name of the conversation" value="{{ renV }}" onChange="{{ onRen }}" onKeyDown="{{ renKey }}" onBlur="{{ renOk }}">'))
TOOLS = when('hasTalk', ibtn('Share', 'share-alt', 'm_share', 'aria-haspopup="dialog" aria-expanded="{{ x_share }}" ') + ibtn('Download conversation', 'download-alt', 'downTalk') + mbtn('Conversation menu', 'ellipsis-v', 'conv'))
POPS = (menu('conv', 'Conversation menu', 'top:44px;right:10px')
        + pop('o_share', '<b>Share conversation</b><p>People in your Grafana organization can open the link. {{ shareT }}</p><span class="ga-bs">'
              + when('shared', '<button type="button" class="ga-abt" onClick="{{ shareUp }}">Update link</button>') + '<button type="button" class="ga-abt ga-pr" onClick="{{ shareGo }}">' + ic('link') + '{{ shareB }}</button></span>',
              'top:44px;right:10px;padding:12px;width:280px', 'Share conversation', 'dialog'))

# the plugin is not connected to Grafana Cloud yet (workspace doc, "Before you begin")
SETUP = ('<div class="ga-aem ga-off">' + ic('plug', 'xxl', 36, 'color:#9fa7b3;margin-bottom:12px') + '<h3>Assistant not configured</h3><p>Connect the plugin to your Grafana Cloud account to use Assistant.</p>'
         '<button type="button" class="ga-abt ga-w" onClick="{{ toPlugin }}">Go to plugin settings</button></div>')


def head(title, sub, more): return f'<dc-import name="CmpPageHeader" title="{title}" sub="{sub}" {more} hint-size="100%,96px"></dc-import>'


HOME = ('<div class="ga-pg">' + head('Assistant', 'Ask about your dashboards, alerts and data', 'a1="Workspace" k1="secondary" on-action="{{ toWorkspace }}"')
        + '<div class="ga-hm"><h3>What do you want to know?</h3>' + BOX + when('hasQuick', '<h4>Quickstart prompts</h4><div class="ga-qs">'
        + each('quick', 'k', '<button type="button" class="ga-qk" onClick="{{ k.go }}"><b>{{ k.n }}</b><small>{{ k.d }}</small></button>', 4) + '</div>') + '</div></div>')


def field(label, body, help_=''): return f'<label class="ga-fd"><span>{label}' + (f'<small>{help_}</small>' if help_ else '') + f'</span>{body}</label>'


SETTINGS = ('<div class="ga-pg">' + head('Settings', 'Rules, quickstart prompts, skills and MCP servers of Assistant', 't1="Custom rules" t2="Quickstart prompts" t3="Skills" t4="Integrations" tab="{{ setTab }}" on-tab="{{ onTab }}" a1="Plugin settings" k1="secondary" on-action="{{ toPlugin }}"')
            + '<div class="ga-pn"><div class="ga-sh"><div><h3>{{ st.t }}</h3><p>{{ st.d }}</p></div>'
            + when('hasLoc', '<span class="ga-sg" role="group" aria-label="Show rules for">' + each('locs', 'l', '<button type="button" class="{{ l.cls }}" aria-pressed="{{ l.on }}" onClick="{{ l.go }}">{{ l.n }}</button>', 3) + '</span>')
            + '<button type="button" class="ga-abt ga-w" onClick="{{ addNew }}">{{ st.add }}</button></div>'
            + when('formOn', '<div class="ga-fm">' + field('Name', '<input id="ga-set-name" type="text" class="ga-in" value="{{ fN }}" onChange="{{ onFN }}">')
                   + field('{{ st.f }}', '<input type="text" class="ga-in" value="{{ fD }}" onChange="{{ onFD }}">')
                   + '<div class="ga-fd"><span>{{ st.l }}</span><span class="ga-sg" role="group" aria-label="{{ st.l }}">' + each('scopes', 'l', '<button type="button" class="{{ l.cls }}" aria-pressed="{{ l.on }}" onClick="{{ l.go }}">{{ l.n }}</button>', 2) + '</span></div>'
                   '<div class="ga-bs" style="justify-content:flex-start"><button type="button" class="{{ saveCls }}" onClick="{{ save }}">Save</button><button type="button" class="ga-abt" onClick="{{ cancel }}">Cancel</button></div></div>')
            + each('setRows', 'x', '<div class="ga-sr">' + when('x.sw', '<button type="button" class="{{ x.swCls }}" role="switch" aria-checked="{{ x.on }}" aria-label="{{ x.swLabel }}" onClick="{{ x.flip }}"></button>')
                   + '<span class="ga-mt"><b>{{ x.n }}</b><small>{{ x.d }}</small></span><span class="ga-lc">{{ x.loc }}</span><button type="button" class="ga-aib" aria-label="{{ x.rmLabel }}" title="{{ x.rmLabel }}" onClick="{{ x.rm }}">' + ic('trash-alt') + '</button></div>', 3)
            + when('noRows', '<p class="ga-no">Nothing here yet.</p>')
            + when('hasPre', '<h4>Pre-configured servers</h4>' + each('pre', 'x', '<div class="ga-sr"><span class="ga-mt"><b>{{ x.n }}</b></span><button type="button" class="ga-abt" aria-label="{{ x.label }}" onClick="{{ x.go }}">Add</button></div>', 2))
            + pop('o_del', '<b>{{ delQ }}</b><p>This cannot be undone.</p><span class="ga-bs"><button type="button" class="ga-abt" onClick="{{ shut }}">Cancel</button><button type="button" class="ga-abt ga-rd" onClick="{{ delGo }}">{{ delB }}</button></span>',
                  'top:72px;left:calc(50% - 160px);padding:16px;width:320px', 'Delete', 'dialog') + '</div></div>')

# the plugin's own page (/plugins/grafana-assistant-app), where a self-managed Grafana connects (self-managed doc)
CONNECT = ('<div class="ga-pg">' + head('Grafana Assistant', 'Connect this Grafana to Assistant in your Grafana Cloud account', '')
           + '<div class="ga-pn"><h3>Connection</h3>'
           + when('linked', '<p>This Grafana is connected to Grafana Cloud.</p><button type="button" class="ga-abt ga-rd" onClick="{{ unlink }}">Reset configuration</button>', 'true')
           + when('unlinked', '<h4>Quick connect</h4><p>Sign in to Grafana Cloud and approve the connection. This sends the address of this Grafana to Grafana Cloud. The request expires after five minutes.</p>'
                  '<button type="button" class="ga-abt ga-w" onClick="{{ link }}">Connect to Grafana Cloud</button>'
                  '<button type="button" class="ga-ash ga-mc" aria-expanded="{{ manStr }}" onClick="{{ manGo }}"><span class="ga-achv" style="{{ manTurn }}">' + ic('angle-right') + '</span>Manual configuration</button>'
                  + when('manOn', '<div class="ga-fm">' + ''.join(field(t, f'<input type="{k}" class="ga-in" autocomplete="off">') for t, k in [('Backend URL', 'text'), ('Instance ID', 'text'), ('API Token', 'password')])
                         + '<div class="ga-bs" style="justify-content:flex-start"><button type="button" class="ga-abt ga-w" onClick="{{ link }}">Save &amp; connect</button><button type="button" class="ga-abt">Paste from clipboard</button></div></div>'))
           + '</div></div>')

PAGE = ('<div class="ga-apg">' + when('listOn', LIST, 'true')
        + '<section class="ga-ach" aria-label="Chat"><header>' + when('listOff', ibtn('Show conversations', 'web-section-alt', 'toggleList')) + HEAD + TOOLS
        + when('canShow', ibtn('Show canvas', 'web-section', 'showReport')) + POPS + '</header>' + THREAD + '</section>'
        + when('canvasOn', CANVAS, 'true') + '</div>')

CHAT = ('<section class="ga-ach ga-acs" aria-label="Assistant chat"><header>' + SPARK + HEAD
        + when('linked', ibtn('New conversation', 'plus', 'fresh'), 'true') + TOOLS + ibtn('Close chat', 'times', 'closeChat') + POPS + '</header>' + when('linked', THREAD, 'true') + when('unlinked', SETUP) + '</section>')

RESET = 'body{margin:0}html,body{background:#050609}*{box-sizing:border-box}button{font:inherit;color:inherit;background:none;border:0;cursor:pointer;text-align:left}'
LINE = 'rgba(204,204,220,.12)'
CSS = (f'.ast{{font:400 14px/22px {FONT};color:#ccccdc}}.ast h3{{margin:0 0 8px;font:500 18px/24px {FONT};color:#fff}}.ast h4{{margin:16px 0 4px;font:500 14px/22px {FONT};color:#fff}}.ast p{{margin:0 0 12px;max-width:70ch}}'
       '.ast b{font-weight:500;color:#fff}.ast small{display:block;font-size:12px;line-height:18px;color:#9fa7b3}'
       '.ast button:focus-visible,.ast input:focus-visible,.ast .ga-cx:focus-visible{outline:2px solid #6e9fff;outline-offset:1px}'
       '.ga-apg{display:flex;gap:12px;height:626px}'
       f'.ga-als,.ga-ach,.ga-acv{{background:#181b1f;border:1px solid {LINE};border-radius:6px;min-width:0;overflow:hidden}}'
       '.ga-als{flex:none;width:272px;padding:0 8px 12px;overflow-y:auto;scrollbar-width:thin}.ga-lh{display:flex;align-items:center;height:48px;padding:0 0 0 8px}.ga-lh b{flex:1}'
       '.ga-alt{position:relative;display:flex;align-items:center;gap:4px;padding:0 0 8px 4px}'
       '.ga-asr{display:flex;align-items:center;gap:6px;flex:1;min-width:0;height:32px;padding:0 8px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#111217;color:#9fa7b3}'
       '.ast input,.ast textarea{flex:1;min-width:0;width:100%;border:0;background:none;color:#eceef1;font:inherit;outline:0}.ast input::placeholder,.ast textarea::placeholder{color:#8d939c}'
       '.ga-abt{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 12px;border-radius:6px;background:rgba(204,204,220,.1);color:#eceef1;font-weight:500;white-space:nowrap;transition:background-color .12s}.ga-abt:hover{background:rgba(204,204,220,.18)}'
       '.ga-abt.ga-pr{background:#ff9830;color:#14161b}.ga-abt.ga-pr:hover{background:#ffad5c}'
       '.ga-aib{position:relative;display:grid;place-items:center;flex:none;width:28px;height:28px;padding:0;border-radius:6px;color:#9fa7b3;transition:background-color .12s,color .12s}.ga-aib:hover,.ga-aib[aria-expanded="true"]{background:rgba(204,204,220,.1);color:#fff}'
       '.ga-nw{background:rgba(204,204,220,.1);color:#eceef1}.ga-aib.set::after{content:"";position:absolute;top:4px;right:4px;width:7px;height:7px;border-radius:100%;background:#ff9830}'
       '.ga-ash{display:flex;align-items:center;gap:6px;width:100%;padding:12px 8px 4px;font-size:12px;font-weight:500;color:#9fa7b3}.ga-achv{display:inline-grid;transition:transform .12s}'
       '.ga-acr{position:relative;display:flex;align-items:center;border-radius:6px;color:#9fa7b3;transition:background-color .12s,color .12s}.ga-acr.need{color:#eceef1}.ga-acr:hover,.ga-acr:focus-within{background:#23262b;color:#eceef1}.ga-acr.on{background:#33281c;color:#fff}'
       '.ga-rb{display:flex;align-items:center;gap:8px;flex:1;min-width:0;height:36px;padding:0 8px}.ga-rt{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
       '.ga-ud{flex:none;width:7px;height:7px;border-radius:100%;background:#6e9fff}.ga-st{display:inline-grid;flex:none;color:#ff9830}.ga-st.bad{color:#ff7383}.ga-st.run{color:#9fa7b3;animation:ga-spin 1.6s linear infinite}'
       '.ga-ra{position:absolute;right:2px;display:flex;opacity:0}.ga-acr:hover .ga-ra,.ga-acr:focus-within .ga-ra{opacity:1;background:#23262b}.ga-acr.on .ga-ra{position:static;opacity:1;background:none}.ga-acr.on .ga-dn{display:none}.ga-acr.on .ga-rb{padding-right:2px}'
       '.ast .ga-rn{height:28px;margin:4px;padding:0 6px;border-radius:4px;border:1px solid #6e9fff;background:#111217}.ga-no{padding:12px 8px;color:#9fa7b3}'
       '.ga-act{display:inline-block;min-width:18px;padding:0 5px;border-radius:9px;background:rgba(204,204,220,.14);color:#ccccdc;font-size:11px;line-height:18px;text-align:center}'
       f'.ga-ach{{position:relative;flex:1;display:flex;flex-direction:column}}.ga-ach header{{display:flex;align-items:center;gap:4px;flex:none;height:48px;padding:0 10px 0 14px;border-bottom:1px solid {LINE}}}.ga-ach header>b{{flex:1;min-width:0;padding-left:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}'
       '.ga-acs{height:774px}.ga-aia{line-height:0;flex:none;padding-top:3px}header .ga-aia{padding:0}'
       '.ga-amg{flex:1;min-height:0;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:16px;scrollbar-width:thin}'
       '.ga-ame{align-self:flex-end;max-width:85%;padding:8px 12px;border-radius:10px;background:rgba(204,204,220,.1);color:#fff}.ga-ait{display:flex;gap:10px;max-width:70ch}'
       '.ga-dv{text-align:center;font-size:12px;color:#9fa7b3}'
       '.ga-acd{display:flex;align-items:center;gap:10px;margin-top:12px;padding:8px 14px 8px 12px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#22252b;transition:border-color .12s}.ga-acd:hover{border-color:#ff9830}'
       '.ga-acp{position:relative;flex:none;margin:0 12px 12px;padding:10px 8px 8px;border-radius:10px;border:1px solid rgba(204,204,220,.2);background:#111217}.ga-acp:focus-within{border-color:#6e9fff}'
       '.ast textarea{display:block;padding:0 6px;resize:none}.ga-tb{display:flex;align-items:center;gap:2px;margin-top:6px}.ga-sp{flex:1}'
       '.ga-tgs{display:flex;flex-wrap:wrap;gap:6px;padding:0 4px 8px}.ga-tg{display:inline-flex;align-items:center;gap:6px;max-width:100%;height:24px;padding:0 2px 0 8px;border-radius:6px;background:rgba(204,204,220,.1);font-size:12px;color:#ccccdc}.ga-tg>span:nth-child(2){min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}'
       '.ga-cx{position:relative;flex:none;width:16px;height:16px;margin:0 6px;border-radius:100%}.ga-cx::after{content:"";position:absolute;inset:3px;border-radius:100%;background:#111217}'
       '.ga-ti{display:inline-flex;align-items:center;gap:4px;height:28px;padding:0 4px 0 8px;border-radius:6px;font-size:12px;color:#ccccdc}.ga-ti:hover,.ga-ti[aria-expanded="true"]{background:rgba(204,204,220,.1);color:#fff}'
       '.ga-asn{display:grid;place-items:center;flex:none;width:32px;height:32px;padding:0;border-radius:6px;background:#ff9830;color:#14161b}.ga-asn:hover{background:#ffad5c}.ga-asn.off{background:rgba(204,204,220,.1);color:#8d939c;cursor:default}'
       '.ga-bk{position:fixed;inset:0;z-index:30}.ga-mn{position:absolute;z-index:31;width:224px;padding:4px;border-radius:8px;border:1px solid rgba(204,204,220,.2);background:#22252b;box-shadow:0 8px 24px rgba(1,4,9,.75);color:#ccccdc}'
       '.ga-mi{display:flex;align-items:center;gap:10px;width:100%;min-height:32px;padding:5px 8px;border-radius:5px}.ga-mi:hover,.ga-mi:focus-visible{background:rgba(204,204,220,.1);color:#fff}.ga-mi.dim{color:#8d939c;cursor:default}.ga-mt{flex:1;min-width:0}'
       '.ga-mi.sep{margin-top:8px;box-shadow:0 -5px 0 -4px rgba(204,204,220,.2)}'
       '.ga-ml{padding:6px 8px 2px;font-size:12px;color:#9fa7b3}.ga-bs{display:flex;justify-content:flex-end;gap:8px}.ga-mn p{margin:4px 0 12px}'
       '.ga-nt{display:flex;align-items:center;gap:8px;flex:none;margin:0 12px 8px;padding:4px 4px 4px 12px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#22252b;color:#eceef1}.ga-nt span:first-child{flex:1}.ga-acv .ga-nt{position:absolute;top:48px;right:0;z-index:29}.ga-lk{color:#6e9fff;font-weight:500}'
       '.ga-acv{position:relative;display:flex;flex-direction:column}.ga-apg .ga-acv{flex:none;width:460px}.canvas{position:relative;z-index:6}.canvas .ga-acv{overflow:visible}'
       f'.ga-asb{{position:relative;display:flex;align-items:stretch;height:41px;flex:none;border-bottom:1px solid {LINE}}}.ga-apg .ga-asb{{height:48px}}.ga-atl{{display:flex;flex:1;min-width:0;overflow-x:auto;scrollbar-width:none}}.ga-asa{{display:flex;align-items:center;gap:2px;padding:0 6px}}.ga-ass{{border-right:1px solid rgba(204,204,220,.08)}}'
       '.ga-atp{position:relative;display:flex;align-items:center;flex:none;padding-right:6px;color:#9fa7b3;border-right:1px solid rgba(204,204,220,.08);transition:background-color .12s}.ga-atp:hover{background:rgba(204,204,220,.06);color:#fff}'
       '.ga-atp.on{color:#fff;background:rgba(204,204,220,.06)}.ga-atp.on::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;background:#ff9830}'
       '.ga-off{height:100%;padding:24px}.ga-abt.ga-w{border:1px solid #f2f2f2;background:#f2f2f2;color:#111}.ga-abt.ga-w:hover{background:#fff}.ga-abt.ga-w.dim{opacity:.45;cursor:default}.ga-abt.ga-rd{border:1px solid rgba(255,82,134,.55);background:transparent;color:#ff5286}'
       '.ga-pg{height:626px;overflow-y:auto;scrollbar-width:thin}.ga-hm{width:100%;max-width:760px;margin:40px auto 0}.ga-hm .ga-acp{margin:0 0 24px}.ga-hm h3{text-align:center;margin-bottom:16px}'
       '.ga-qs{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px}.ga-qk{padding:10px 14px;border-radius:6px;border:1px solid rgba(204,204,220,.12);background:#181b1f;transition:background-color .12s}.ga-qk:hover{background:#23262b}'
       '.ga-pn{position:relative;margin-top:16px;padding:20px;border-radius:6px;border:1px solid rgba(204,204,220,.12);background:#181b1f}.ga-sh{display:flex;align-items:flex-start;gap:12px;margin-bottom:8px}.ga-sh>div{flex:1;min-width:0}.ga-sh h3{margin-bottom:4px}'
       '.ga-sr{display:flex;align-items:center;gap:14px;padding:10px 0;border-top:1px solid rgba(204,204,220,.12)}.ga-lc{padding:0 8px;border-radius:4px;background:rgba(204,204,220,.1);font-size:12px;line-height:20px;white-space:nowrap}'
       '.ga-sw{position:relative;flex:none;width:32px;height:16px;padding:0;border-radius:8px;background:rgba(204,204,220,.25);transition:background-color .12s}.ga-sw::after{content:"";position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:100%;background:#eceef1;transition:transform .12s}.ga-sw.on{background:#3d71d9}.ga-sw.on::after{transform:translateX(16px)}'
       '.ga-sg{display:inline-flex;padding:2px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#111217}.ga-sb{height:26px;padding:0 10px;border-radius:4px;font-size:12px;color:#9fa7b3;white-space:nowrap}.ga-sb:hover{color:#fff}.ga-sb.on{background:rgba(204,204,220,.14);color:#fff}'
       '.ga-fm{display:grid;gap:12px;margin:8px 0 16px;padding:16px;border-radius:6px;background:rgba(204,204,220,.04)}.ga-fd{display:grid;grid-template-columns:200px minmax(0,440px);align-items:center;color:#eceef1}.ga-fd .ga-sg{justify-self:start}'
       '.ast .ga-in{height:32px;padding:0 10px;border-radius:6px;border:1px solid rgba(204,204,220,.2);background:#111217}.ga-mc{margin-top:16px;padding:8px 0;font-size:14px;color:#eceef1}'
       '.ga-atb{display:flex;align-items:center;gap:8px;height:100%;padding:0 6px 0 12px;white-space:nowrap}.ga-acx{display:grid;place-items:center;flex:none;width:22px;height:22px;padding:0;border-radius:4px;color:#9fa7b3}.ga-acx:hover{background:rgba(204,204,220,.14);color:#fff}'
       '.ga-apn{flex:1;min-height:0;overflow-y:auto;padding:20px}.canvas .ga-apn{min-height:583px}.ga-aem{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;flex:1}'
       f'.ga-atx{{width:100%;max-width:640px;border-collapse:collapse}}.ga-atx th,.ga-atx td{{padding:7px 0;text-align:left;border-bottom:1px solid {LINE};font-weight:400}}.ga-atx th{{color:#9fa7b3;font-size:12px}}'
       f".ga-apn pre{{margin:0 0 16px;padding:10px 12px;border-radius:6px;background:#111217;border:1px solid {LINE};font:400 12px/18px 'Roboto Mono',monospace;color:#ccccdc;white-space:pre-wrap;overflow-wrap:anywhere}}"
       )
# a mounted board's CSS does not reach its host, so the hosts carry these rules too: every rule stays inside .ast
CSS = re.sub(r'([^{}]+)\{', lambda m: ','.join(x if x.startswith('.ast') else '.ast ' + x for x in m.group(1).split(',')) + '{', CSS)
CSS += '@keyframes ga-spin{to{transform:rotate(360deg)}}@media (prefers-reduced-motion:reduce){.ast *{transition:none!important;animation:none!important}}'

LOGIC = r"""class Component extends DCLogic {
// Assistant (C28), DES-63: Grafana's assistant in Orbit's frame. The strip, its actions and the empty state follow Grafana's PageCanvasTabs;
// the list, chat, message box, summary and downloads follow Grafana's public docs of the workspace. The contents are samples.
// part "page" is the workspace, "canvas" the page tabs (pageName = the live page's tab), "chat" the panel beside a page, "home" and "settings" the
// assistant's other pages, "connect" the plugin's own page. linked=false is the "not configured" state. Only what self-managed Grafana has is drawn.
// Not confirmed by a source: the layout of home and settings (they follow Orbit's page templates), and "not configured" outside the workspace.
constructor(props) { super(props); this.state = { talk: null, canvas: undefined, list: true, q: '', draft: '', working: false, done: false, menu: '', flt: '', workSec: true, ren: null, note: null,
setTab: 1, loc: '', form: null, del: -1, man: false, link: undefined,
tags: props && props.part === 'home' ? [] : [{ ic: 'apps', n: 'Kubernetes / Compute Resources / Cluster' }] }; }
focusEl(id) { if (typeof document !== 'undefined') setTimeout(() => { const el = document.getElementById(id); if (el) el.focus(); }, 0); }
renderVals() {
const p = this.props; const s = this.state; const part = p.part || 'page';
const TALKS = [
{ id: 'mem', sec: 'open', n: 'Memory limits above 100%', at: '3m', msgs: [{ me: true, t: 'Why is Memory Limits Commitment at 112%?' }, { it: true, card: true, t: 'The limits of all pods add up to more memory than the cluster has. Usage is 61.7%, so nothing fails now. prometheus, loki and tempo set limits far above what they use.' }] },
{ id: 'disk', sec: 'open', st: 'ask', n: 'Quiet the disk space alert', at: '1h', msgs: [{ me: true, t: 'The disk space alert fires every night. Can it wait longer?' }, { it: true, t: 'It fires during the nightly backup and ends after 12 minutes. Shall I set a pending period of 15 minutes?' }] },
{ id: 'title', sec: 'open', st: 'approve', unread: true, n: 'Clearer dashboard titles', at: '2h', msgs: [{ me: true, t: 'Make the titles in the Platform folder clearer.' }, { it: true, t: 'I need your approval to save the three new titles.' }] },
{ id: 'promql', sec: 'open', unread: true, n: 'Explain a PromQL query', at: '1d', msgs: [{ me: true, t: 'What does this rate() do?' }, { it: true, t: 'It gives the average increase per second over the last five minutes.' }] },
{ id: 'slo', sec: 'working', st: 'run', n: 'Draft an SLO for Grafana', at: '2m', msgs: [{ me: true, t: 'Draft an SLO for Grafana’s response time.' }, { it: true, t: 'Reading the last 30 days of request times.' }] },
{ id: 'pg', sec: 'done', n: 'Dashboard for PostgreSQL', at: '3d', msgs: [{ me: true, t: 'Make a dashboard for the PostgreSQL server.' }, { it: true, t: 'The dashboard is saved in the Platform folder.' }] },
{ id: 'loki', sec: 'done', arch: true, n: 'Old Loki labels', at: '9d', msgs: [{ me: true, t: 'Which labels are not used?' }, { it: true, t: 'Two labels had no queries in 30 days.' }] }];
const STATE = { ask: ['question-circle', 'Assistant asked you a question', ''], approve: ['shield', 'Waiting for your approval', ''], run: ['spinner', 'Working', ' run'] };
// the home page always starts a new conversation; the open one stays as it is until something is sent
const base = p.talk || s.talk || { id: 'mem', sent: {} }; const talk = part === 'home' ? Object.assign({}, base, { id: 'new', sent: Object.assign({}, base.sent, { new: [] }) }) : base; const meta = talk.meta || {};
const call = (f, x) => { if (typeof f === 'function') { f(x); return true; } return false; };
const put = (t) => { if (!call(p.onTalk, t)) this.setState({ talk: t }); }; const setTalk = (o) => put(Object.assign({}, talk, o));
const metaOf = (id, o) => Object.assign({}, meta, { [id]: Object.assign({}, meta[id], o) }); const setMeta = (id, o) => put(Object.assign({}, base, { meta: metaOf(id, o) }));
const say = (t, undo) => this.setState({ note: { t, undo: undo ? talk : null } });
const LIST = TALKS.map((t) => Object.assign({}, t, meta[t.id]));
const cur = LIST.find((t) => t.id === talk.id); const sent = talk.sent[talk.id] || []; const own = meta[talk.id] || {};

// menus: one is open at a time, and `items` holds its rows
const item = (n, ic, go, o) => Object.assign({ act: true, lab: false, n, ic: ic || '', hasIc: !!ic, d: '', hasD: false, on: false, role: 'menuitem', ck: undefined, dis: undefined, cls: 'ga-mi',
go: () => { this.setState({ menu: '' }); if (go) go(); } }, o);
const pick1 = (on, o) => Object.assign({ on, role: 'menuitemradio', ck: on ? 'true' : 'false' }, o);
const label = (n) => ({ lab: true, act: false, n });
const done = (t) => { const back = t.sec === 'done'; setMeta(t.id, { sec: back ? 'open' : 'done' }); if (!back) say('Marked as done', true); };
const more = (t, where) => [item(t.pin ? 'Unpin' : 'Pin', 'bookmark', () => setMeta(t.id, { pin: !t.pin })),
item(t.sec === 'done' ? 'Reopen' : 'Mark as done', t.sec === 'done' ? 'sync' : 'check', () => done(t)),
item('Rename', 'pen', () => { this.renOff = false; this.setState({ ren: { where, id: t.id, v: t.n } }); this.focusEl('ga-ren-' + where); }),
item(t.arch ? 'Unarchive' : 'Archive', 'archive', () => { setMeta(t.id, { arch: !t.arch }); if (!t.arch) say('Conversation archived', true); }, { cls: 'ga-mi sep' })];

// tabs
const TABS = { page: { n: p.pageName, ic: 'apps' }, report: { n: 'Memory report', ic: 'file-alt' }, queries: { n: 'Queries', ic: 'search', count: 3 } };
const ALL = p.pageName ? ['page', 'report', 'queries'] : ['report', 'queries'];
const hosted = typeof p.onCanvas === 'function';
const canvas = p.canvas || (!hosted && s.canvas !== undefined ? s.canvas : { open: ALL, active: 'report' });
const setCanvas = (c) => { if (hosted) p.onCanvas(c); else this.setState({ canvas: c }); };
const open = canvas ? canvas.open.filter((k) => ALL.indexOf(k) >= 0) : []; const active = open.length ? canvas.active : '';
const close = (k) => { const i = open.indexOf(k); const left = open.filter((x) => x !== k); setCanvas({ open: left, active: active === k ? left[Math.min(i, left.length - 1)] || '' : active }); };
const closed = ALL.filter((k) => open.indexOf(k) < 0);
const toTab = (k) => setCanvas({ open: ALL.filter((x) => x === k || open.indexOf(x) >= 0), active: k });
const canvasOn = part === 'canvas' || (part === 'page' && talk.id === 'mem' && !!canvas);

// conversations
const FILTERS = { arch: 'Archived' };
const q = s.q.trim().toLowerCase();
const seen = LIST.filter((t) => t.n.toLowerCase().indexOf(q) >= 0 && (s.flt === 'arch' ? t.arch : !t.arch || !!q));
const secOf = (t) => (s.flt === 'arch' || (t.sec === 'working' && !s.workSec) ? 'open' : t.sec);
const rows = (list) => list.slice().sort((a, b) => (b.pin ? 1 : 0) - (a.pin ? 1 : 0)).map((t) => { const on = t.id === talk.id; const st = STATE[t.st]; const unread = !!t.unread && !on; const edit = !!s.ren && s.ren.where === 'row' && s.ren.id === t.id;
return { n: t.n, at: t.at, ic: 'comment-alt', cls: on ? 'ga-acr on' : (st && t.st !== 'run') || unread ? 'ga-acr need' : 'ga-acr', cur: on ? 'true' : 'false', unread, pinned: !!t.pin, edit, show: !edit,
hasSt: !!st, st: st ? st[1] : '', stIc: st ? st[0] : 'check', stCls: 'ga-st' + (st ? st[2] : ''), tip: t.n + (st ? '. ' + st[1] : '') + '. Last activity ' + t.at + ' ago',
pick: () => setTalk({ id: t.id, meta: Object.assign({}, meta, { [t.id]: Object.assign({}, meta[t.id], { unread: false }) }) }),
doneLabel: (t.sec === 'done' ? 'Reopen: ' : 'Mark as done: ') + t.n, done: () => done(t), moreLabel: 'More actions for ' + t.n, more: () => this.setState({ menu: 'row:' + t.id }), menuOn: s.menu === 'row:' + t.id }; });
const mayArch = seen.filter((t) => !t.pin && !t.arch);

// message box
const mode = own.mode || 'Assistant'; const toSide = (o) => call(p.onSide, Object.assign({}, talk, o));
const ask = (t) => { const o = { sent: Object.assign({}, talk.sent, { [talk.id]: sent.concat([{ me: true, t }, { it: true, t: 'Sample answer: in Grafana, Assistant answers here.' }]) }) }; this.setState({ draft: '' });
if (part !== 'home') setTalk(o); else if (mode !== 'Dashboarding' || !toSide(o)) call(p.onAsk, Object.assign({}, talk, o)); };
const send = () => { const t = s.draft.trim(); if (t) ask(t); };
// self-managed Grafana: Dashboarding moves a conversation of the workspace to the chat beside the page, where the dashboard is built
const setMode = (m) => { if (part !== 'page' || m !== 'Dashboarding') { setMeta(talk.id, { mode: m }); return; }
if (!toSide({ meta: metaOf(talk.id, { mode: m }) })) { setMeta(talk.id, { mode: m }); say('The conversation moves to the Assistant sidebar'); } };
const msgs = (cur ? cur.msgs : []).concat(sent).map((m) => ({ t: m.t, me: !!m.me, it: !!m.it, div: !!m.div, card: !!m.card }));
const addTag = (ic, n) => this.setState({ draft: s.draft.replace(/@$/, ''), tags: s.tags.filter((x) => x.n !== n).concat([{ ic, n }]) });
const attach = () => { const n = s.tags.filter((x) => x.ic === 'paperclip').length; if (n >= 5) say('A message can have up to five files'); else addTag('paperclip', n ? 'memory-' + (n + 1) + '.csv' : 'memory.csv'); };
const last = msgs.map((m) => m.div).lastIndexOf(true); const compact = msgs.length - last - 1 >= 4; const used = Math.min(96, (last < 0 ? 8 : 4) + 2 * (msgs.length - last - 1));
const tier = own.tier || 'Auto'; const setTier = (t) => setMeta(talk.id, { tier: t });
const CONTEXT = [['Data sources', 'database', 'prometheus'], ['Labels', 'list-ul', 'namespace="monitoring"'], ['Metrics', 'chart-line', 'container_memory_working_set_bytes'], ['Dashboards', 'apps', 'Platform / PostgreSQL server'],
['Entities', 'cube', 'prometheus-0'], ['Skills', 'bolt', 'Write an SLO'], ['Notebooks', 'file-alt', 'Night shift notes']];

// settings: one list per tab, kept with the conversation state so that the home page shows the same quickstarts
const CFG = { rules: [{ n: 'PromQL style', d: 'Use a recording rule when there is one. Name the unit in every answer.', loc: 'Everybody', on: true }, { n: 'Short answers', d: 'Answer in three sentences or fewer.', loc: 'Personal', on: true }, { n: 'Platform names', d: 'Start every dashboard title with the name of the service.', loc: 'Folder: Platform', on: false }],
quick: [{ n: 'Explain this dashboard', d: 'What does this dashboard show, and what looks unusual?', loc: 'Everybody', on: true }, { n: 'Alerts of today', d: 'Which alerts fired today, and which still fire?', loc: 'Everybody', on: true }, { n: 'Write a query', d: 'Write a PromQL query for memory in use by namespace.', loc: 'Everybody', on: true }, { n: 'Dashboard for PostgreSQL', d: 'Make a dashboard for the PostgreSQL server.', loc: 'Just me', on: true }],
skills: [{ n: 'Alert runbook', d: '/runbook · Write a runbook for an alert rule in our format.', loc: 'Everybody', on: true }, { n: 'Weekly report', d: '/weekly · Sum up the week for the Platform folder.', loc: 'Just me', on: true }],
mcp: [{ n: 'GitHub', d: 'https://mcp.example.com/github', loc: 'Everybody' }] };
const SET = { rules: { t: 'Custom rules', d: 'Instructions Assistant follows in every conversation.', add: 'Create rule', f: 'Rule', l: 'Location', s: ['Personal', 'Everybody', 'Folder'] }, quick: { t: 'Quickstart prompts', d: 'Prompts that people can start with one click.', add: 'Create quickstart prompt', f: 'Prompt', l: 'Scope', s: ['Just me', 'Everybody'] },
skills: { t: 'Skills', d: 'Repeatable instructions, started with a / command.', add: 'New skill', f: 'Content', l: 'Visibility', s: ['Just me', 'Everybody'] }, mcp: { t: 'MCP servers', d: 'Servers that give Assistant tools in other systems.', add: 'Add Custom Server', f: 'URL', l: 'Scope', s: ['Just me', 'Everybody'] } };
const cfg = Object.assign({}, CFG, base.cfg); const tabK = Object.keys(SET)[s.setTab - 1]; const st = SET[tabK]; const list = cfg[tabK]; const form = s.form || { n: '', d: '', loc: '' }; const delX = list[s.del];
const setList = (l) => put(Object.assign({}, base, { cfg: Object.assign({}, base.cfg, { [tabK]: l }) }));
const seg = (n, on, go) => ({ n, on: on ? 'true' : 'false', cls: on ? 'ga-sb on' : 'ga-sb', go }); const val = (e) => (e && e.target ? e.target.value : '');
const linked = p.linked !== undefined ? p.linked !== false : s.link !== false; const setLink = (on) => { if (!call(p.onLink, on)) this.setState({ link: on }); };

const key = s.menu.split(':')[0];
const ITEMS = {
flt: () => [item('All', '', () => this.setState({ flt: '' }), pick1(!s.flt))].concat(Object.keys(FILTERS).map((k) => item(FILTERS[k], '', () => this.setState({ flt: k }), pick1(s.flt === k))),
[item('Working section', '', () => this.setState({ workSec: !s.workSec }), pick1(s.workSec, { role: 'menuitemcheckbox', cls: 'ga-mi sep' })), item('Archive all…', 'archive', () => this.setState({ menu: 'all' }), { cls: 'ga-mi sep' })]),
row: () => more(LIST.find((t) => t.id === s.menu.slice(4)), 'row'),
conv: () => (part === 'chat' ? [item('Open in Workspace', 'external-link-alt', () => { if (typeof p.onWorkspace === 'function') p.onWorkspace(); })] : []).concat(cur ? more(cur, 'head') : []),
sum: () => (open.length ? [label('Open')] : []).concat(open.map((k) => item(TABS[k].n, TABS[k].ic, () => toTab(k), pick1(k === active))), closed.length ? [label('Recently closed')] : [], closed.map((k) => item(TABS[k].n, TABS[k].ic, () => toTab(k)))),
down: () => (active === 'report' ? ['Markdown', 'PDF'] : ['CSV']).map((f) => item('Download ' + f, 'download-alt', () => say(TABS[active].n + ' downloaded as ' + f))),
plus: () => [item('Add context', 'at', () => this.setState({ menu: 'at' })), item('Attach files', 'paperclip', attach),
item('Compact chat', 'compress-alt', compact ? () => setTalk({ sent: Object.assign({}, talk.sent, { [talk.id]: sent.concat([{ div: true, t: 'Chat context compacted' }]) }) }) : null, compact ? {} : { cls: 'ga-mi dim', dis: 'true', d: 'Needs at least four messages', hasD: true })],
at: () => CONTEXT.map((c) => item(c[0], c[1], () => { addTag(c[1], c[2]); this.focusEl('ga-box-' + part); })),
mode: () => [['Assistant', 'Questions, queries and navigation'], ['Dashboarding', part === 'page' ? 'Moves the conversation to the sidebar' : 'Build and edit a dashboard'], ['Learn', 'Guided lessons']].map((m) => item(m[0], '', () => setMode(m[0]), pick1(mode === m[0], { d: m[1], hasD: true }))),
tier: () => [item('Auto', '', () => setTier(tier === 'Auto' ? 'Medium' : 'Auto'), pick1(tier === 'Auto', { role: 'menuitemcheckbox', d: 'Assistant chooses the size', hasD: true }))].concat(
[['Small', 'Uses the fewest tokens'], ['Medium', 'Between the two'], ['Large', 'The most capable']].map((t, i) => item(t[0], '', () => setTier(t[0]), pick1(tier === t[0], { d: t[1], hasD: true, cls: i ? 'ga-mi' : 'ga-mi sep' })))) };
// Enter, Escape and leaving the field can come together: only the first one counts
const renEnd = (keep) => { const r = s.ren; if (!r || this.renOff) return; this.renOff = true; this.setState({ ren: null }); if (keep && r.v.trim()) setMeta(r.id, { n: r.v.trim() }); };
const head = !!s.ren && s.ren.where === 'head';

const v = { isPage: part === 'page' && linked, isOff: (part === 'page' || part === 'home') && !linked, isHome: part === 'home' && linked, isSet: part === 'settings', isCon: part === 'connect', linked, unlinked: !linked, isCanvas: part === 'canvas', isChat: part === 'chat', title: !linked ? 'Assistant' : cur ? cur.n : 'New conversation', isNew: !msgs.length, hasTalk: msgs.length > 0 && linked, msgs,
tabs: open.map((k) => ({ n: TABS[k].n, ic: TABS[k].ic, hasCount: !!TABS[k].count, count: TABS[k].count || '', cls: k === active ? 'ga-atp on' : 'ga-atp', sel: k === active ? 'true' : 'false', closeLabel: 'Close ' + TABS[k].n,
pick: () => setCanvas({ open, active: k }), close: () => close(k) })),
canvasOn, canShow: talk.id === 'mem' && !canvas, vReport: active === 'report', vQueries: active === 'queries', vClosed: !open.length, canPage: active === 'page', canDown: active === 'report' || active === 'queries',
asPage: () => setCanvas(null), closeCanvas: () => setCanvas(null), reopen: () => setCanvas({ open: ALL, active: ALL[0] }),
showReport: () => { if (typeof p.onReport === 'function') p.onReport(); else setCanvas({ open: open.indexOf('report') >= 0 ? open : ALL, active: 'report' }); },
fresh: () => setTalk({ id: 'new', meta: Object.assign({}, meta, { new: {} }), sent: Object.assign({}, talk.sent, { new: [] }) }), newLabel: 'New conversation', closeChat: () => { if (typeof p.onClose === 'function') p.onClose(); },
listOn: s.list, listOff: !s.list, toggleList: () => this.setState({ list: !s.list, menu: '' }),
q: s.q, onQ: (e) => this.setState({ q: e && e.target ? e.target.value : '' }), hasF: !!s.flt, fName: FILTERS[s.flt] || '', fltCls: s.flt ? 'ga-aib set' : 'ga-aib', fltLabel: s.flt ? 'Filter: ' + FILTERS[s.flt] : 'Filter conversations',
none: !seen.length, allQ: 'Archive ' + mayArch.length + (mayArch.length === 1 ? ' conversation?' : ' conversations?'),
allGo: () => { const m = Object.assign({}, meta); mayArch.forEach((t) => { m[t.id] = Object.assign({}, m[t.id], { arch: true }); }); setTalk({ meta: m }); this.setState({ menu: '' }); say(mayArch.length + ' archived', true); },
draft: s.draft, boxId: 'ga-box-' + part, onDraft: (e) => { const t = e && e.target ? e.target.value : ''; this.setState({ draft: t, menu: /(^|\s)@$/.test(t) ? 'at' : '' }); },
onKey: (e) => { if (e && e.key === 'Enter' && !e.shiftKey) { if (e.preventDefault) e.preventDefault(); send(); } }, send, sendCls: s.draft.trim() ? 'ga-asn' : 'ga-asn off', attach,
hasTags: s.tags.length > 0, tags: s.tags.map((g) => ({ n: g.n, ic: g.ic, rm: 'Remove ' + g.n, go: () => this.setState({ tags: s.tags.filter((x) => x !== g) }) })),
cxLabel: 'Context window: ' + used + '% used', cxStyle: 'background:conic-gradient(#ff9830 ' + used + '%,rgba(204,204,220,.25) 0)', tier, tierLabel: 'Model size: ' + tier,
downTalk: () => say('Conversation downloaded as JSON'), shared: !!own.shared, shareB: own.shared ? 'Copy link' : 'Create link',
shareT: own.shared ? 'It shows the conversation as it was when you made the link.' : 'It is a snapshot of the conversation as it is now.',
shareGo: () => { this.setState({ menu: '' }); if (!own.shared) setMeta(talk.id, { shared: true }); say('Link copied'); }, shareUp: () => { this.setState({ menu: '' }); say('Link updated with the latest messages'); },
mode, modeLabel: 'Mode: ' + mode, hasTier: p.modelSize !== false, ph: mode === 'Dashboarding' ? 'Describe the dashboard you want' : mode === 'Learn' ? 'What do you want to learn?' : 'Ask a question, or type @ to add context',
toWorkspace: () => call(p.onWorkspace), toPlugin: () => call(p.onPlugin), hasQuick: cfg.quick.some((x) => x.on), quick: cfg.quick.filter((x) => x.on).map((x) => ({ n: x.n, d: x.d, go: () => ask(x.d) })),
st, setTab: String(s.setTab), onTab: (i) => this.setState({ setTab: Number(i), form: null, loc: '', menu: '' }), hasLoc: tabK === 'rules', locs: [['All', ''], ['Just me', 'Personal'], ['Everybody', 'Everybody']].map((l) => seg(l[0], s.loc === l[1], () => this.setState({ loc: l[1] }))),
addNew: () => { this.setState({ form: { n: '', d: '', loc: st.s[0] } }); this.focusEl('ga-set-name'); }, formOn: !!s.form, fN: form.n, fD: form.d, onFN: (e) => this.setState({ form: Object.assign({}, form, { n: val(e) }) }), onFD: (e) => this.setState({ form: Object.assign({}, form, { d: val(e) }) }),
scopes: st.s.map((n) => seg(n, form.loc === n, () => this.setState({ form: Object.assign({}, form, { loc: n }) }))), saveCls: form.n.trim() && form.d.trim() ? 'ga-abt ga-w' : 'ga-abt ga-w dim', cancel: () => this.setState({ form: null }),
save: () => { if (!form.n.trim() || !form.d.trim()) return; setList(list.concat([{ n: form.n.trim(), d: form.d.trim(), loc: form.loc, on: true }])); this.setState({ form: null }); },
setRows: list.map((x, i) => ({ x, i })).filter((o) => !s.loc || o.x.loc === s.loc).map(({ x, i }) => ({ n: x.n, d: x.d, loc: x.loc, sw: tabK !== 'mcp', on: x.on ? 'true' : 'false', swCls: x.on ? 'ga-sw on' : 'ga-sw', swLabel: 'Use ' + x.n, flip: () => setList(list.map((y, j) => (j === i ? Object.assign({}, y, { on: !y.on }) : y))), rmLabel: 'Delete ' + x.n, rm: () => this.setState({ menu: 'del', del: i }) })),
noRows: !list.some((x) => !s.loc || x.loc === s.loc), hasPre: tabK === 'mcp', pre: ['Linear', 'Notion'].filter((n) => !cfg.mcp.some((x) => x.n === n)).map((n) => ({ n, label: 'Add ' + n, go: () => setList(list.concat([{ n, d: 'https://mcp.example.com/' + n.toLowerCase(), loc: 'Just me' }])) })),
delQ: delX ? 'Delete ' + delX.n + '?' : '', delB: tabK === 'rules' ? 'Delete rule' : 'Delete', delGo: () => { setList(list.filter((x, j) => j !== s.del)); this.setState({ menu: '', del: -1 }); },
link: () => setLink(true), unlink: () => setLink(false), manOn: s.man, manStr: s.man ? 'true' : 'false', manTurn: s.man ? 'transform:rotate(90deg)' : '', manGo: () => this.setState({ man: !s.man }),
titleShow: !head, titleEdit: head, renV: s.ren ? s.ren.v : '', onRen: (e) => this.setState({ ren: Object.assign({}, s.ren, { v: e && e.target ? e.target.value : '' }) }),
renKey: (e) => { const k = e && e.key; if (k === 'Enter') renEnd(true); else if (k === 'Escape') { if (e.stopPropagation) e.stopPropagation(); renEnd(false); } }, renOk: () => renEnd(true),
noteT: s.note ? s.note.t : '', noteUndo: !!s.note && !!s.note.undo, noteCv: !!s.note && part === 'canvas', noteCh: !!s.note && part !== 'canvas', noNote: () => this.setState({ note: null }),
undo: () => { const u = s.note && s.note.undo; this.setState({ note: null }); if (u) setTalk({ meta: u.meta || {} }); },
shut: () => this.setState({ menu: '' }), rootKey: (e) => { if (e && e.key === 'Escape' && s.menu) { if (e.stopPropagation) e.stopPropagation(); this.setState({ menu: '' }); } },
items: ITEMS[key] ? ITEMS[key]() : [], openRows: rows(seen.filter((t) => secOf(t) === 'open')) };
['flt', 'conv', 'share', 'sum', 'down', 'plus', 'at', 'mode', 'tier', 'all', 'del'].forEach((k) => { const on = s.menu === k; v['o_' + k] = on; v['x_' + k] = on ? 'true' : 'false'; v['m_' + k] = () => this.setState({ menu: on ? '' : k }); });
// a closed section still shows the open conversation, as Grafana's Working section does
['working', 'done'].forEach((k) => { const list = seen.filter((t) => secOf(t) === k); const on = s[k] || !!q; v[k + 'Has'] = list.length > 0; v[k + 'N'] = list.length; v[k + 'Str'] = on ? 'true' : 'false'; v[k + 'Turn'] = on ? 'transform:rotate(90deg)' : '';
v[k + 'Rows'] = rows(on ? list : list.filter((t) => t.id === talk.id)); v[k + 'Go'] = () => this.setState({ [k]: !s[k] }); });
return v;
}
}"""

PROPS = {'part': {'editor': 'enum', 'options': ['page', 'canvas', 'chat', 'home', 'settings', 'connect'], 'default': 'page'}, 'pageName': {'editor': 'text', 'default': ''},
         'linked': {'editor': 'boolean', 'default': True}, 'modelSize': {'editor': 'boolean', 'default': True},
         **{k: {'editor': None} for k in ('canvas', 'talk', 'onCanvas', 'onTalk', 'onReport', 'onClose', 'onWorkspace', 'onSide', 'onAsk', 'onPlugin', 'onLink')}, '$preview': {'width': 1376, 'height': 630}}
open(P + 'CmpAssistant.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Assistant</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n<helmet>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=Roboto+Mono:wght@400&display=swap" rel="stylesheet"><style>\n' + RESET + CSS + '\n</style>\n</helmet>\n<div class="ast" onKeyDown="{{ rootKey }}">'
    + when('isPage', PAGE, 'true') + when('isCanvas', '<div class="canvas">' + CANVAS + '</div>') + when('isChat', CHAT) + when('isHome', HOME) + when('isOff', '<div class="ga-pg">' + SETUP + '</div>') + when('isSet', SETTINGS) + when('isCon', CONNECT)
    + "</div>\n</x-dc>\n<script type=\"text/x-dc\" data-dc-script data-props='" + json.dumps(PROPS, separators=(',', ':')) + "'>\n" + LOGIC + '\n</script>\n</body>\n</html>\n')

# ---- 2. C06: the assistant as a section of the dock menu, just before Alerting (navtreeimpl/applinks.go) ------
def nav(expr):  # the same section for the menu sheet and for the Prototype's pages; expr is '', 'plain' (no sub pages) or 'full'
    return ("const as = " + expr + "; if (as) { const M = A.monitoring; const S = (n, ic, d, route) => ({ id: n, n, ic, bi: 'list', dk: 'list', d, route, iconName: n });\n"
            "const sec = Object.assign(S('Assistant', 'as', 'Ask about your dashboards, alerts and data', '/a/grafana-assistant-app'), { subs: as === 'full' ? [\n"
            "S('Workspace', 'as', 'Conversations, chat and canvas on one page', '/a/grafana-assistant-app/workspace'), S('Settings', 'r5', 'Rules, quickstart prompts, skills and MCP servers of Assistant', '/a/grafana-assistant-app/settings')] : [] });\n"
            "M.pages.splice(M.pages.findIndex((x) => x.n === 'Alerting'), 0, sec); M.sub = 'Grafana · ' + M.pages.length + ' pages'; }\n")


APPS = 'liveApps(on) {\nconst A = this.apps(); '
m = open(P + 'CmpMenuSheet.dc.html').read()


def sheet(done, a, b):  # lc_compose writes the logic again on every build, but not the template
    global m
    if done in m: return
    assert m.count(a) == 1, ('sheet', a[:90], m.count(a)); m = m.replace(a, b)


if 'i_as }}' not in m:
    m, k = re.subn(r'<sc-if value="\{\{ ([\w.]*i_)r3 \}\}"[^>]*>.*?</sc-if>', lambda x: x[0] + x[0].replace(x[1] + 'r3', x[1] + 'as').replace('icon="bell"', 'icon="ai-sparkle"'), m)
    assert k == 3, ('sheet icons', k)
sheet('"assistant":', '"$preview":{"width":1112', '"assistant":{"editor":"enum","options":["off","plain","full"],"default":"off"},"$preview":{"width":1112')
sheet('const as =', APPS, 'liveApps(on) {\nconst A = this.apps(); ' + nav("['plain', 'full'].indexOf(this.props.assistant) >= 0 ? this.props.assistant : ''"))
sheet("'r5', 'as',", "'r5', 't0'", "'r5', 'as', 't0'")
# while the assistant is on, a page without sub pages opens at once; off keeps today's behaviour
sheet('const straight', "const pages = shown.map((x, i) =>", "const straight = (x) => ['plain', 'full'].indexOf(p.assistant) >= 0 && !!p.onOpen && !x.groups && !!x.subs && !x.subs.length;\nconst pages = shown.map((x, i) =>")
sheet('straight(x) ?', "pick: () => this.setState({ page: i, group: 0, focus: 0 }) }, x.ic)", "pick: () => (straight(x) ? p.onOpen(app, x.n) : this.setState({ page: i, group: 0, focus: 0 })) }, x.ic)")
open(P + 'CmpMenuSheet.dc.html', 'w').write(m)

# ---- 3. S23: the assistant in the Prototype, off by default -----------------------------------------------
s = open(P + 'Prototype.dc.html').read()


def one(a, b):
    global s
    assert s.count(a) == 1, ('lc_assistant', a[:90], s.count(a)); s = s.replace(a, b)


def sw(k, cls, tip): return f'<button type="button" class="asw{cls}" role="switch" aria-checked="{{{{ {k}Str }}}}" title="Prototype only: {tip}" onClick="{{{{ {k}Go }}}}"><span class="{{{{ {k}Dot }}}}"></span>{{{{ {k}Label }}}}</button>'


SWITCH = ('<span class="asx">' + sw('ast', '', 'shows how the assistant looks when it is on')
          + when('astSubs', sw('sub', ' asub', 'the Assistant section with or without sub pages in the menu') + sw('tab', ' atab', "Grafana's page tabs, which are off in the current version") + sw('con', ' acon', 'the plugin with or without its connection to Grafana Cloud')) + '</span>')
one('hint-size="760px,36px"></dc-import></div>', 'hint-size="760px,36px"></dc-import>' + SWITCH + '</div>'
    + when('astTabs', '<div style="grid-column:span 12;min-width:0"><dc-import name="CmpAssistant" part="canvas" page-name="{{ astPage }}" canvas="{{ astCanvas }}" on-canvas="{{ astSetCanvas }}" hint-size="100%,626px"></dc-import></div>')
    + when('astView', '<div style="grid-column:span 12;min-width:0"><dc-import name="CmpAssistant" part="{{ astPart }}" talk="{{ astTalk }}" on-talk="{{ astSetTalk }}" linked="{{ astLinked }}" on-side="{{ astSide }}" on-ask="{{ astAsk }}" on-workspace="{{ astEnter }}" on-plugin="{{ astPlugin }}" on-link="{{ astLink }}" hint-size="100%,626px"></dc-import></div>'))
one('</main>', '</main>' + when('astChat', '<div class="acw" style="{{ mnStyle }}"><dc-import name="CmpAssistant" part="chat" talk="{{ astTalk }}" on-talk="{{ astSetTalk }}" on-report="{{ astReport }}" on-close="{{ astChatGo }}" on-workspace="{{ astEnter }}" linked="{{ astLinked }}" on-plugin="{{ astPlugin }}" hint-size="400px,774px"></dc-import></div>'))
one('<dc-import name="CmpTopBar" on-home="{{ goHome }}"', '<dc-import name="CmpTopBar" assistant="{{ astTop }}" chat-open="{{ astChat }}" on-chat="{{ astChatGo }}" on-workspace="{{ astEnter }}" on-exit="{{ astExit }}" on-home="{{ goHome }}"')
one('<div class="s23dk"><dc-import name="CmpDock"', '<div class="s23dk" style="{{ astDock }}"><dc-import name="CmpDock" assistant="{{ astOn }}"')
one('<dc-import name="CmpMenuSheet" live', '<dc-import name="CmpMenuSheet" assistant="{{ astNav }}" live')
one('<div class="r">', '<div class="r" style="{{ astRow }}">')
k = s.index('</style>', s.index('<helmet>'))
s = s[:k] + ('/*DES-63 assistant*/.bcr{display:flex;align-items:center;justify-content:space-between;gap:12px}main.mn{min-width:0}.acw{flex:none;width:400px}'
             f'.asw{{display:inline-flex;align-items:center;gap:8px;flex:none;height:28px;padding:0 10px;border-radius:6px;border:1px dashed rgba(204,204,220,.3);color:#9fa7b3;font:400 12px/18px {FONT};white-space:nowrap}}.asw:hover,.asw:focus-visible{{color:#fff;border-color:#ff9830;outline:0}}'
             '.asx{display:flex;gap:8px;margin-left:auto}.asd{width:8px;height:8px;border-radius:100%;border:1px solid #9fa7b3}.asd.on{background:#ff9830;border-color:#ff9830}' + CSS) + s[k:]
one(APPS, APPS + nav("((x) => (x && x.on ? x.nav || 'full' : ''))((this.state || {}).ast)"))
one('mockItems() {\nconst A = this.apps();', 'mockItems() {\nconst A = this.liveApps();')
one('openPage(app, page, sub) { ', "openPage(app, page, sub) { if (page === 'Assistant') { this.setState({ menu: false, apps: false, switcher: false, sib: false, adding: false }); if (sub === 'Workspace') this.astEnter(); else this.go(sub === 'Settings' ? 'aset' : 'ahome'); return; }\n")
# the assistant's trail: its section is the home page, the caret lists Workspace and Settings; the plugin's page sits under Administration
one("if (view === 'page' && opened) { const a = A[opened.app];", """if (view === 'aplug') return t(adm, { bc1: 'Plugins and data', bc2: 'Plugins', bc3: 'Grafana Assistant' }, {});
if (view === 'ahome') return t(mon, { bc1: 'Assistant' }, { 0: home }, A.monitoring.pages.map((x) => x.n), (n) => this.openPage('monitoring', n));
if (view === 'assistant' || view === 'aset') return t(mon, { bc1: 'Assistant', bc2: view === 'aset' ? 'Settings' : 'Workspace' }, { 0: home, 1: () => this.go('ahome') }, ['Workspace', 'Settings'], (n) => this.openPage('monitoring', 'Assistant', n));
if (view === 'page' && opened) { const a = A[opened.app];""")
one('renderVals() {\n', r"""// DES-63: the assistant is off by default. ast.on is the Prototype's own switch, not a part of the product.
ast() { return Object.assign({ on: false, nav: 'full', tabs: false, linked: true, chat: false, canvas: null, talk: { id: 'mem', sent: {} } }, this.state.ast); }
setAst(o) { this.setState({ ast: Object.assign(this.ast(), o) }); }
// Dashboarding is built beside a page, so a conversation that comes to the workspace is back in the Assistant mode
astEnter(talk) { const { view, opened, viewApp, lcMode } = this.state; if (view === 'assistant') return; const k = talk && talk.id ? talk : this.ast().talk; const m = (k.meta || {})[k.id];
this.astBack = { view, opened, viewApp, lcMode, chat: this.ast().chat }; this.go('assistant'); this.setAst({ chat: false, talk: m && m.mode === 'Dashboarding' ? Object.assign({}, k, { meta: Object.assign({}, k.meta, { [k.id]: Object.assign({}, m, { mode: 'Assistant' }) }) }) : k }); }
// the section or its sub pages go away: leave its pages and drop its bookmarks
astLeave() { const { view, bm } = this.state; if (['assistant', 'ahome', 'aset', 'aplug'].indexOf(view) >= 0) this.go('home');
const left = {}; Object.keys(bm).forEach((k) => { if (k.indexOf('monitoring/Assistant') !== 0) left[k] = bm[k]; }); this.setState({ bm: left }); }
renderVals() {
const v = this.pageVals(); const a = this.ast(); const { view } = this.state; const inView = a.on && view === 'assistant'; const part = a.on ? { assistant: 'page', ahome: 'home', aset: 'settings', aplug: 'connect' }[view] : ''; const tabs = a.on && a.tabs && !part && !!a.canvas;
const exit = (o) => { const b = this.astBack || { view: 'home', opened: null }; this.go(b.view); this.setState({ opened: b.opened, viewApp: b.viewApp || this.state.viewApp, lcMode: b.lcMode || this.state.lcMode }); this.setAst(o && o.talk ? { chat: true, talk: o.talk } : { chat: !!b.chat }); };
const dot = (on) => ({ Str: on ? 'true' : 'false', Dot: on ? 'asd on' : 'asd' }); const put = (k, on, o) => { const d = dot(on); v[k + 'Str'] = d.Str; v[k + 'Dot'] = d.Dot; Object.keys(o).forEach((x) => { v[k + x] = o[x]; }); };
put('tab', a.tabs, { Label: 'Page tabs', Go: () => this.setAst({ tabs: !a.tabs, canvas: null }) }); put('con', a.linked, { Label: 'Connected', Go: () => this.setAst({ linked: !a.linked }) });
Object.assign(v, { astOn: a.on, astStr: a.on ? 'true' : 'false', astDot: a.on ? 'asd on' : 'asd', astLabel: a.on ? 'Prototype: assistant on' : 'Prototype: assistant off',
astGo: () => { this.astLeave(); this.setAst({ on: !a.on, nav: 'full', tabs: false, linked: true, chat: false, canvas: null }); }, astSubs: a.on && !a.chat, astNav: a.on ? a.nav : 'off', astEnter: () => this.astEnter(),
subStr: a.nav === 'full' ? 'true' : 'false', subDot: a.nav === 'full' ? 'asd on' : 'asd', subLabel: 'Sub pages', subGo: () => { this.astLeave(); this.setAst({ nav: a.nav === 'full' ? 'plain' : 'full', chat: false }); },
astView: !!part, astPart: part || 'page', astLinked: a.linked, astLink: (on) => this.setAst({ linked: on }), astPlugin: () => { this.go('aplug'); this.setAst({ chat: false }); }, astAsk: (k) => this.astEnter(k),
astSide: (k) => { if (inView) exit({ talk: k }); else this.setAst({ chat: true, talk: k }); }, astTabs: tabs, astCanvas: a.canvas, astPage: v.bc4 || v.bc3 || v.bc2 || v.bc1, astSetCanvas: (c) => this.setAst({ canvas: c }), astTalk: a.talk, astSetTalk: (t) => this.setAst({ talk: t }),
astChat: a.on && a.chat && !inView, astTop: !a.on ? 'off' : inView ? 'exit' : a.tabs ? 'chat' : 'both', astChatGo: () => this.setAst({ chat: !this.ast().chat }), astExit: () => exit(),
// without page tabs, a report opens in the workspace, which has its own canvas
astReport: () => (a.tabs && !part ? this.setAst({ canvas: { open: ['page', 'report', 'queries'], active: 'report' } }) : this.astEnter()), astDock: a.on && a.chat && !inView ? 'right:414px' : '', astRow: a.on && a.chat && !inView ? 'flex-direction:row' : '' });
const nav = v.navigate; v.navigate = (k, b) => (k === 'assistant' ? this.go('ahome') : nav(k, b));
if (part) v.dockSel = part === 'connect' ? '' : 'assistant';
// a pane covers the page, as in Grafana's PageCanvasFrame; the page's own tab shows it again
if (tabs && a.canvas.active !== 'page') ['vHome', 'vDash', 'vApps', 'vManage', 'vLife', 'vBm', 'vPage'].forEach((k) => { v[k] = false; });
return v;
}
pageVals() {
""")
open(P + 'Prototype.dc.html', 'w').write(s)

# ---- 4. S24 and S25: the same board with another start, without the Prototype's switch --------------------
base = s.replace(SWITCH, ''); START = "Object.assign(this.state, { view: 'home', "
assert base != s and base.count(START) == 1
SCREENS = [
    ('AssistantPage', 'S24 · Assistant workspace in the frame (off by default)', "view: 'assistant', ast: { on: true }"),
    ('AssistantTabs', 'S25 · Page tabs below the breadcrumb, chat beside the page (off by default)',
     "view: 'dashboard', ast: { on: true, tabs: true, chat: true, canvas: { open: ['page', 'report', 'queries'], active: 'page' } }"),
    ('AssistantHome', 'S27 · Assistant home page (off by default)', "view: 'ahome', ast: { on: true }"),
    ('AssistantSettings', 'S28 · Assistant settings: what self-managed Grafana has (off by default)', "view: 'aset', ast: { on: true }"),
    ('AssistantSetup', 'S29 · Assistant not configured (off by default)', "view: 'assistant', ast: { on: true, linked: false }")]
for f, title, start in SCREENS:
    t = base.replace(START, START.replace("view: 'home'", start)).replace('<title>Prototype</title>', f'<title>{f}</title>')
    open(P + f + '.dc.html', 'w').write(t)

# ---- S26: the dock and its menu with the assistant on, in both states ---------------------------------------
def state(title, text, kind):
    return (f'<section><h2>{title}</h2><p>{text}</p><div class="s26m"><dc-import name="CmpMenuSheet" app="monitoring" page="Assistant" assistant="{kind}" hint-size="1080px,470px"></dc-import></div>'
            '<div class="s26d"><dc-import name="CmpDock" assistant="true" selected="assistant" open-overlay="menu" hint-size="820px,64px"></dc-import></div></section>')


head = base[base.index('<helmet>'):base.index('</helmet>')]
open(P + 'AssistantMenu.dc.html', 'w').write(
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>AssistantMenu</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n' + head
    + f'<style>.s26{{min-height:1340px;padding:40px 0 0;background:#0a0b0e;color:#ccccdc;font:400 14px/22px {FONT}}}.s26 section{{width:1112px;margin:0 auto}}.s26 section+section{{margin-top:40px}}.s26 h2{{margin:0 16px 4px;font:500 18px/24px {FONT};color:#fff}}.s26 p{{margin:0 16px}}'
    '.s26m{height:480px}.s26d{display:flex;justify-content:center;height:72px}</style></helmet>\n<div class="s26">'
    + state('Assistant without sub pages', 'A plain button, like Explore: no number and no arrow. A click opens its page at once.', 'plain')
    + state('Assistant with sub pages', 'A section, like Alerting and Administration: the number, the arrow, and its sub pages listed beside it.', 'full')
    + '</div>\n</x-dc>\n<script type="text/x-dc" data-dc-script data-props=\'{"$preview":{"width":1440,"height":1340}}\'>\nclass Component extends DCLogic {\n'
      '// S26, DES-63: both show only while the assistant is on. The dock is the same in both.\nrenderVals() { return {}; }\n}\n</script>\n</body>\n</html>\n')

# ---- 5. canvas entries ------------------------------------------------------------------------------------
cj = json.load(open(P + 'canvas.json')); B = cj['boards']
B.setdefault('CmpAssistant.dc.html', {'h': 630, 'is_interactive': True, 'page': 'components', 'title': 'C28 · Assistant: component', 'w': 1376, 'x': 9496, 'y': B['CmpIcon.dc.html']['y']})
for i, (f, title, _) in enumerate(SCREENS):
    B.setdefault(f + '.dc.html', {'h': 900, 'is_interactive': True, 'page': 'screens', 'title': title, 'w': 1440, 'x': 1520 * (i + 1 if i < 2 else i + 2), 'y': B['AppsPin.dc.html']['y']})
B.setdefault('AssistantMenu.dc.html', {'h': 1340, 'is_interactive': True, 'page': 'screens', 'title': 'S26 · Assistant in the dock and its menu: without and with sub pages (off by default)', 'w': 1440, 'x': 4560, 'y': B['AppsPin.dc.html']['y']})
for f in ['CmpAssistant'] + [x[0] for x in SCREENS] + ['AssistantMenu']:
    if f + '.dc.html' not in cj['order']: cj['order'].append(f + '.dc.html')
json.dump(cj, open(P + 'canvas.json', 'w'), indent=1)

# ---- 6. R06: the place of Grafana's page tabs ---------------------------------------------------------------
r = open(P + 'RefFrame.dc.html').read(); ROW = '<tr><td>Page tabs of the assistant</td>'
if ROW not in r:
    a = r.index('<tr><td>Invite, sign in, assistant</td>'); b = r.index('</tr>', a) + 5
    r = r[:b] + (ROW + '<td>Directly below the breadcrumb row, above the page (S25, C28)</td><td><code>PageCanvasFrame, PageCanvasTabs</code></td>'
                 '<td><span class="rtg tv">Verified in v13.4.0</span></td><td><span class="rtg tv">Decided</span> Off in the current version; the place is kept for it (OD5). '
                 'The chat panel opens on the right only, Grafana’s default</td></tr>') + r[b:]
    open(P + 'RefFrame.dc.html', 'w').write(r)
print('assistant ok')
