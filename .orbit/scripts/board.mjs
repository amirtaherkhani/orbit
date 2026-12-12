#!/usr/bin/env node
// Moves tasks on the Orbit project board. Rules: .claude/rules/orbit-tasks.md.
//   board.mjs move <issue number> "<status>"   move one task, adding it to the board if needed
//   board.mjs list [group | status | task]     list tasks; open ones unless you ask for done or one task
//   board.mjs check                            list tasks whose status does not match GitHub; changes nothing
//   board.mjs sync                             fix what check lists
import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const OWNER = 'amirtaherkhani';
const REPO = `${OWNER}/orbit`;
const BOARD = '5';
// shortcut: reads at most 500 rows, raise it when the board gets near that.
const LIMIT = '500';
export const STATUSES = ['Proposed', 'Approved', 'In progress', 'Waiting for PR', 'Done'];
// The repository is public: only the owner's own issues count, and the UPD issues that orbit-upstream-watch.yml opens
// with the repository's own token (no one outside can write as github-actions here; Grafana's workflows are off).
const WATCH = new Set(['app/github-actions', 'github-actions', 'github-actions[bot]']);
export const isOwners = ({ author, title }) => author === OWNER || (WATCH.has(author) && /^UPD-\d+: Bring Grafana v\d/.test(title));
// A session adds this label when it starts a task, after the owner's yes. Any session can set and read it over REST, which
// cloud sessions can't do with the board, and only people with write access can label an issue here.
export const STARTED = 'in progress';

// What GitHub proves about each task. It never proves an approval, so sync never sets Approved. It sets In progress only
// for an issue that a session labeled when it started.
export function plan({ items, issues, prs }) {
  const status = new Map(items.map((i) => [i.number, i.status]));
  // The repository is public: only the owner's own issues and branches count.
  const waiting = new Set(prs.filter((p) => !p.isCrossRepository && !p.isDraft).flatMap((p) => p.closes));
  const moves = [];
  const notes = [];
  for (const { number, title, state, stateReason, author, labels = [] } of issues) {
    const from = status.get(number);
    if (!isOwners({ author, title })) {
      if (state === 'OPEN') {
        notes.push(`#${number} was opened by someone else; left alone`);
      }
      continue;
    }
    let to = null;
    if (state === 'CLOSED') {
      if (stateReason === 'COMPLETED') {
        to = 'Done';
      } else if (from && from !== 'Done') {
        notes.push(`#${number} was closed without being done; the owner decides its status`);
      }
    } else if (from === 'Done') {
      notes.push(`#${number} is Done on the board but still open; the owner decides`);
    } else if (waiting.has(number)) {
      to = 'Waiting for PR';
    } else if (labels.includes(STARTED)) {
      to = 'In progress';
    } else if (from === 'In progress') {
      notes.push(`#${number} is In progress on the board without the "${STARTED}" label; the owner decides`);
    } else if (!from) {
      to = 'Proposed';
    }
    if (to && to !== from) {
      moves.push({ number, title, from: from || 'not on the board', to });
    }
  }
  return { moves, notes };
}

