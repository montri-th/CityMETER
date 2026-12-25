/**
 * The board of sources: reads data/freshness.json of every demo in ../demos.json when the page is opened, and works out the
 * state of each source with the demos' own rule (js/shell/freshness.js). Nothing is stored here: a demo that is released
 * with newer data changes the board by itself. A source a demo borrows from another (`of`) is counted at its owner, which
 * lists the demos that use it. A demo whose file cannot be read is named, never left out in silence.
 *
 *   ?lang=en          the English page
 *   ?state=late       only one state: late2 · late · soon · fresh · unknown
 */
const EN = new URLSearchParams(location.search).get('lang') === 'en', T = (th, en) => (EN ? en : th);
const ROOT = new URL('../../../', location.href), DAY = 86400000, SOON = 45;
const STATES = {late2: ['เลยสองรอบ', 'Two rounds late'], late: ['รอข้อมูลรอบใหม่', 'Waiting for the next round'], soon: [`ครบรอบใน ${SOON} วัน`, `Due within ${SOON} days`], fresh: ['อยู่ในรอบ', 'In its round'], unknown: ['แหล่งไม่บอกรอบ', 'No round stated']};
const LANES = {A: ['สคริปต์อ่านจากแหล่งได้', 'A script reads the source'], B: ['ผ่านชีตวิจัยของทีม', 'Through the team’s research sheet'], C: ['ต้องมีคนโหลดหรือขอสิทธิ์', 'A person loads it or asks for it']};
const $ = id => document.getElementById(id), esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const json = async url => { const r = await fetch(url, {cache: 'no-cache'}); if (!r.ok) throw new Error(`${r.status} ${url}`); return r.json(); };

if (EN) {
  document.documentElement.lang = 'en'; document.title = 'How far the data of each demo reaches · CityMETER';
  for (const el of document.querySelectorAll('[data-en]')) el.textContent = el.dataset.en;
  $('fb-find').placeholder = 'Find a source or a demo'; $('fb-find').setAttribute('aria-label', 'Find a source or a demo'); $('fb-count').setAttribute('aria-label', 'Show one state');
  $('fb-lang').textContent = 'ไทย'; $('fb-lang').lang = 'th'; $('fb-lang').href = '?lang=th';
}

const hub = await json(new URL('../demos.json', location.href)), demos = hub.demos, base = d => new URL(d.url).pathname.replace(/^\/|\/$/g, '');
const {stateOf, periodEnd} = await import(new URL(`${base(demos.find(d => d.path === 'bank') || demos[0])}/js/shell/freshness.js`, ROOT));
const {periodLabel, dateLabel} = await import(new URL(`${base(demos.find(d => d.path === 'bank') || demos[0])}/js/shell/trend.js`, ROOT));
const label = p => (p === null || p === undefined ? '–' : /^\d{4}-\d{2}-\d{2}$/.test(p) ? dateLabel(p, EN ? 'en' : 'th') : periodLabel(p, EN ? 'en' : 'th'));
const read = await Promise.all(demos.map(async d => { try { return {d, doc: await json(new URL(`${base(d)}/data/freshness.json`, ROOT))}; } catch { return {d, doc: null}; } }));

const today = new Date(), day = [today.getFullYear(), String(today.getMonth() + 1).padStart(2, '0'), String(today.getDate()).padStart(2, '0')].join('-'), rows = new Map(), silent = read.filter(r => !r.doc).map(r => r.d);
for (const {d, doc} of read) for (const s of doc?.sources || []) {
  if (s.of) continue;
  const st = stateOf(s, today), due = Number.isFinite(st.limit) && st.period ? new Date((periodEnd(st.period) + st.limit + 1) * DAY).toISOString().slice(0, 10) : null;
  const state = st.state === 'fresh' && st.limit - st.days <= SOON ? 'soon' : st.state;
  rows.set(`${d.path}/${s.id}`, {d, s, state, due, users: [d]});
}
for (const {d, doc} of read) for (const s of doc?.sources || []) if (s.of) { const [demo, id] = [s.of.demo ?? String(s.of).split('/')[0].split(':')[0], s.of.source ?? s.of.id ?? s.id]; const own = rows.get(`${demo}/${id}`) || rows.get(`${demo}/${s.id}`); if (own && !own.users.includes(d)) own.users.push(d); }

