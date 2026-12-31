#!/usr/bin/env node
/**
 * How the data may be used: terms/index.html and en/terms/index.html, with the head, the header and the footer of the page
 * of all demos. The words are here, in both languages, one list each: say in plain words what a reader may do, what to ask
 * first, and what belongs to somebody else already. Never say more is forbidden than is: what comes from OpenStreetMap
 * stays open under its own licence.
 *
 *   node scripts/build-terms.mjs [--check]
 */
import {readFileSync, writeFileSync, mkdirSync, existsSync} from 'node:fs';

export const UPDATED = {th: '1 มกราคม 2570', en: '1 January 2027', iso: '2027-01-01'};
const MAIL = 'hello@landometer.com', OSM = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap contributors</a>',
  ODBL = '<a href="https://opendatacommons.org/licenses/odbl/1-0/" target="_blank" rel="noopener noreferrer">ODbL</a>';
export const WORDS = {
  th: {
    title: 'ใช้ข้อมูลบนเว็บนี้ได้แค่ไหน', eyebrow: 'CityMETER · เดโม', home: 'ดูเดโมทั้งหมด', other: 'English',
    lead: 'ดู ค้น แชร์ลิงก์ และอ้างตัวเลขได้เลย ถ้าอยากได้ทั้งชุด หรือจะให้โปรแกรมดึงไป คุยกับเราก่อน',
    description: 'สิ่งที่ทำกับข้อมูลบนเดโม CityMETER ได้เลย สิ่งที่ขอให้คุยกับเราก่อน และส่วนที่ใช้ตามเงื่อนไขของเจ้าของเดิม',
    free: ['ทำได้เลย ไม่ต้องขอ', [
      'เปิดดู ค้นหา เทียบ และแชร์ลิงก์ของสถานที่หรือพื้นที่',
      'อ้างตัวเลขหรือใช้ภาพหน้าจอในงานของคุณ โดยบอกชื่อชุดข้อมูล แหล่งที่มา วันที่ของข้อมูล และใส่ลิงก์กลับมาที่หน้านั้น',
      'ใช้ข้อมูลของพื้นที่ที่คุณเปิดดู ช่วยตัดสินใจเรื่องของคุณหรือของบริษัทคุณ',
      'ให้ผู้ช่วย AI ของคุณอ่านหน้าที่คุณเปิดอยู่ เพื่อตอบคำถามของคุณ']],
    ask: ['คุยกับเราก่อน', [
      'คัดลอกทั้งชุดหรือส่วนใหญ่ของชุด ไม่ว่าจะใช้โปรแกรม ส่วนเสริมของเบราว์เซอร์ หรือไล่เก็บทีละหน้า',
      'นำข้อมูลไปเผยแพร่ต่อ ขายต่อ หรือทำเป็นฐานข้อมูลหรือบริการของคุณ',
      'นำข้อมูลไปฝึกโมเดล AI']],
    theirs: ['ส่วนที่มีเจ้าของอยู่แล้ว', [
      `แผนที่ ถนน และรูปอาคารจำนวนมากมาจาก OpenStreetMap (${OSM}) ใช้ต่อได้ตามสัญญา ${ODBL} หัวข้อ “คุยกับเราก่อน” ไม่ได้จำกัดข้อมูลส่วนนี้ ถ้าอยากได้ชุดที่เราทำต่อจาก OpenStreetMap ขอได้ทางอีเมลด้านล่าง`,
      'ข้อมูลเปิดของหน่วยงานรัฐใช้ได้ตามเงื่อนไขของหน่วยงานนั้น ชื่อหน่วยงานอยู่ในหัวข้อ “วิธีจัดทำข้อมูล” ของแต่ละเดโม',
      'โลโก้ ชื่อแบรนด์ และเนื้อหาบนเว็บต้นทางเป็นของเจ้าของแบรนด์และเว็บนั้น เราใส่ลิงก์ให้ไปอ่านต่อที่ต้นทาง']],
    whole: ['อยากได้ทั้งชุด หรืออยากต่อกับระบบของคุณ', 'บอกเราว่าอยากใช้ชุดไหน พื้นที่ไหน และเอาไปทำอะไร แล้วเราจะตอบว่าส่งให้ได้แบบไหน', 'เขียนถึงเรา', 'ขอใช้ข้อมูล CityMETER'],
    care: ['ก่อนนำไปใช้จริง', 'ข้อมูลรวบรวมจากหลายแหล่ง แต่ละหน้าบอกวันที่และสิ่งที่ยังไม่ครบไว้ ข้อมูลเหล่านี้ไม่ใช่เอกสารราชการ และไม่ยืนยันสิทธิในที่ดิน ขอบเขตการปกครอง หรือผลของธุรกิจ ตรวจกับแหล่งต้นทางก่อนใช้ทำสัญญาหรือยื่นเรื่องกับหน่วยงาน'],
    when: `ใช้ตั้งแต่ ${UPDATED.th}`,
  },
  en: {
    title: 'How the data on this site may be used', eyebrow: 'CityMETER · Demos', home: 'All demos', other: 'ไทย',
    lead: 'Look, search, share links and quote figures as you like. For a whole dataset, or to let a program collect it, talk to us first.',
    description: 'What you may do with the data of the CityMETER demos, what to ask us first, and what follows the terms of its own owner.',
    free: ['No need to ask', [
      'Open, search and compare the pages, and share the link of a place or an area',
      'Quote a figure or use a screenshot in your work, with the name of the dataset, its source, the date of the data and a link back to the page',
      'Use what a page says of an area you look at to decide something of your own, or for your company',
      'Let your own AI assistant read the page you have open, to answer your question']],
    ask: ['Talk to us first', [
      'To copy a whole dataset or most of one, with a program, a browser extension or page by page',
      'To publish or sell the data again, or to make a database or a service of your own from it',
      'To train an AI model on it']],
    theirs: ['What belongs to somebody else already', [
      `Maps, roads and many building shapes come from OpenStreetMap (${OSM}) and may be used under the ${ODBL} licence. “Talk to us first” does not limit that part. Ask by e-mail, below, for the sets we made from OpenStreetMap.`,
      'Open data of a public agency follows the terms of that agency. Each demo names its agencies under “How the data was made”.',
      'Logos, brand names and what stands on a source’s own site belong to their owners. We link to the source for the rest.']],
    whole: ['For a whole dataset, or a link to your own system', 'Tell us which dataset, which area and what it is for, and we will say what we can send.', 'Write to us', 'Using CityMETER data'],
    care: ['Before you act on it', 'The data comes from many sources, and each page gives its dates and what is still missing. It is not an official document, and it does not confirm rights in land, administrative boundaries or business results. Check with the source before you sign a contract or file a request with an agency.'],
    when: `In use since ${UPDATED.en}`,
  },
};
const root = new URL('../', import.meta.url), esc = v => String(v).replace(/&(?![a-z]+;)/g, '&amp;');
const STYLE = `<style>.terms-page .keep{white-space:nowrap}.terms-page h2{margin:40px 0 12px;font-family:var(--summary-display);font-size:22px;line-height:1.4}.terms-page ul{margin:0;padding-left:1.2em}.terms-page li,.terms-page p{max-width:44em;line-height:1.8}.terms-page li+li{margin-top:8px}.terms-page .button{display:inline-flex;align-items:center;min-height:48px;margin-top:8px}.terms-page .terms-when{margin-top:40px;color:var(--text-secondary,inherit);font-size:14px}</style>`;

