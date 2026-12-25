#!/usr/bin/env node
/**
 * Checks citymeter-trend/1 files (docs/time-series/trend.schema.json, plan.json task TS-01).
 *
 *   node scripts/check-trend.mjs <file.json>… [--areas <area-index.json>]
 *   node scripts/check-trend.mjs --self-test
 *
 * Beyond the structure of the schema it holds the rules of the plan (section 4.4, LDS EVID-05):
 * every point has a state; a measured value is a number other than zero, a measured zero is 0, and every other state
 * carries no number (missing is never zero); periods follow the grain and stay inside the file's time; one point per
 * period (and part); not_yet only after the last measured point; segments of one definition never overlap and every
 * point falls in one; parents are areas of the same file; and, with --areas, every area is in the demo's area index.
 * A stock (`measure.stock`, citymeter-shell 0.7.2) is read by its 12-month averages; an S3 measure is never a stock.
 * A source may carry its English name (`source.nameEn`, optional): a non-empty string when given.
 * --self-test runs the fixtures: the good ones must pass, each bad one must fail with the message it names in `$expect`.
 */
import {readFileSync, readdirSync, realpathSync} from 'node:fs';
import {join, dirname, basename} from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const FIXTURES = join(ROOT, 'docs/time-series/fixtures');
const STATES = ['measured', 'measured_zero', 'no_data', 'out_of_scope', 'suppressed', 'not_yet'];
const KINDS = ['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7'];
const LEVELS = ['country', 'province', 'D', 'S', 'M', 'L'];
const CHARTS = ['line', 'bars', 'inout', 'season', 'events'];
const RULES = {'yearly-first-last': 'year', 'monthly-12v12': 'month', none: null};
const AT = /^(TH|[A-Z]{2,4}(\/[A-Z]\/[0-9A-Za-z-]+)*)$/;
const YEAR = /^\d{4}$/;
const MONTH = /^\d{4}-(0[1-9]|1[0-2])$/;

const isObj = v => v && typeof v === 'object' && !Array.isArray(v);
const periodRe = grain => (grain === 'month' ? MONTH : YEAR);

