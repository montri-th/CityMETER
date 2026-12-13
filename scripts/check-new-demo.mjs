#!/usr/bin/env node
/**
 * Checks that a new CityMETER demo has what docs/new-demo/starter.json asks for (time-series plan TS-71):
 *
 *   node scripts/check-new-demo.mjs <demo dir> [--family <a demo dir carrying the family's shell>]
 *   node scripts/check-new-demo.mjs --self-test
 *
 * The checks are the starter's `checks`: the required files; the shell and the shared files equal to the SHA-256 of the
 * demo's own js/shell/manifest.json, and (with --family) that manifest equal to the family's; robots noindex; Thai and
 * English declared; one version across package.json, design-intent.json and handoff/product-brief.json and one cache
 * tag in index.html equal to releaseTag; a trend panel from day one (js/trend-view.js on ./shell/trend.js with a file
 * of its own in data/trend or a context set read by URL); every file in data/trend passes scripts/check-trend.mjs
 * (receipts aside); no exported sheet and no private sheet link in the demo's files. Exit code 0 when every check
 * passes, 1 when one fails, 2 on a usage error.
 */
import {readFileSync, readdirSync, existsSync, statSync} from 'node:fs';
import {join, dirname, relative} from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {checkTrend, loadAreas, isMain} from './check-trend.mjs';

const HUB = join(dirname(fileURLToPath(import.meta.url)), '..');
export const STARTER = JSON.parse(readFileSync(join(HUB, 'docs/new-demo/starter.json'), 'utf8'));
const sha = path => createHash('sha256').update(readFileSync(path)).digest('hex');
const readJSON = path => JSON.parse(readFileSync(path, 'utf8'));
const SKIP_DIRS = new Set(['.git', 'node_modules', '.cache', 'evidence', '.handoff-stage', 'dist']);
/** A link that carries the id of a Google sheet, document, deck or Drive file (placeholders such as `d/private` do not match). */
export const PRIVATE_LINK = /(?:docs\.google\.com\/(?:spreadsheets|document|presentation)\/d\/|drive\.google\.com\/(?:file\/d\/|drive\/folders\/|open\?id=))[A-Za-z0-9_-]{20,}/;
/** A quoted bare id of a Google file (`'1Abc…'`, 33–44 characters with upper and lower case): an id without its link. */
export const hasPrivateId = text => [...text.matchAll(/['"`](1[A-Za-z0-9_-]{32,43})['"`]/g)].some(m => /[A-Z]/.test(m[1]) && /[a-z]/.test(m[1]));

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (SKIP_DIRS.has(name)) continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out); else out.push(p);
  }
  return out;
}

