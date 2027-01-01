#!/usr/bin/env node
/**
 * Checks data/freshness.json of the demos (citymeter-freshness/1, docs/upkeep/freshness.schema.json).
 *
 *   node scripts/check-freshness.mjs <folder of a demo>… [--family <folder that holds the demos side by side>]
 *   node scripts/check-freshness.mjs --self-test
 *
 * The file says, for every source of a demo, how often it is published, the newest period the demo holds and the day it was read.
 * This check does not believe it: every date is read again from the demo's own data, at the place the source names in `from`, and must
 * be the same. So a guessed date, a build date and the end of a chart's axis all fail. It also holds that
 *   · a rhythm is one of the seven, with the family's number of days or a `why`, and stands in the words `from.cycle` quotes from the
 *     demo's method, from the method of the demo it came from, or from the ledger of this hub (docs/time-series/plan.json);
 *   · every data file the page reads has a source that speaks for it (`from`, `files`, a trend measure in `uses`) or a reason in `noFigures`;
 *   · every part named in `uses` stands in the page, and a series of another demo (`of`) names a source of that demo and no date of its own;
 *   · no address but a public page, no private file, no mail address, no telephone number.
 * Where the demo carries js/shell/freshness.js, that module must accept the file as well.
 *
 * A place is `file#path|filter|…`: path `a.b` · `[3]` · `[-1]` · `[*]` · `.*` · `[id=X]`, with `?` after a step that may be absent;
 * filters measured[:part] (the last period that was measured) · max · min · be (Buddhist year) · date (the first date written in a text)
 * · fyq (“FY2568 Q3”) · /regex/ (its first group).
 * --self-test runs docs/upkeep/fixtures: the good file must pass, each bad one must fail with the message it names in `$expect`.
 */
import {existsSync, readFileSync, readdirSync, realpathSync, statSync} from 'node:fs';
import {basename, dirname, join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const FIXTURES = join(ROOT, 'docs/upkeep/fixtures');
export const LATE_AFTER = Object.freeze({daily: 3, monthly: 75, quarterly: 200, yearly: 550, round: 365, event: null, unknown: null});
const FIELDS = ['id', 'th', 'en', 'cycle', 'newest', 'readOn', 'lateAfterDays', 'lane', 'uses', 'concludes', 'why', 'url', 'from', 'files', 'of'];
const PERIOD = /^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?)?$/, STANDING = ['count', 'map', 'answer', 'ranking', 'place'];
const PART = /^(?:(rule|pressed|pf|hs):|([a-z-]+)=)?([A-Za-z][\w-]*)(\*)?$/, RHYTHM = {MONTH: 'monthly', YEAR: 'yearly'};
const MADE_HERE = /\.(built|builtOn|builtAt|generatedAt|publishedAt|preparedOn)$/;                  // the day a file was made is no date of its source
const PRIVATE = [[/docs\.google|drive\.google|spreadsheets\/d\/|chatgpt\.com|claude\.ai\/|\/api\//i, 'a private or production address'], [/[\w.+-]+@[\w-]+\.[a-z]{2,}/i, 'a mail address'],
  [/(?<![\d-])0[2-9]\d?[- ]\d{3}[- ]\d{3,4}(?!\d)/, 'a telephone number'], [/(?<![\w-])[\w-]{40,}(?![\w-])/, 'something that looks like the id of a private file']];
const isObj = v => v && typeof v === 'object' && !Array.isArray(v), words = v => typeof v === 'string' && v.trim().length > 0;
const MONTHS = {'ม.ค.': 1, 'ก.พ.': 2, 'มี.ค.': 3, 'เม.ย.': 4, 'พ.ค.': 5, 'มิ.ย.': 6, 'ก.ค.': 7, 'ส.ค.': 8, 'ก.ย.': 9, 'ต.ค.': 10, 'พ.ย.': 11, 'ธ.ค.': 12,
  Jan: 1, Feb: 2, Mar: 3, Apr: 4, May: 5, Jun: 6, Jul: 7, Aug: 8, Sep: 9, Oct: 10, Nov: 11, Dec: 12};
const WRITTEN = new RegExp(`(?:(\\d{1,2}) )?(${Object.keys(MONTHS).map(m => m.replace(/\./g, '\\.')).join('|')})[a-z]* (\\d{4})`);
const two = n => String(n).padStart(2, '0'), empty = v => v === null || v === undefined || v === '' || v === -1 || v === '-1';

class Gone extends Error {}
const need = (ok, msg) => { if (!ok) throw new Gone(msg); return ok; };

function select(doc, path) {
  let values = [doc], i = 0;
  const step = /(?:\.?(\*|[A-Za-z0-9_-]+)|\[(-?\d+|\*)\]|\[([A-Za-z]+)=([^\]]+)\])(\?)?/y;
  while (i < path.length) {
    step.lastIndex = i;
    const m = need(step.exec(path), `cannot read the path at “${path.slice(i)}”`), [, key, index, field, wanted, maybe] = m;
    i = step.lastIndex;
    values = values.flatMap(v => {
      if (key === '*' || index === '*') { need(v && typeof v === 'object', 'nothing to go through there'); return Object.values(v); }
      if (key !== undefined) { need(maybe || (isObj(v) && Object.hasOwn(v, key)), `no “${key}” there`); return isObj(v) && Object.hasOwn(v, key) ? [v[key]] : []; }
      if (index !== undefined) { const at = Array.isArray(v) ? v.at(+index) : undefined; need(maybe || at !== undefined, `no element ${index} there`); return at === undefined ? [] : [at]; }
      const hit = (Array.isArray(v) ? v : []).find(x => isObj(x) && String(x[field]) === wanted);
      need(hit || maybe, `no element with ${field}=${wanted}`);
      return hit ? [hit] : [];
    });
  }
  return values;
}

