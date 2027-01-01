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
 * (receipts aside); no exported sheet and no private sheet link in the demo's files; and (time-series plan TS-39) the
 * files the portal will publish for the demo within the starter's fileBudget, counted the way the portal assembles a
 * demo (portalFiles). Exit code 0 when every check passes, 1 when one fails, 2 on a usage error.
 */
import {readFileSync, readdirSync, existsSync, statSync, mkdtempSync, mkdirSync, writeFileSync, rmSync} from 'node:fs';
import {join, dirname, relative, resolve, sep} from 'node:path';
import {tmpdir} from 'node:os';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {checkTrend, loadAreas, isMain} from './check-trend.mjs';
import {checkFreshness, demoAt} from './check-freshness.mjs';

const HUB = join(dirname(fileURLToPath(import.meta.url)), '..');
export const STARTER = JSON.parse(readFileSync(join(HUB, 'docs/new-demo/starter.json'), 'utf8'));
const sha = path => createHash('sha256').update(readFileSync(path)).digest('hex');
const readJSON = path => JSON.parse(readFileSync(path, 'utf8'));
const SKIP_DIRS = new Set(['.git', 'node_modules', '.cache', 'evidence', '.handoff-stage', 'dist']);
/** A link that carries the id of a Google sheet, document, deck or Drive file (placeholders such as `d/private` do not match). */
export const PRIVATE_LINK = /(?:docs\.google\.com\/(?:spreadsheets|document|presentation)\/d\/|drive\.google\.com\/(?:file\/d\/|drive\/folders\/|open\?id=))[A-Za-z0-9_-]{20,}/;
/** An address on GitHub, as a page would link it. */
export const GITHUB_LINK = /\/\/(?:[\w-]+\.)*github(?:usercontent)?\.com/i;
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

/**
 * (TS-39) The files the portal will publish for a demo directory: the page files and the root stylesheets, and every
 * file in the published folders; the versioned folders and the root stylesheets count twice (the portal also publishes
 * a versioned copy the browser keeps for a year); the shared folders (js/shell, assets/lds) are published once for every
 * demo and do not count. The rule is the starter's fileBudget.count; on the 16 December 2026 assembly it gives each
 * demo's own count exactly.
 */
