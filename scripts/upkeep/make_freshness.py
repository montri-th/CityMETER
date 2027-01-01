#!/usr/bin/env python3
"""data/freshness.json of every CityMETER demo (citymeter-freshness/1), written from the demo's own data.

  python3 -I make_freshness.py [--repos DIR] [--hub DIR] [--on YYYY-MM-DD] [--check] [demo …]

No date is typed here. `newest` and `read` name a file of the demo and the place in it (`file#path|filter`), and the script
reads it; `None` means that the demo's data does not say, and the file then holds null. A place that is gone, a text without the
date it had, or two different answers stop the script with one line that names the demo and the source.

  path     a.b.c · [3] · [-1] · [*] every element · .* every value · [id=X] the element with that id · a “?” after a step: skip where it is absent
  filters  measured        a trend row list: the last period that was measured (never the end of the axis); measured:part one part
           max · min       the newest or the oldest of several
           be              a Buddhist year (2568, 2568/2) as the year of the common era
           date            the first date written in a text, Thai or English (“13 Nov 2026”, “พ.ค. 2569”)
           fyq             “FY2568 Q3”, a quarter of the Thai fiscal year, as its last month
           /regex/         the first group of the match

`cyc` is where the rhythm of a source is written: (document, words that stand in it). The document is the demo's method, the
method of the demo a copy came from (`road:DATA_METHOD.md`) or the hub's ledger (docs/time-series/plan.json; there also as
`#path` to the field that states it). `#` in the words stands for any digit, so that a new year in the document is no stop.
Without such words the rhythm is `unknown` and the source is never called late.
"""
import argparse
import datetime as dt
import fnmatch
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
HUB = next((p for p in (HERE / 'hub', *HERE.parents) if (p / 'docs/time-series/plan.json').exists()), HERE / 'hub')
REPOS = HERE / 'repos' if (HERE / 'repos').is_dir() else HUB.parent         # the demos stand side by side, the hub among them
SCHEMA = 'citymeter-freshness/1'
LATE = {'daily': 3, 'monthly': 75, 'quarterly': 200, 'yearly': 550, 'round': 365, 'event': None, 'unknown': None}
AA = 'administrativearea'
DM = 'DATA_METHOD.md'
PLAN = 'hub:docs/time-series/plan.json'



def beside(repos, demo):
    """Another demo's folder, read only for its documents and the names of its series: among the demos given, else the copies beside this script."""
    return next((p for p in (repos / demo, REPOS / demo, HUB.parent / demo) if p.is_dir()), repos / demo)


class Stop(SystemExit):
    pass


def need(ok, *what):
    if not ok:
        raise Stop('make_freshness: ' + ' · '.join(str(x) for x in what))


# ---------------------------------------------------------------- reading a date where the demo keeps it
MONTHS = {'ม.ค.': 1, 'ก.พ.': 2, 'มี.ค.': 3, 'เม.ย.': 4, 'พ.ค.': 5, 'มิ.ย.': 6, 'ก.ค.': 7, 'ส.ค.': 8, 'ก.ย.': 9, 'ต.ค.': 10, 'พ.ย.': 11, 'ธ.ค.': 12,
          'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4, 'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8, 'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12}
WRITTEN = re.compile(r'(?:(\d{1,2}) )?(' + '|'.join(re.escape(m) for m in MONTHS) + r')[a-z]* (\d{4})')
TOKEN = re.compile(r'(?:\.?(\*|[A-Za-z0-9_-]+)|\[(-?\d+|\*)\]|\[([A-Za-z]+)=([^\]]+)\])(\?)?')
PERIOD = re.compile(r'^\d{4}(-\d{2}(-\d{2})?)?$')
COUNTED = ('measured', 'measured_zero')
RHYTHM = {'MONTH': 'monthly', 'YEAR': 'yearly'}
_docs = {}
_code = {}


def load(path):
    if path not in _docs:
        _docs[path] = json.loads(path.read_text(encoding='utf-8'))
    return _docs[path]


def select(doc, path, where):
    values, i = [doc], 0
    while i < len(path):
        m = TOKEN.match(path, i)
        need(m and m.end() > i, where, f'cannot read the path at “{path[i:]}”')
        i, out = m.end(), []
        key, index, field, wanted, maybe = m.groups()
        for v in values:
            if key == '*' or index == '*':
                out += list(v.values()) if isinstance(v, dict) else list(v)
            elif key is not None:
                need(maybe or (isinstance(v, dict) and key in v), where, f'no “{key}” there')
                out += [v[key]] if key in v else []
            elif index is not None:
                there = isinstance(v, list) and -len(v) <= int(index) < len(v)
                need(maybe or there, where, f'no element {index} there')
                out += [v[int(index)]] if there else []
            else:
                hit = [x for x in v if isinstance(x, dict) and str(x.get(field)) == wanted]
                need(hit or maybe, where, f'no element with {field}={wanted}')
                out += hit[:1]
        values = out
    return values


def written(text, where):
    m = WRITTEN.search(str(text))
    need(m, where, f'no date in “{str(text)[:60]}”')
    y = int(m[3])
    y -= 543 if y > 2400 else 0
    return f'{y}-{MONTHS[m[2]]:02d}' + (f'-{int(m[1]):02d}' if m[1] else '')


def apply(values, name, where):
    if name in ('max', 'min'):
        clean = [v for v in values if v not in (None, '', -1, '-1')]
        need(clean, where, 'nothing to compare')
        return [(max if name == 'max' else min)(str(v) for v in clean)]
    if name.startswith('measured'):
        part = name.partition(':')[2]
        found = [r[0] for rows in values for r in rows if r[2] in COUNTED and (not part or (len(r) > 3 and r[3] == part))]
        need(found, where, 'no measured period')
        return [max(found)]
    if name == 'be':
        out = []
        for v in values:
            m = re.match(r'^(2[45]\d\d)', str(v))
            need(m or v in (None, '', -1, '-1'), where, f'“{v}” is no Buddhist year')
            if m:
                out.append(str(int(m[1]) - 543))
        return out
    if name == 'date':
        return [written(v, where) for v in values]
    if name == 'fyq':
        out = []
        for v in values:
            m = re.search(r'FY(2\d{3}) Q([1-4])', str(v))
            need(m, where, 'no fiscal quarter there')
            y, q = int(m[1]) - 543, int(m[2])
            out.append(f'{y - 1}-12' if q == 1 else f'{y}-{3 * (q - 1):02d}')
        return out
    if name.startswith('/') and name.endswith('/'):
        out = []
        for v in values:
            m = re.search(name[1:-1], str(v))
            need(m, where, f'“{str(v)[:60]}” does not hold {name}')
            out.append(m[1])
        return out
    raise Stop(f'make_freshness: {where} · unknown filter {name}')


def read_place(root, ref, where, raw=False):
    """The one value a reference names. The checker of the hub reads the same references (scripts/check-freshness.mjs)."""
    file, _, rest = ref.partition('#')
    path, *filters = re.split(r'\|(?![^/]*/(?:\||$))|\|(?=/)', rest)
    need((root / file).exists(), where, f'{file} is not there')
    values = select(load(root / file), path, where)
    for f in filters:
        values = apply(values, f, where)
    seen = sorted({str(v) for v in values if v not in (None, '')})
    need(len(seen) == 1, where, f'{ref} gives {len(seen)} answers' + (f' ({seen[0]} … {seen[-1]}): say max or min' if seen else ''))
    if raw:
        return seen[0]
    v = seen[0]
    if re.match(r'^\d{4}-\d{2}-\d{2}[T ]', v):
        v = v[:10]
    need(PERIOD.match(v), where, f'{ref} gives “{v[:60]}”, which is no year, month or day')
    return v


# ---------------------------------------------------------------- the entries
def S(id, th, en, cycle, newest=None, read=None, lane='B', uses='count map', cyc=None, after=None, why=None, url=None, files=(), concludes=''):
    """A source the demo holds itself. lane A: a script reads it · B: it lives in the research sheet, its writer brings the next round · C: a person has to load, decide or ask (also where CityMETER's own database holds no newer round)."""
    return {'kind': 'own', 'id': id, 'th': th, 'en': en, 'cycle': cycle, 'newest': newest, 'read': read, 'lane': lane, 'uses': uses.split(),
            'cyc': cyc, 'after': after, 'why': why, 'url': url, 'files': list(files), 'concludes': concludes.split()}


def L(source, uses, demo=AA, files=()):
    """A series the page reads beside it, from another demo's published files: that demo's file holds its dates. `files`: the small file of that demo the page reads, or a file made from it."""
    return {'kind': 'lent', 'demo': demo, 'source': source, 'uses': uses.split(), 'files': list(files)}


SHEET_ROUND = (DM, 'esearch master')
#: What the eight demos with the shared area section (js/context-trends.js) read from Administrative Area.
AREA = [L('civil-register', 'population'), L('births-moves', 'births-deaths moves'), L('employment', 'employment'), L('electricity', 'electricity-residential electricity-business')]
#: The rail stations a demo carries from CityMETER · Transit.
RAIL = lambda file, uses='aha-rail rail-compare action=select-station': S('rail-stations', 'สถานีรถไฟฟ้า · CityMETER Transit', 'Rail stations · CityMETER Transit', 'round', f'{file}#meta.context.rail.asOf', None, 'B', uses, (DM, 'transit-data-'))
FILES = {      # demo → {data file the page reads: why no source speaks for it}, for a name that holds figures in other demos
    'landexpropriation': {'data/districts.json': 'outlines and names of areas and lines', 'data/places.json': 'outlines and names of areas and lines'},
    'housesale': {'data/units.json': 'shapes of buildings and grounds'},
    'landsale': {'data/checklist.json': 'what to check before buying, in the words of the agencies it links to'},
}

PLACE_HISTORY = lambda f, uses: [
    S('rail-riders', 'ผู้โดยสารแอร์พอร์ต เรล ลิงก์ รายสถานี · กรมการขนส่งทางราง', 'Airport Rail Link riders by station · Department of Rail Transport', 'monthly', f'{f}#series.rail-riders.end', f'{f}#sources[key=ridership].readOn', 'B', uses['rail-riders'], (DM, 'entries and exits | months 2022-01')),
    S('school-students', 'นักเรียนรายโรงเรียนรายปีการศึกษา · CityMETER School', 'Students by school and academic year · CityMETER School', 'yearly', f'{f}#series.students-obec.end', f'{f}#sources[key=students].readOn', 'A', uses['students'], (DM, 'students per school and year')),
    S('university-students', 'นักศึกษารายหน่วยรายงาน ภาคการศึกษาที่ 1 · กระทรวงการอุดมศึกษาฯ', 'University students by reporting unit, first semester · Ministry of Higher Education', 'yearly', f'{f}#series.uni-students.end', f'{f}#sources[key=uni-students].readOn', 'B', uses['uni-students'], (DM, 'University students (first semester)')),
    S('health-visits', 'ผู้ป่วยนอกและผู้ป่วยในรายสถานพยาบาล รายปีงบประมาณ · กระทรวงสาธารณสุข', 'Outpatient visits and inpatient cases by facility and fiscal year · Ministry of Public Health', 'yearly', f'{f}#series.opd-visits.end', f'{f}#sources[key=opd].readOn', 'A', uses['health'], (DM, 'Outpatient visits per fiscal year')),
    S('hotel-register-uti', 'ห้องพักตามทะเบียนโรงแรมจังหวัดอุทัยธานี', 'Rooms in Uthai Thani’s hotel register', 'yearly', f'{f}#series.hotel-rooms.end', f'{f}#sources[key=hotel-rooms].readOn', 'B', uses['hotel-rooms'], (DM, 'registered hotels with a figure in every year')),
    S('land-allocation', 'ระเบียนจัดสรรที่ดินตามปีที่ยื่นคำขอ · กรมที่ดิน', 'Land allocation records by year of request · Department of Lands', 'event', f'{f}#series.allocations.end', f'{f}#sources[key=permits].readOn', 'B', uses['allocations'], (DM, 'Land allocation records by year of request')),
]
#: Roads, rail, expropriation and firms round a place: data/nearby-proxies.json of three demos.
NEARBY = lambda f, area=False: [
    S('road-counts', 'ยอดนับรถของกรมทางหลวง ผ่าน CityMETER Road และ Land Expropriation', 'Vehicle counts of the Department of Highways, through CityMETER Road and Land Expropriation', 'yearly', f'{f}#road.doh.year', f'{f}#road.asOf', 'B', 'rule:road-high rule:road-up rule:road-down', ('road:' + DM, 'กรมทางหลวง ปี 25##')),
    S('road-junctions', 'ยอดนับรถที่ทางแยกของกรุงเทพมหานคร ผ่าน CityMETER Road', 'Vehicle counts at Bangkok’s junctions, through CityMETER Road', 'monthly', f'{f}#road.junctions.to', f'{f}#road.asOf', 'A', 'rule:junction-high', ('road:' + DM, 'ไฟล์รายเดือน')),
    S('rail-projects', 'สถานีรถไฟฟ้าที่เปิดแล้วและที่กำลังสร้าง · CityMETER Transit', 'Rail stations, open and under construction · CityMETER Transit', 'round', f'{f}#rail.asOf', None, 'B', 'rule:rail-in rule:rail-soon rule:p-rail' if area else 'rule:rail-near rule:rail-soon', (DM, 'CityMETER Transit')),
    S('expropriation', 'เขตที่ดินที่จะเวนคืนและถนนใหม่ · ราชกิจจานุเบกษา ผ่าน CityMETER Land Expropriation', 'Expropriation decrees and new roads · Royal Gazette, through CityMETER Land Expropriation', 'event', f'{f}#land.asOf', None, 'B', 'rule:zone rule:p-zone rule:road-soon rule:p-road' if area else 'rule:zone rule:road-soon', (AA + ':' + DM, 'พระราชกฤษฎีกาที่ยังไม่หมดอายุ')),
    S('road-access', 'รถขับมาถึงได้จากรอบด้านแค่ไหน แบบจำลองจากถนนของ OpenStreetMap · CityMETER Road Accessibility', 'How much of the surroundings can drive here, modelled on OpenStreetMap roads · CityMETER Road Accessibility', 'round', f'{f}#access.asOf', None, 'A',
      'rule:drive-high rule:drive-low rule:one-way', ('roadaccessibility:' + DM, 'ใบรับของแต่ละรอบ')),
    S('firms', 'นิติบุคคลจดใหม่และเลิก รายอำเภอรายเดือน · กรมพัฒนาธุรกิจการค้า ผ่าน CityMETER Company', 'Businesses registered and dissolved by district and month · Department of Business Development, through CityMETER Company', 'monthly', f'{f}#firms.windows.new.latest[-1]', None, 'B', 'rule:biz-up rule:biz-down rule:biz-closed rule:biz-dense rule:biz-thin', ('company:' + DM, 'DBD monthly registrations and dissolutions')),
]

#: Table 17.1, from which two demos model the overnight visitors round a place.
GUESTS = lambda ref, uses: S('guests-by-province', 'ผู้เข้าพักรายจังหวัดรายปี (ตาราง 17.1) · กระทรวงการท่องเที่ยวและกีฬา', 'Guests by province and year (table 17.1) · Ministry of Tourism and Sports', 'yearly',
                             ref + r'|/พ\.ศ\. (25\d\d)/|be', None, 'B', uses, ('commercialdistrict:' + DM, "The province's guests of the year"))
#: What the evidence cards and trend charts of the two place demos read from Administrative Area.
DISTRICT = 'rule:dist-pop-up rule:dist-pop-down rule:dist-work-up rule:dist-work-down'
PLACE_AREA = lambda: [L('civil-register', 'population ' + DISTRICT), *(dict(e) for e in AREA[1:]), L('projection', 'rule:ahead-up rule:ahead-down rule:ahead-work-up rule:ahead-work-down'), L('household-survey', 'rule:inc-up rule:inc-down rule:tight'), L('flood', 'rule:flood-seen')]

#: The figures of the province block («จังหวัดนี้เทียบ 77 จังหวัด», data/context/province-figures.json) by their source; three pages show it.
FIGURES = {'civil-register-card': 'pop popYoy', 'civil-register': 'age014 age60 density', 'visitors': 'vis rcpt rcptPv visPc foreign visYoy', 'vehicles-new': 'cars', 'companies': 'coNew coCap coNewPk coNewYoy coDis',
           'births-moves': 'netMoves birthsPk', 'employment': 'emp empRatio empYoy', 'electricity': 'elecBiz elecResPc elecResYoy elecBizYoy', 'health-workforce': 'docPk', 'condo-registrations': 'condo5y',
           'household-survey': 'hh hhInc hhIncChg hhSize hhMkt hhExp hhExpShare', 'vehicle-stock': 'carStock bevShare', 'homes-model': 'homeDens', 'road-access': 'roadReach', 'local-revenue': 'inc incPc incYoy', 'gpp': 'gpp gppPc', 'flood': 'floodAvg floodMax'}
#: … and the counts from the registers of other demos, whose own pages hold their dates.
FIGURES_OF_REGISTERS = set('students facWk facPk roomsPk uniPk centrePk grocPk bankPk autoPk furnPk optPk beautyPk apparelPk goldPk sportPk cinemaPk bizPk restPk pharmPk hobbyPk'.split())
IN_BLOCK = lambda source: ' '.join('pf:' + x for x in FIGURES[source].split())


def with_figures(rows, lend=False):
    """Adds the figures of the block to the sources that hold them; `lend`: also lends the sources the page shows nowhere else."""
    left = dict(FIGURES)
    for e in rows:
        source = e['source'] if e['kind'] == 'lent' else e['id'] if not lend else None
        if source in left:
            e['uses'] = e['uses'] + ['pf:' + x for x in left.pop(source).split()]
    need(lend or not left, AA, f'no entry for the sources of the province block: {" ".join(left)}')
    return rows + [L(source, IN_BLOCK(source)) for source in left]


def shop(name):
    """The fifteen generated shops share one entry; their words and the area series they read stand in js/dataset.js."""
    def entry(root):
        text = (root / 'js/dataset.js').read_text(encoding='utf-8')
        word = lambda key: (re.search(rf'^  {key}: ["\'](.+?)["\'],$', text, re.M) or need(False, name, f'js/dataset.js names no {key}'))[1]
        ctx = re.search(r'^export const CONTEXT = Object\.freeze\((\{.*\})\);$', text, re.M)
        need(ctx, name, 'js/dataset.js holds no CONTEXT')
        measure = json.loads(ctx[1])['measure']
        source = {m: s for s, ms in MEASURES.items() for m in ms}.get(measure)
        need(source, name, f'no source of Administrative Area publishes {measure}')
        return [S('listings', f'รายการ{word("nounTh")} · ทะเบียนวิจัย CityMETER', f'Listings of {word("nounEn")} · CityMETER research register', 'round', 'data/shops.json#meta.asOf', 'data/shops.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย CityMETER')),
                S('neighbourhoods', 'ขอบเขตย่าน · ทะเบียนย่านกลาง CityMETER', 'Neighbourhood outlines · CityMETER central neighbourhood registry', 'round', None, 'data/neighborhoods.geojson#metadata.checkedOn', 'B', 'rank-title', (DM, 'ทะเบียนย่านกลาง CityMETER')),
                L(source, measure)]
    return entry