const FILTERS = {
  max: v => { const c = v.filter(x => !empty(x)).map(String).sort(); need(c.length, 'nothing to compare'); return [c.at(-1)]; },
  min: v => { const c = v.filter(x => !empty(x)).map(String).sort(); need(c.length, 'nothing to compare'); return [c[0]]; },
  be: v => v.flatMap(x => { const m = /^(2[45]\d\d)/.exec(String(x)); need(m || empty(x), `“${x}” is no Buddhist year`); return m ? [String(m[1] - 543)] : []; }),
  date: v => v.map(x => { const m = need(WRITTEN.exec(String(x)), `no date in “${String(x).slice(0, 60)}”`), y = +m[3]; return `${y > 2400 ? y - 543 : y}-${two(MONTHS[m[2]])}${m[1] ? `-${two(+m[1])}` : ''}`; }),
  fyq: v => v.map(x => { const m = need(/FY(2\d{3}) Q([1-4])/.exec(String(x)), 'no fiscal quarter there'), y = m[1] - 543, q = +m[2]; return q === 1 ? `${y - 1}-12` : `${y}-${two(3 * (q - 1))}`; }),
  measured: (v, part) => { const p = v.flatMap(rows => rows.filter(r => ['measured', 'measured_zero'].includes(r[2]) && (!part || r[3] === part)).map(r => r[0])).sort(); need(p.length, 'no measured period'); return [p.at(-1)]; },
};

/** The one value a place names, as the page's file must hold it. */
export function readPlace(json, ref, {raw = false} = {}) {
  const cut = ref.indexOf('#'), file = ref.slice(0, cut), [path, ...filters] = ref.slice(cut + 1).split('|');
  need(cut > 0, `“${ref}” names no file and place`);
  let values = select(json(file), path);
  for (const f of filters) {
    const [name, part] = f.split(':');
    if (/^\/.*\/$/s.test(f)) values = values.map(x => need(new RegExp(f.slice(1, -1)).exec(String(x)), `“${String(x).slice(0, 60)}” does not hold ${f}`)[1]);
    else values = need(FILTERS[name], `unknown filter ${f}`)(values, part);
  }
  const seen = [...new Set(values.filter(v => v !== null && v !== undefined && v !== '').map(String))];
  need(seen.length === 1, `${ref} gives ${seen.length} answers`);
  return raw || !/^\d{4}-\d{2}-\d{2}[T ]/.test(seen[0]) ? seen[0] : seen[0].slice(0, 10);
}