/** The checks of one demo directory: [{id, ok, detail}]. `family` is another demo directory whose manifest is the family's. */
export function checkDemo(dir, {family = null} = {}) {
  const results = [];
  const add = (id, ok, detail = '') => results.push({id, ok, detail});
  const has = f => existsSync(join(dir, f));

  const missing = STARTER.requiredFiles.filter(f => !has(f));
  add('files', !missing.length, missing.length ? `missing: ${missing.join(', ')}` : `${STARTER.requiredFiles.length} files`);

  if (has('js/shell/manifest.json')) {
    const m = readJSON(join(dir, 'js/shell/manifest.json'));
    const entries = {...(m.files || {}), ...(m.shared || {})};
    const bad = Object.entries(entries).filter(([f, h]) => !has(f) || sha(join(dir, f)) !== h).map(([f]) => f);
    let detail = bad.length ? `differ from the manifest: ${bad.slice(0, 6).join(', ')}` : `${Object.keys(entries).length} files of ${m.name} ${m.version}`;
    let ok = !bad.length && m.version === STARTER.shell.version;
    if (m.version !== STARTER.shell.version) detail += ` · shell ${m.version}, the starter names ${STARTER.shell.version}`;
    if (family) {
      const fm = join(family, 'js/shell/manifest.json');
      if (!existsSync(fm)) { ok = false; detail += ' · no manifest in --family'; } else if (sha(fm) !== sha(join(dir, 'js/shell/manifest.json'))) { ok = false; detail += ' · manifest differs from the family'; }
    }
    add('shell', ok, detail);
  } else add('shell', false, 'no js/shell/manifest.json');

  const html = has('index.html') ? readFileSync(join(dir, 'index.html'), 'utf8') : '';
  add('discovery', /<meta\s+name="robots"\s+content="noindex,\s*nofollow"\s*\/?>/i.test(html), 'robots noindex, nofollow');
  const langs = (html.match(/<meta\s+name="citymeter:languages"\s+content="([^"]*)"/i) || [])[1] || '';
  add('languages', /\bth\b/.test(langs) && /\ben\b/.test(langs), langs ? `citymeter:languages = ${langs}` : 'no citymeter:languages meta');

  const pkg = has('package.json') ? readJSON(join(dir, 'package.json')) : {};
  const brief = has('handoff/product-brief.json') ? readJSON(join(dir, 'handoff/product-brief.json')) : {};
  const extraHandoff = ['handoff/product-statement.json', 'handoff/implementation-plan.json'].filter(has).map(f => [f, readJSON(join(dir, f))]);
  const versions = {package: pkg.version, designIntent: has('design-intent.json') ? readJSON(join(dir, 'design-intent.json')).productVersion : undefined, brief: brief.productVersion};
  for (const [f, d] of extraHandoff) versions[f.slice(8, -5)] = d.productVersion;
  const releaseTag = brief.releaseTag ?? null;
  const tags = [...new Set([...html.matchAll(/\?v=([0-9]{8}-r[0-9]+)/g)].map(x => x[1]))];
  const cacheTag = typeof brief.delivery?.cacheTag === 'string' ? brief.delivery.cacheTag : null;
  const vs = [...new Set(Object.values(versions))];
  const vOk = vs.length === 1 && vs[0] !== undefined && tags.length === 1 && (releaseTag === null || releaseTag === tags[0]) && (cacheTag === null || cacheTag.startsWith(`?v=${tags[0]}`));
  add('versions', vOk, `versions ${JSON.stringify(versions)} · cache tags in index.html ${tags.join(', ') || 'none'}${releaseTag ? ` · releaseTag ${releaseTag}` : ''}${cacheTag ? ` · delivery.cacheTag ${cacheTag.slice(0, 16)}` : ''}`);

  // identity: one product id, one address, one theme key, in every machine spot that carries them (prose is free)
  const idProblems = [];
  const productId = pkg.name;
  const ids = {'package.json name': pkg.name, 'product-brief productId': brief.productId};
  for (const [f, d] of extraHandoff) ids[`${f.slice(8, -5)} productId`] = d.productId;
  if (has('handoff/handoff.schema.json')) ids['handoff.schema productId.const'] = readJSON(join(dir, 'handoff/handoff.schema.json')).properties?.productId?.const;
  const bh = has('scripts/build-handoff.mjs') ? readFileSync(join(dir, 'scripts/build-handoff.mjs'), 'utf8') : '';
  const bhId = (bh.match(/productId:\s*'([^']+)'/) || [])[1];
  if (bhId) ids['build-handoff productId'] = bhId;
  for (const [k, v] of Object.entries(ids)) if (v !== productId) idProblems.push(`${k} ${v} ≠ ${productId}`);
  const slug = (String(brief.repository || '').match(/^https:\/\/github\.com\/montri-th\/([a-z0-9-]+)$/) || [])[1];
  if (!slug) idProblems.push(`repository ${brief.repository}`);
  const live = `https://montri-th.github.io/${slug}/`;
  if (brief.liveUrl !== live) idProblems.push(`liveUrl ${brief.liveUrl} ≠ ${live}`);
  const pub = (html.match(/data-public="([^"]*)"/) || [])[1];
  if (pub !== live) idProblems.push(`data-public ${pub}`);
  const other = [...new Set([...html.matchAll(/montri-th\.github\.io\/([A-Za-z0-9_-]+)|github\.com\/montri-th\/([A-Za-z0-9_-]+)/g)].map(x => x[1] || x[2]))].filter(x => x !== slug);
  if (other.length) idProblems.push(`index.html names ${other.join(', ')}`);
  for (const [re, what] of [[/repository:\s*'([^']+)'/, 'build-handoff repository'], [/liveUrl:\s*'([^']+)'/, 'build-handoff liveUrl']]) {
    const v = (bh.match(re) || [])[1];
    if (v && v !== (what.endsWith('repository') ? brief.repository : live)) idProblems.push(`${what} ${v}`);
  }
  const vl = has('scripts/verify-live.mjs') ? (readFileSync(join(dir, 'scripts/verify-live.mjs'), 'utf8').match(/opt\('--base',\s*'([^']+)'\)/) || [])[1] : null;
  if (vl && vl !== live) idProblems.push(`verify-live base ${vl}`);
  const name = (html.match(/data-name="([^"]*)"/) || [])[1];
  const spots = {'<title>': [/<title>([^<]*)<\/title>/, `${name} · CityMETER`], 'og:title': [/<meta property="og:title" content="([^"]*)"/, `${name} · CityMETER`],
    'product-name': [/<span class="product-name">([^<]*)<\/span>/, name], 'h1#dataset-title': [/<h1 id="dataset-title"[^>]*>([^<]*)<\/h1>/, name],
    'help link': [/id="help-public-site">([^<]*)<\/a>/, `เว็บ ${name}`]};
  for (const [k, [re, want]] of Object.entries(spots)) { const v = (html.match(re) || [])[1]; if (v !== undefined && v !== want) idProblems.push(`${k} “${v}” ≠ “${want}”`); }
  if (has('site.webmanifest')) { const w = readJSON(join(dir, 'site.webmanifest')); if (w.name !== `${name} · CityMETER` || w.short_name !== name) idProblems.push(`site.webmanifest ${w.name} / ${w.short_name}`); }
  const theme = (html.match(/data-theme-key="([^"]*)"/) || [])[1];
  if (!/^citymeter-[a-z0-9-]+-theme$/.test(theme || '')) idProblems.push(`data-theme-key ${theme}`);
  const appTheme = has('js/app.js') ? (readFileSync(join(dir, 'js/app.js'), 'utf8').match(/THEME_KEY = '([^']+)'/) || [])[1] : null;
  if (appTheme && appTheme !== theme) idProblems.push(`js/app.js THEME_KEY ${appTheme} ≠ ${theme}`);
  for (const a of STARTER.archetypes) {
    const isRef = slug === a.repo.split('/')[1];
    if (!isRef && (productId === a.productId || theme === a.themeKey)) idProblems.push(`still ${a.repo}'s ${productId === a.productId ? 'product id' : 'theme key'}`);
  }
  add('identity', !idProblems.length, idProblems.length ? idProblems.slice(0, 5).join(' · ') : `${productId} · ${name} · ${live} · ${theme}`);

  const tv = has('js/trend-view.js') ? readFileSync(join(dir, 'js/trend-view.js'), 'utf8') : '';
  const trendFiles = has('data/trend') ? walk(join(dir, 'data/trend')).filter(f => f.endsWith('.json') && !/receipts/.test(f)) : [];
  const contexts = STARTER.contextSets.filter(c => tv.includes(c.path.split('<CODE>')[0].replace(/\/$/, '')) || tv.includes(c.path.replace(/\.json$/, '').split('<CODE>')[0]));
  const usesModule = /from\s+['"]\.\/shell\/trend\.js['"]/.test(tv);
  add('trend', usesModule && (trendFiles.length > 0 || contexts.length > 0 || /\.\.\/[a-z]+\/data\/trend\//.test(tv)),
    !tv ? 'no js/trend-view.js' : `${usesModule ? 'uses ./shell/trend.js' : 'does not import ./shell/trend.js'} · own files ${trendFiles.length} · context sets ${[...new Set(contexts.map(c => c.id.split('.')[0]))].join(', ') || 'none'}`);

  if (trendFiles.length) {
    const areas = has('data/area-index.json') ? loadAreas(join(dir, 'data/area-index.json')) : null;
    const bad = [];
    for (const f of trendFiles) {
      let errors;
      try { errors = checkTrend(readJSON(f), {areas}); } catch (e) { errors = [`(file): ${e.message}`]; }
      if (errors.length) bad.push(`${relative(dir, f)}: ${errors[0]}`);
    }
    add('trend-files', !bad.length, bad.length ? `${bad.length} of ${trendFiles.length} fail · ${bad.slice(0, 3).join(' | ')}` : `${trendFiles.length} files pass${areas ? ' (areas checked)' : ''}`);
  } else add('trend-files', true, 'no file of its own');

  const files = walk(dir);
  const sheets = files.filter(f => /\.(xlsx|xls|ods)$/i.test(f)).map(f => relative(dir, f));
  const links = files.filter(f => /\.(md|json|js|mjs|html|css|txt|py|csv|webmanifest)$/.test(f) && statSync(f).size < 5e6)
    .filter(f => { const t = readFileSync(f, 'utf8'); return PRIVATE_LINK.test(t) || hasPrivateId(t); }).map(f => relative(dir, f));
  add('hygiene', !sheets.length && !links.length, sheets.length || links.length ? `spreadsheets: ${sheets.join(', ') || '—'} · a sheet, document or Drive file id: ${links.slice(0, 4).join(', ') || '—'}` : 'no spreadsheet, no private id');
  return results;
}

function selfTest() {
  // the starter itself: every archetype pinned, every check named, every context set a path of the publishing demo
  let failures = 0;
  const fail = m => { failures++; console.log(`FAIL ${m}`); };
  if (STARTER.schema !== 'citymeter-new-demo-starter/1') fail('starter schema');
  if (STARTER.archetypes.length !== 5) fail('five archetypes');
  for (const a of STARTER.archetypes) if (!/^[0-9a-f]{40}$/.test(a.commit) || !/^montri-th\/[a-z]+$/.test(a.repo)) fail(`archetype ${a.id}: repo and full commit`);
  const ids = new Set(STARTER.checks.map(c => c.id));
  for (const id of ['files', 'shell', 'discovery', 'languages', 'versions', 'identity', 'trend', 'trend-files', 'hygiene']) if (!ids.has(id)) fail(`check ${id} not named`);
  for (const a of STARTER.archetypes) if (!/^citymeter-[a-z0-9-]+$/.test(a.productId || '')) fail(`archetype ${a.id}: productId`);
  const ctxIds = new Set(STARTER.contextSets.map(c => c.id));
  for (const c of STARTER.contextSets) {
    if (!c.path.startsWith('../administrativearea/data/trend/') || !c.path.endsWith('.json')) fail(`context ${c.id}: path`);
    if (!['month', 'year'].includes(c.grain)) fail(`context ${c.id}: grain ${c.grain}`);
  }
  for (const a of STARTER.archetypes) for (const r of a.trend.reads || []) if (!ctxIds.has(r)) fail(`archetype ${a.id} reads ${r}, not a context set`);
  if (!STARTER.archetypes.every(a => a.trend.has || a.trend.add)) fail('an archetype without a trend panel needs the way to add one');
  for (const f of ['AGENTS.md', 'PRODUCT_STATEMENT.md', 'DATA_METHOD.md', 'design-intent.json', 'handoff/product-brief.json', 'js/trend-view.js', 'js/shell/manifest.json']) if (!STARTER.requiredFiles.includes(f)) fail(`requiredFiles: ${f}`);
  for (const k of ['steps', 'identity', 'rules', 'dont', 'acceptance', 'verify']) if (!STARTER[k]?.length) fail(`starter.${k} is empty`);
  // the guide and the machine file agree: every pinned commit, context file, check and the version are in STARTER.md
  const guide = readFileSync(join(HUB, 'docs/new-demo/STARTER.md'), 'utf8');
  for (const a of STARTER.archetypes) if (!guide.includes(a.commit.slice(0, 7)) || !guide.includes(a.repo)) fail(`STARTER.md lacks ${a.repo} @ ${a.commit.slice(0, 7)}`);
  for (const c of STARTER.contextSets) if (!guide.includes(c.path)) fail(`STARTER.md lacks ${c.path}`);
  for (const c of STARTER.checks) if (!guide.includes('`' + c.id + '`')) fail(`STARTER.md lacks check ${c.id}`);
  if (!guide.includes(`| รุ่น | ${STARTER.version} ·`)) fail('STARTER.md version differs from starter.json');
  for (const [text, want] of [['https://docs.google.com/spreadsheets/d/' + 'x'.repeat(30) + '/edit', true], ['https://drive.google.com/file/d/private/view', false],
    ['https://drive.google.com/drive/folders/' + 'A1'.repeat(14), true], ['https://docs.google.com/document/d/private/edit', false]]) if (PRIVATE_LINK.test(text) !== want) fail(`private link pattern on ${text.slice(0, 40)}…`);
  for (const [text, want] of [[`ID = '1${'aB_'.repeat(14)}x'`, true], [`sha = '${'0f'.repeat(32)}'`, false], [`k = '1${'ab'.repeat(20)}'`, false]]) if (hasPrivateId(text) !== want) fail(`bare id pattern on ${text.slice(0, 24)}…`);
  console.log(failures ? `${failures} self-test failure(s)` : `PASS new-demo starter ${STARTER.version}: ${STARTER.archetypes.length} archetypes · ${STARTER.steps.length} steps · ${STARTER.checks.length} checks · ${STARTER.contextSets.length} context sets`);
  return failures;
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2);
  if (args.includes('--self-test')) process.exit(selfTest() ? 1 : 0);
  const fi = args.indexOf('--family');
  const family = fi >= 0 ? args[fi + 1] : null;
  const dir = args.find((a, i) => !a.startsWith('--') && (fi < 0 || i !== fi + 1));
  if (!dir || !existsSync(dir)) { console.log('usage: node scripts/check-new-demo.mjs <demo dir> [--family <demo dir>] | --self-test'); process.exit(2); }
  const results = checkDemo(dir, {family});
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'} ${r.id.padEnd(12)} ${r.detail}`);
  const failed = results.filter(r => !r.ok).length;
  console.log(failed ? `${failed} of ${results.length} checks fail` : `all ${results.length} checks pass`);
  process.exit(failed ? 1 : 0);
}