#: The measures each source of Administrative Area is published as (the `data-measure` of a chart).
MEASURES = {
    'civil-register': ['population', 'population-age-0-14', 'population-age-15-59', 'population-age-60-plus', 'population-female-15-59'],
    'visitors': ['visitors', 'visitors-year'], 'vehicles-new': ['vehicles-new', 'vehicles-new-motorcycle', 'vehicles-new-all'], 'companies': ['companies', 'companies-capital'],
    'births-moves': ['births-deaths', 'moves'], 'employment': ['employment'], 'electricity': ['electricity-residential', 'electricity-business'],
    'health-workforce': ['health-doctors', 'health-nurses'], 'condo-registrations': ['condo-registrations', 'condo-registrations-month', 'condo-registrations-month-units'],
    'household-survey': ['household-income', 'household-spending'], 'local-revenue': ['local-revenue'], 'flood': ['flood-share']}
T = 'data/trend/'

DEMOS = {
    AA: [
        S('civil-register', 'คนในทะเบียนราษฎรรายเดือน · กรมการปกครอง', 'Registered population by month · Department of Provincial Administration', 'monthly', f'{T}population-pack/TH.json#docs.population.areas.TH|measured', f'{T}population-pack/TH.json#docs.population.source.retrievedAt', 'A', ' '.join(MEASURES['civil-register']) + ' rule:dist-pop-up rule:dist-pop-down rule:dist-work-down', (DM, 'The monthly population files')),
        S('civil-register-card', 'คนในทะเบียนราษฎรของการ์ดจังหวัด · กรมการปกครอง', 'Registered population on the province card · Department of Provincial Administration', 'monthly', 'data/provinces-data.json#metadata.sources.bora_population_control.period|/, (\\d{4}-\\d{2})$/', 'data/index.json#meta.sheetReadOn', 'B', 'li-kpi-title li-ckpi-title', (DM, 'The monthly population files')),
        S('visitors', 'ผู้เยี่ยมเยือนรายจังหวัดรายเดือน · กระทรวงการท่องเที่ยวและกีฬา', 'Visitors by province and month · Ministry of Tourism and Sports', 'monthly', f'{T}visitors.json#areas.*|measured', f'{T}visitors.json#source.retrievedAt', 'B', ' '.join(MEASURES['visitors']) + ' rule:visit-swing', (DM, 'visitors per month (person-visits)')),
        S('vehicles-new', 'รถจดทะเบียนใหม่รายเดือน · กรมการขนส่งทางบก', 'New vehicle registrations by month · Department of Land Transport', 'monthly', f'{T}vehicles-new.json#areas.TH|measured', f'{T}vehicles-new.json#source.retrievedAt', 'B', ' '.join(MEASURES['vehicles-new']), (DM, 'the Department of Land Transport\'s monthly files')),
        S('companies', 'นิติบุคคลจดใหม่และเลิกรายเดือน · กรมพัฒนาธุรกิจการค้า', 'Businesses registered and dissolved by month · Department of Business Development', 'monthly', f'{T}companies.json#areas.TH|measured', f'{T}companies.json#source.retrievedAt', 'B', ' '.join(MEASURES['companies']) + ' rule:close-rate', (DM, 'businesses registered and dissolved per month'), files=[f'{T}companies-capital.json']),
        S('births-moves', 'การเกิด การตาย และการย้ายตามทะเบียนบ้าน รายปี · กรมการปกครอง ผ่านสำนักงานสถิติแห่งชาติ', 'Births, deaths and registered moves by year · Department of Provincial Administration, through the National Statistical Office', 'yearly', f'{T}births-deaths.json#areas.TH|measured', f'{T}births-deaths.json#source.retrievedAt', 'B', ' '.join(MEASURES['births-moves']), (DM, 'read with the shared module\'s yearly rule'), url=f'{T}births-deaths.json#source.url'),
        S('employment', 'ผู้มีงานทำรายจังหวัด เฉลี่ยทั้งปี · สำนักงานสถิติแห่งชาติ', 'People employed by province, mean of the year · National Statistical Office', 'yearly', f'{T}employment.json#areas.TH|measured', f'{T}employment.json#source.retrievedAt', 'B', 'employment', (DM, 'the mean of the year\'s four quarters'), url=f'{T}employment.json#source.url'),
        S('electricity', 'ไฟฟ้าที่บ้านและกิจการใช้ รายจังหวัดรายปี · กระทรวงพลังงาน', 'Electricity sold to homes and businesses, by province and year · Ministry of Energy', 'yearly', f'{T}electricity-residential.json#areas.TH|measured', f'{T}electricity-residential.json#source.retrievedAt', 'B', ' '.join(MEASURES['electricity']), (DM, 'read with the shared module\'s yearly rule'), url=f'{T}electricity-residential.json#source.url', files=[f'{T}electricity-business.json']),
        S('health-workforce', 'แพทย์และพยาบาลรายจังหวัดรายปี · กระทรวงสาธารณสุข', 'Doctors and nurses by province and year · Ministry of Public Health', 'yearly', f'{T}health-doctors.json#areas.TH|measured', f'{T}health-doctors.json#source.retrievedAt', 'B', ' '.join(MEASURES['health-workforce']), (DM, 'doctors by province and year'), url=f'{T}health-doctors.json#source.url'),
        S('health-latest', 'บุคลากรรอบล่าสุดของแต่ละสถานพยาบาล · กระทรวงสาธารณสุข', 'Staff in each facility’s latest report · Ministry of Public Health', 'event', f'{T}health-latest.json#areas.TH.snapTo', f'{T}health-latest.json#source.retrievedAt', 'A', '', (DM, 'each unit reports on its own date'), url=f'{T}health-latest.json#source.url'),
        S('condo-registrations', 'อาคารชุดจดทะเบียนรายเดือน · กรมที่ดิน', 'Condominiums registered by month · Department of Lands', 'monthly', f'{T}condo-registrations-month.json#areas.TH|measured', f'{T}condo-registrations-month.json#source.retrievedAt', 'B', ' '.join(MEASURES['condo-registrations']), (DM, 'monthly condominium registration report'), url=f'{T}condo-registrations-month.json#source.url'),
        S('household-survey', 'รายได้และรายจ่ายครัวเรือน จากการสำรวจทุกสองปี · สำนักงานสถิติแห่งชาติ', 'Household income and spending, a survey every second year · National Statistical Office', 'yearly', f'{T}household-income.json#areas.TH|measured', f'{T}household-income.json#source.retrievedAt', 'B', 'household-income household-spending rule:th-income-up rule:th-income-down rule:inc-up rule:inc-down rule:tight rule:th-market market', (DM, 'asks income every second year'), after=915, why='the survey asks income every second year: 730 days, and the half year a yearly source gets'),
        S('local-revenue', 'รายได้องค์กรปกครองส่วนท้องถิ่น รายปีงบประมาณ · กรมส่งเสริมการปกครองท้องถิ่น', 'Revenue of local governments by fiscal year · Department of Local Administration', 'yearly', f'{T}local-revenue.json#areas.*|measured', f'{T}local-revenue.json#source.retrievedAt', 'B', 'local-revenue li-kpi-title', (DM, 'per fiscal year')),
        S('gpp', 'ผลิตภัณฑ์จังหวัด (GPP) · สศช. ผ่านรายงานสถิติรายปีของสำนักงานสถิติแห่งชาติ', 'Gross provincial product · NESDC, through the yearbook of the National Statistical Office', 'yearly', 'data/provinces-data.json#metadata.sources.gpp_2024_nso_yearbook.period|/^(\\d{4}) /', 'data/index.json#meta.sheetReadOn', 'B', 'li-kpi-title li-ckpi-title', (DM, 'NESDC via the NSO yearbook')),
        S('local-roads', 'ถนนท้องถิ่นรายจังหวัด · รายงานโครงสร้างพื้นฐานของ สนข.', 'Local roads by province · infrastructure report of the Office of Transport Policy', 'unknown', 'data/provinces-data.json#metadata.sources.local_road_province_2024.period|/^(\\d{4}) /', 'data/index.json#meta.sheetReadOn', 'B', 'li-kpi-title'),
        S('flood', 'พื้นที่ที่ดาวเทียมพบน้ำท่วม รายปี · GISTDA', 'Area where satellites saw flooding, by year · GISTDA', 'yearly', 'data/context/flood.json#years[-1]', 'data/context/flood.json#source.retrievedAt', 'C', 'flood-share rule:flood-seen rule:th-flood', (DM, 'น้ำท่วมที่ดาวเทียมพบ รายปี')),
        S('vehicle-stock', 'รถจดทะเบียนสะสมรายจังหวัด แยกชนิดเชื้อเพลิง · กรมการขนส่งทางบก', 'Vehicles on the register by province and fuel · Department of Land Transport', 'unknown', 'data/context/vehicle-stock.json#asOf', 'data/context/vehicle-stock.json#source.retrieved', 'B', '', url='data/context/vehicle-stock.json#source.page'),
        S('homes-model', 'คนต่อพื้นที่ที่มีบ้าน แบบจำลองจากทะเบียนราษฎร · CityMETER Resident', 'People by the land that holds homes, modelled from the civil register · CityMETER Resident', 'monthly', 'data/context/ground.json#sources.resident.asOf', None, 'A', 'rule:live-spread rule:live-tight', (DM, 'The monthly population files')),
        S('projection', 'ฐานของประมาณการประชากร: ทะเบียนราษฎรเดือนธันวาคม · กรมการปกครอง', 'Base of the population projection: the December register · Department of Provincial Administration', 'yearly', f'{T}population-projection/TH.json#time.history[-1]', f'{T}population-projection/TH.json#source.retrievedAt', 'A', 'proj rule:th-ahead-up rule:th-ahead-down rule:p-ahead-up rule:p-ahead-down rule:p-ahead-work-up rule:p-ahead-work-down rule:ahead-up rule:ahead-down rule:ahead-work-up rule:ahead-work-down', (DM, 'the register\'s yearly files')),
        S('area-register', 'หน่วยปกครองและสถานที่ในแต่ละหน่วย · ทะเบียนวิจัย CityMETER', 'Local governments and the places in each · CityMETER research register', 'round', None, 'data/index.json#meta.sheetReadOn', 'B', 'count map answer ranking rule:draws rule:top-shops', (DM, 'research sheet “Administrative area”'), files=['data/metrics.json']),
        S('centres', 'ศูนย์การค้าและย่านในแต่ละหน่วย · CityMETER Shopping Center และ Commercial District', 'Centres and neighbourhoods in each unit · CityMETER Shopping Center and Commercial District', 'round', 'data/context/members.json#sources.shopping.asOf', None, 'B', 'mb-title rule:ctr-high rule:planned', (DM, 'ทะเบียนปัจจุบันของ Shopping Center'), files=['data/context/members.json', 'data/context/province-figures.json']),
        *NEARBY('data/context/nearby-proxies.json', area=True),
        S('openings', 'สิ่งที่จะเปิด ขยาย หรือปิด · ประกาศของเจ้าของและข่าว', 'What opens, grows or closes · owners’ notices and the press', 'round', None, 'data/market/coming.json#readOn', 'B', 'market', (DM, 'What opens, grows or closes'), files=['data/market/coming.json']),
        S('market-research', 'เวลาเปิด จำนวนสาขาที่บริษัทรายงาน และตัวเลขตลาด · ทะเบียนวิจัย CityMETER', 'Opening hours, stores companies report and market figures · CityMETER research register', 'round', None, 'data/market/index.json#research.readOn', 'B', 'market', (DM, 'research sheet of the market layer')),
    ],
    'pharmacy': [
        S('store-register', 'ทะเบียนวิจัยร้านยา · CityMETER', 'Pharmacies · CityMETER research register', 'round', 'data/pharmacies.json#meta.asOf', 'data/pharmacies.json#meta.checkedOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('fda-licences', 'ใบอนุญาตขายยาแผนปัจจุบัน (ขย1) · สำนักงานคณะกรรมการอาหารและยา', 'Licences to sell modern medicines (Khor Yor 1) · Food and Drug Administration', 'unknown', 'data/pharmacies.json#sources[id=FDA_KHY1].asOf', 'data/pharmacies.json#sources[id=FDA_KHY1].retrievedOn', 'B', 'count map answer ranking', url='data/pharmacies.json#sources[id=FDA_KHY1].url'),
        S('council-directory', 'รายชื่อร้านยาในระบบของสภาเภสัชกรรม', 'Pharmacies in the Pharmacy Council’s system', 'unknown', None, 'data/pharmacies.json#sources[id=ACC_PHARM_DRUGSTORE].retrievedOn', 'B', 'count', url='data/pharmacies.json#sources[id=ACC_PHARM_DRUGSTORE].url'),
        S('council-quality', 'รายชื่อร้านยาคุณภาพ · สภาเภสัชกรรม', 'Quality pharmacies · Pharmacy Council', 'unknown', None, 'data/pharmacies.json#sources[id=ACC_PHARM_QUALITY].retrievedOn', 'B', 'count', url='data/pharmacies.json#sources[id=ACC_PHARM_QUALITY].url'),
        S('chain-pages', 'หน้าสาขาและหน้าทางการของเครือร้านยา', 'Branch pages of the pharmacy chains', 'round', 'data/pharmacies.json#brands[*].checkedOn|max', 'data/pharmacies.json#sources[id=CHAIN_SOURCES].retrievedOn', 'B', 'count', SHEET_ROUND),
        *AREA,
    ],
    'camera': [
        S('outlets', 'จุดขายกล้อง · ทะเบียนวิจัย CityMETER', 'Camera shops · CityMETER research register', 'round', 'data/camera.json#meta.asOf', 'data/camera.json#meta.checkedOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('neighbourhoods', 'ขอบเขตย่าน · CityMETER', 'Neighbourhood outlines · CityMETER', 'round', None, 'data/neighborhoods.geojson#metadata.checkedOn', 'A', 'rank-title', (DM, 'CityMETER production neighbourhood layer')),
    ],
    'luxurybrands': [
        S('points-of-sale', 'จุดขายแบรนด์หรู · ทะเบียนวิจัย CityMETER', 'Luxury points of sale · CityMETER research register', 'round', 'data/luxury.json#meta.asOf', 'data/luxury.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'Rounds read:')),
    ],
    'opticalshops': [
        S('listings', 'สาขาร้านแว่น · ทะเบียนวิจัย CityMETER', 'Optical shops · CityMETER research register', 'round', 'data/optical.json#meta.asOf', 'data/optical.json#meta.readOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('neighbourhoods', 'ขอบเขตย่าน · ทะเบียนย่านกลาง CityMETER', 'Neighbourhood outlines · CityMETER central neighbourhood registry', 'round', None, 'data/neighborhoods.geojson#metadata.checkedOn', 'B', 'rank-title', (DM, 'ทะเบียนย่านกลาง')),
    ],
    'fitness': [
        S('branches', 'สาขาฟิตเนสและสตูดิโอ · ทะเบียนวิจัย CityMETER', 'Fitness branches and studios · CityMETER research register', 'round', 'data/fitness.json#meta.asOf', 'data/fitness.json#meta.latestBranchCheck', 'B', 'count map answer ranking', (DM, 'Fitness Thailand — Research Master')),
        L('civil-register', 'population population-age-15-59'), *AREA[1:],
    ],
    'grocery': [
        S('store-register', 'สาขาร้านค้าปลีกอาหาร 17 เชน · ทะเบียนวิจัย CityMETER', 'Branches of 17 grocery chains · CityMETER research register', 'round', 'data/grocery.json#meta.asOf', 'data/build-receipt.json#asOf', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย'), files=['data/retail-refresh.json', 'data/detail/*', 'data/spatial/*']),
        S('register-additions', 'สาขาและแบรนด์ที่ทะเบียนวิจัย CityMETER เพิ่มหลังรอบแรก', 'Branches and brands the CityMETER research register added after the first round', 'round', 'data/register-refresh.json#sources[*][1]|max', 'data/register-refresh.json#readOn', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย')),
        S('legacy-points', 'สาขาที่ยังใช้ข้อมูลเดิมของ CityMETER ส่วนใหญ่เป็น Lotus’s', 'Branches still taken from CityMETER’s older file, mostly Lotus’s', 'round', 'data/grocery.json#sources[key=lotuss_legacy_checked].date|date', "data/grocery.json#sources[key=lotuss_legacy_checked].date|/Lotus's (.*?) \\(/|date", 'C', 'count map', (DM, 'ชีตวิจัย')),
        S('area-people', 'คนในทะเบียนราษฎรที่ใช้คิดสาขาต่อคน · กรมการปกครอง', 'Registered population behind stores per person · Department of Provincial Administration', 'monthly', 'data/grocery.json#meta.population.source|date', 'data/build-receipt.json#peopleRefresh.readOn', 'A', 'metric-population metric-capita', (DM, 'คนในทะเบียนราษฎรรายเดือน'), files=['data/areas.json'], concludes='aha-compare aha-bars unit-compare people pressed:capita'),
        *AREA,
    ],
    'restaurant': [
        S('map-register', 'ร้านอาหารบนแผนที่ CityMETER · ทะเบียนวิจัย CityMETER', 'Restaurants on the CityMETER map · CityMETER research register', 'round', None, 'data/restaurants.json#meta.retrievedOn', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย')),
        S('chain-register', 'สาขาร้านเครือทั่วประเทศ · ทะเบียนวิจัย CityMETER', 'Branches of restaurant chains nationwide · CityMETER research register', 'round', 'data/chains.json#meta.checkedTo', 'data/release.json#register.readAt', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย'), files=['data/segments.json']),
        S('host-buildings', 'อาคารเจ้าบ้านของร้าน · ทะเบียนศูนย์การค้า โรงแรม และสำนักงานของ CityMETER', 'Buildings that host the restaurants · CityMETER centre, hotel and office registers', 'round', None, 'data/land.json#meta.checkedOn', 'B', 'place', (DM, 'ชีตวิจัย')),
        *AREA,
    ],
    'artsedutainment': lambda root: [
        S('listings', 'พิพิธภัณฑ์ ศิลปะ และแหล่งเรียนรู้ · ทะเบียนวิจัย CityMETER', 'Museums, art and learning places · CityMETER research register', 'round', 'data/arts-edutainment.json#meta.checkedOn', 'data/arts-edutainment.json#meta.readOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('retail-venues', 'ศูนย์การค้าที่ตั้งของสถานที่ · CityMETER Shopping Center', 'Retail venues the places stand in · CityMETER Shopping Center', 'round', 'data/arts-edutainment.json#meta.context.venues.asOf', None, 'B', 'place', (DM, 'CityMETER retail venue registry')),
        RAIL('data/arts-edutainment.json'),
        L('civil-register', 'population population-age-0-14'),
    ] + ([S('place-outlines', 'เส้นขอบและขนาดบริเวณของสถานที่ · OpenStreetMap', 'Outlines and size of the places’ grounds · OpenStreetMap', 'round', 'data/grounds.json#osmDataDate', None, 'B', 'place', (DM, 'อ่านทีละคู่'),
           files=['data/grounds.json'])] if (root / 'data/grounds.json').exists() else []),
    'condominium': [
        S('appraisal', 'ราคาประเมินห้องชุด · กรมธนารักษ์', 'Appraisal prices of condominium units · Treasury Department', 'event', 'data/condos.json#meta.appraisal.announced[-1]', 'data/condos.json#meta.appraisal.readOn', 'C', 'count map answer ranking', (DM, 'announcement date'), files=['data/records.json', 'data/floors/*']),
        S('record-register', 'รายการอาคารชุดและพื้นที่ · ทะเบียนวิจัย CityMETER', 'Condominium records and their areas · CityMETER research register', 'round', 'data/condos.json#meta.checkedOn', 'data/condos.json#meta.readOn', 'B', 'count map', SHEET_ROUND, files=['data/record-points.json']),
        S('units', 'จำนวนห้องชุดตามทะเบียนอาคารชุด · กรมที่ดิน', 'Units in the condominium register · Department of Lands', 'unknown', None, 'data/condos.json#meta.units.readOn', 'B', 'place'),
        L('listings', 'offers-section', 'condosale', ['data/pair.json']), L('listings', 'offers-section', 'condorent', ['data/pair.json']),
        L('condo-registrations', 'condo-registrations condo-registrations-month condo-registrations-month-units'), L('civil-register', 'population'),
    ],
    'hotel': [
        S('stay-register', 'ที่พักและห้องพัก · ทะเบียนวิจัย CityMETER', 'Places to stay and their rooms · CityMETER research register', 'round', 'data/hotels.json#meta.checkedDates[-1]', 'data/hotels.json#meta.checkedOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('map-points', 'พิกัดของที่พักที่ทะเบียนไม่มีจุด · OpenStreetMap และหน้าของที่พัก', 'Points of the stays the register has none for · OpenStreetMap and the stays’ own pages', 'round', 'data/hotels.json#meta.pointReview.map.asOf', 'data/hotels.json#meta.pointReview.readOn', 'B', 'map', (DM, 'the next round reads the map file again')),
        S('recorded-prices', 'ราคาที่พักที่ CityMETER Hotel บันทึก แหล่งไม่ระบุช่วงเวลา', 'Prices CityMETER Hotel recorded; the source states no period', 'unknown', None, None, 'A', 'place'),
        RAIL('data/hotels.json'),
        S('retail-venues', 'ศูนย์การค้าใกล้ที่พัก · CityMETER Shopping Center', 'Shopping centres near a stay · CityMETER Shopping Center', 'round', 'data/hotels.json#meta.context.retail.asOf', None, 'B', 'place', (DM, 'CityMETER Shopping centers')),
        L('visitors', 'visitors'), *AREA,
    ],
    'housingestate': [
        S('dol-allotments', 'ระเบียนจัดสรรที่ดิน · กรมที่ดิน ผ่าน CityMETER', 'Land allocation records · Department of Lands, through CityMETER', 'round', None, 'data/estates.json#meta.readOn', 'A', 'count map answer ranking', SHEET_ROUND, files=['data/records.json', 'data/record-points.json']),
        S('developer-projects', 'บัญชีโครงการของผู้พัฒนา · ทะเบียนวิจัย CityMETER', 'Developers’ project lists · CityMETER research register', 'round', 'data/estates.json#meta.checkedOn', 'data/portfolio.json#meta.readOn', 'B', 'count launches', SHEET_ROUND),
        S('issuer-reports', 'รายงานประจำปีของบริษัทจดทะเบียน', 'Annual reports of listed companies', 'yearly', 'data/portfolio.json#projects.*.issuer?[*].asOf|max', 'data/portfolio.json#meta.readOn', 'B', 'place', (DM, 'annual-report facts')),
        RAIL('data/estates.json'),
        L('listings', 'offer-section', 'housesale', ['data/pair.json']), L('civil-register', 'population'),
    ],
    'office': [
        S('office-register', 'อาคารและสำนักงาน · ทะเบียนวิจัย CityMETER', 'Office buildings and premises · CityMETER research register', 'round', 'data/offices.json#meta.checkedOn', 'data/offices.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'research master tabs exported that day')),
        S('asking-rents', 'ค่าเช่าที่ประกาศบนหน้าสาธารณะ', 'Asking rents on public listing pages', 'round', 'data/offices.json#meta.rentMonths[-1]', 'data/offices.json#meta.readOn', 'B', 'count', (DM, 'listing months')),
        S('legacy-rents', 'ราคาเดิมของ CityMETER ที่ไม่ระบุช่วงเวลา', 'CityMETER’s older prices, without a period', 'unknown', None, None, 'A', 'place'),
        S('vat-list', 'ผู้จดทะเบียนภาษีมูลค่าเพิ่มในอาคาร · กรมสรรพากร', 'VAT registrants in the building · Revenue Department', 'unknown', 'data/vat-establishments.json#meta.source|date', None, 'B', 'vat-tenants vat-list'),
        RAIL('data/offices.json'),
    ],
    'factory': [
        S('factory-register', 'โรงงานตามทะเบียนกรมโรงงานและกระทรวงอุตสาหกรรม · ทะเบียนวิจัย CityMETER', 'Factories of the Department of Industrial Works and the ministry · CityMETER research register', 'round', 'data/factories.json#meta.checkedOn', 'data/factories.json#sources[id=ICTC_FACTORY_DATA_20261116].checkedOn', 'B', 'count map answer ranking', (DM, 'research master')),
        S('factory-workers', 'จำนวนคนงานตามทะเบียน · กรมโรงงานอุตสาหกรรม', 'Workers in the register · Department of Industrial Works', 'unknown', 'data/factories.json#meta.workerSources[id=diw].period', 'data/factories.json#sources[id=DIW_factype3].checkedOn', 'B', 'count map answer ranking', url='data/factories.json#sources[id=DIW_factype3].url'),
        S('factory-started', 'รายชื่อโรงงานเริ่มประกอบกิจการรายเดือน · กรมโรงงานอุตสาหกรรม', 'Monthly list of factories that started · Department of Industrial Works', 'monthly', f'{T}factory-flows.json#areas.TH|measured:start', f'{T}factory-flows.json#source.retrievedAt', 'B', 'factory-flows factory-flow-workers factory-flows-year factory-flow-workers-year', (DM, 'The monthly lists of the Department of Industrial Works'), url=f'{T}factory-flows.json#source.url', files=[f'{T}factory-flow-workers.json', f'{T}factory-flows-year.json', f'{T}factory-flow-workers-year.json']),
        S('factory-closed', 'รายชื่อโรงงานที่จำหน่ายทะเบียน (เลิก) รายเดือน · กรมโรงงานอุตสาหกรรม', 'Monthly list of factories whose registration was cancelled (closed) · Department of Industrial Works', 'monthly', f'{T}factory-flows.json#areas.TH|measured:cancel', f'{T}factory-flows.json#source.retrievedAt', 'B', 'factory-flows factory-flow-workers factory-flows-year factory-flow-workers-year', (DM, 'The monthly lists of the Department of Industrial Works')),
        S('factory-expansions', 'โรงงานที่ขยายกิจการรายเดือน · กรมโรงงานอุตสาหกรรม ผ่าน CityMETER', 'Factories that expanded, by month · Department of Industrial Works, through CityMETER', 'monthly', f'{T}factory-expansions.json#areas.TH|measured', f'{T}factory-expansions.json#source.retrievedAt', 'C', 'factory-expansions', (PLAN, '#dataContracts.productionSeries[id=PS-FAC].mode')),
        S('estates', 'นิคม สวน และเขตอุตสาหกรรม · ทะเบียนวิจัย CityMETER', 'Industrial estates, parks and zones · CityMETER research register', 'round', 'data/factories.json#meta.context.estates.checkedOn', 'data/estate-context.json#meta.directorySnapshotOn', 'B', 'estate-list', (DM, 'research master')),
    ],
    'factory/industrialestate': [
        S('estate-register', 'นิคม สวน และเขตอุตสาหกรรม · ทะเบียนวิจัย CityMETER', 'Industrial estates, parks and zones · CityMETER research register', 'round', 'data/estates.json#meta.catalogCheckedOn', None, 'B', 'count map answer ranking', (DM, 'esearch')),
        S('ieat-directory', 'ทำเนียบโรงงานในนิคม · การนิคมอุตสาหกรรมแห่งประเทศไทย', 'Directory of factories in the estates · Industrial Estate Authority of Thailand', 'unknown', None, 'data/directory.json#meta.snapshotOn', 'B', 'directory-box'),
        S('factories-around', 'โรงงานและคนงานรอบนิคม · CityMETER Factory', 'Factories and workers round an estate · CityMETER Factory', 'unknown', 'data/estates.json#meta.around.workerSources[id=diw].period', 'data/estates.json#meta.around.workerSources[id=moi].checkedOn', 'B', 'es-around', files=['data/around.json']),
        L('factory-started', 'factory-flows', 'factory'), L('factory-closed', 'factory-flows', 'factory'),
    ],
    'governmentoffice': [
        S('office-points', 'จุดหน่วยงานรัฐ · ทะเบียนวิจัย CityMETER', 'Government offices · CityMETER research register', 'round', 'data/offices.json#meta.checkedOn', 'data/offices.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'Research sheet “CityMETER Government Office')),
        S('personnel', 'บุคลากรที่ CityMETER บันทึกรายสำนักงาน แหล่งไม่ระบุช่วงเวลา', 'Staff CityMETER records per office; the source states no period', 'unknown', None, 'data/offices.json#meta.readOn', 'A', 'count'),
        S('announcements', 'ประกาศย้ายหรือเปิดสำนักงานของหน่วยงาน', 'Notices of offices that moved or opened', 'event', 'data/offices.json#events[*].date|max', 'data/offices.json#meta.readOn', 'B', 'event-list', (PLAN, 'เหตุการณ์พร้อมวันที่และหลักฐาน')),
        RAIL('data/offices.json'),
    ],
    'hospital': [
        S('facility-register', 'สถานพยาบาลและเตียง · ทะเบียน HCODE และ CityMETER ผ่านทะเบียนวิจัย CityMETER', 'Health facilities and beds · HCODE and CityMETER, through the CityMETER research register', 'round', 'data/hospitals.json#meta.checkedOn', 'data/hospitals.json#meta.readOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('nhso-network', 'บทบาทในเครือข่ายหน่วยบริการ · สปสช.', 'Role in the service network · National Health Security Office', 'quarterly', 'data/hospitals.json#meta.context.role.source|fyq', 'data/hospitals.json#meta.points.retrievedOn[-1]', 'C', 'fact=nhso-role', (DM, 'ปีงบ 25## ไตรมาส #')),
        S('lab-prices', 'ราคาตรวจแล็บที่โรงพยาบาลแจ้ง · กรมการค้าภายใน', 'Laboratory prices hospitals report · Department of Internal Trade', 'unknown', None, 'data/hospitals.json#meta.basket.checkedOn[-1]', 'B', 'price-section', url='data/hospitals.json#meta.basket.source'),
        S('social-security', 'สถานพยาบาลหลักประกันสังคม รายชื่อประจำปี · สำนักงานประกันสังคม', 'Main hospitals of social security, the yearly list · Social Security Office', 'yearly', 'data/sso-network.json#meta.yearCE', 'data/sso-network.json#meta.research.readOn', 'B', 'action=filter-sso', (DM, 'ประจำปี 25##'), url='data/sso-network.json#meta.list.url'),
        S('patients', 'ผู้ป่วยนอกและผู้ป่วยใน รายปีงบประมาณ · กระทรวงสาธารณสุข ผ่าน CityMETER', 'Outpatient visits and inpatient cases by fiscal year · Ministry of Public Health, through CityMETER', 'yearly', f'{T}opd-visits.json#areas.TH|measured', f'{T}opd-visits.json#source.retrievedAt', 'A', 'hospital-opd-visits hospital-ipd-cases', (DM, 'Patients by fiscal year'), files=[f'{T}ipd-cases.json', f'{T}opd-visits-facilities.json', f'{T}ipd-cases-facilities.json', f'{T}services-coverage.json']),
        RAIL('data/hospitals.json'),
        L('civil-register', 'population population-age-60-plus'), *AREA[1:], L('health-workforce', 'health-doctors health-nurses'), L('health-latest', 'ctx-health-latest'),
    ],
    'school': [
        S('school-roster', 'รายชื่อสถานศึกษา นักเรียน และครู ปี 2569 · CityMETER', 'Schools, students and teachers, the 2026 roster · CityMETER', 'yearly', 'data/schools.json#meta.sourceYear', 'data/schools.json#meta.readOn', 'B', 'count map answer ranking', (PLAN, '#dataContracts.productionSeries[id=PS-SCH].mode')),
        S('students', 'นักเรียนรายปีการศึกษา · CityMETER', 'Students by academic year · CityMETER', 'yearly', f'{T}students-obec.json#areas.TH|measured', f'{T}students-obec.json#source.retrievedAt', 'A', 'students-obec students-all', (DM, 'Students per year'), files=[f'{T}students-all.json']),
        S('private-students', 'นักเรียนโรงเรียนเอกชนรายภาคเรียน · สช.', 'Private-school students by semester · Office of the Private Education Commission', 'yearly', 'data/schools.json#history[-1]|be', 'data/schools.json#meta.checkedOn', 'B', 'history-list', (DM, 'semesters 1–2 of')),
        S('quality', 'ผลประเมินภายนอกรายปีงบประมาณ · สมศ.', 'External assessment by fiscal year · ONESQA', 'yearly', 'data/schools.json#cols.qy[*]|max|be', 'data/schools.json#meta.checkedOn', 'B', 'quality-list', (DM, 'ปีงบ 25##–25##')),
        S('fees', 'ประกาศค่าเล่าเรียนของโรงเรียน', 'Tuition the schools announce', 'yearly', 'data/schools.json#fee.*.year|/(20\\d\\d)/|max', 'data/schools.json#meta.checkedOn', 'B', 'fact-line fee-list', (DM, 'annual tuition')),
        S('learning-places', 'ทะเบียนโรงเรียนนอกระบบ (เรียนเสริม) · สช.', 'Register of non-formal schools · Office of the Private Education Commission', 'unknown', None, 'data/learning.json#meta.checkedOn', 'B', 'count'),
        RAIL('data/schools.json'),
    ],
    'marketfoodcourt': [
        S('listings', 'ตลาดและศูนย์อาหาร · ทะเบียนวิจัยสถานที่ค้าปลีก CityMETER', 'Markets and food courts · CityMETER retail venue register', 'round', 'data/markets.json#meta.registry.asOf', 'data/markets.json#meta.catalog.readOn', 'B', 'count map answer ranking', (DM, 'ทะเบียนวิจัย')),
        S('area-people', 'คนในทะเบียนราษฎรของพื้นที่ · กรมการปกครอง', 'Registered population of the area · Department of Provincial Administration', 'monthly', 'data/areas.json#meta.peopleMonth', None, 'A', 'metric-population metric-capita', (DM, 'คนในทะเบียนราษฎรรายเดือน'), concludes='aha-compare aha-bars unit-compare people pressed:capita'),
        L('civil-register', 'population'),
    ],
    'park': [
        S('park-register', 'สวนสาธารณะ · ทะเบียนวิจัย CityMETER', 'Public parks · CityMETER research register', 'round', 'data/parks.json#meta.checkedOn', 'data/parks.json#meta.master.exportedOn', 'B', 'count map answer ranking', SHEET_ROUND),
        S('older-points', 'พิกัดสวนตามบัญชีเดิม ยังไม่ยืนยันตำแหน่ง', 'Park positions of an older list, not verified', 'unknown', 'data/parks.json#meta.points.source.snapshot', None, 'B', 'map'),
        L('civil-register', 'population-age-0-14'),
    ],
    'shophouserent': None, 'shophousesale': None,
    'landsale': [
        S('listings', 'ประกาศขายที่ดิน · เว็บประกาศที่ทีมวิจัย CityMETER เก็บ', 'Land listings · listing sites, collected by the CityMETER research team', 'round', 'data/listings.json#meta.dates[-1]', 'data/listings.json#meta.asOf', 'B', 'count map answer ranking', (DM, 'ไฟล์ส่งออกของชีตวิจัย'), files=['data/history.json']),
        S('reic-land-index', 'ดัชนีราคาที่ดินเปล่า กรุงเทพฯ และปริมณฑล · ศูนย์ข้อมูลอสังหาริมทรัพย์', 'Vacant-land price index, Bangkok and vicinities · Real Estate Information Center', 'quarterly', 'data/official.json#index.rows[-1][3]', None, 'C', 'context', (DM, 'ไตรมาส #/####')),
        L('civil-register', 'population'),
    ],
    'condosale': [
        S('listings', 'ประกาศขายคอนโด · เว็บประกาศที่ทีมวิจัย CityMETER เก็บ', 'Condominium sale listings · listing sites, collected by the CityMETER research team', 'round', None, 'data/condos.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'Research Master ####-##-##'), files=['data/records.json', 'data/floors/*']),
        L('listings', 'pair-section', 'condorent', ['data/pair.json']), L('appraisal', 'answer', 'condominium'), L('record-register', 'map', 'condominium', ['data/record-points.json']),
        S('units', 'จำนวนห้องชุดตามทะเบียนอาคารชุด · กรมที่ดิน', 'Units in the condominium register · Department of Lands', 'unknown', None, 'data/condos.json#meta.units.readOn', 'B', 'place'),
        L('condo-registrations', 'condo-registrations condo-registrations-month condo-registrations-month-units'), L('civil-register', 'population'),
    ],
    'condorent': [
        S('listings', 'ประกาศเช่าคอนโด · เว็บประกาศที่ทีมวิจัย CityMETER เก็บ', 'Condominium rent listings · listing sites, collected by the CityMETER research team', 'round', None, 'data/condos.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'Research Master ####-##-##'), files=['data/records.json', 'data/floors/*']),
        L('listings', 'gap-section', 'condosale', ['data/pair.json']), L('appraisal', 'floor-section', 'condominium'), L('record-register', 'map', 'condominium', ['data/record-points.json']),
        S('units', 'จำนวนห้องชุดตามทะเบียนอาคารชุด · กรมที่ดิน', 'Units in the condominium register · Department of Lands', 'unknown', None, 'data/condos.json#meta.units.readOn', 'B', 'place'),
        L('condo-registrations', 'condo-registrations condo-registrations-month condo-registrations-month-units'), L('civil-register', 'population'),
    ],
    'housesale': [
        S('listings', 'ประกาศขายบ้าน · เว็บประกาศที่ทีมวิจัย CityMETER เก็บ', 'House listings · listing sites, collected by the CityMETER research team', 'round', 'data/pages.json#ads.*[*][3]?|max', 'data/houses.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'Research Master ####-##-##'), files=['data/records.json']),
        L('dol-allotments', 'place map', 'housingestate'), L('civil-register', 'population'),
    ],
    'landexpropriation': [
        S('gazette', 'พ.ร.ฎ. กำหนดเขตที่ดินที่จะเวนคืน · ราชกิจจานุเบกษา', 'Royal decrees on land to be expropriated · Royal Gazette', 'event', 'data/landexpropriation.json#meta.indexThrough', 'data/landexpropriation.json#meta.asOf', 'B', 'count map answer ranking', (DM, 'ตัวบทและแผนที่ท้าย พ.ร.ฎ.'), files=['data/boundaries.json', 'data/checks.json', 'data/maps/*', 'data/trend/expropriation-decrees.json', 'data/decree-notes.json']),
        S('road-maps', 'ถนนและงานก่อสร้างในเขต ณ 1 ม.ค. ของทุกปี · OpenStreetMap', 'Roads and road building in the zones on 1 January of each year · OpenStreetMap', 'yearly', 'data/ahead.json#meta.mapDate', 'data/ahead.json#meta.sources[0].checked', 'A', 'answer ranking', (DM, 'ณ 1 ม.ค. ของทุกปี'), url='data/ahead.json#meta.sources[0].url'),
        S('road-counts', 'ปริมาณจราจรบนทางหลวง · กรมทางหลวง', 'Traffic on national highways · Department of Highways', 'yearly', 'data/highways.json#meta.years[-1]', 'data/highways.json#meta.source.checked', 'A', 'answer', (DM, 'จุดเดิมทุกปี ####–####'), url='data/highways.json#meta.source.url'),
        S('highway-contracts', 'รายงานความก้าวหน้างานก่อสร้างทางหลวง ฉบับเดือนพฤศจิกายน · กรมทางหลวง', 'Progress reports on highway works, the November issue · Department of Highways', 'yearly', 'data/ahead.json#contracts.reports[-1]', 'data/ahead.json#contracts.source.checked', 'B', 'answer', (DM, 'ฉบับเดือนพฤศจิกายน ####–####'), url='data/ahead.json#contracts.source.url'),
        L('places-counted', 'place', 'commercialdistrict', ['data/impact.json', 'data/impact-places.json']), L('projection', 'population'),
    ],
    'nonbank': [
        S('listings', 'รายการสาขานอนแบงก์ · ทะเบียนวิจัย CityMETER', 'Listings of non-bank branches · CityMETER research register', 'round', 'data/shops.json#meta.asOf', 'data/shops.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'สมุดงานรุ่นนี้')),
        S('neighbourhoods', 'ขอบเขตย่าน · ทะเบียนย่านกลาง CityMETER', 'Neighbourhood outlines · CityMETER central neighbourhood registry', 'round', None, 'data/neighborhoods.geojson#metadata.checkedOn', 'B', 'rank-title', (DM, 'ทะเบียนย่านกลาง CityMETER')),
        L('civil-register', 'population'),
    ],
    'temple': [
        S('place-register', 'ศาสนสถาน · ทะเบียนวิจัย CityMETER', 'Places of worship · CityMETER research register', 'round', 'data/places.json#meta.asOf', 'data/places.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'ทะเบียนวิจัย CityMETER'), files=['data/areas.json', 'data/p/*']),
        S('buddhist-register', 'ทะเบียนวัด · สำนักงานพระพุทธศาสนาแห่งชาติ', 'Temple register · National Office of Buddhism', 'unknown', 'data/places.json#sources[id=NOB-REG-2024].asOfTh|date', 'data/places.json#meta.asOf', 'B', 'count map answer ranking', url='data/places.json#sources[id=NOB-REG-2024].url'),
        S('christian-register', 'ทะเบียนศาสนสถานคริสต์ · กรมการศาสนา', 'Register of Christian places · Department of Religious Affairs', 'unknown', 'data/places.json#sources[id=CHR-SOURCE-01].asOfEn|/^(\\d{4}) /', 'data/places.json#meta.asOf', 'B', 'count map', url='data/places.json#sources[id=CHR-SOURCE-01].url'),
        L('civil-register', 'population'),
    ],
    'touristdestination': [
        S('supply-register', 'แหล่งท่องเที่ยว กิจกรรม และชุมชน · ทะเบียนวิจัย CityMETER', 'Attractions, activities and communities · CityMETER research register', 'round', 'data/tourism.json#meta.checkedOn', 'data/tourism.json#meta.readOn', 'B', 'count map answer ranking', (DM, 'esearch master')),
        S('guests-by-province', 'ผู้เข้าพักรายจังหวัดรายปี (ตาราง 17.1) · กระทรวงการท่องเที่ยวและกีฬา', 'Guests by province and year (table 17.1) · Ministry of Tourism and Sports', 'yearly', 'data/context/areas.json#inputs.mots.year', 'data/context/areas.json#inputs.mots.readOn', 'B', 'ctx-tiles', (DM, 'ผู้เข้าพักต่อปี'), files=['data/context/around/*']),
        S('stays', 'ห้องพักรอบแหล่ง · CityMETER Hotel', 'Rooms round a place · CityMETER Hotel', 'round', 'data/context/areas.json#inputs.hotel.checkedOn', None, 'B', 'ctx-tiles', (DM, 'CityMETER Hotel')),
        RAIL('data/tourism.json'),
        L('visitors', 'visitors'),
    ],
    'transit': [
        S('station-register', 'สถานี สาย และจุดเปลี่ยนสาย · ทะเบียนวิจัย CityMETER', 'Stations, lines and interchanges · CityMETER research register', 'round', 'data/transit.json#meta.asOf', 'data/transit.json#meta.registry.registryCheckedOn', 'B', 'count map answer ranking', (DM, 'esearch master')),
        S('construction-progress', 'ความคืบหน้างานก่อสร้างสายใหม่ · รฟม. รฟท. และกรมการขนส่งทางราง', 'Construction progress of new lines · MRTA, SRT and the Department of Rail Transport', 'round', 'data/transit.json#lines[*].progressAll?[*].period|max', 'data/transit.json#meta.round.readOn', 'B', 'pipeline-title progress', (PLAN, 'ความก้าวหน้าเก็บเป็นรอบ (S7)')),
        S('bts-riders', 'ผู้โดยสารรถไฟฟ้า BTS รายสถานี · สถิติกรุงเทพมหานครประจำปี', 'BTS riders by station · Bangkok’s statistical yearbook', 'yearly', 'data/transit.json#meta.sources[id=SRC-TR-RAIL-BTS-RIDERSHIP-2564].period|/^(\\d{4}) /', 'data/transit.json#meta.sources[id=SRC-TR-RAIL-BTS-RIDERSHIP-2564].checkedOn', 'B', 'metric=bts_*', (DM, 'ผู้โดยสารขาออก รวมทั้งปี')),
        S('arl-riders', 'ผู้โดยสารแอร์พอร์ต เรล ลิงก์ รายสถานี เฉลี่ยทั้งปี · กรมการขนส่งทางราง', 'Airport Rail Link riders by station, mean of the year · Department of Rail Transport', 'yearly', 'data/transit.json#stations[*].ridership?[metric=arl_passenger_arrival_daily_mean_2024]?.period|/^ปี (25\\d\\d)/|max|be', 'data/transit.json#meta.sources[id=SRC-TR-RAIL-ARL-DAILY].checkedOn', 'B', 'metric=arl_*', (DM, 'เฉลี่ยต่อวัน ปี 25##')),
        S('schedules', 'ตารางเดินรถเมล์ เรือ และรถไฟทางไกล (GTFS) · สนข.', 'Bus, boat and long-distance rail schedules (GTFS) · Office of Transport Policy', 'unknown', 'data/bus.json#meta.calendarDate', 'data/layer-srt.json#meta.checkedOn', 'A', 'station-modes', files=['data/boat.json']),
        S('motorcycle-stands', 'วินมอเตอร์ไซค์รับจ้าง · กรุงเทพมหานคร', 'Motorcycle-taxi stands · Bangkok Metropolitan Administration', 'unknown', None, 'data/layer-moto.json#meta.checkedOn', 'A', 'station-modes'),
        S('terminals', 'สถานีขนส่งและจุดจอด บขส. · กระทรวงคมนาคม', 'Bus terminals and Transport Company stops · Ministry of Transport', 'unknown', None, 'data/layer-intercity.json#meta.checkedOn', 'B', 'station-modes'),
        S('airports', 'สนามบิน · เอกสารการบิน (AIP) ของ กพท.', 'Airports · Civil Aviation Authority’s AIP', 'unknown', None, 'data/layer-air.json#meta.checkedOn', 'B', 'station-modes'),
    ],
    'university': [
        S('students', 'นักศึกษารายหน่วยรายงาน · กระทรวงการอุดมศึกษาฯ', 'Students by reporting unit · Ministry of Higher Education', 'yearly', 'data/universities.json#meta.period.be|be', 'data/universities.json#meta.sources.students.checked', 'B', 'count map answer ranking', (DM, 'semester 2 of 25## and 25##'), url='data/universities.json#meta.sources.students.url'),
        S('roster', 'ทะเบียนสถานศึกษา ปีการศึกษา 2566 · กระทรวงการอุดมศึกษาฯ', 'Institution roster, academic year 2023 · Ministry of Higher Education', 'yearly', 'data/universities.json#meta.sources.roster.th|/(25\\d\\d)$/|be', 'data/universities.json#meta.sources.roster.checked', 'B', 'roster-line', (DM, 'ปีการศึกษา 25##')),
        S('tuition', 'ค่าเรียนตามประกาศของมหาวิทยาลัย', 'Tuition the universities announce', 'yearly', 'data/tuition.json#meta.years[*]|max|be', 'data/tuition.json#meta.checkedOn', 'B', 'fee-band fee-headline', (DM, 'academic years 25##–25##')),
        S('admission', 'ที่นั่งและคะแนน TCAS รอบ 3 · ทปอ.', 'Seats and scores of TCAS round 3 · Council of University Presidents', 'yearly', 'data/admission.json#meta.source.publishedOn', 'data/admission.json#meta.readOn', 'B', 'admission-section admission-total', (DM, 'Seats in TCAS 25## round 3')),
        S('campuses', 'วิทยาเขตและอาคาร · ทะเบียนวิจัย CityMETER', 'Campuses and buildings · CityMETER research register', 'round', 'data/universities.json#meta.checkedOn', 'data/universities.json#meta.readOn', 'B', 'count map', SHEET_ROUND, files=['data/campus.json']),
        RAIL('data/universities.json'),
    ],
    'road': [
        S('road-register', 'ถนนและผู้ดูแล · ทะเบียนวิจัย CityMETER', 'Roads and who looks after them · CityMETER research register', 'round', 'data/road.json#meta.asOf', 'data/road.json#meta.series.drr.checked', 'B', 'count map', (DM, 'Research master')),
        S('doh-traffic', 'ปริมาณรถบนทางหลวงรายปี · กรมทางหลวง', 'Traffic on highways by year · Department of Highways', 'yearly', 'data/road.json#meta.series.doh.year|be', 'data/road.json#meta.sources[id=SRC-ROAD-DOH-AADT2568-20261204].checked', 'B', 'pressed:doh', (DM, 'กรมทางหลวง ปี 25##'), url='data/road.json#meta.series.doh.url', concludes='pressed:doh'),
        S('drr-traffic', 'ปริมาณรถบนทางหลวงชนบทรายปีงบประมาณ · กรมทางหลวงชนบท', 'Traffic on rural roads by fiscal year · Department of Rural Roads', 'yearly', 'data/road.json#meta.series.drr.period|date', 'data/road.json#meta.series.drr.checked', 'B', 'pressed:drr', (DM, 'กรมทางหลวงชนบท ปีงบประมาณ'), concludes='pressed:drr'),
        S('exat-traffic', 'รถผ่านด่านทางพิเศษรายปีงบประมาณ · การทางพิเศษแห่งประเทศไทย', 'Vehicles through expressway plazas by fiscal year · Expressway Authority of Thailand', 'yearly', 'data/road.json#meta.series.exat.year|be', 'data/road.json#meta.series.exat.checked', 'B', 'pressed:exat', (DM, 'การทางพิเศษแห่งประเทศไทย ปีงบประมาณ'), concludes='pressed:exat'),
        S('bma-traffic', 'รถที่ทางแยกรายเดือน · สำนักการจราจรและขนส่ง กรุงเทพมหานคร', 'Vehicles at junctions by month · Traffic and Transportation Department, Bangkok', 'monthly', 'data/bma-intersections.json#meta.files[-1].month', 'data/bma-intersections.json#meta.source.checked', 'A', 'pressed:bma junctions', (DM, 'ไฟล์รายเดือน'), url='data/bma-intersections.json#meta.source.url', files=['data/bma-traffic.json'], concludes='pressed:bma'),
        S('road-length', 'ความยาวถนนรายปีแยกหน่วยงาน · สนข.', 'Road length by agency and year · Office of Transport Policy', 'yearly', 'data/road.json#measures[*].yearBe|max|be', 'data/road.json#meta.sources[id=SRC-ROAD-OTP-LENGTH-2560-2568-20261111].checked', 'B', 'length-trend', (DM, 'ความยาวโครงข่ายรายปี'), url='data/road.json#meta.measures.url'),
        S('motorway-plazas', 'รถผ่านด่านมอเตอร์เวย์รายเดือน เผยแพร่ปีละไฟล์ · กรมทางหลวง', 'Vehicles through motorway plazas by month, one file a year · Department of Highways', 'yearly', 'data/traffic-monthly.json#motorway.meta.files[-1].year', 'data/traffic-monthly.json#motorway.meta.source.checked', 'C', 'motorway', (DM, 'ปริมาณรถผ่านด่านมอเตอร์เวย์รายเดือน'), url='data/traffic-monthly.json#motorway.meta.source.url'),
        S('pattaya-junctions', 'รถที่ทางแยกของเมืองพัทยา ตารางรายปี · เมืองพัทยา', 'Vehicles at Pattaya’s junctions, a yearly table · Pattaya City', 'yearly', 'data/traffic-monthly.json#pattaya.meta.years[-1]', 'data/traffic-monthly.json#pattaya.meta.source.checked', 'B', 'pattaya-title', (PLAN, 'ทางแยกในเมืองพัทยา 31 แยก รายเดือนปี'), url='data/traffic-monthly.json#pattaya.meta.source.url'),
        S('road-notices', 'ประกาศเปิดใช้ งานก่อสร้าง และค่าผ่านทาง', 'Notices of openings, works and tolls', 'event', 'data/road.json#status[*].published|max', 'data/road.json#status[*].checked|max', 'B', 'status-title', (DM, 'ประกาศทดลองเปิด')),
        S('traffic-estimates', 'ประมาณการรถบนถนนที่ยังไม่มียอดนับ · แบบจำลอง CityMETER', 'Estimated traffic where nobody counted · CityMETER model', 'yearly', 'data/estimates.json#meta.series.doh|be', None, 'A', 'coverage', (DM, 'ยอดปีก่อนหน้า'), files=['data/traffic-classes.json']),
        L('vehicles-new', 'vehicles-new'),
    ],
    'company': [
        S('vat-list', 'ผู้จดทะเบียนภาษีมูลค่าเพิ่ม · กรมสรรพากร', 'VAT registrants · Revenue Department', 'unknown', 'data/index.json#meta.snapshot', None, 'B', 'count map answer ranking', files=['data/companies.json', 'data/industry/*', 'data/buildings.json']),
        S('registrations', 'นิติบุคคลจดใหม่และเลิกรายเดือน · กรมพัฒนาธุรกิจการค้า', 'Businesses registered and dissolved by month · Department of Business Development', 'monthly', f'{T}companies.json#areas.TH|measured', f'{T}companies.json#source.retrievedAt', 'B', 'companies', (DM, 'DBD monthly registrations and dissolutions'), files=['data/events/*', f'{T}companies-district-readings.json']),
        S('active-firms', 'นิติบุคคลที่ยังดำเนินการรายจังหวัด รายงานประจำปี · กรมพัฒนาธุรกิจการค้า', 'Active juristic persons by province, the yearly report · Department of Business Development', 'yearly', 'data/series.json#bench.BKK.asOf', None, 'B', 'co-bench', (DM, 'DBD data report 20##')),
    ],
    'population': [
        S('civil-register', 'คนในทะเบียนราษฎรรายเดือน · กรมการปกครอง ผ่าน CityMETER', 'Registered population by month · Department of Provincial Administration, through CityMETER', 'monthly', 'data/latest.json#period', 'data/latest.json#retrievedAt.population.*|max', 'A', 'count map answer ranking', (DM, 'monthly counts'), files=['data/places.json', 'data/areas.json', 'data/subdistricts/*']),
        S('december-register', 'ทะเบียนราษฎรแยกรายอายุ เดือนธันวาคมของทุกปี · กรมการปกครอง', 'Register by single age, December of each year · Department of Provincial Administration', 'yearly', 'data/projection/years.json#measured[-1]', 'data/register/history.json#source.retrieved', 'A', 'history generations', (DM, 'an age-sex pyramid for each December'), files=['data/projection/*']),
    ],
    'resident': [
        S('civil-register', 'คนในทะเบียนราษฎรรายตำบล · กรมการปกครอง ผ่าน CityMETER', 'Registered population by subdistrict · Department of Provincial Administration, through CityMETER', 'monthly', 'data/method.json#people.period', None, 'A', 'count map answer', (PLAN, '#dataContracts.productionSeries[id=PS-POP].mode'), files=['data/areas.json', 'data/subdistricts.json', 'data/cells/*', 'data/homes/*']),
        S('buildings', 'อาคาร Building V4 · CityMETER', 'Buildings V4 · CityMETER', 'unknown', None, 'data/method.json#buildings.readOn', 'A', 'count map'),
        S('openstreetmap', 'การใช้อาคารและที่ดิน · OpenStreetMap', 'Use of buildings and land · OpenStreetMap', 'unknown', 'data/method.json#evidence.openstreetmap.dataTo', None, 'A', 'map'),
        L('civil-register', 'population trend-summary'),
    ],
    'roadaccessibility': [
        S('street-network', 'เส้นถนนทั้งประเทศ · OpenStreetMap', 'Streets of the whole country · OpenStreetMap', 'round', 'data/index.json#input.osmReplicationTimestamp', None, 'A', 'count map answer', (DM, 'ใบรับของแต่ละรอบ')),
        S('resident-people', 'คนรอบทำเล จากทะเบียนราษฎรที่ CityMETER · Resident ประมาณลงบ้าน', 'People around a place, of the civil register, placed in homes by CityMETER · Resident', 'round', 'data/access/index.json#asOf.people', None, 'A', 'count map answer', (DM, 'คนที่ขับรถมาถึงได้')),
        L('civil-register', 'population'), L('vehicles-new', 'vehicles-new'),
    ],
    'commercialdistrict': [
        S('neighbourhood-register', 'ย่านและขอบเขตย่าน · ทะเบียนย่านกลาง CityMETER', 'Neighbourhoods and their outlines · CityMETER central neighbourhood registry', 'round', 'data/neighborhoods.json#meta.review.on', 'data/neighborhoods.json#meta.registry.readOn', 'B', 'count map answer ranking', (DM, 'ทะเบียนย่านกลาง CityMETER'), files=['data/hood/*', 'data/character.json', 'data/admin-units.json']),
        S('places-counted', 'ร้านและสถานที่ในย่าน 38 ชุดข้อมูล · เดโม CityMETER', 'Shops and places in a neighbourhood, 38 datasets · CityMETER demos', 'round', 'data/neighborhoods.json#datasets[id=tourism].dates.checkedOn', None, 'B', 'count map answer ranking rule:top-count rule:top-density rule:top-rare rule:top-share rule:ctr-high rule:one-centre', (DM, '**Which datasets.** The 16 demos'), files=['data/around.json', 'data/profile.json', 'data/areas.json']),
        S('condo-prices', 'ราคาประเมินห้องชุดในย่าน · กรมธนารักษ์ ผ่านทะเบียนวิจัย CityMETER', 'Appraisal prices of units in a neighbourhood · Treasury Department, through the CityMETER research register', 'round', 'data/neighborhoods.json#meta.condo.checkedOn', 'data/neighborhoods.json#meta.condo.readOn', 'B', 'nb-character', ('condominium:' + DM, 'esearch master'), files=['data/condo/*']),
        S('residents-model', 'คนอยู่รอบย่าน แบบจำลองจากทะเบียนราษฎร · กรมการปกครอง', 'Residents round a neighbourhood, modelled from the civil register · Department of Provincial Administration', 'monthly', 'data/people/meta.json#residents.populationMonth', None, 'A', 'nb-people rule:res-high rule:res-low', (AA + ':' + DM, 'The monthly population files')),
        S('residents-months', 'คนในย่านรายเดือน แบบจำลองจากทะเบียนราษฎร · กรมการปกครอง', 'Residents of a neighbourhood by month, modelled from the civil register · Department of Provincial Administration', 'monthly', 'data/residents/meta.json#end', None, 'A', 'residents-trend rule:inres-down rule:inres-up', (DM, 'Monthly residents inside the neighbourhood')),
        S('rail-stations', 'สถานีรถไฟฟ้า · CityMETER Transit', 'Rail stations · CityMETER Transit', 'round', 'data/rail.json#meta.asOf', None, 'B', 'nb-around', (DM, 'the operating stations of CityMETER Transit')),
        S('open-map', 'สวนและศาสนสถานในย่าน · OpenStreetMap', 'Parks and places of worship in a neighbourhood · OpenStreetMap', 'unknown', 'data/neighborhoods.json#meta.osm.date', None, 'A', 'nb-around', files=['data/parks.json']),
        *PLACE_HISTORY('data/places/meta.json', {'rail-riders': 'pressed:rail-riders hs:rail-riders', 'students': 'pressed:students-obec pressed:students-all hs:students-obec', 'uni-students': 'pressed:uni-students hs:uni-students', 'health': 'pressed:opd-visits pressed:ipd-cases', 'hotel-rooms': 'pressed:hotel-rooms', 'allocations': 'pressed:allocations'}),
        GUESTS('data/people/meta.json#gst.source.th', 'people=gst rule:gst-high'),
        *NEARBY('data/nearby-proxies.json'), *PLACE_AREA(), L('openings', 'rule:draw-went'), L('visitors', 'rule:visit-swing'),
    ],
    'shoppingcenter': [
        S('venue-register', 'ศูนย์การค้าและสถานที่ค้าปลีก · ทะเบียนวิจัย CityMETER', 'Shopping centres and retail venues · CityMETER research register', 'round', 'data/venues.json#meta.asOf', None, 'B', 'count map answer ranking rule:comp-high rule:planned', (DM, 'ชุดข้อมูลจากทะเบียนวิจัย'), files=['data/details/*', 'data/directory/*', 'data/pending.json', 'data/admin-units.json']),
        S('tenants', 'รายชื่อร้านในศูนย์ · ทะเบียนวิจัย CityMETER', 'Shops inside the centres · CityMETER research register', 'round', 'data/tenant-index.json#meta.checkedTo', 'data/tenant-coverage-audit.json#rosterRefresh.on', 'B', 'tenant-list', (DM, 'รายชื่อร้านไม่ใช่การสำรวจครบทุกร้าน'), files=['data/tenants/*', 'data/tenant-profiles.json', 'data/venue-amenities.json']),
        S('year-opened', 'ปีที่เปิดของศูนย์ · ทะเบียนวิจัย CityMETER', 'Year each centre opened · CityMETER research register', 'round', 'data/build-report.json#openingYearRefresh.fromRegistryDate', None, 'B', 'pressed:centres-opened rule:new-centres', (DM, 'ศูนย์การค้าตามปีที่เปิด')),
        S('around-centre', 'ร้านและสถานที่รอบศูนย์ · ชุดข้อมูล CityMETER', 'Shops and places round a centre · CityMETER datasets', 'round', 'data/locale/meta.json#asOf', None, 'B', 'venue-locale', (DM, 'ชุดข้อมูลจากทะเบียนวิจัย'), files=['data/profile/*', 'data/locale/*', 'data/compare/residents-workers.json']),
        S('residents-model', 'คนอยู่รอบศูนย์ แบบจำลองจากทะเบียนราษฎร · กรมการปกครอง', 'Residents round a centre, modelled from the civil register · Department of Provincial Administration', 'monthly', 'data/residents/meta.json#populationMonth', 'data/residents/meta.json#readOn', 'A', 'locale-residents rule:res-high rule:res-high rule:res-low rule:river', (AA + ':' + DM, 'The monthly population files')),
        S('rail-stations', 'สถานีรถไฟฟ้า · CityMETER Transit', 'Rail stations · CityMETER Transit', 'round', 'data/stations.json#meta.asOf', None, 'B', 'aha-rail res-rail action=select-station', (DM, 'สถานีจาก CityMETER Transit')),
        *PLACE_HISTORY('data/place-history/meta.json', {'rail-riders': 'pressed:rail-riders hs:rail-riders', 'students': 'pressed:students-obec pressed:students-all hs:students-obec', 'uni-students': 'pressed:uni-students hs:uni-students', 'health': 'pressed:opd-visits pressed:ipd-cases', 'hotel-rooms': 'pressed:hotel-rooms', 'allocations': 'pressed:allocations rule:alloc-new'}),
        GUESTS('data/profile/meta.json#scale.gst.source.th', 'sm-me'),
        S('local-revenue', 'รายได้องค์กรปกครองส่วนท้องถิ่น รายปีงบประมาณ · กรมส่งเสริมการปกครองท้องถิ่น', 'Revenue of local governments by fiscal year · Department of Local Administration', 'yearly', r'data/lens-cards.json#rules[id=lao-high].basis.th|/ปีงบ (25\d\d)/|be',
          r'data/lens-cards.json#rules[id=lao-high].basis.th|/\(อ่าน ([^)]*)\)/|date', 'B', 'rule:lao-high', (AA + ':' + DM, 'per fiscal year')),
        S('hatyai-flood', 'รายงานเหตุน้ำท่วมหาดใหญ่ · Thai PBS / ThaiHelp', 'Reports from the Hat Yai flood · Thai PBS / ThaiHelp', 'event', r'data/lens-cards.json#rules[id=hatyai-flood].th|/–(\d+ พ\.ย\. 25\d\d)/|date',
          r'data/lens-cards.json#rules[id=hatyai-flood].basis.th|/\(อ่าน ([^)]*)\)/|date', 'B', 'rule:hatyai-flood', (DM, '`hatyai-flood`')),
        *NEARBY('data/nearby-proxies.json'), *PLACE_AREA(), L('openings', 'rule:rival-went'), L('visitors', 'rule:visit-swing'),
    ],
}
DEMOS[AA] = with_figures(DEMOS[AA])
for _name in ('commercialdistrict', 'shoppingcenter'):
    DEMOS[_name] = with_figures(DEMOS[_name], lend=True)
for _name in ('apparel bank beautyclinic beautystores carservice cinematheatre furniture goldshops hobbystores massagespa nail pet playground salonbarber sportstores').split():
    DEMOS[_name] = shop(_name)
for _name, _offer in (('shophouserent', ('อาคารพาณิชย์ให้เช่า', 'Shophouses for rent')), ('shophousesale', ('อาคารพาณิชย์เสนอขาย', 'Shophouses for sale'))):
    DEMOS[_name] = [
        S('listings', f'ประกาศ{_offer[0]} · เว็บประกาศที่ทีมวิจัย CityMETER เก็บ', f'{_offer[1]}, public listings · listing sites, collected by the CityMETER research team', 'round', 'data/listings.json#meta.checkedRange[1]', 'data/listings.json#meta.asOf', 'B', 'count map answer ranking', (DM, 'ชีตวิจัย')),
        L('civil-register', 'population')]

#: Evidence cards that blend several sources in one sentence: the page cannot tell which figure is in it, so its builder has to leave late figures out.
#: (hist-up and hist-down name their series, `hs:…`, and are dropped by it.)
BLENDED = set('hist-up hist-down lead-people lead-power lead-size low-power low-size dense-retail prov-lead prov-up prov-down price-high price-low peers-few peers-many p-few p-many com-high work-high work-low vis-high set-high '.split())

#: Data files a page reads that hold no figure of a source of their own.
NO_FIGURES = [(r'logo', 'logos'), (r'data/brand-groups\.json$', 'which brands stand under one parent company'), (r'data/old-groups\.json$', 'where the groups of an earlier release stood, for their old addresses'), (r'data/gatherings\.json$', 'counted from the neighbourhoods of each kind of business in Administrative Area, whose own sources speak for them'), (r'data/neighbourhood-names-en\.json$', 'English names of neighbourhoods'), (r'data/lens-cards\.json$', 'evidence cards worked out from the sources above; each card states its own source and date'), (r'provinces\.(geo)?json|districts\.geojson|boundaries\.geojson|areas\.geojson|area-index|/geo/|/frames/|hood-districts|lines-|rail-lines|neighborhoods\.geojson', 'outlines and names of areas and lines'),
              (r'building|extents|sites|models|record-extents|grounds', 'shapes of buildings and grounds'), (r'-map/|/crossing/|residents-map', 'a picture of figures named elsewhere')]


# ---------------------------------------------------------------- writing one file
def rhythm(repos, root, hub, e, where):
    """The document that states the rhythm, with the words the entry quotes; None for a source without one."""
    if e['cycle'] == 'unknown':
        need(not e['cyc'], where, 'an unknown rhythm quotes no document')
        return None
    need(e['cyc'], where, f'says “{e["cycle"]}” and names no document that says so')
    doc, words = e['cyc']
    path = hub / doc[4:] if doc.startswith('hub:') else beside(repos, doc.split(':')[0]) / doc.split(':', 1)[1] if ':' in doc else root / doc
    need(path.exists(), where, f'{doc} is not there')
    if words.startswith('#'):                                # the ledger states it in a field of its own
        said = select(load(path), words[1:], where)[0]
        need(RHYTHM.get(said) == e['cycle'], where, f'{doc}{words} says “{said}”, the entry says “{e["cycle"]}”')
        return f'{doc}{words} = {said}'
    found = re.search(re.escape(words).replace(r'\#', r'\d'), ' '.join(path.read_text(encoding='utf-8').split()))
    need(found, where, f'{doc} no longer says “{words}”: read it again and set the rhythm')
    return f'{doc}: “{found[0]}”'


def reads(root):
    """The data files the page's own code names, `${…}` as `*`."""
    out = set()
    for f in sorted((root / 'js').glob('*.js')):
        code = re.sub(r'/\*.*?\*/|(?m:(?:^|\s)//[^\n]*$)', ' ', f.read_text(encoding='utf-8'), flags=re.S)
        for m in re.finditer(r"""(?<![./\w])data/[A-Za-z0-9_./${}()\[\]?:'" -]*?(?:\.geojson|\.json|\.bin\.gz)|(?<=`)data/[A-Za-z0-9_-]+/(?=\$\{)""", code):
            name = re.sub(r'\$\{[^}]*\}+\)?', '*', m[0])
            out.add(name if not name.endswith('/') else name + '*')
    return {n for n in out if ' ' not in n and '"' not in n and "'" not in n}


STANDING = {'count', 'map', 'answer', 'ranking', 'place'}
ROLLED = {'metric', 'fact'}      # attributes freshness_roll.py puts in the page (transit's riders, hospital's network role)


def page_code(root):
    if root not in _code:
        _code[root] = '\n'.join(f.read_text(encoding='utf-8') for f in [*sorted((root / 'js').glob('*.js')), root / 'index.html'])
    return _code[root]


def rules_of(root):
    f = root / 'data/lens-cards.json'
    return {r['id'] for r in load(f)['rules']} if f.exists() else set()


def series_of(root):
    """The series the cards of the place history name."""
    f = root / 'data/lens-cards.json'
    return {x for x in load(f)['labels'] if x.startswith('hs:')} if f.exists() else set()


def packed(repos):
    """The measures Administrative Area publishes in packs (population and its age groups)."""
    return set().union(*(load(f)['docs'] for f in (beside(repos, AA) / 'data/trend').glob('*-pack/TH.json')))


def known_part(repos, root, part):
    """A part named in `uses` or `concludes` must stand in the page: a card of data/lens-cards.json, a trend measure, an id or a class."""
    if part in STANDING or part.startswith(('rule:', 'hs:')):         # compared with data/lens-cards.json before
        return True
    if '=' in part:
        name, _, word = part.partition('=')
        return name in ROLLED or f'data-{name}=' in page_code(root) and re.search(rf'(?<![\w-]){re.escape(word)}(?![\w-])', page_code(root)) is not None
    kind, _, word = part.rpartition(':')
    if kind == 'pf':
        return word in {m['id'] for m in load(beside(repos, AA) / 'data/context/province-figures.json')['measures']} and 'pf-block' in page_code(root)
    if re.search(rf'(?<![\w-]){re.escape(word)}(?![\w-])', page_code(root)):
        return True
    if word.startswith('metric-') and 'metric-${kind}' in page_code(root):      # the tile of a figure: metricTile(value, label, '<kind>', …)
        return f"'{word[7:]}'" in page_code(root)
    return kind == '' and (word in packed(repos) or any((base / 'data/trend' / f'{word}{x}').exists() for base in (root, beside(repos, AA), beside(repos, 'factory')) for x in ('.json', '-pack')))


def own(repos, root, hub, name, e):
    where = f'{name} · {e["id"]}'
    limit = LATE[e['cycle']] if e['after'] is None else e['after']
    need((e['after'] is None) == (e['why'] is None), where, 'an own number of days needs its reason')
    newest = read_place(root, e['newest'], f'{where} · newest') if e['newest'] else None
    read = read_place(root, e['read'], f'{where} · readOn') if e['read'] else None
    need(not e['newest'] or not re.search(r'\.(built|builtOn|builtAt|generatedAt|publishedAt)$', e['newest'].split('|')[0]), where, 'a build date is no date of the source')
    row = {'id': e['id'], 'th': e['th'], 'en': e['en'], 'cycle': e['cycle'], 'newest': newest, 'readOn': read, 'lateAfterDays': limit, 'lane': e['lane'], 'uses': e['uses']}
    if e['concludes']:
        row['concludes'] = e['concludes']
    if e['why']:
        row['why'] = e['why']
    if e['url']:
        row['url'] = read_place(root, e['url'], f'{where} · url', raw=True)
        need(re.match(r'^https?://', row['url']) and not re.search(r'docs\.google|drive\.google|/api/|sheet', row['url']), where, 'that address is not a public page of the source')
    row['from'] = {k: v for k, v in (('newest', e['newest']), ('readOn', e['read']), ('cycle', rhythm(repos, root, hub, e, where))) if v}
    if e['files']:
        row['files'] = e['files']
    return row


def entries(repos, name):
    e = DEMOS[name]
    return e(repos / name) if callable(e) else e


def build(repos, hub, name, on):
    root = repos / name
    need(root.is_dir(), name, f'{root} is not there')
    rows, taken, gone = [], set(), []
    for e in entries(repos, name):
        if e['kind'] == 'lent':
            theirs = next((x for x in entries(repos, e['demo']) if x['kind'] == 'own' and x['id'] == e['source']), None)
            need(theirs, name, f'{e["demo"]} names no source {e["source"]}')
            row = {'id': e['source'] if e['source'] not in {r['id'] for r in rows} else f'{e["demo"]}-{e["source"]}', 'th': theirs['th'], 'en': theirs['en'], 'cycle': theirs['cycle'], 'newest': None, 'readOn': None,
                   'lateAfterDays': LATE[theirs['cycle']] if theirs['after'] is None else theirs['after'], 'lane': theirs['lane'], 'uses': e['uses'], 'of': {'demo': e['demo'], 'source': e['source']}}
            row |= {'why': theirs['why']} if theirs['why'] else {}
            row |= {'files': e['files']} if e.get('files') else {}
            taken |= set(e.get('files', []))
        else:
            row = own(repos, root, hub, name, e)
            taken |= {row['from'][k].split('#')[0] for k in ('newest', 'readOn') if k in row['from']} | set(e['files'])
            for f in sorted(t for t in taken if t.startswith('data/trend/') and (root / t).is_file()):
                doc = load(root / f)                         # a chart is found by its measure, which is not always the name of its file
                if doc.get('schema') == 'citymeter-trend/1' and f == row['from'].get('newest', '').split('#')[0]:
                    need(doc['measure']['id'] in row['uses'], f'{name} · {e["id"]}', f'`uses` does not name the measure of {f}: {doc["measure"]["id"]}')
        need(row['id'] not in {r['id'] for r in rows}, name, f'two sources are called {row["id"]}')
        # a card that does not occur in this version is left out; a misspelt one shows as a card nobody speaks for (below)
        row['uses'] = [u for u in dict.fromkeys(row['uses']) if (not u.startswith('rule:') or u[5:] in rules_of(root)) and (not u.startswith('hs:') or u in series_of(root))]
        taken |= {f'data/trend/{u}.json' for u in row['uses']} if e['kind'] == 'own' else set()
        for part in row['uses'] + row.get('concludes', []):
            if not known_part(repos, root, part):
                gone.append(f'{row["id"]} → {part}')
        rows.append(row)
    need(not gone, name, 'the page has no such part: ' + ', '.join(gone))
    named = {u for r in rows for u in r['uses']}
    blind = {f'rule:{x}' for x in rules_of(root) - BLENDED} | series_of(root)
    blind -= named
    need(not blind, name, 'evidence cards no source speaks for: ' + ' '.join(sorted(blind)) + ' (name them in the `uses` of a source, or in BLENDED)')
    if 'pf-block' in page_code(root) and (beside(repos, AA) / 'data/context/province-figures.json').exists():
        new = {m['id'] for m in load(beside(repos, AA) / 'data/context/province-figures.json')['measures']} - {u[3:] for u in named if u.startswith('pf:')} - FIGURES_OF_REGISTERS
        need(not new, name, 'figures of the province block no source speaks for: ' + ' '.join(sorted(new)) + ' (name them in FIGURES, or in FIGURES_OF_REGISTERS)')
    silent = {}
    for f in sorted(reads(root)):
        if any(f == t or fnmatch.fnmatch(f, t) or fnmatch.fnmatch(t, f) for t in taken):
            continue
        silent[f] = FILES.get(name, {}).get(f) or next((w for pat, w in NO_FIGURES if re.search(pat, f)), None)
    dumb = [f for f, why in silent.items() if not why]
    need(not dumb, name, f'the page reads {", ".join(dumb)}, which no source speaks for: name them in `files` of a source, or in NO_FIGURES with the reason')
    doc = {'schema': SCHEMA, 'demo': name.split('/')[-1], 'builtOn': on, 'sources': rows}
    if silent:
        doc['noFigures'] = silent
    return doc


def text_of(doc):
    """One source a line, so that a change of one date is one line of a diff."""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(', ', ': '))
    head = ''.join(f' {j(k)}: {j(doc[k])},\n' for k in ('schema', 'demo', 'builtOn'))
    tail = f',\n "noFigures": {j(doc["noFigures"])}' if 'noFigures' in doc else ''
    return '{\n' + head + ' "sources": [\n' + ',\n'.join('  ' + j(s) for s in doc['sources']) + '\n ]' + tail + '\n}\n'


def reader_accepts(root, paths):
    """The page's own reader (js/shell/freshness.js of that demo) on the file that was written."""
    js = ("import {readFileSync} from 'node:fs'; import {pathToFileURL} from 'node:url'; const [m, ...f] = process.argv.slice(1);"
          "const {validFreshness, createFreshness} = await import(pathToFileURL(m).href);"
          "for (const p of f) { const d = JSON.parse(readFileSync(p, 'utf8')); if (!validFreshness(d) || !createFreshness(d)) { console.log('refused ' + p); process.exit(1); } }")
    r = subprocess.run(['node', '--input-type=module', '-e', js, str(root / 'js/shell/freshness.js'), *map(str, paths)], capture_output=True, text=True)
    need(r.returncode == 0, root.name, 'the shell module refuses the file: ' + (r.stdout + r.stderr).strip()[:300])


def write(a, name):
    doc, target = build(a.repos, a.hub, name, a.on), a.repos / name / 'data/freshness.json'
    old = json.loads(target.read_text(encoding='utf-8')) if target.exists() else None
    if old and {**old, 'builtOn': ''} == {**doc, 'builtOn': ''}:
        doc['builtOn'] = old['builtOn']                      # nothing moved: the file keeps its day
    same = target.exists() and target.read_text(encoding='utf-8') == text_of(doc)
    if a.check:
        print(f'{"ok  " if same else "OLD "} {name}')
        return same
    target.write_text(text_of(doc), encoding='utf-8')
    reader_accepts(a.repos / name, [target])
    n = doc['sources']
    print(f'{name}: {len(n)} sources ({sum("of" in s for s in n)} read from another demo) · {sum(s["newest"] is not None for s in n)} with a newest period · {target.stat().st_size} bytes{" · unchanged" if same else ""}')
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--repos', type=pathlib.Path, default=REPOS, help='the folder that holds one folder per demo')
    ap.add_argument('--hub', type=pathlib.Path, default=HUB, help='the hub, for its ledger of sources')
    ap.add_argument('--on', default=dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).date().isoformat(), help='the day the file is made (builtOn), Bangkok time')
    ap.add_argument('--check', action='store_true', help='compare only: exit 1 when a file is missing or its data moved on')
    ap.add_argument('demos', nargs='*')
    a = ap.parse_args()
    bad = []
    # a page that lives inside another demo (factory/industrialestate) is made with that demo
    asked = list(dict.fromkeys(page for name in a.demos or DEMOS for page in [name, *(k for k in DEMOS if k.startswith(f'{name}/'))]))
    for name in asked:
        try:                                                 # one demo that stops does not hold up the others; its file stays as it was
            need(name in DEMOS, name, 'no entry')
            bad += [] if write(a, name) else [name]
        except Stop as stop:
            print(stop)
            bad.append(name)
    if bad:
        raise SystemExit(f'make_freshness: {len(bad)} of {len(asked)} not in order: ' + ' '.join(bad))


if __name__ == '__main__':
    main()