/** What the check can see of a demo: its folder, the folders beside it and this hub. */
export function demoAt(root, {family = null} = {}) {
  const docs = new Map();
  const json = file => { need(existsSync(join(root, file)), `${file} is not there`); if (!docs.has(file)) docs.set(file, JSON.parse(readFileSync(join(root, file), 'utf8'))); return docs.get(file); };
  const text = f => (existsSync(f) && statSync(f).isFile() ? readFileSync(f, 'utf8') : null);
  const scripts = existsSync(join(root, 'js')) ? readdirSync(join(root, 'js')).filter(f => f.endsWith('.js')).map(f => readFileSync(join(root, 'js', f), 'utf8')) : [];
  const packs = existsSync(join(root, 'data/trend')) ? readdirSync(join(root, 'data/trend')).filter(f => f.endsWith('-pack') && existsSync(join(root, 'data/trend', f, 'TH.json'))) : [];
  return {root, json, scripts, packed: new Set(packs.flatMap(f => Object.keys(json(`data/trend/${f}/TH.json`).docs || {}))), has: file => existsSync(join(root, file)), page: [...scripts, text(join(root, 'index.html')) || ''].join('\n'),
    document(name) {
      if (name.startsWith('hub:')) return text(join(ROOT, name.slice(4)));
      const [demo, file] = name.includes(':') ? name.split(':') : [null, name];
      return demo ? (family ? text(join(family, demo, file)) ?? undefined : undefined) : text(join(root, file));
    },
    sibling: demo => { const f = family && join(family, demo, 'data/freshness.json'); return f && existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : undefined; }};
}