/** One page, from the page of all demos in the same language. */
export function page(lang, hub) {
  const w = WORDS[lang], here = lang === 'en' ? 'en/terms/' : 'terms/', there = lang === 'en' ? 'en/demos/' : 'demos/', up = lang === 'en' ? '../../' : '../';
  const head = hub.slice(0, hub.indexOf('</head>'));
  const swap = (text, from, to, what) => { if (!from.test(text)) throw new Error(`the page of all demos has no ${what}`); return text.replace(from, to); };
  let top = head.replaceAll(`CityMETER/${there}`, `CityMETER/${here}`).replaceAll('CityMETER/demos/"', 'CityMETER/terms/"').replaceAll('CityMETER/en/demos/"', 'CityMETER/en/terms/"');
  top = swap(top, /<title>[^<]*<\/title>/, `<title>${w.title} · CityMETER</title>`, 'title');
  top = swap(top, /(<meta name="description" content=")[^"]*/, `$1${w.description}`, 'description');
  top = swap(top, /(<meta property="og:title" content=")[^"]*/, `$1${w.title} · CityMETER`, 'og:title');
  top = swap(top, /(<meta property="og:description" content=")[^"]*/, `$1${w.description}`, 'og:description');
  top = top.replace(/<link rel="alternate" type="application\/json"[^>]*>/, '').replace(/<meta name="citymeter:demo-hub"[^>]*>/, '').replace(/<script defer src="[^"]*demo-hub-public[^"]*"><\/script>/, '').replace(/<script type="application\/json" id="demo-hub-config">.*?<\/script>/s, '');
  const header = `<header class="hub-header"><a class="hub-logo" href="${up}"><img src="${up}media/landometer-logo-horizontal.png" width="172" height="47" alt="Landometer"/></a><nav aria-label="${lang === 'en' ? 'Menu' : 'เมนู'}"><a href="${up}${there}">${w.home}</a><a href="${up}${lang === 'en' ? 'terms/' : 'en/terms/'}" hreflang="${lang === 'en' ? 'th' : 'en'}" lang="${lang === 'en' ? 'th' : 'en'}" data-hub-lang>${w.other}</a></nav></header>`;
  const list = ([title, items]) => `<h2>${title}</h2>\n<ul>${items.map(t => `<li>${t}</li>`).join('')}</ul>`;
  const footer = hub.slice(hub.indexOf('<footer '), hub.indexOf('</footer>') + 9);
  return `${top}${STYLE}</head>
<body class="catalog-detail-page demo-hub-page terms-page" id="top"><a class="hub-skip" href="#main-content">${lang === 'en' ? 'Skip to content' : 'ข้ามไปเนื้อหา'}</a>
${header}
<main id="main-content" class="hub-main">
<section class="hub-hero" aria-labelledby="hub-title"><p class="eyebrow">${w.eyebrow}</p><h1 id="hub-title">${w.title.replace(/ได้แค่ไหน$/, '<span class="keep">$&</span>')}</h1><p class="hub-lead">${w.lead}</p></section>
${list(w.free)}
${list(w.ask)}
${list(w.theirs)}
<h2>${w.whole[0]}</h2>
<p>${w.whole[1]}</p>
<p><a class="button button-accent" href="mailto:${MAIL}?subject=${encodeURIComponent(w.whole[3])}">${w.whole[2]} · ${MAIL}</a></p>
<h2>${w.care[0]}</h2>
<p>${esc(w.care[1])}</p>
<p class="terms-when">${w.when}</p>
</main>
${footer}</body></html>
`;
}
const check = process.argv.includes('--check'); let wrong = 0;
for (const lang of ['th', 'en']) {
  const out = new URL(lang === 'en' ? 'en/terms/index.html' : 'terms/index.html', root), html = page(lang, readFileSync(new URL(lang === 'en' ? 'en/demos/index.html' : 'demos/index.html', root), 'utf8'));
  if (check) { if (!existsSync(out) || readFileSync(out, 'utf8') !== html) { wrong++; console.error(`${out.pathname}: run node scripts/build-terms.mjs`); } }
  else { mkdirSync(new URL('./', out), {recursive: true}); writeFileSync(out, html); console.log(out.pathname, html.length); }
}
if (check) { console.log(wrong ? 'terms: out of date' : 'terms: both pages are what the script writes'); process.exitCode = wrong ? 1 : 0; }