export function portalFiles(dir, count = STARTER.fileBudget.count) {
  let n = 0;
  for (const f of walk(dir).map(p => relative(dir, p).split(sep).join('/'))) {
    if (count.shared.some(s => f.startsWith(s + '/'))) continue;
    const parts = f.split('/'), top = parts.length === 1, css = top && f.endsWith('.css');
    if (top ? !(count.pageFiles.includes(f) || css) : !count.folders.includes(parts[0])) continue;
    n += css || (!top && count.versioned.includes(parts[0])) ? 2 : 1;
  }
  return n;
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

  // No link to GitHub on the page or in the documents it opens (owner, 25 December 2026): a source kept there is named in words.
  const drawn = f => readFileSync(join(dir, f), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '').replace(/^\s*repository: ['"][^'"]*['"],?$/gm, '');
  const onGitHub = [...files.map(f => relative(dir, f)).filter(f => (f === 'index.html' || /^js[\\/][^\\/]+\.js$/.test(f)) && GITHUB_LINK.test(drawn(f))),
    ...['PRODUCT_STATEMENT.md', 'DATA_METHOD.md', 'llms.txt'].filter(f => has(f) && /github\.com\/montri-th/i.test(readFileSync(join(dir, f), 'utf8')))];
  add('no-github', !onGitHub.length, onGitHub.length ? `a link to GitHub in ${onGitHub.join(', ')}` : 'no link to GitHub on the page or in the documents it opens');

  // Places that name a venue of CityMETER · Shopping Center (ids SC-…): the page draws the mall's whole campus with the shell's module.
  const venueIds = new Set(files.filter(f => /^data[\\/]/.test(relative(dir, f)) && /\.(json|geojson)$/.test(f)).flatMap(f => readFileSync(f, 'utf8').match(/"SC-[A-Za-z0-9]{4,}"/g) || []));
  const usesCampus = files.some(f => /^js[\\/][^\\/]+\.js$/.test(relative(dir, f)) && /from\s+['"]\.\/shell\/venue-campus\.js['"]/.test(readFileSync(f, 'utf8')));
  add('campus', !venueIds.size || usesCampus, venueIds.size ? `${venueIds.size} venue ids of Shopping Center in data/ · ${usesCampus ? 'uses' : 'does not import'} ./shell/venue-campus.js` : 'no venue id of Shopping Center in data/');

  // The look of the family: a page with a 3D scene names its family once and keeps no scene number of its own (the shared test
  // tests/shell.test.js reads the page's files line by line; here only that the page has joined).
  if (has('js/massing.js')) {
    const look = has('js/look.js') ? (readFileSync(join(dir, 'js/look.js'), 'utf8').match(/sceneFor\(['"]([a-z]+)['"]\)/) || [])[1] : null;
    const known = has('js/shell/scene.js') ? [...(readFileSync(join(dir, 'js/shell/scene.js'), 'utf8').match(/export const FAMILIES = Object\.freeze\(\{([\s\S]*?)\n\}\);/)?.[1] || '').matchAll(/^  ([a-z]+): \{/gm)].map(x => x[1]) : [];
    const reads = has('js/massing.js') && /from\s+['"]\.\/look\.js['"]/.test(readFileSync(join(dir, 'js/massing.js'), 'utf8'));
    add('look', known.includes(look) && reads, look ? `family ${look} of ${known.join(' · ') || 'no preset'} · js/massing.js ${reads ? 'reads' : 'does not read'} js/look.js` : 'a 3D scene without js/look.js');
  } else add('look', true, 'no 3D scene');

  // The market section and the freshness of the sources (shell 0.10.0): the page uses the shell's modules; what they say is tested in the demo.
  const app = ['js/app.js', 'js/panel.js'].filter(has).map(f => readFileSync(join(dir, f), 'utf8')).join('\n'), page = has('index.html') ? readFileSync(join(dir, 'index.html'), 'utf8') : '';
  const uses = module => new RegExp(`from\\s+['"]\\./shell/${module}\\.js['"]`).test(app);
  add('market', uses('market') && /\.mount\(/.test(app) && page.includes('market.css'), uses('market') ? 'uses ./shell/market.js' : 'does not import ./shell/market.js');
  // Its dates are read again from the demo's own data (check-freshness.mjs): a file that is only there says nothing.
  const sources = has('data/freshness.json') ? checkFreshness(JSON.parse(readFileSync(join(dir, 'data/freshness.json'), 'utf8')), demoAt(resolve(dir), {family: family ? dirname(resolve(family)) : null})).errors : ['is missing'];
  add('freshness', !sources.length && uses('fresh-line'), `data/freshness.json ${sources.length ? `${sources.length} to put right, the first: ${sources[0]}` : 'says where each of its dates stands'} · ${uses('fresh-line') ? 'uses' : 'does not import'} ./shell/fresh-line.js`);

  // Search, links, counting and buildings (shell 0.13.0): the page has its register of names, the shell's header and, with a 3D scene, buildings that come in time.
  add('search', has('js/find.js') && uses('finder'), `js/find.js ${has('js/find.js') ? 'is there' : 'is missing'} · ${uses('finder') ? 'uses' : 'does not import'} ./shell/finder.js`);
  const scripts = files.filter(f => /^js[\\/][^\\/]+\.js$/.test(relative(dir, f))).map(f => readFileSync(f, 'utf8')).join('\n'), header = /from\s+['"]\.\/shell\/header\.js['"]/.test(scripts);
  add('share', header && ['links', 'share', 'keep', 'count', 'tally'].every(m => has(`js/shell/${m}.js`)), header ? "the shell's header, with links.js, share.js, keep.js and count.js" : 'does not import ./shell/header.js');
  if (has('js/massing.js')) {
    const inTime = /\binTime\(/.test(readFileSync(join(dir, 'js/massing.js'), 'utf8')), ties = /from\s+['"]\.\/shell\/(venue-campus|building-join|building-units)\.js['"]/.test(scripts), asks = /cmTileUrl/.test(readFileSync(join(dir, 'js/massing.js'), 'utf8'));
    add('buildings', !asks || (inTime && ties), asks ? `js/massing.js ${inTime ? 'uses inTime' : 'waits for every building tile'} · a place is ${ties ? '' : 'not '}tied to a building with the shell` : 'the scene asks for no building tile of its own');
  } else add('buildings', true, 'no 3D scene');

  // A register that arrives in parts (shell 0.14.0): a file of named places with their points is read with parts.js, so the site can send the country coarse and the rest by province.
  const registers = files.filter(f => /^data[\\/][^\\/]+\.json$/.test(relative(dir, f)) && statSync(f).size >= 300e3).filter(f => { const t = readFileSync(f, 'utf8'); return /"(?:lat|latitude)"/.test(t) && /"(?:lon|lng|longitude)"/.test(t) && /"(?:name|nameTh|name_th|names|brand|title)"/.test(t); }).map(f => relative(dir, f));
  add('parts', !registers.length || uses('parts'), registers.length ? `${registers.join(' · ')} · the page ${uses('parts') ? 'reads' : 'does not read'} a register in parts (./shell/parts.js)` : 'no register of named places of 300 KB or more');

  const budget = STARTER.fileBudget, onPortal = portalFiles(dir);
  add('budget', onPortal <= budget.perDemo, `${onPortal} files on the portal · budget ${budget.perDemo} · ${budget.count.versioned.join('/')}/ and root .css count twice`);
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
  for (const id of ['files', 'shell', 'discovery', 'languages', 'versions', 'identity', 'trend', 'trend-files', 'hygiene', 'no-github', 'campus', 'look', 'market', 'freshness', 'search', 'share', 'buildings', 'budget']) if (!ids.has(id)) fail(`check ${id} not named`);
  // the file budget (TS-39): its figures agree with each other, and the count rule gives a known tree its known count
  const b = STARTER.fileBudget || {};
  const p = b.portal || {};
  if (!Number.isInteger(b.perDemo) || b.perDemo <= 0) fail('fileBudget.perDemo');
  if (p.headroomToWarn !== p.warnAt - p.files || p.headroomToLimit !== p.limit - p.files || !(p.warnAt < p.limit)) fail('fileBudget.portal figures disagree');
  if (b.newDemosWithin?.warn !== Math.floor(p.headroomToWarn / b.perDemo) || b.newDemosWithin?.limit !== Math.floor(p.headroomToLimit / b.perDemo)) fail('fileBudget.newDemosWithin');
  if (!['pageFiles', 'folders', 'versioned', 'shared'].every(k => Array.isArray(b.count?.[k]) && b.count[k].length)) fail('fileBudget.count');
  const tree = mkdtempSync(join(tmpdir(), 'new-demo-budget-'));
  try {
    for (const f of ['index.html', 'site.webmanifest', 'README.md', 'navigation.css', 'package.json', 'js/app.js', 'js/shell/trend.js', 'assets/icons/a.svg',
      'assets/lds/x.woff2', 'data/places.json', 'data/trend/x.json', 'tests/app.test.js', 'scripts/build-data.py', 'handoff/product-brief.json']) {
      mkdirSync(dirname(join(tree, f)), {recursive: true});
      writeFileSync(join(tree, f), '');
    }
    // index.html, site.webmanifest 1 each · navigation.css 2 · js/app.js 2 · assets/icons/a.svg 2 · data 2 files 1 each = 10
    if (portalFiles(tree) !== 10) fail(`portalFiles on the fixture: ${portalFiles(tree)}, expected 10`);
  } finally { rmSync(tree, {recursive: true, force: true}); }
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
  if (!guide.includes(`citymeter-shell\` ${STARTER.shell.version} |`)) fail('STARTER.md shell version differs from starter.json');
  const th = n => n.toLocaleString('en-US');
  for (const n of [b.perDemo, th(p.files), th(p.headroomToWarn), th(p.headroomToLimit), th(p.warnAt), th(p.limit)]) if (!guide.includes(String(n))) fail(`STARTER.md lacks the budget figure ${n}`);
  if (!guide.includes(`${b.newDemosWithin?.warn} เดโมก่อนถึงเส้นเตือน`) || !guide.includes(`${b.newDemosWithin?.limit} เดโมก่อนถึงเพดาน`)) fail('STARTER.md lacks the new-demo capacity');
  for (const [text, want] of [['https://docs.google.com/spreadsheets/d/' + 'x'.repeat(30) + '/edit', true], ['https://drive.google.com/file/d/private/view', false],
    ['https://drive.google.com/drive/folders/' + 'A1'.repeat(14), true], ['https://docs.google.com/document/d/private/edit', false]]) if (PRIVATE_LINK.test(text) !== want) fail(`private link pattern on ${text.slice(0, 40)}…`);
  for (const [text, want] of [['<a href="https://github.com/montri-th/hotel">', true], ['https://raw.githubusercontent.com/a/b', true], ['https://montri-th.github.io/hotel/', false]]) if (GITHUB_LINK.test(text) !== want) fail(`GitHub link pattern on ${text}`);
  for (const [text, want] of [[`ID = '1${'aB_'.repeat(14)}x'`, true], [`sha = '${'0f'.repeat(32)}'`, false], [`k = '1${'ab'.repeat(20)}'`, false]]) if (hasPrivateId(text) !== want) fail(`bare id pattern on ${text.slice(0, 24)}…`);
  console.log(failures ? `${failures} self-test failure(s)` : `PASS new-demo starter ${STARTER.version}: ${STARTER.archetypes.length} archetypes · ${STARTER.steps.length} steps · ${STARTER.checks.length} checks · ${STARTER.contextSets.length} context sets · budget ${STARTER.fileBudget.perDemo} files`);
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
