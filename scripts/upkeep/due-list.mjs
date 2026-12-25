#!/usr/bin/env node
/**
 * The sources whose next round is due by a day, for the month's order to the research sheet (docs/upkeep/README.md).
 *
 *   node scripts/upkeep/due-list.mjs --family <folder that holds the demos side by side> [--on YYYY-MM-DD] [--days 31] [--json]
 *   node scripts/upkeep/due-list.mjs --self-test
 *
 * Reads data/freshness.json of every demo and works out the day each source falls due with the demos' own rule: the end of its newest
 * period, plus `lateAfterDays`, plus one day. A source a demo borrows (`of`) is listed once, at its owner, with the demos that wait for it.
 * Lists what is due on or before --on plus --days, the oldest first, by how the next round comes: A a script reads the source ·
 * B through the research sheet · C a person loads it or asks for it. A source that states no round is never listed as late.
 */
import {existsSync, readFileSync, readdirSync, realpathSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const DAY = 86400000, LANES = {A: 'สคริปต์อ่านจากแหล่งได้', B: 'ผ่านชีตวิจัยของทีม', C: 'ต้องมีคนโหลดหรือขอสิทธิ์'};
const iso = n => new Date(n * DAY).toISOString().slice(0, 10), cell = v => String(v ?? '').replace(/\|/g, '/').replace(/\s+/g, ' ').trim() || '–';
/** The last day of a period as a count of days: 2566 is written 2023, a month and a day as they stand. */
export const endOf = p => { const [y, m, d] = String(p).split('-').map(Number); return Math.floor((d ? Date.UTC(y, m - 1, d) : m ? Date.UTC(y, m, 0) : Date.UTC(y, 12, 0)) / DAY); };
export const dueOf = s => (s.newest && Number.isFinite(s.lateAfterDays) ? endOf(s.newest) + s.lateAfterDays + 1 : null);

/** Every source of the demos, once: {demo, id, th, newest, readOn, due, late, lane, users}. `docs` is {demo: freshness.json}. */
export function rowsOf(docs, on) {
  const rows = new Map(), today = endOf(on);
  for (const [demo, doc] of Object.entries(docs)) for (const s of doc.sources || []) if (!s.of) { const due = dueOf(s); rows.set(`${demo}/${s.id}`, {demo, id: s.id, th: s.th, en: s.en, url: s.url ?? null, cycle: s.cycle, newest: s.newest, readOn: s.readOn, lane: s.lane, due: due === null ? null : iso(due), days: due === null ? null : due - today, late2: due !== null && today - endOf(s.newest) > 2 * s.lateAfterDays, users: [demo]}); }
  for (const [demo, doc] of Object.entries(docs)) for (const s of doc.sources || []) if (s.of) { const own = rows.get(`${s.of.demo}/${s.of.source ?? s.of.id ?? s.id}`); if (!own) throw new Error(`${demo}/${s.id}: its owner ${s.of.demo} has no such source`); if (!own.users.includes(demo)) own.users.push(demo); }
  return [...rows.values()];
}
export const dueBy = (rows, days) => rows.filter(r => r.due !== null && r.days <= days).sort((a, b) => a.due.localeCompare(b.due) || b.users.length - a.users.length || a.id.localeCompare(b.id));

export function markdown(rows, on, days) {
  const list = dueBy(rows, days), out = [`# แหล่งที่ถึงรอบอ่านใหม่ภายใน ${iso(endOf(on) + days)}`, '', `คิด ณ ${on} จากไฟล์รอบข้อมูลของทุกเดโม ${rows.length} แหล่ง ถึงรอบ ${list.length} แหล่ง ในนี้เลยสองรอบแล้ว ${list.filter(r => r.late2).length} แหล่ง`];
  for (const [lane, words] of Object.entries(LANES)) {
    const part = list.filter(r => r.lane === lane); out.push('', `## ${words} (${part.length})`, '');
    if (!part.length) { out.push('ไม่มี'); continue; }
    out.push('| ถึงรอบ | แหล่ง | ข้อมูลถึง | อ่านเมื่อ | เดโมที่รอ | หน้าของแหล่ง |', '| --- | --- | --- | --- | --- | --- |', ...part.map(r => `| ${r.due}${r.late2 ? ' · เลยสองรอบ' : ''} | ${cell(r.th)} | ${cell(r.newest)} | ${cell(r.readOn)} | ${cell(r.users.join(' · '))} | ${cell(r.url)} |`));
  }
  return out.join('\n') + '\n';
}

function selfTest() {
  const docs = {a: {sources: [{id: 'm', th: 'รายเดือน', cycle: 'monthly', newest: '2026-10', readOn: '2026-12-02', lateAfterDays: 75, lane: 'B'}, {id: 'y', th: 'รายปี', cycle: 'yearly', newest: '2023', readOn: null, lateAfterDays: 550, lane: 'A'}, {id: 'u', th: 'ไม่บอกรอบ', cycle: 'unknown', newest: '2001', readOn: null, lateAfterDays: null, lane: 'C'}]},
    b: {sources: [{id: 'm2', th: 'ยืมมา', cycle: 'monthly', newest: null, readOn: null, lateAfterDays: 75, lane: 'B', of: {demo: 'a', source: 'm'}}]}};
  const rows = rowsOf(docs, '2026-12-26'), at = id => rows.find(r => r.id === id), bad = [];
  const is = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) bad.push(`${what}: ${JSON.stringify(got)} is not ${JSON.stringify(want)}`); };
  is('rows', rows.length, 3); is('month', [at('m').due, at('m').days, at('m').late2, at('m').users], ['2027-01-15', 20, false, ['a', 'b']]); is('year', [at('y').due, at('y').late2], ['2025-07-04', false]);
  is('two rounds', rowsOf(docs, '2027-01-05').find(r => r.id === 'y').late2, true); is('no round', at('u').due, null);
  is('by', dueBy(rows, 31).map(r => r.id), ['y', 'm']); is('nearer', dueBy(rows, 10).map(r => r.id), ['y']); is('columns', new Set(markdown(rows, '2026-12-26', 31).split('\n').filter(l => l.startsWith('|')).map(l => l.split('|').length)).size, 1);
  let stopped = false; try { rowsOf({b: docs.b}, '2026-12-26'); } catch { stopped = true; } is('an owner that is missing stops', stopped, true);
  console.log(`due-list self-test: ${bad.length ? bad.join('\n') : '9 questions, 0 failed'}`); return bad.length ? 1 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href) {
  const arg = (n, d) => { const i = process.argv.indexOf(n); return i < 0 ? d : process.argv[i + 1]; };
  if (process.argv.includes('--self-test')) process.exit(selfTest());
  const family = arg('--family'), now = new Date(), on = arg('--on', [now.getFullYear(), String(now.getMonth() + 1).padStart(2, '0'), String(now.getDate()).padStart(2, '0')].join('-')), days = Number(arg('--days', 31));
  if (!family || !existsSync(family)) { console.error('usage: node scripts/upkeep/due-list.mjs --family <folder that holds the demos side by side> [--on YYYY-MM-DD] [--days 31] [--json]'); process.exit(2); }
  const docs = {}; for (const d of readdirSync(family).sort()) { const f = join(family, d, 'data/freshness.json'); if (existsSync(f)) docs[d] = JSON.parse(readFileSync(f, 'utf8')); }
  const rows = rowsOf(docs, on); process.stdout.write(process.argv.includes('--json') ? JSON.stringify(dueBy(rows, days), null, 1) + '\n' : markdown(rows, on, days));
}