/** The data files the page's own code names, with `*` for the part it fills in. */
function reads(scripts) {
  const out = new Set();
  for (const s of scripts) {
    const code = s.replace(/\/\*[\s\S]*?\*\//g, ' ').replace(/(^|\s)\/\/.*$/gm, ' ');
    for (const m of code.matchAll(/(?<![./\w])data\/[A-Za-z0-9_./${}()[\]?:'" -]*?(?:\.geojson|\.json|\.bin\.gz)|(?<=`)data\/[A-Za-z0-9_-]+\/(?=\$\{)/g)) {
      const name = m[0].replace(/\$\{[^}]*\}+\)?/g, '*');
      if (!/[ '"]/.test(name)) out.add(name.endsWith('/') ? `${name}*` : name);
    }
  }
  return [...out].sort();
}
const like = (name, pattern) => new RegExp(`^${pattern.split('*').map(x => x.replace(/[.+?^${}()|[\]\\]/g, '\\$&')).join('.*')}$`).test(name);

/** Validates one file against the demo it belongs to; returns a list of messages, each naming the source. */
export function checkFreshness(doc, demo) {
  const errors = [], notes = [], err = (where, msg) => errors.push(`${where}: ${msg}`);
  if (!isObj(doc)) return {errors: ['(file): not a JSON object'], notes};
  for (const k of Object.keys(doc)) if (!['schema', 'demo', 'builtOn', 'sources', 'noFigures'].includes(k)) err(k, 'unknown field');
  if (doc.schema !== 'citymeter-freshness/1') err('schema', 'must be "citymeter-freshness/1"');
  if (!words(doc.demo) || !/^\d{4}-\d{2}-\d{2}$/.test(doc.builtOn || '')) err('(file)', 'needs demo and builtOn');
  if (!Array.isArray(doc.sources) || !doc.sources.length) { err('sources', 'missing'); return {errors, notes}; }
  for (const [pattern, what] of PRIVATE) { const m = pattern.exec(JSON.stringify(doc)); if (m) err('(file)', `holds ${what}: ${m[0].slice(0, 24)}…`); }
  const ids = new Set(), spoken = new Set(), horizon = `${+String(doc.builtOn).slice(0, 4) + 1}-12-31`;
  for (const s of doc.sources) {
    const at = s?.id || '(source)';
    if (!isObj(s)) { err(at, 'not an object'); continue; }
    for (const k of Object.keys(s)) if (!FIELDS.includes(k)) err(`${at}.${k}`, 'unknown field');
    if (!/^[a-z0-9][a-z0-9-]*$/.test(s.id || '') || ids.has(s.id)) err(at, 'needs an id of its own'); ids.add(s.id);
    if (!words(s.th) || !/[\u0E00-\u0E7F]/.test(s.th) || !words(s.en) || /[\u0E00-\u0E7F]/.test(s.en)) err(at, 'needs its name in Thai and in English');
    if (!Object.hasOwn(LATE_AFTER, s.cycle)) { err(`${at}.cycle`, `must be one of ${Object.keys(LATE_AFTER).join(' ')}`); continue; }
    if (s.lateAfterDays !== LATE_AFTER[s.cycle] && !words(s.why)) err(`${at}.lateAfterDays`, `is not the ${LATE_AFTER[s.cycle]} days of “${s.cycle}”: say why`);
    if (!/^[ABC]$/.test(s.lane || '')) err(`${at}.lane`, 'must be A (a script reads the source), B (it lives in the research sheet) or C (a person or a permission)');
    if (s.url !== undefined && !/^https?:\/\//.test(s.url)) err(`${at}.url`, 'must be a public page');
    if (!Array.isArray(s.uses)) err(`${at}.uses`, 'missing');
    for (const part of [...(s.uses || []), ...(s.concludes || [])]) {
      if (STANDING.includes(part)) continue;
      const m = PART.exec(part), word = m?.[3], page = demo.page;
      const known = m && (m[1] === 'rule' ? demo.has('data/lens-cards.json') && demo.json('data/lens-cards.json').rules.some(r => r.id === word) : m[1] === 'hs' ? demo.has('data/lens-cards.json') && Object.hasOwn(demo.json('data/lens-cards.json').labels, part) : m[1] === 'pf' ? page.includes('pf-block') && (!demo.has('data/context/province-figures.json') || demo.json('data/context/province-figures.json').measures.some(x => x.id === word)) : m[2] ? page.includes(`data-${m[2]}=`) && (m[4] || page.includes(word))
        : new RegExp(`(?<![\\w-])${word}(?![\\w-])`).test(page) || (word.startsWith('metric-') && page.includes(`'${word.slice(7)}'`)) || demo.has(`data/trend/${word}.json`) || demo.packed.has(word) || Boolean(s.of));
      if (!known) err(`${at}.uses`, `the page has no part “${part}”`);
      if (!s.of) spoken.add(`data/trend/${part}.json`);
    }
    for (const f of s.files || []) spoken.add(f);
    if (s.of) {
      if (s.newest !== null || s.readOn !== null) err(at, 'is read from another demo: that demo’s file holds its dates');
      const theirs = demo.sibling(s.of.demo);
      if (!theirs) notes.push(`${at}: ${s.of.demo} is not beside this demo (--family), so its source was not looked up`);
      else if (!theirs.sources.some(x => x.id === s.of.source && !x.of)) err(`${at}.of`, `${s.of.demo} names no source ${s.of.source}`);
      continue;
    }
    for (const key of ['newest', 'readOn']) {
      const place = s.from?.[key];
      if (s[key] === null) { if (place) err(`${at}.${key}`, 'is null and names a place'); continue; }
      if (typeof s[key] !== 'string' || !PERIOD.test(s[key])) { err(`${at}.${key}`, 'must be a year, a month, a day or null'); continue; }
      if (s[key] > horizon) err(`${at}.${key}`, `${s[key]} is more than a year ahead`);
      if (!place) { err(`${at}.${key}`, 'names no place in the demo’s data (from): a date nobody can find is a guess'); continue; }
      spoken.add(place.split('#')[0]);
      const path = place.slice(place.indexOf('#') + 1).split('|')[0];
      if (key === 'newest' && MADE_HERE.test(`.${path}`)) err(`${at}.newest`, 'is the day a file was made, not a date of the source');
      if (key === 'newest' && /(^|\.)time\.end$/.test(path)) err(`${at}.newest`, 'is the end of the axis, not the last period that was measured');
      try { const found = readPlace(demo.json, place); if (found !== s[key]) err(`${at}.${key}`, `says ${s[key]}, the demo’s data says ${found}`); } catch (e) { if (!(e instanceof Gone)) throw e; err(`${at}.${key}`, e.message); }
    }
    const said = s.from?.cycle;
    if (s.cycle === 'unknown') { if (said) err(`${at}.cycle`, 'an unknown rhythm quotes no document'); continue; }
    if (!words(said)) { err(`${at}.cycle`, `says “${s.cycle}” and quotes no document that says so (from.cycle)`); continue; }
    const quote = /^([^“#]+): “([\s\S]+)”$/.exec(said), field = /^([^#]+)#(\S+) = (\S+)$/.exec(said), text = demo.document((quote || field || [])[1] || '');
    if (!quote && !field) err(`${at}.cycle`, 'from.cycle must read: document: “words”, or document#path = value');
    else if (text === undefined) notes.push(`${at}: ${(quote || field)[1]} is not beside this demo (--family), so its words were not looked up`);
    else if (text === null) err(`${at}.cycle`, `${(quote || field)[1]} is not there`);
    else if (quote && !text.split(/\s+/).join(' ').includes(quote[2])) err(`${at}.cycle`, `${quote[1]} does not say “${quote[2]}”`);
    else if (field) { let value = null; try { value = select(JSON.parse(text), field[2])[0]; } catch { /* said below */ } if (value !== field[3] || RHYTHM[value] !== s.cycle) err(`${at}.cycle`, `${field[1]} says “${value}”`); }
  }
  for (const f of reads(demo.scripts)) if (![...spoken, ...Object.keys(doc.noFigures || {})].some(t => f === t || like(f, t) || like(t, f))) err('(file)', `the page reads ${f}, and no source speaks for it`);
  return {errors, notes};
}

/** The page's own module on the same file. */
async function moduleSays(root, doc) {
  const f = join(root, 'js/shell/freshness.js');
  if (!existsSync(f)) return [];
  const {validFreshness, createFreshness} = await import(pathToFileURL(f).href);
  return validFreshness(doc) && createFreshness(doc) ? [] : ['js/shell/freshness.js: refuses the file'];
}

async function selfTest() {
  const demo = demoAt(join(FIXTURES, 'demo'), {family: FIXTURES}), fails = [];
  const good = JSON.parse(readFileSync(join(FIXTURES, 'demo/data/freshness.json'), 'utf8')), {errors} = checkFreshness(good, demo);
  if (errors.length) fails.push(`the good file: ${errors.join(' | ')}`);
  const bad = readdirSync(FIXTURES).filter(f => /^bad-.*\.json$/.test(f)).sort();
  for (const f of bad) {
    const {$expect, $change, ...rest} = JSON.parse(readFileSync(join(FIXTURES, f), 'utf8'));
    if (Object.keys(rest).length) fails.push(`${f}: only $expect and $change belong here`);
    const doc = structuredClone(good);
    for (const [id, change] of Object.entries($change)) { const s = id === '(file)' ? doc : doc.sources.find(x => x.id === id); for (const [k, v] of Object.entries(change)) if (v === '$delete') delete s[k]; else s[k] = v; }
    const got = checkFreshness(doc, demo).errors;
    if (!got.some(e => e.includes($expect))) fails.push(`${f}: expected “${$expect}”, got ${got.join(' | ') || 'no error'}`);
  }
  for (const f of fails) console.log(`FAIL  ${f}`);
  console.log(`check-freshness self-test: 1 good file, ${bad.length} bad ones, ${fails.length} failed`);
  return fails.length === 0;
}

const main = process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url));
if (main) {
  const args = process.argv.slice(2);
  if (args.includes('--self-test')) process.exit(await selfTest() ? 0 : 1);
  const i = args.indexOf('--family'), family = i >= 0 ? resolve(args[i + 1]) : null, folders = args.filter((a, k) => k !== i && k !== (i < 0 ? -1 : i + 1));
  if (!folders.length) { console.error('usage: node scripts/check-freshness.mjs <folder of a demo>… [--family <folder>] | --self-test'); process.exit(2); }
  let bad = 0;
  for (const folder of folders) {
    const root = resolve(folder), file = join(root, 'data/freshness.json');
    let errors = [`data/freshness.json is not there`], notes = [];
    if (existsSync(file)) { const doc = JSON.parse(readFileSync(file, 'utf8')); ({errors, notes} = checkFreshness(doc, demoAt(root, {family}))); errors.push(...await moduleSays(root, doc)); }
    bad += errors.length > 0;
    console.log(`${errors.length ? 'FAIL' : 'ok  '} ${basename(root)}${notes.length ? ` (${notes.length} not looked up: no --family)` : ''}`);
    for (const e of errors.slice(0, 20)) console.log(`       ${e}`);
  }
  process.exit(bad ? 1 : 0);
}