// Tasks that match a group (bug), a status word (approved, pr), an issue number (46) or an ID (DES-25).
export function select({ items, issues }, query = '') {
  const status = new Map(items.map((i) => [i.number, i.status]));
  const q = query.toLowerCase().replace(/^#/, '');
  return issues
    .filter(isOwners)
    .map((i) => ({ ...i, status: status.get(i.number) || 'not on the board', id: i.title.match(/^[A-Z]+-\d+(?=:)/)?.[0] || '' }))
    .filter((t) => {
      if (/^\d+$/.test(q)) {
        return t.number === Number(q);
      }
      if (/^[a-z]+-\d+$/.test(q)) {
        return t.id.toLowerCase() === q;
      }
      if (t.status.toLowerCase() === q || t.status.toLowerCase().split(' ').includes(q)) {
        return true;
      }
      return t.state === 'OPEN' && (!q || t.id.toLowerCase().startsWith(`${q}-`));
    })
    .sort((a, b) => a.id.split('-')[0].localeCompare(b.id.split('-')[0]) || a.number - b.number);
}

const gh = (...a) => execFileSync('gh', a, { encoding: 'utf8', maxBuffer: 1 << 26 });
const ghJson = (...a) => JSON.parse(gh(...a));
const project = (cmd, ...a) => ghJson('project', cmd, BOARD, '--owner', OWNER, '--format', 'json', ...a);

function setter() {
  const { id: projectId } = project('view');
  const field = project('field-list').fields.find((f) => f.name === 'Status');
  return (number, to, onlyIfUnset = false) => {
    const option = field.options.find((o) => o.name === to);
    if (!option) {
      throw new Error(`the board has no status "${to}"`);
    }
    // Adding an issue that is already on the board only returns its item.
    const { id } = project('item-add', '--url', `https://github.com/${REPO}/issues/${number}`);
    // The board list lags behind new items, so a task that looks missing may already have a status: ask the item itself.
    if (onlyIfUnset) {
      const query = `query{node(id:"${id}"){... on ProjectV2Item{fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}}`;
      const now = ghJson('api', 'graphql', '-f', `query=${query}`).data.node.fieldValueByName?.name;
      if (now) {
        return now;
      }
    }
    gh('project', 'item-edit', '--id', id, '--project-id', projectId, '--field-id', field.id, '--single-select-option-id', option.id);
    return to;
  };
}

function unlabel(number) {
  try {
    gh('api', '-X', 'DELETE', `repos/${REPO}/issues/${number}/labels/${encodeURIComponent(STARTED)}`);
  } catch (e) {
    // GitHub answers 404 when the issue doesn't have the label, which is already what we want.
    if (!/HTTP 404/.test(e.stderr?.toString() || '')) {
      throw e;
    }
  }
}

function read() {
  return {
    items: project('item-list', '--limit', LIMIT)
      .items.filter((i) => i.content?.type === 'Issue' && i.content.repository === REPO)
      .map((i) => ({ number: i.content.number, status: i.status })),
    issues: ghJson('issue', 'list', '--repo', REPO, '--state', 'all', '--limit', LIMIT, '--json', 'number,title,state,stateReason,author,labels')
      .map((i) => ({ ...i, author: i.author.login, labels: i.labels.map((l) => l.name) })),
    prs: ghJson('pr', 'list', '--repo', REPO, '--state', 'open', '--limit', LIMIT, '--json', 'isCrossRepository,isDraft,closingIssuesReferences')
      .map((p) => ({ ...p, closes: p.closingIssuesReferences.map((r) => r.number) })),
  };
}

function main([cmd, ...args]) {
  if (cmd === 'move') {
    const [number, to] = args;
    if (!/^\d+$/.test(number || '') || !STATUSES.includes(to)) {
      throw new Error(`use: board.mjs move <issue number> "<${STATUSES.join(' | ')}>"`);
    }
    // Keep the label in step, or sync would move the task back: it marks In progress, and goes when work stops.
    if (to === 'In progress') {
      gh('api', '-X', 'POST', `repos/${REPO}/issues/${number}/labels`, '-f', `labels[]=${STARTED}`);
    } else if (to === 'Proposed' || to === 'Approved') {
      unlabel(number);
    }
    setter()(number, to);
    console.log(`✔ #${number} → ${to}`);
  } else if (cmd === 'list') {
    const tasks = select(read(), args.join(' '));
    tasks.forEach((t) => console.log(`#${t.number} | ${t.title} | ${t.status}`));
    if (!tasks.length) {
      console.log('○ no task matches');
    }
  } else if (cmd === 'check' || cmd === 'sync') {
    const { moves, notes } = plan(read());
    const set = cmd === 'sync' && moves.length ? setter() : null;
    for (const m of moves) {
      const to = set ? set(m.number, m.to, m.to === 'Proposed') : m.to;
      console.log(`${set ? '✔' : '✘'} #${m.number} ${m.title}: ${m.from} → ${to}`);
    }
    notes.forEach((n) => console.log(`? ${n}`));
    if (!moves.length) {
      console.log('✔ the board matches GitHub');
    }
  } else {
    throw new Error('use: board.mjs move | list | check | sync');
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2));
  } catch (e) {
    console.error(`✘ ${e.stderr?.toString().trim() || e.message}`);
    process.exit(1);
  }
}