/** Validates one parsed document; returns a list of messages, each naming where the problem is. */
export function checkTrend(doc, {areas = null} = {}) {
  const errors = [];
  const err = (where, msg) => errors.push(`${where}: ${msg}`);
  if (!isObj(doc)) return ['(file): not a JSON object'];
  const allowed = new Set(['schema', 'measure', 'source', 'time', 'boundary', 'segments', 'areas', 'parents', 'display', 'direction', 'notes']);
  for (const k of Object.keys(doc)) if (!allowed.has(k)) err(k, 'unknown field');
  if (doc.schema !== 'citymeter-trend/1') err('schema', 'must be "citymeter-trend/1"');

  const m = doc.measure;
  if (!isObj(m)) err('measure', 'missing');
  else {
    for (const k of ['id', 'th', 'en', 'unit']) if (typeof m[k] !== 'string' || !m[k]) err(`measure.${k}`, 'missing');
    if (!KINDS.includes(m.kind)) err('measure.kind', `must be one of ${KINDS.join(' ')}`);
    if (typeof m.additive !== 'boolean') err('measure.additive', 'must be true or false');
    if (m.stock !== undefined && typeof m.stock !== 'boolean') err('measure.stock', 'must be true or false when given');
    if (m.stock === true && m.kind === 'S3') err('measure.stock', 'an S3 measure counts flows, never a stock');
    if (m.parts !== undefined) {
      if (!Array.isArray(m.parts) || m.parts.length < 2) err('measure.parts', 'at least two parts');
      else m.parts.forEach((p, i) => { if (!isObj(p) || !p.id || !p.th || !p.en) err(`measure.parts[${i}]`, 'needs id, th and en'); });
    }
    if ((m.kind === 'S3') !== Array.isArray(m.parts)) err('measure.parts', 'an S3 measure has parts, and only an S3 measure');
  }
  const parts = Array.isArray(m?.parts) ? new Set(m.parts.map(p => p.id)) : null;

  const s = doc.source;
  if (!isObj(s)) err('source', 'missing');
  else {
    if (typeof s.name !== 'string' || !s.name) err('source.name', 'missing');
    if (s.nameEn !== undefined && (typeof s.nameEn !== 'string' || !s.nameEn)) err('source.nameEn', 'must be a non-empty string when given');
    if (!/^[0-9a-f]{64}$/.test(s.sha256 || '')) err('source.sha256', 'must be the 64-hex SHA-256 of the raw response or file read');
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?[+-]\d{2}:\d{2}$/.test(s.retrievedAt || '')) err('source.retrievedAt', 'must be an ISO time with its offset');
    if (s.url !== undefined && !/^https:\/\//.test(s.url)) err('source.url', 'must be https');
    if (!s.endpoint && !s.file) err('source', 'names the endpoint or the file it read');
    if (s.endpoint && /^https?:|\/\/|\./.test(s.endpoint.split('/')[0])) err('source.endpoint', 'a route without its host');
    if (s.reads !== undefined) {
      if (!Array.isArray(s.reads)) err('source.reads', 'a list of reads');
      else s.reads.forEach((r, i) => {
        if (!/^[0-9a-f]{64}$/.test(r?.sha256 || '')) err(`source.reads[${i}].sha256`, 'must be a 64-hex SHA-256');
        if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?[+-]\d{2}:\d{2}$/.test(r?.retrievedAt || '')) err(`source.reads[${i}].retrievedAt`, 'must be an ISO time with its offset');
        if (!r?.endpoint && !r?.file) err(`source.reads[${i}]`, 'names the endpoint or the file it read');
      });
    }
  }

  const t = doc.time;
  let grain = null;
  if (!isObj(t)) err('time', 'missing');
  else {
    if (!['YEAR', 'MONTH', 'CUSTOM'].includes(t.mode)) err('time.mode', 'must be YEAR, MONTH or CUSTOM');
    if (!['year', 'month'].includes(t.grain)) err('time.grain', 'must be year or month');
    else grain = t.grain;
    if (grain) {
      const re = periodRe(grain);
      for (const k of ['start', 'end']) if (!re.test(t[k] || '')) err(`time.${k}`, `must be ${grain === 'month' ? 'yyyy-mm' : 'yyyy'}`);
      if (t.start > t.end) err('time', 'start is after end');
      if (t.preliminaryFrom != null && (!re.test(t.preliminaryFrom) || t.preliminaryFrom < t.start || t.preliminaryFrom > t.end)) err('time.preliminaryFrom', 'must be a period inside start–end');
    }
  }

  const b = doc.boundary;
  if (!isObj(b)) err('boundary', 'missing');
  else {
    if (!LEVELS.includes(b.level)) err('boundary.level', `must be one of ${LEVELS.join(' ')}`);
    if (typeof b.version !== 'string' || !b.version) err('boundary.version', 'missing');
  }

  const segs = Array.isArray(doc.segments) ? doc.segments : [];
  if (!segs.length) err('segments', 'at least one segment');
  const ids = new Set();
  segs.forEach((g, i) => {
    const where = `segments[${i}]${g?.id ? ` (${g.id})` : ''}`;
    if (!isObj(g)) return err(where, 'not an object');
    if (!g.id) err(where, 'missing id');
    else if (ids.has(g.id)) err(where, 'duplicate id'); else ids.add(g.id);
    if (!g.definition) err(where, 'missing definition');
    if (g.definitionEn !== undefined && (typeof g.definitionEn !== 'string' || !g.definitionEn)) err(where, 'definitionEn must be a non-empty string when given');
    if (grain && (!periodRe(grain).test(g.from || '') || !periodRe(grain).test(g.to || ''))) err(where, `from and to must be ${grain === 'month' ? 'yyyy-mm' : 'yyyy'}`);
    if (g.from > g.to) err(where, 'from is after to');
  });
  const sorted = [...segs].filter(isObj).sort((a, b2) => String(a.from).localeCompare(String(b2.from)));
  for (let i = 1; i < sorted.length; i++) {
    if (sorted[i].from <= sorted[i - 1].to) err(`segments (${sorted[i - 1].id} · ${sorted[i].id})`, 'overlap: one period would belong to two definitions');
  }
  const segmentOf = p => sorted.find(g => g.from <= p && p <= g.to);

  const A = doc.areas;
  if (!isObj(A) || !Object.keys(A).length) err('areas', 'at least one area');
  let points = 0;
  for (const [at, list] of Object.entries(isObj(A) ? A : {})) {
    const base = `areas.${at}`;
    if (!AT.test(at)) err(base, 'not an area address (TH, a province code, or a demo `at` path)');
    if (areas && AT.test(at) && !areas.has(at)) err(base, 'not in the demo\'s area index');
    if (!Array.isArray(list)) { err(base, 'must be a list of points'); continue; }
    const seen = new Set();
    const lastMeasured = new Map();
    list.forEach((pt, i) => {
      points++;
      const where = `${base}[${i}]${Array.isArray(pt) && typeof pt[0] === 'string' ? ` (${pt[0]}${parts && pt[3] ? ` · ${pt[3]}` : ''})` : ''}`;
      if (!Array.isArray(pt) || pt.length < 3 || pt.length > 4) return err(where, 'a point is [period, value, state] (and its part for an S3 measure)');
      const [p, v, st, part] = pt;
      if (grain && !periodRe(grain).test(p)) err(where, `period must be ${grain === 'month' ? 'yyyy-mm' : 'yyyy'}`);
      if (t && grain && (p < t.start || p > t.end)) err(where, `outside time ${t.start}–${t.end}`);
      if (!STATES.includes(st)) err(where, `state must be one of ${STATES.join(' ')}`);
      if (st === 'measured' && !(typeof v === 'number' && Number.isFinite(v))) err(where, 'a measured point carries a number');
      if (st === 'measured' && v === 0) err(where, 'a measured 0 is state measured_zero');
      if (st === 'measured_zero' && v !== 0) err(where, 'measured_zero carries the number 0');
      if (STATES.includes(st) && !['measured', 'measured_zero'].includes(st) && v !== null) err(where, `${st} must not carry a number (missing is never zero)`);
      if (parts) {
        if (!parts.has(part)) err(where, `part must be one of ${[...parts].join(' ')}`);
      } else if (pt.length === 4) err(where, 'a part is only for an S3 measure with measure.parts');
      const key = `${p}|${part ?? ''}`;
      if (seen.has(key)) err(where, 'a second point for the same period'); else seen.add(key);
      if (st === 'measured' || st === 'measured_zero') {
        const k = part ?? '';
        if (!lastMeasured.has(k) || lastMeasured.get(k) < p) lastMeasured.set(k, p);
      }
      if (segs.length && typeof p === 'string' && !segmentOf(p)) err(where, 'falls in no segment');
    });
    list.forEach((pt, i) => {
      if (Array.isArray(pt) && pt[2] === 'not_yet') {
        const last = lastMeasured.get(pt[3] ?? '');
        if (last && pt[0] < last) err(`${base}[${i}] (${pt[0]})`, `not_yet before the last measured period ${last}`);
      }
    });
  }

  if (doc.parents !== undefined) {
    if (!isObj(doc.parents)) err('parents', 'must be an object');
    else for (const [child, parent] of Object.entries(doc.parents)) {
      if (!A?.[child]) err(`parents.${child}`, 'not an area of this file');
      if (!A?.[parent]) err(`parents.${child}`, `parent ${parent} is not an area of this file`);
    }
  }

  const d = doc.display;
  if (!isObj(d)) err('display', 'missing');
  else {
    if (!CHARTS.includes(d.chart)) err('display.chart', `must be one of ${CHARTS.join(' ')}`);
    if (d.table !== true) err('display.table', 'every chart has a table to read instead');
    if (d.chart === 'inout' && !parts) err('display.chart', 'inout needs measure.parts');
    if (d.transform !== undefined && !['none', 'index'].includes(d.transform)) err('display.transform', 'must be none or index');
  }

  const r = doc.direction;
  if (!isObj(r)) err('direction', 'missing');
  else {
    if (!(r.rule in RULES)) err('direction.rule', `must be one of ${Object.keys(RULES).join(' ')}`);
    else if (RULES[r.rule] && grain && RULES[r.rule] !== grain) err('direction.rule', `${r.rule} needs ${RULES[r.rule]} periods`);
    if (!(typeof r.flatPct === 'number' && r.flatPct >= 0 && r.flatPct <= 20)) err('direction.flatPct', 'a percentage from 0 to 20');
    if (r.consistency !== undefined && JSON.stringify(r.consistency) !== '[80,60]') err('direction.consistency', 'the thresholds of plan 4.4 are [80, 60]');
  }
  if (doc.notes !== undefined && !(Array.isArray(doc.notes) && doc.notes.every(n => typeof n === 'string'))) err('notes', 'a list of strings');
  return errors.length ? errors : (points ? [] : ['areas: no point at all']);
}

