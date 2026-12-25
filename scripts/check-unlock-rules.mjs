#!/usr/bin/env node
/**
 * Checks the rules that say when a part of a demo page opens: docs/upkeep/unlock-rules.json (citymeter-unlock/1).
 *
 *   node scripts/check-unlock-rules.mjs [file.json]
 *   node scripts/check-unlock-rules.mjs --self-test
 *
 * The builder of a demo's data decides, not the page: for every dataset and level it writes, for each rule that applies,
 * {"open", "have", "all", "need"}, worked out as `unlockOf` does here. A closed part prints one line, `lackLine`: what is
 * there, what is needed. That line is also the research order of the next month. A threshold is a default; every figure
 * beside an open part keeps its number of records.
 *
 * A metric whose name ends in Share is a share of `all` (need = the smallest whole number that reaches it); any other metric is a count.
 */
import {readFileSync, realpathSync} from 'node:fs';
import {join, dirname} from 'node:path';
import {fileURLToPath} from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const RULES_FILE = join(ROOT, 'docs/upkeep/unlock-rules.json');
const IDS = Array.from({length: 11}, (_, i) => `UR-${String(i + 1).padStart(2, '0')}`);
const OPS = {'>=': (a, b) => a >= b, '>': (a, b) => a > b, '<=': (a, b) => a <= b, '<': (a, b) => a < b, '==': (a, b) => a === b};
const FIELDS = ['id', 'part', 'value', 'th', 'en', 'test', 'counts', 'lackTh', 'lackEn', 'measured'];
const isObj = v => v && typeof v === 'object' && !Array.isArray(v), words = v => typeof v === 'string' && v.trim() === v && v.length > 0;
const thai = s => /[\u0E00-\u0E7F]/.test(s);

/** {open, have, all, need} of a rule for one dataset and level. A count that is not known is not zero: null opens nothing. */
export function unlockOf(rule, {have, all}) {
  const {metric, op, value} = rule.test, share = metric.endsWith('Share');
  if (!Number.isInteger(have) || !Number.isInteger(all)) return {open: false, have: have ?? null, all: all ?? null, need: null};
  const need = share ? Math.ceil(value * all - 1e-9) : value;
  return {open: all > 0 && OPS[op](have, need), have, all, need};
}

/** The one line under the heading of a closed part. */
export function lackLine(rule, result, lang = 'th') {
  const en = lang === 'en', fill = v => (v === null ? (en ? 'an unknown number' : 'จำนวนที่ยังไม่ทราบ') : v.toLocaleString('en-US'));
  return (en ? 'Not open yet: ' : 'ยังไม่เปิด: ') + (en ? rule.lackEn : rule.lackTh).replace(/\{(have|all|need)\}/g, (_, k) => fill(result[k]));
}

export function checkRules(doc) {
  const errors = [], err = (where, msg) => errors.push(`${where}: ${msg}`);
  const test = (t, at) => {
    if (!isObj(t) || !/^[a-z][A-Za-z]+$/.test(t.metric || '')) return err(at, 'needs a metric, an op and a value');
    if (!Object.hasOwn(OPS, t.op)) err(`${at}.op`, `must be one of ${Object.keys(OPS).join(' ')}`);
    if (!Number.isFinite(t.value) || t.value <= 0) err(`${at}.value`, 'must be a number above zero');
    else if (t.metric.endsWith('Share') ? t.value > 1 : !Number.isInteger(t.value)) err(`${at}.value`, 'a share is at most 1, a count is a whole number');
  };
  if (!isObj(doc) || doc.schema !== 'citymeter-unlock/1') return ['schema: must be "citymeter-unlock/1"'];
  if (!Array.isArray(doc.rules)) return ['rules: missing'];
  if (doc.rules.map(r => r?.id).join() !== IDS.join()) err('rules', `must be ${IDS[0]} to ${IDS.at(-1)}, each once and in order: the ids are kept for good`);
  const parts = new Set();
  for (const r of doc.rules) {
    const at = r?.id || '(rule)';
    if (!isObj(r)) { err(at, 'not an object'); continue; }
    for (const k of Object.keys(r)) if (!FIELDS.includes(k)) err(`${at}.${k}`, 'unknown field');
    if (!/^[a-z][a-z-]+$/.test(r.part || '') || parts.has(r.part)) err(`${at}.part`, 'a short id of its own'); else parts.add(r.part);
    if (r.value !== null && !/^V\d+$/.test(r.value || '')) err(`${at}.value`, 'the plan’s id (V1 …), or null where the plan’s id is not known');
    for (const [k, isThai] of [['th', true], ['en', false], ['lackTh', true], ['lackEn', false]]) if (!words(r[k]) || thai(r[k]) !== isThai) err(`${at}.${k}`, isThai ? 'Thai words are missing' : 'English words are missing');
    if (!isObj(r.counts) || !words(r.counts.th) || !thai(r.counts.th) || !words(r.counts.en) || thai(r.counts.en)) err(`${at}.counts`, 'must say in both languages what is counted, and out of what');
    test(r.test, `${at}.test`);
    for (const k of ['lackTh', 'lackEn']) {
      const holes = [...String(r[k] || '').matchAll(/\{([^}]*)\}/g)].map(m => m[1]);
      for (const h of ['have', 'all', 'need']) if (holes.filter(x => x === h).length !== 1) err(`${at}.${k}`, `must hold {${h}} once`);
      if (holes.some(h => !['have', 'all', 'need'].includes(h))) err(`${at}.${k}`, 'an unknown place for a number');
      if (/\d/.test(String(r[k] || '').replace(/\{[^}]*\}/g, '').replace(/3 มิติ|3D/g, ''))) err(`${at}.${k}`, 'types a number that belongs in {have}, {all} or {need}');
    }
    if (r.measured !== undefined) { test(r.measured?.test, `${at}.measured.test`); if (!words(r.measured?.th) || !words(r.measured?.en)) err(`${at}.measured`, 'needs th and en'); }
  }
  return errors;
}