const order = Object.keys(STATES), all = [...rows.values()].sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state) || String(a.due || '9').localeCompare(String(b.due || '9')) || a.d.name.localeCompare(b.d.name));
const count = st => all.filter(r => r.state === st).length, bad = count('late') + count('late2');
let only = new URLSearchParams(location.search).get('state'); if (!STATES[only]) only = null;
$('fb-lead').textContent = T(`${all.length} แหล่งใน ${read.length - silent.length} เดโม · เลยรอบแล้ว ${bad} แหล่ง · จะครบรอบใน ${SOON} วัน ${count('soon')} แหล่ง · ณ ${dateLabel(day, 'th')}`,
  `${all.length} sources in ${read.length - silent.length} demos · ${bad} past their round · ${count('soon')} due within ${SOON} days · on ${dateLabel(day, 'en')}`)
  + (silent.length ? T(` · ยังไม่มีไฟล์รอบข้อมูล: ${silent.map(d => d.name).join(', ')}`, ` · no round file yet: ${silent.map(d => d.name).join(', ')}`) : '');

function draw() {
  $('fb-count').innerHTML = order.map(k => `<li><button type="button" data-only="${k}" aria-pressed="${only === k}"><b>${count(k)}</b> ${esc(STATES[k][EN ? 1 : 0])}</button></li>`).join('');
  const q = $('fb-find').value.trim().toLowerCase();
  const list = all.filter(r => (!only || r.state === only) && (!q || [r.s.th, r.s.en, ...r.users.map(d => d.name)].join(' ').toLowerCase().includes(q)));
  $('fb-shown').textContent = T(`แสดง ${list.length} จาก ${all.length} แหล่ง`, `${list.length} of ${all.length} sources`);
  const cell = (label, html, cls = '') => `<td data-label="${esc(label)}"${cls ? ` class="${cls}"` : ''}><span>${html}</span></td>`;
  $('fb-rows').innerHTML = list.map(r => `<tr><td><span class="fb-src">${esc(EN ? r.s.en : r.s.th)}</span><span class="fb-more">${r.users.slice(0, 6).map(d => `<a href="${esc(EN && d.urlEn ? d.urlEn : d.url)}">${esc(d.name)}</a>`).join(' · ')}${r.users.length > 6 ? T(` และอีก ${r.users.length - 6} เดโม`, ` and ${r.users.length - 6} more demos`) : ''}</span></td>`
    + cell(T('สถานะ', 'State'), `<span class="fb-state" data-state="${r.state}"><i aria-hidden="true"></i>${esc(STATES[r.state][EN ? 1 : 0])}</span>`)
    + cell(T('ข้อมูลถึง', 'Data up to'), esc(label(r.s.newest)), 'num') + cell(T('อ่านเมื่อ', 'Read on'), esc(label(r.s.readOn)), 'num') + cell(T('ถึงรอบอ่านใหม่', 'Next round due'), esc(label(r.due)), 'num')
    + cell(T('รอบใหม่มาทางไหน', 'How the next round comes'), esc(LANES[r.s.lane]?.[EN ? 1 : 0] || '–')) + '</tr>').join('');
}
$('fb-count').addEventListener('click', e => { const b = e.target.closest('[data-only]'); if (!b) return; only = only === b.dataset.only ? null : b.dataset.only; draw(); document.querySelector(`[data-only="${b.dataset.only}"]`)?.focus(); });
$('fb-find').addEventListener('input', draw);
draw();
document.documentElement.dataset.board = 'ready';