/** Area index of a demo (data/area-index.json shape) or the fixture sample → a Set of `at` addresses plus TH. */
export function loadAreas(path) {
  const idx = JSON.parse(readFileSync(path, 'utf8'));
  const set = new Set(['TH']);
  for (const p of idx.provinces || []) set.add(p.id);
  const a = idx.areas || {};
  (a.id || []).forEach((id, i) => set.add(`${a.province[i]}/D/${id}`));
  return set;
}

function run(files, areasPath) {
  const areas = areasPath ? loadAreas(areasPath) : null;
  let bad = 0;
  for (const f of files) {
    let doc;
    try { doc = JSON.parse(readFileSync(f, 'utf8')); } catch (e) { console.log(`FAIL ${f}\n  (file): ${e.message}`); bad++; continue; }
    const errors = checkTrend(doc, {areas});
    if (errors.length) { bad++; console.log(`FAIL ${f}`); for (const e of errors) console.log(`  ${e}`); }
    else console.log(`OK   ${f} · ${Object.keys(doc.areas).length} areas · ${Object.values(doc.areas).reduce((n, l) => n + l.length, 0)} points`);
  }
  return bad;
}

function selfTest() {
  const areasPath = join(FIXTURES, 'areas/sample.json');
  const areas = loadAreas(areasPath);
  const good = readdirSync(FIXTURES).filter(f => f.endsWith('.json')).map(f => join(FIXTURES, f));
  const badDir = join(FIXTURES, 'bad');
  const badFiles = readdirSync(badDir).filter(f => f.endsWith('.json')).map(f => join(badDir, f));
  let failures = 0;
  for (const f of good) {
    const errors = checkTrend(JSON.parse(readFileSync(f, 'utf8')), {areas});
    if (errors.length) { failures++; console.log(`FAIL good fixture ${basename(f)}\n  ${errors.join('\n  ')}`); }
    else console.log(`PASS good fixture ${basename(f)}`);
  }
  for (const f of badFiles) {
    const doc = JSON.parse(readFileSync(f, 'utf8'));
    const expect = doc.$expect;
    delete doc.$expect;
    const errors = checkTrend(doc, {areas});
    const hit = expect && errors.some(e => e.includes(expect));
    if (!hit) { failures++; console.log(`FAIL bad fixture ${basename(f)}: expected "${expect}", got\n  ${errors.join('\n  ') || '(no error)'}`); }
    else console.log(`PASS bad fixture ${basename(f)} fails: ${errors.find(e => e.includes(expect))}`);
  }
  if (good.length < 3 || badFiles.length < 5) { failures++; console.log('FAIL the self-test needs at least 3 good and 5 bad fixtures'); }
  console.log(failures ? `${failures} self-test failure(s)` : `PASS trend contract: ${good.length} good fixtures pass, ${badFiles.length} bad fixtures fail where they should`);
  return failures;
}

/** True when this file is the script node runs, also through a symlink or a relative path (P-T37: through a symlink the
 * old test compared two different paths, checked nothing and exited 0). */
export function isMain(moduleUrl = import.meta.url, argv1 = process.argv[1]) {
  if (!argv1) return false;
  try { return realpathSync(fileURLToPath(moduleUrl)) === realpathSync(argv1); } catch { return false; }
}

if (isMain()) {
  const args = process.argv.slice(2);
  if (args.includes('--self-test')) process.exit(selfTest() ? 1 : 0);
  const i = args.indexOf('--areas');
  const areasPath = i >= 0 ? args[i + 1] : null;
  const files = args.filter((a, j) => a !== '--areas' && (i < 0 || j !== i + 1));
  if (!files.length) { console.log('usage: node scripts/check-trend.mjs <file.json>… [--areas <area-index.json>] | --self-test'); process.exit(2); }
  process.exit(run(files, areasPath) ? 1 : 0);
}