function selfTest() {
  const good = JSON.parse(readFileSync(RULES_FILE, 'utf8')), bad = [], fails = [];
  const change = (name, expect, edit) => { const d = structuredClone(good); edit(d); bad.push([name, expect, d]); };
  change('a rule is gone', 'must be UR-01 to UR-11', d => d.rules.splice(4, 1));
  change('an id is used again', 'must be UR-01 to UR-11', d => { d.rules[1].id = 'UR-01'; });
  change('no English', 'UR-06.en: English words are missing', d => { d.rules[5].en = 'กราฟ'; });
  change('a line without the need', 'UR-04.lackTh: must hold {need} once', d => { d.rules[3].lackTh = d.rules[3].lackTh.replace('{need}', 'หนึ่ง'); });
  change('a number typed into the line', 'UR-05.lackEn: types a number', d => { d.rules[4].lackEn += ' (5)'; });
  change('a share above one', 'UR-01.test.value: a share is at most 1', d => { d.rules[0].test.value = 60; });
  change('an unknown comparison', 'UR-10.test.op: must be one of', d => { d.rules[9].test.op = '=>'; });
  change('nothing says what is counted', 'UR-11.counts: must say', d => { delete d.rules[10].counts; });
  const errors = checkRules(good);
  if (errors.length) fails.push(`the rules themselves: ${errors.join(' | ')}`);
  for (const [name, expect, doc] of bad) if (!checkRules(doc).some(e => e.includes(expect))) fails.push(`${name}: expected “${expect}”, got ${checkRules(doc).join(' | ') || 'no error'}`);
  const [ur01, , , ur04] = good.rules, same = (a, b, what) => { if (JSON.stringify(a) !== JSON.stringify(b)) fails.push(`${what}: ${JSON.stringify(a)}`); };
  same(unlockOf(ur01, {have: 412, all: 430}), {open: true, have: 412, all: 430, need: 258}, 'a share that is reached');
  same(unlockOf(ur01, {have: 257, all: 430}).open, false, 'a share that is one short');
  same(unlockOf(ur04, {have: null, all: 12}), {open: false, have: null, all: 12, need: null}, 'an unknown count is not zero');
  same(unlockOf(ur04, {have: 0, all: 0}).open, false, 'an area without records');
  same(lackLine(ur01, unlockOf(ur01, {have: 1200, all: 4300})), 'ยังไม่เปิด: ยังระบุตำบลได้ 1,200 จาก 4,300 รายการ ต้องได้อย่างน้อย 2,580', 'the line in Thai');
  for (const f of fails) console.log(`FAIL  ${f}`);
  console.log(`check-unlock-rules self-test: ${good.rules.length} rules, ${bad.length} bad copies, ${fails.length} failed`);
  return fails.length === 0;
}

const main = process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url));
if (main) {
  const args = process.argv.slice(2);
  if (args.includes('--self-test')) process.exit(selfTest() ? 0 : 1);
  const file = args[0] || RULES_FILE, errors = checkRules(JSON.parse(readFileSync(file, 'utf8')));
  for (const e of errors) console.log(`  ${e}`);
  console.log(`${errors.length ? 'FAIL' : 'ok  '} ${errors.length ? file : 'docs/upkeep/unlock-rules.json: 11 rules in two languages'}`);
  process.exit(errors.length ? 1 : 0);
}
