#!/usr/bin/env node
// Moves tasks on the Orbit project board. Rules: .claude/rules/orbit-tasks.md.
//   board.mjs move <issue number> "<status>"   move one task, adding it to the board if needed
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

// What GitHub proves about each task. It never proves an approval, so sync never sets Approved or In progress.
export function plan({ items, issues, prs }) {
  const status = new Map(items.map((i) => [i.number, i.status]));
  // The repository is public: only the owner's own issues and branches count.
  const waiting = new Set(prs.filter((p) => !p.isCrossRepository && !p.isDraft).flatMap((p) => p.closes));
  const moves = [];
  const notes = [];
  for (const { number, title, state, stateReason, author } of issues) {
    const from = status.get(number);
    if (author !== OWNER) {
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
    } else if (!from) {
      to = 'Proposed';
    }
    if (to && to !== from) {
      moves.push({ number, title, from: from || 'not on the board', to });
    }
  }
  return { moves, notes };
}

const gh = (...a) => execFileSync('gh', a, { encoding: 'utf8', maxBuffer: 1 << 26 });
const ghJson = (...a) => JSON.parse(gh(...a));
const project = (cmd, ...a) => ghJson('project', cmd, BOARD, '--owner', OWNER, '--format', 'json', ...a);

function setter() {
  const { id: projectId } = project('view');
  const field = project('field-list').fields.find((f) => f.name === 'Status');
  return (number, to) => {
    const option = field.options.find((o) => o.name === to);
    if (!option) {
      throw new Error(`the board has no status "${to}"`);
    }
    // Adding an issue that is already on the board only returns its item.
    const { id } = project('item-add', '--url', `https://github.com/${REPO}/issues/${number}`);
    gh('project', 'item-edit', '--id', id, '--project-id', projectId, '--field-id', field.id, '--single-select-option-id', option.id);
  };
}

function read() {
  return {
    items: project('item-list', '--limit', LIMIT)
      .items.filter((i) => i.content?.type === 'Issue' && i.content.repository === REPO)
      .map((i) => ({ number: i.content.number, status: i.status })),
    issues: ghJson('issue', 'list', '--repo', REPO, '--state', 'all', '--limit', LIMIT, '--json', 'number,title,state,stateReason,author')
      .map((i) => ({ ...i, author: i.author.login })),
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
    setter()(number, to);
    console.log(`✔ #${number} → ${to}`);
  } else if (cmd === 'check' || cmd === 'sync') {
    const { moves, notes } = plan(read());
    const set = cmd === 'sync' && moves.length ? setter() : null;
    for (const m of moves) {
      set?.(m.number, m.to);
      console.log(`${set ? '✔' : '✘'} #${m.number} ${m.title}: ${m.from} → ${m.to}`);
    }
    notes.forEach((n) => console.log(`? ${n}`));
    if (!moves.length) {
      console.log('✔ the board matches GitHub');
    }
  } else {
    throw new Error('use: board.mjs move | check | sync');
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
