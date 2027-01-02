#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Monthly snapshot ledger of the demo family (time-series plan task TS-30, series kind S7).

Each month the ledger keeps how many records the data of every demo holds in each province, read from the demo's
repository at a stated commit. A count alone never says what happened: from the second round on, the records of two
rounds are compared by their own keys, and every change goes to one of two kinds that are kept apart —

  coverage    records that entered or left the data (research reached further, a source was cleaned, a record moved
              province). Coverage is never an opening or a closing.
  evidenced   records kept in both rounds whose own status moved into an open or a closed state that the source
              states (a station from construction to operating, a shop to permanently closed).

A dataset counted from province totals (no record keys) or without a status that states open or closed leaves the
kind it cannot tell as null, with the reason. Nothing of the ledger is shown on a page before three rounds (TS-30,
gate G-T3).

    python3 -I scripts/trend/build_ledger.py --sources DIR --round 2026-12 [--ref origin/main] [--at 2026-12-13T22:30+07:00]
    python3 -I scripts/trend/build_ledger.py --sources DIR --round 2027-01 --add   # only the datasets that round lacks
    python3 -I scripts/trend/build_ledger.py --sources DIR --check   # re-read every round at its commits, rebuild, compare
    python3 -I scripts/trend/build_ledger.py --self-test             # the change rules on a synthetic pair of rounds

DIR holds a clone of every demo repository under the repository's name (montri-th/<repo>). Bytes are read with
`git show <commit>:<path>`, never from a working tree. The script writes docs/time-series/ledger/rounds/<round>.json,
the record of the round, then rebuilds docs/time-series/ledger/<dataset>.json (citymeter-trend/1, kind S7) from every
round. Provinces are read by code (a 3-letter province id, or the first two digits of a district or subdistrict code
through the area index); datasets whose rows carry only a province name look the name up, letter for letter, in
the official list of 77 provinces (or the demo's own province table), and a name that is not there stays at country
level. A dataset that joins the ledger later has its first round then; its entry says when it was read (`takenAt`). The ledger counts records in our data: a province with no record in a round is a measured zero of our data,
never a statement that the place has none.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / 'docs/time-series/ledger'
ROUNDS = LEDGER / 'rounds'
ICT = dt.timezone(dt.timedelta(hours=7))
OWNER = 'montri-th'
AREA_INDEX = ('school', 'data/area-index.json')  # the family's area index: 77 provinces, their codes and names
SCHEMA = 'citymeter-ledger-round/1'


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '\n'


def dump_round(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + '\n'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class Repo:
    """Committed bytes of one demo repository at one commit; remembers every file it read."""

    def __init__(self, sources, repo, ref):
        self.dir = Path(sources) / repo
        self.repo = repo
        self.commit = self.git('rev-parse', ref + '^{commit}').decode().strip()
        self.reads = []

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.dir), *args], capture_output=True, check=True).stdout

    def read(self, path):
        raw = self.git('show', f'{self.commit}:{path}')
        self.reads.append({'path': path, 'bytes': len(raw), 'sha256': sha(raw)})
        return raw

    def json(self, path):
        return json.loads(self.read(path))

    def check_json(self, path):
        """A file read only to check a count against the demo's own report; not one of the reads of the data."""
        return json.loads(self.git('show', f'{self.commit}:{path}'))


class Areas:
    """Province ids of the family's area index, by code and by official name."""

    def __init__(self, index):
        self.ids = [p['id'] for p in index['provinces']]
        self.by_code = {p['code']: p['id'] for p in index['provinces']}
        self.by_th = {p['name']: p['id'] for p in index['provinces']}
        self.by_en = {p['nameEn']: p['id'] for p in index['provinces']}
        self.known = set(self.ids)
        assert len(self.ids) == 77 and len(self.known) == 77, 'the area index must list 77 provinces'

    def check(self, pid):
        return pid if pid in self.known else None

    def from_code(self, code):
        code = str(code or '')
        return self.by_code.get(code[:2]) if len(code) >= 4 and code[:4].isdigit() else None


def rows_result(rows, *, by_name=0, keys=True):
    return {'rows': rows, 'byName': by_name, 'keyed': keys}


def at(lst, i):
    return lst[i] if isinstance(i, int) and 0 <= i < len(lst) else None


# Each adapter returns rows (key, province id or None, status or None), or province totals for a dataset whose data
# keeps no record list. `definition` says in words what one record is; `status` names the states that count as open,
# closed, or not yet open (the evidenced kind of change), or is None when the data states no such status.

def a_administrativearea(r, A):
    d = r.json('data/index.json')
    u = d['units']
    rows = [(u['id'][i], A.check(u['province'][i]), None) for i in range(len(u['id']))]
    assert sum(p['units'] for p in d['provinces']) == len(rows), 'units per province must add up to the unit list'
    return rows_result(rows), d.get('meta', {})


def a_camera(r, A):
    d = r.json('data/camera.json')
    rows = [(x['id'], A.by_th.get(x['province']), x['status']) for x in d['rows']]
    assert len(rows) == d['meta']['outlets']
    return rows_result(rows, by_name=len(rows)), d['meta']


def a_commercialdistrict(r, A):
    d = r.json('data/neighborhoods.json')
    rows = [(x['id'], A.check(x['province']), None) for x in d['rows']]
    assert len(rows) == d['meta']['totals']['outlined']
    return rows_result(rows), d['meta']


def a_company(r, A):
    d = r.json('data/index.json')
    totals = {A.check(p['id']): p['est'] for p in d['provinces']}
    assert None not in totals
    return {'totals': totals, 'total': d['national']['est']}, d['meta']


def cols_rows(d, A, *, key='key', status=None, status_list=None, province_list=None):
    c = d['cols']
    plist = province_list if province_list is not None else d['provinces']
    out = []
    for i, k in enumerate(c[key]):
        pid = A.check(at(plist, c['province'][i]))
        st = None
        if status:
            st = at(status_list, c[status][i])
        out.append((k, pid, st))
    return out


def a_factory(r, A):
    d = r.json('data/factories.json')
    rows = cols_rows(d, A, status='moi', status_list=d['moi'])
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_fitness(r, A):
    d = r.json('data/fitness.json')
    rows = cols_rows(d, A, status='status', status_list=d['vocab']['status'])
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_governmentoffice(r, A):
    d = r.json('data/offices.json')
    districts = d['districts']
    rows = [(k, A.from_code(at(districts, d['cols']['district'][i])), None) for i, k in enumerate(d['cols']['key'])]
    expect = {g['id']: g['rows'] for g in d['groups']}
    for g in d['groups']:
        if g['file']:
            gd = r.json(g['file'])
            add = [(k, A.from_code(at(districts, gd['cols']['district'][i])), None) for i, k in enumerate(gd['cols']['key'])]
            assert len(add) == g['rows'], g['id']
            rows += add
    assert len(rows) == sum(expect.values())
    return rows_result(rows), d['meta']


def a_grocery(r, A):
    d = r.json('data/grocery.json')
    a = r.json('data/areas.json')
    f = {name: i for i, name in enumerate(d['fields'])}
    dist, prov = a['districts'], a['provinces']
    df = {name: i for i, name in enumerate(dist['fields'])}
    pf = {name: i for i, name in enumerate(prov['fields'])}
    rows = []
    for x in d['rows']:
        drow = at(dist['rows'], x[f['district']])
        prow = at(prov['rows'], drow[df['p']]) if drow else None
        rows.append((x[f['id']], A.check(prow[pf['abbr']]) if prow else None, None))
    assert len(rows) == d['meta']['pointRows']
    return rows_result(rows), d['meta']


def a_hospital(r, A):
    d = r.json('data/hospitals.json')
    rows = cols_rows(d, A)
    assert len(rows) == r.check_json('data/build-report.json')['rows']
    return rows_result(rows), d['meta']


def a_hotel(r, A):
    d = r.json('data/hotels.json')
    rows = cols_rows(d, A)
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_housingestate(r, A):
    d = r.json('data/estates.json')
    totals = {A.check(p): n for p, n in zip(d['provinces'], d['areas']['records'])}
    assert None not in totals and sum(totals.values()) == d['meta']['counts']['records']
    return {'totals': totals, 'total': d['meta']['counts']['records']}, d['meta']


def a_industrialestate(r, A):
    d = r.json('industrialestate/data/estates.json')
    rows = [(e['id'], A.check(e['province']), None) for e in d['estates']]
    assert len(rows) == d['meta']['counts']['records']
    return rows_result(rows), d['meta']


def a_luxurybrands(r, A):
    d = r.json('data/luxury.json')
    own = {f['properties']['nameEn']: f['properties']['code'] for f in r.json('data/provinces.geojson')['features']}
    rows = [(x['id'], A.check(own.get(x['province'])), x['status']) for x in d['rows']]
    assert len(rows) == d['meta']['records']
    return rows_result(rows, by_name=len(rows)), d['meta']


def a_office(r, A):
    d = r.json('data/offices.json')
    rows = cols_rows(d, A)
    assert len(rows) == r.check_json('data/build-report.json')['counts']['rows']
    return rows_result(rows), d['meta']


def a_opticalshops(r, A):
    d = r.json('data/optical.json')
    rows = [(x['id'], A.by_en.get(x['province']) if x['province'] else None, x['status']) for x in d['rows']]
    assert len(rows) == d['meta']['records']
    return rows_result(rows, by_name=sum(1 for x in d['rows'] if x['province'])), d['meta']


def a_pharmacy(r, A):
    d = r.json('data/pharmacies.json')
    rows = cols_rows(d, A, status='status', status_list=d['vocab']['status'])
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_restaurant(r, A):
    d = r.json('data/restaurants.json')
    c = d['cols']
    rows = [(k, A.from_code(at(d['areas'], c['area'][i])), None) for i, k in enumerate(c['key'])]
    assert len(rows) == d['meta']['rows']
    counts = Counter(p for _, p, _ in rows)
    assert all(counts.get(p, 0) == n for p, n in d['meta']['rowsByProvince'].items()), 'rows per province must match the demo'
    return rows_result(rows), d['meta']


def a_road(r, A):
    d = r.json('data/road.json')
    # Road keeps its own province letters (js/provinces-list.js: DOPA code, letters, names); two differ from the family's
    # area index (UTD for UTT, NRT for NST), so its letters go through the DOPA code, never through a name.
    table = re.findall(r"\['(\d{2})',\s*'([A-Z]{3})'", r.read('js/provinces-list.js').decode())
    own = {letters: A.by_code.get(code) for code, letters in table}
    assert len(own) == 77 and None not in own.values(), 'Road province table must name 77 provinces by DOPA code'
    s = d['sections']
    f = {name: i for i, name in enumerate(s['fields'])}
    rows = [(x[f['id']], own.get(x[f['p']]), None) for x in s['rows']]
    return rows_result(rows), d['meta']


def a_school(r, A):
    d = r.json('data/schools.json')
    closed = d.get('closed') or {}
    c = d['cols']
    rows = [(k, A.check(at(d['provinces'], c['province'][i])), 'closed' if str(i) in closed else 'open')
            for i, k in enumerate(c['key'])]
    assert len(rows) == r.check_json('data/build-report.json')['rows']
    return rows_result(rows), d['meta']


def a_shoppingcenter(r, A):
    d = r.json('data/venues.json')
    rows, by_name = [], 0
    for x in d['rows']:
        if not x.get('countable'):
            continue
        pid = A.check(x.get('provinceCode'))
        if pid is None and x.get('addrProvince'):
            pid = A.by_th.get(x['addrProvince'])
            by_name += pid is not None
        rows.append((x['id'], pid, x['status']))
    assert len(rows) == d['meta']['counts']['countable']
    return rows_result(rows, by_name=by_name), d['meta']


def a_touristdestination(r, A):
    d = r.json('data/tourism.json')
    rows = cols_rows(d, A)
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_transit(r, A):
    d = r.json('data/transit.json')
    rows = [(s['id'], A.check(s.get('provinceCode')), s['status']) for s in d['stations']]
    assert len(rows) == sum(r.check_json('data/build-report.json')['stations'].values())
    return rows_result(rows), d['meta']


def a_university(r, A):
    d = r.json('data/universities.json')
    c = d['units']
    rows = [(k, A.check(at(d['provinces'], c['province'][i])), None) for i, k in enumerate(c['key'])]
    assert len(rows) == r.check_json('data/build-report.json')['counts']['units']
    return rows_result(rows), d['meta']


def a_shops(r, A):
    """The shop demos share one file: one row per listing of the research master, the province by its English name."""
    d = r.json('data/shops.json')
    if 'packed' in d:  # the largest one keeps its rows by column (js/rows.js of the demo)
        pk, n = d['packed'], d['packed']['n']

        def column(c):
            if 'c' in c:
                return [c['c']] * n
            return [c['d'][j] for j in c['i']] if c.get('i') else c['v']
        cols = {k: column(pk['cols'][k]) for k in ('id', 'province', 'status')}
        data = list(zip(cols['id'], cols['province'], cols['status']))
    else:
        data = [(x['id'], x['province'], x['status']) for x in d['rows']]
    rows = [(k, A.by_en.get(p) if p else None, st) for k, p, st in data]
    assert len(rows) == d['meta']['records']
    assert all(p is not None or not name for (_, p, _), (_, name, _) in zip(rows, data)), 'a province name that is not in the official list'
    return rows_result(rows, by_name=sum(1 for _, name, _ in data if name)), d['meta']


def a_marketfoodcourt(r, A):
    d = r.json('data/markets.json')
    prov = r.json('data/areas.json')['provinces']
    abbr = [x[prov['fields'].index('abbr')] for x in prov['rows']]
    f = {name: i for i, name in enumerate(d['fields'])}
    rows = [(x[f['id']], A.check(at(abbr, x[f['p']])), at(d['statuses'], x[f['status']])) for x in d['rows']]
    assert len(rows) == d['meta']['counts']['rows']
    return rows_result(rows), d['meta']


def a_condominium(r, A):
    d = r.json('data/records.json')
    rows = [(k, A.check(at(d['provinces'], d['cols']['p'][i])), None) for i, k in enumerate(d['cols']['id'])]
    assert len(rows) == d['meta']['records']
    return rows_result(rows), d['meta']


def a_offers_by_place(r, A):
    """Offers counted by the building or the estate they belong to: the demo keeps no id of a single offer."""
    d = r.json('data/records.json')
    c, totals = d['cols'], Counter()
    for p, n in zip(c['p'], c['n']):
        totals[A.check(at(d['provinces'], p))] += n
    assert None not in totals and sum(totals.values()) == d['meta']['listings']
    return {'totals': dict(totals), 'total': d['meta']['listings']}, d['meta']


def a_landsale(r, A):
    d = r.json('data/listings.json')
    f = {name: i for i, name in enumerate(d['fields'])}
    rows = [(x[f['id']], A.check(x[f['province']]), None) for x in d['rows']]
    assert len(rows) == d['meta']['counts']['rows']
    return rows_result(rows), d['meta']


def a_shophouse(r, A):
    d = r.json('data/listings.json')
    rows = [(x['id'], A.check(x['province']), None) for x in d['rows']]
    assert len(rows) == d['meta']['counts']['rows']
    return rows_result(rows), d['meta']


def a_landexpropriation(r, A):
    d = r.json('data/landexpropriation.json')
    f = {name: i for i, name in enumerate(d['cols'])}
    # A decree that runs through several provinces belongs to none of them alone: it counts for the country only.
    rows = [(x[f['id']], A.check(x[f['provinces']][0]) if len(x[f['provinces']]) == 1 else None, None) for x in d['rows']]
    assert len(rows) == d['meta']['counts']['decrees']
    return rows_result(rows), d['meta']


def a_artsedutainment(r, A):
    d = r.json('data/arts-edutainment.json')
    rows = cols_rows(d, A)
    assert len(rows) == d['meta']['rows']
    return rows_result(rows), d['meta']


def a_park(r, A):
    d = r.json('data/parks.json')
    rows = cols_rows(d, A, province_list=[p['id'] for p in d['provinces']])
    assert len(rows) == d['meta']['records']
    return rows_result(rows), d['meta']


def a_temple(r, A):
    d = r.json('data/places.json')
    prov = r.json('data/areas.json')['provinces']
    abbr = [x[prov['fields'].index('abbr')] for x in prov['rows']]
    f = {name: i for i, name in enumerate(d['fields'])}
    rows = [(x[f['key']], A.check(at(abbr, x[f['p']])), None) for x in d['rows']]
    assert len(rows) == d['meta']['records']
    return rows_result(rows), d['meta']


def S(open_, closed, not_yet=()):
    return {'open': sorted(open_), 'closed': sorted(closed), 'notYet': sorted(not_yet)}


# id → repository, display names, what one record is (Thai, English), adapter, status semantics, definition version.
DATASETS = {
    'administrativearea': ('administrativearea', 'Administrative Area', 'หน่วยปกครอง (อปท. และแขวง) ในข้อมูลเดโม', 'Administrative units (local governments and Bangkok khwaeng) in the demo data', a_administrativearea, None),
    'camera': ('camera', 'Camera Shops', 'จุดขายร้านกล้องในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Camera-shop outlets in the demo data; province from the province name of the row', a_camera, None),
    'commercialdistrict': ('commercialdistrict', 'Commercial District', 'ย่านที่รับเข้าทะเบียนแล้วในข้อมูลเดโม (ไม่นับย่านรอพิจารณา)', 'Neighbourhoods admitted to the registry in the demo data (candidates left out)', a_commercialdistrict, None),
    'company': ('company', 'Company', 'สถานประกอบการนิติบุคคล (สำนักงานใหญ่และสาขา) ตามยอดรวมรายจังหวัดของเดโม', 'Juristic-person establishments (head offices and branches) from the demo’s province totals', a_company, None),
    'factory': ('factory', 'Factory', 'โรงงานในข้อมูลเดโม', 'Factories in the demo data', a_factory, S({'ดำเนินการ'}, {'หยุดดำเนินการ', 'จำหน่าย'}, {'ได้รับใบอนุญาต'})),
    'fitness': ('fitness', 'Fitness', 'จุดบริการฟิตเนสและสตูดิโอในข้อมูลเดโม', 'Fitness and studio locations in the demo data', a_fitness, S({'listed'}, {'closed'}, {'announced'})),
    'governmentoffice': ('governmentoffice', 'Government Office', 'ที่ทำการหน่วยงานรัฐทุกกลุ่มในข้อมูลเดโม', 'Government office sites of every group in the demo data', a_governmentoffice, None),
    'grocery': ('grocery', 'Grocery', 'ร้านค้าปลีกอาหารที่มีจุดในข้อมูลเดโม', 'Grocery stores with a point in the demo data', a_grocery, None),
    'hospital': ('hospital', 'Hospital', 'สถานพยาบาลในข้อมูลเดโม', 'Health facilities in the demo data', a_hospital, None),
    'hotel': ('hotel', 'Hotel', 'ที่พักในข้อมูลเดโม', 'Accommodation records in the demo data', a_hotel, None),
    'housingestate': ('housingestate', 'Housing Estate', 'ระเบียนจัดสรรที่ดินตามยอดรวมรายจังหวัดของเดโม', 'Housing-estate records from the demo’s province totals', a_housingestate, None),
    'industrialestate': ('factory', 'Industrial Estate', 'นิคมและเขตอุตสาหกรรมในข้อมูลเดโม', 'Industrial estates and zones in the demo data', a_industrialestate, None),
    'luxurybrands': ('luxurybrands', 'Luxury Brands', 'จุดขายแบรนด์หรูในข้อมูลเดโม จังหวัดตามตารางจังหวัดของเดโม', 'Luxury-brand points of sale in the demo data; province from the demo’s own province table', a_luxurybrands, S({'source_listed', 'provider_listed_not_field_verified', 'not_revalidated'}, {'permanently closed'})),
    'office': ('office', 'Office', 'ระเบียนสำนักงานในข้อมูลเดโม', 'Office records in the demo data', a_office, None),
    'opticalshops': ('opticalshops', 'Optical Shops', 'จุดขายร้านแว่นในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Optical-shop outlets in the demo data; province from the province name of the row', a_opticalshops, None),
    'pharmacy': ('pharmacy', 'Pharmacy', 'ร้านยาในข้อมูลเดโม', 'Pharmacies in the demo data', a_pharmacy, S({'not_field_verified'}, set(), {'source_future_opening_review'})),
    'restaurant': ('restaurant', 'Restaurants', 'ร้านอาหารในข้อมูลเดโม', 'Restaurants in the demo data', a_restaurant, None),
    'road': ('road', 'Road', 'ช่วงถนนในทะเบียนของเดโม', 'Road sections in the demo register', a_road, None),
    'school': ('school', 'School', 'สถานศึกษาในข้อมูลเดโม', 'Schools in the demo data', a_school, S({'open'}, {'closed'})),
    'shoppingcenter': ('shoppingcenter', 'Shopping Center', 'สถานที่ค้าปลีกที่เดโมนับ (countable)', 'Retail venues the demo counts (countable)', a_shoppingcenter, S({'supply'}, {'closed'}, {'planned'})),
    'touristdestination': ('touristdestination', 'Tourist Destination', 'แหล่งท่องเที่ยว กิจกรรม และชุมชนในข้อมูลเดโม', 'Attractions, activities and communities in the demo data', a_touristdestination, None),
    'transit': ('transit', 'Transit', 'สถานีรถไฟฟ้าและรถไฟในข้อมูลเดโม', 'Rail stations in the demo data', a_transit, S({'operating'}, set(), {'construction'})),
    'university': ('university', 'University', 'หน่วยมหาวิทยาลัยรายจังหวัดในข้อมูลเดโม', 'University units by province in the demo data', a_university, None),
    # joined in round 2027-01
    'apparel': ('apparel', 'Apparel', 'รายการร้านเสื้อผ้าในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Apparel store listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'bank': ('bank', 'Bank', 'รายการสาขาธนาคารในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Bank branch listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'beautyclinic': ('beautyclinic', 'Beauty Clinic', 'รายการคลินิกความงามในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Beauty clinic listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'beautystores': ('beautystores', 'Beauty Stores', 'รายการร้านเครื่องสำอางและความงามในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Beauty store listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'carservice': ('carservice', 'Car Service', 'รายการศูนย์บริการรถยนต์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Car service listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'cinematheatre': ('cinematheatre', 'Cinema and Theatre', 'รายการโรงภาพยนตร์และโรงละครในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Cinema and theatre listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'furniture': ('furniture', 'Furniture and DIY', 'รายการร้านเฟอร์นิเจอร์ ของแต่งบ้าน และเครื่องครัวในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Furniture, home and kitchen store listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'goldshops': ('goldshops', 'Gold Shops', 'รายการร้านทองในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Gold shop listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'hobbystores': ('hobbystores', 'Hobby Stores', 'รายการร้านงานอดิเรกในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Hobby store listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'massagespa': ('massagespa', 'Massage and Spa', 'รายการร้านนวด สปา และออนเซ็นในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Massage, spa and onsen listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'nail': ('nail', 'Nail Salon', 'รายการร้านทำเล็บในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Nail salon listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'nonbank': ('nonbank', 'Non-bank', 'รายการสาขานอนแบงก์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Non-bank branch listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'pet': ('pet', 'Pet', 'รายการร้านและบริการสัตว์เลี้ยงในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Pet shop and service listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'playground': ('playground', 'Playground', 'รายการสนามเด็กเล่นและศูนย์กิจกรรมครอบครัวในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Playground and family centre listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'salonbarber': ('salonbarber', 'Salon and Barber', 'รายการร้านทำผมและบาร์เบอร์ในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Hair salon and barber listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'sportstores': ('sportstores', 'Sport Stores', 'รายการร้านอุปกรณ์กีฬาในข้อมูลเดโม จังหวัดตามชื่อจังหวัดในแถว', 'Sports store listings in the demo data, province by the province name in the row', a_shops, S({'source_listed_not_field_verified'}, {'permanently closed'}, {'announced_not_open'})),
    'marketfoodcourt': ('marketfoodcourt', 'Market and Food Court', 'ตลาดและศูนย์อาหารในข้อมูลเดโม', 'Markets and food courts in the demo data', a_marketfoodcourt,
                        S({'operating_source_evidence', 'official_listing_not_field_verified'}, {'closed_source_evidence'}, {'future_project'})),
    'condominium': ('condominium', 'Condominium', 'อาคารชุดในข้อมูลเดโม', 'Condominiums in the demo data', a_condominium, None),
    'condorent': ('condorent', 'Condo for Rent', 'ประกาศให้เช่าห้องชุดในข้อมูลเดโม ตามจังหวัดของอาคาร', 'Condo rental offers in the demo data, by the province of the building', a_offers_by_place, None),
    'condosale': ('condosale', 'Condo for Sale', 'ประกาศขายห้องชุดในข้อมูลเดโม ตามจังหวัดของอาคาร', 'Condo sale offers in the demo data, by the province of the building', a_offers_by_place, None),
    'housesale': ('housesale', 'House for Sale', 'ประกาศขายบ้านในข้อมูลเดโม ตามจังหวัดของหมู่บ้านหรือตำบล', 'House sale offers in the demo data, by the province of the estate or subdistrict', a_offers_by_place, None),
    'landsale': ('landsale', 'Land for Sale', 'ประกาศขายที่ดินในข้อมูลเดโม', 'Land sale offers in the demo data', a_landsale, None),
    'shophouserent': ('shophouserent', 'Shophouse for Rent', 'ประกาศให้เช่าอาคารพาณิชย์ในข้อมูลเดโม', 'Shophouse rental offers in the demo data', a_shophouse, None),
    'shophousesale': ('shophousesale', 'Shophouse for Sale', 'ประกาศขายอาคารพาณิชย์ในข้อมูลเดโม', 'Shophouse sale offers in the demo data', a_shophouse, None),
    'landexpropriation': ('landexpropriation', 'Land Expropriation', 'พระราชกฤษฎีกาเวนคืนที่ดินในข้อมูลเดโม', 'Land expropriation decrees in the demo data', a_landexpropriation, None),
    'artsedutainment': ('artsedutainment', 'Arts and Edutainment', 'สถานที่ศิลปะและแหล่งเรียนรู้ในข้อมูลเดโม', 'Arts and learning places in the demo data', a_artsedutainment, None),
    'park': ('park', 'Park', 'สวนในทะเบียนของเดโม ทั้งที่นับและที่รอหลักฐาน', 'Parks in the demo register, counted or awaiting evidence', a_park, None),
    'temple': ('temple', 'Temple', 'ศาสนสถานในทะเบียนของเดโม', 'Places of worship in the demo register', a_temple, None),
}
NOTES = {
    'company': 'ยอดรวมรายจังหวัดของเดโม ไม่มีรหัสรายการ จึงแยกชนิดการเปลี่ยนไม่ได้',
    'housingestate': 'ยอดรวมรายจังหวัดของเดโม ไม่มีรหัสรายการ จึงแยกชนิดการเปลี่ยนไม่ได้',
    'governmentoffice': 'รวมกลุ่มการศึกษา ศาสนา และชุมชนที่อยู่ในไฟล์แยก (data/groups/)',
    'restaurant': 'ข้อมูลของเดโมครอบคลุม 7 จังหวัด',
    'road': 'นับแถวช่วงถนนใน data/road.json (sections) ไม่ใช่ยอดระเบียนของทะเบียนวิจัย และไม่รวมยอดถนนท้องถิ่นรายจังหวัด',
    'shoppingcenter': 'จังหวัดจากรหัสจังหวัดของจุด ถ้าไม่มีใช้ชื่อจังหวัดในที่อยู่ตามรายชื่อทางการ',
    'condorent': 'เดโมไม่เก็บรหัสของประกาศแต่ละใบ จึงแยกชนิดการเปลี่ยนไม่ได้ · นับทุกประกาศที่อ่าน รวมประกาศที่อาจเป็นห้องเดียวกัน (condosale และ housesale แบบเดียวกัน)',
    'landexpropriation': 'พระราชกฤษฎีกาที่ผ่านหลายจังหวัดหรือยังไม่รู้จังหวัด นับเฉพาะทั้งประเทศ',
    'park': 'นับทั้งทะเบียน จำนวนที่หน้าเว็บนับน้อยกว่านี้ เพราะนับเฉพาะสวนที่มีหลักฐานว่าเปิดให้ใช้',
}
# Demos that hold a value per area or per cell, not a register of records: their own series say how they change.
NOT_A_REGISTER = {'population': 'จำนวนคนรายพื้นที่', 'resident': 'จำนวนคนรายพื้นที่และรายอาคาร', 'roadaccessibility': 'ค่าของช่องตารางทั่วประเทศ'}
DEFINITION = 'v1'  # bump for a dataset whose adapter changes what one record is; the trend file then starts a segment
DATE_KEYS = ('asOf', 'builtOn', 'readOn', 'checkedOn', 'snapshot', 'sheetReadOn', 'built', 'generatedAt', 'retrievedOn')


def version_of(repo, dataset):
    folder = 'industrialestate/' if dataset == 'industrialestate' else ''
    for path, key in ((folder + 'design-intent.json', 'productVersion'), (folder + 'package.json', 'version'), ('package.json', 'version')):
        try:
            v = json.loads(repo.git('show', f'{repo.commit}:{path}')).get(key)
        except subprocess.CalledProcessError:
            continue
        if isinstance(v, str):
            return v
    return ''


def data_dates(meta):
    out = {}
    for k in DATE_KEYS:
        v = meta.get(k) if isinstance(meta, dict) else None
        if isinstance(v, str) and len(v) >= 10 and v[:4].isdigit() and v[4] == '-':
            out[k] = v[:10]
    return out


def read_dataset(sources, ref, dataset, A):
    repo_name, name, th, en, adapter, status = DATASETS[dataset]
    repo = Repo(sources, repo_name, ref)
    result, meta = adapter(repo, A)
    return repo, result, meta


def summarise(result):
    if 'totals' in result:
        totals = {p: n for p, n in result['totals'].items() if n}
        return {'total': result['total'], 'byArea': dict(sorted(totals.items())),
                'unplaced': result['total'] - sum(result['totals'].values()), 'byName': 0}, None
    rows = result['rows']
    by = Counter(p for _, p, _ in rows if p)
    keys = [k for k, _, _ in rows]
    joined = '\n'.join(sorted(keys)).encode()
    out = {'total': len(rows), 'byArea': dict(sorted(by.items())), 'unplaced': sum(1 for _, p, _ in rows if not p),
           'byName': result['byName'],
           'keys': {'count': len(keys), 'unique': len(set(keys)) == len(keys), 'sha256': sha(joined)}}
    statuses = Counter(s for _, _, s in rows if s is not None)
    if statuses:
        out['statusCounts'] = dict(sorted(statuses.items()))
    return out, rows


def classify(prev_rows, rows, status):
    """The two kinds of change between two rounds of one dataset, each counted by province (TH = all)."""
    P = {k: (p, s) for k, p, s in prev_rows}
    C = {k: (p, s) for k, p, s in rows}
    cov = {'added': Counter(), 'removed': Counter(), 'moved': Counter()}
    for k, (p, _) in C.items():
        if k not in P:
            cov['added'][p or 'TH'] += 1
        elif P[k][0] != p:
            cov['moved'][p or 'TH'] += 1
    for k, (p, _) in P.items():
        if k not in C:
            cov['removed'][p or 'TH'] += 1
    ev = None
    if status:
        ev = {'opened': Counter(), 'closed': Counter()}
        for k, (p, s) in C.items():
            if k not in P:
                continue
            before = P[k][1]
            if s in status['closed'] and before not in status['closed']:
                ev['closed'][p or 'TH'] += 1
            elif s in status['open'] and before in status['notYet']:
                ev['opened'][p or 'TH'] += 1

    def total(c):
        return {'TH': sum(c.values()), **dict(sorted((k, v) for k, v in c.items() if k != 'TH'))}
    return ({k: total(v) for k, v in cov.items()}, {k: total(v) for k, v in ev.items()} if ev is not None else None)


def changes_for(dataset, prev_round, rows, sources, A):
    _, _, _, _, _, status = DATASETS[dataset]
    if prev_round is None:
        return {'coverage': None, 'evidenced': None, 'basis': 'รอบแรกของสมุด ไม่มีรอบก่อนให้เทียบ'}
    if rows is None:
        return {'coverage': None, 'evidenced': None,
                'basis': 'ข้อมูลเป็นยอดรวมรายจังหวัด ไม่มีรหัสรายการ จึงแยกชนิดการเปลี่ยนไม่ได้'}
    entry = next((e for e in prev_round['datasets'] if e['id'] == dataset), None)
    if entry is None:
        return {'coverage': None, 'evidenced': None, 'basis': 'รอบแรกของชุดนี้ในสมุด ไม่มีรอบก่อนให้เทียบ'}
    repo_name = DATASETS[dataset][0]
    _, prev_result, _ = read_dataset(sources, entry['commit'], dataset, A)
    cov, ev = classify(prev_result['rows'], rows, status)
    basis = f"เทียบรหัสรายการกับรอบ {prev_round['round']} ({OWNER}/{repo_name}@{entry['commit'][:7]})"
    if ev is None:
        basis += ' · ข้อมูลไม่มีช่องสถานะที่บอกเปิดหรือปิด จึงไม่นับชนิดที่มีหลักฐาน'
    return {'coverage': cov, 'evidenced': ev, 'basis': basis}


def add_to_round(sources, ref, rnd, taken_at, previous):
    """The datasets a round lacks, read now: what the round already holds stays as it is, byte for byte."""
    idx = rnd['areaIndex']
    A = Areas(Repo(sources, idx['repository'].split('/')[1], idx['commit']).json(AREA_INDEX[1]))
    have = {e['id'] for e in rnd['datasets']}
    return {**rnd, 'datasets': rnd['datasets'] + read_entries(sources, ref, [d for d in DATASETS if d not in have], A, previous, taken_at)}


def take_round(sources, ref, round_id, taken_at, previous):
    idx_repo = Repo(sources, AREA_INDEX[0], ref)
    A = Areas(idx_repo.json(AREA_INDEX[1]))
    datasets = read_entries(sources, ref, DATASETS, A, previous)
    return {
        'schema': SCHEMA, 'round': round_id, 'takenAt': taken_at,
        'about': 'สมุดรอบข้อมูลของครอบครัวเดโม CityMETER (แผนชุดเวลา TS-30 · ชุด S7): จำนวนระเบียนรายจังหวัดของข้อมูลทุกเดโม '
                 'อ่านจาก repository ของเดโมที่ commit ที่ระบุ · การเปลี่ยนแยกสองชนิด: coverage คือระเบียนที่เข้าหรือออกจากข้อมูล '
                 '(ไม่ใช่การเปิดหรือปิด) · evidenced คือระเบียนเดิมที่สถานะในแหล่งเปลี่ยนเป็นเปิดหรือปิด · ยังไม่แสดงบนหน้าเว็บจนครบ 3 รอบ',
        'areaIndex': {'repository': f'{OWNER}/{idx_repo.repo}', 'commit': idx_repo.commit, 'reads': idx_repo.reads},
        'datasets': datasets,
    }


def read_entries(sources, ref, names, A, previous, taken_at=None):
    datasets = []
    for dataset in names:
        repo, result, meta = read_dataset(sources, ref, dataset, A)
        summary, rows = summarise(result)
        entry = {
            'id': dataset, 'name': DATASETS[dataset][1], 'definition': DEFINITION,
            'repository': f'{OWNER}/{repo.repo}', 'commit': repo.commit, 'version': version_of(repo, dataset),
            'dataDates': data_dates(meta), 'reads': repo.reads, **summary,
            'statusRule': DATASETS[dataset][5],
            'changes': changes_for(dataset, previous, rows, sources, A),
        }
        if taken_at:
            entry['takenAt'] = taken_at
        datasets.append(entry)
    return datasets

def trend_file(dataset, rounds):
    repo_name, name, th, en, _, _ = DATASETS[dataset]
    entries = [(r['round'], e.get('takenAt', r['takenAt']), e) for r in rounds for e in r['datasets'] if e['id'] == dataset]
    areas = sorted({p for _, _, e in entries for p in e['byArea']})
    points = {'TH': [[rid, e['total'], 'measured' if e['total'] else 'measured_zero'] for rid, _, e in entries]}
    for p in areas:
        points[p] = [[rid, e['byArea'].get(p, 0), 'measured' if e['byArea'].get(p) else 'measured_zero'] for rid, _, e in entries]
    segs = []
    for rid, _, e in entries:
        if segs and segs[-1]['id'] == f"records-{e['definition']}":
            segs[-1]['to'] = rid
        else:
            segs.append({'id': f"records-{e['definition']}", 'from': rid, 'to': rid,
                         'definition': th, 'definitionEn': en,
                         'note': ' · '.join(filter(None, ['นับระเบียนในข้อมูลของเดโม ไม่ใช่จำนวนในโลกจริง · จังหวัดที่ไม่มีระเบียนในรอบหนึ่งเป็นศูนย์ของข้อมูลเรา', NOTES.get(dataset)]))})
    reads = []
    for rid, taken, e in entries:
        for rd in e['reads']:
            reads.append({'file': f"{e['repository']}@{e['commit']}:{rd['path']}", 'retrievedAt': taken, 'sha256': rd['sha256']})
    last_round, last_taken, last = entries[-1]
    main = reads[-len(last['reads'])]
    notes = ['สมุดรอบข้อมูล (S7) ของครอบครัวเดโม CityMETER · ยังไม่แสดงบนหน้าเว็บจนครบ 3 รอบ (แผนชุดเวลา TS-30 · ด่าน G-T3)',
             'จำนวนที่เพิ่มหรือลดอาจมาจากการวิจัยครอบคลุมขึ้นหรือการล้างข้อมูล ไม่ใช่การเปิดหรือปิด · การเปลี่ยนแยกสองชนิดอยู่ใน rounds/<รอบ>.json']
    if last.get('unplaced'):
        notes.append(f"รอบ {last_round}: {last['unplaced']:,} ระเบียนไม่ระบุจังหวัด นับรวมเฉพาะทั้งประเทศ")
    if last.get('byName'):
        notes.append(f"รอบ {last_round}: {last['byName']:,} ระเบียนอ่านจังหวัดจากชื่อจังหวัดในแถว เทียบรายชื่อทางการแบบตรงทุกตัวอักษร")
    doc = {
        'schema': 'citymeter-trend/1',
        'measure': {'id': f'ledger-{dataset}', 'th': f'ระเบียนในข้อมูลเดโม {name}', 'en': f'Records in the {name} demo data',
                    'unit': 'รายการ', 'unitEn': 'records', 'denominator': None, 'kind': 'S7', 'additive': True, 'stock': True},
        'source': {'name': f'สมุดรอบข้อมูล CityMETER · เดโม {name}' + (f' รุ่น {last["version"]}' if last['version'] else ''),
                   'file': main['file'], 'retrievedAt': last_taken, 'sha256': main['sha256'],
                   'release': f'{last["repository"]} {last["version"]}'.strip()},
        'time': {'mode': 'MONTH', 'grain': 'month', 'start': entries[0][0], 'end': last_round, 'preliminaryFrom': None,
                 'calendar': 'gregorian'},
        'boundary': {'level': 'province', 'version': '77 จังหวัด ตามตารางพื้นที่ของครอบครัวเดโม (School data/area-index.json)'},
        'segments': segs,
        'areas': points,
        'parents': {p: 'TH' for p in areas},
        'display': {'chart': 'line', 'transform': 'none', 'table': True,
                    'question': f'ข้อมูลเดโม {name} มีระเบียนเท่าไรในแต่ละรอบ',
                    'questionEn': f'How many records the {name} demo data holds each round'},
        'direction': {'rule': 'none', 'flatPct': 2},
        'notes': notes,
    }
    other = [r for r in reads if r is not main]
    if other:
        doc['source']['reads'] = other
    return doc


THAI_MONTHS = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def thai_time(iso):
    d = dt.datetime.fromisoformat(iso)
    return f'{d.day} {THAI_MONTHS[d.month - 1]} {d.year + 543} {d:%H:%M} น.'


def rule_text(rule):
    if not rule:
        return '—'
    parts = []
    for key, word in (('open', 'เปิด'), ('closed', 'ปิด'), ('notYet', 'ยังไม่เปิด')):
        if rule[key]:
            parts.append(f"{word}: {' · '.join(f'`{v}`' for v in rule[key])}")
    return '<br>'.join(parts)


def readme(rounds):
    """docs/time-series/ledger/README.md, rebuilt with every round so its numbers are the files' numbers."""
    last = rounds[-1]
    later = [e for e in last['datasets'] if 'takenAt' in e]
    lines = [
        '# สมุดรอบข้อมูลรายเดือน · ชุด S7 (แผนชุดเวลา TS-30)',
        '',
        'ทุกเดือนเก็บว่าข้อมูลของแต่ละเดโมมีระเบียนกี่รายการในแต่ละจังหวัด อ่านจาก repository ของเดโมที่ commit ที่ระบุ '
        'เพื่อให้ครอบครัวเดโมบอกได้ว่าข้อมูลเปลี่ยนอย่างไรเมื่อเก็บครบหลายรอบ · ไฟล์นี้สร้างโดย `scripts/trend/build_ledger.py` ทุกรอบ อย่าแก้ด้วยมือ',
        '',
        '| เรื่อง | รายละเอียด |',
        '|---|---|',
        f"| รอบในสมุด | {len(rounds)} รอบ · ล่าสุด {last['round']} อ่าน {thai_time(last['takenAt'])} |",
        '| แสดงบนหน้าเว็บ | ยังไม่แสดง จนชุดนั้นครบ 3 รอบ (ด่าน G-T3) |',
        '| ขอบเขต | 77 จังหวัดตามตารางพื้นที่ของครอบครัวเดโม (School `data/area-index.json`) และทั้งประเทศ (TH) |',
        '| นับอะไร | ระเบียนในข้อมูลของเดโม ไม่ใช่จำนวนในโลกจริง · จังหวัดที่ไม่มีระเบียนในรอบหนึ่งเป็นศูนย์ของข้อมูลเรา ไม่ใช่คำยืนยันว่าพื้นที่นั้นไม่มี |',
        '',
        '## การเปลี่ยนสองชนิด แยกกันเสมอ',
        '',
        '| ชนิด | ช่องในไฟล์รอบ | นับอะไร |',
        '|---|---|---|',
        '| ครอบคลุม | `changes.coverage` (`added` · `removed` · `moved`) | ระเบียนที่เข้าหรือออกจากข้อมูล หรือย้ายจังหวัด จากการวิจัยครอบคลุมขึ้น การล้างข้อมูล หรือการแก้ตำแหน่ง · ไม่ใช่การเปิดหรือปิด |',
        '| มีหลักฐาน | `changes.evidenced` (`opened` · `closed`) | ระเบียนที่อยู่ทั้งสองรอบและสถานะในแหล่งเปลี่ยนเป็นเปิดหรือปิดตามกติกาสถานะของชุด (`statusRule`) |',
        '',
        'เทียบกันด้วยรหัสรายการของข้อมูลสองรอบที่ commit ของแต่ละรอบ · ระเบียนใหม่ที่เข้ามาพร้อมสถานะเปิดเป็นการครอบคลุม ไม่ใช่ร้านเปิดใหม่ · '
        'ชุดที่เป็นยอดรวมรายจังหวัดไม่มีรหัสรายการ จึงแยกชนิดไม่ได้ · ชุดที่ไม่มีช่องสถานะเปิดหรือปิดนับได้เฉพาะชนิดครอบคลุม · รอบแรกยังไม่มีการเปลี่ยน',
        '',
        f"## ชุดข้อมูลรอบ {last['round']}",
        '',
        f"Observed fact · ที่มา: ไฟล์ข้อมูลของแต่ละเดโมที่ commit ในตาราง อ่าน {thai_time(last['takenAt'])} · ขอบเขต: จังหวัดและทั้งประเทศ",
        *([''] + [f"{len(later)} ชุดเริ่มในรอบนี้ อ่าน {thai_time(later[0]['takenAt'])}: " + ' · '.join(e['name'] for e in later)] if later else []),
        '',
        '| ชุด | นับอะไร | ระเบียน | จังหวัดที่มี | ไม่ระบุจังหวัด | จังหวัดจากชื่อ | รุ่นและ commit | กติกาสถานะ |',
        '|---|---|---:|---:|---:|---:|---|---|',
    ]
    for e in last['datasets']:
        _, name, th, _, _, _ = DATASETS[e['id']]
        lines.append(f"| `{e['id']}` {name} | {th} | {e['total']:,} | {len(e['byArea'])} | {e['unplaced']:,} | {e['byName']:,} | "
                     f"{e['version']} · `{e['commit'][:7]}` | {rule_text(e['statusRule'])} |")
    total = sum(e['total'] for e in last['datasets'])
    lines += [
        '',
        f"รวม {len(last['datasets'])} ชุด {total:,} ระเบียน (ห้ามอ่านเป็นยอดรวมของเมือง เพราะแต่ละชุดนับคนละสิ่ง)",
        '',
        '## ข้อจำกัดที่ต้องรู้',
        '',
    ]
    for dataset, note in NOTES.items():
        lines.append(f'- `{dataset}`: {note}')
    lines.append('- ไม่อยู่ในสมุดเพราะไม่ใช่ทะเบียนที่นับเป็นรายการ: ' + ' · '.join(f'`{k}` ({v})' for k, v in NOT_A_REGISTER.items()))
    lines += [
        '- จังหวัดอ่านจากรหัส ยกเว้น Camera Shops, Optical Shops และเดโมร้าน 16 ชุดที่เริ่มในรอบ 2027-01 ซึ่งแถวมีแต่ชื่อจังหวัด Luxury Brands ที่ใช้ตารางจังหวัดของเดโมเอง และ Shopping Center ที่ไม่มีรหัสจังหวัดบางแถว: ใช้ชื่อเทียบรายชื่อทางการแบบตรงทุกตัวอักษร ชื่อที่ไม่ตรงนับเฉพาะทั้งประเทศ',
        '- Road ใช้อักษรย่อจังหวัดของตัวเอง สองจังหวัดต่างจากตารางพื้นที่ของครอบครัว (UTD แทน UTT · NRT แทน NST) สมุดแปลงผ่านรหัสจังหวัดของกรมการปกครอง',
        '',
        '## ไฟล์',
        '',
        '| ไฟล์ | คืออะไร |',
        '|---|---|',
        '| `rounds/<yyyy-mm>.json` | บันทึกของแต่ละรอบ: commit ไฟล์ที่อ่านพร้อม SHA-256 จำนวนรายจังหวัด รหัสรายการ (SHA-256 ของรายการเรียงแล้ว) สถานะ และการเปลี่ยนสองชนิด |',
        '| `<ชุด>.json` | `citymeter-trend/1` ชุด S7 หนึ่งไฟล์ต่อหนึ่งชุด สร้างจากทุกรอบ |',
        '',
        '## เก็บรอบใหม่',
        '',
        '```sh',
        '# DIR มี clone ของทุก repository เดโมของ montri-th ชื่อตาม repository',
        'python3 -I scripts/trend/build_ledger.py --sources DIR --round yyyy-mm      # อ่าน origin/main ของทุกเดโม',
        'python3 -I scripts/trend/build_ledger.py --sources DIR --round yyyy-mm --add  # เติมเฉพาะชุดที่รอบนั้นยังไม่มี',
        'python3 -I scripts/trend/build_ledger.py --sources DIR --check              # อ่านทุกรอบซ้ำที่ commit เดิม แล้วเทียบไบต์',
        'python3 -I scripts/trend/build_ledger.py --self-test                        # กติกาแยกชนิดการเปลี่ยน',
        'node scripts/check-trend.mjs docs/time-series/ledger/*.json',
        '```',
    ]
    return '\n'.join(lines) + '\n'


def load_rounds():
    return [json.loads(p.read_text('utf-8')) for p in sorted(ROUNDS.glob('*.json'))]


def write_trends(rounds, *, check=False):
    bad = []
    text = readme(rounds)
    path = LEDGER / 'README.md'
    if check:
        if not path.exists() or path.read_text('utf-8') != text:
            bad.append(str(path.relative_to(ROOT)))
    else:
        path.write_text(text, 'utf-8')
    for dataset in DATASETS:
        text = dump(trend_file(dataset, rounds))
        path = LEDGER / f'{dataset}.json'
        if check:
            if not path.exists() or path.read_text('utf-8') != text:
                bad.append(str(path.relative_to(ROOT)))
        else:
            path.write_text(text, 'utf-8')
    return bad


def self_test():
    status = S({'operating'}, {'closed'}, {'construction'})
    prev = [('a', 'BKK', 'operating'), ('b', 'BKK', 'construction'), ('c', 'CMI', 'operating'), ('d', 'CMI', 'operating'), ('e', 'PKT', 'review')]
    cur = [('a', 'BKK', 'closed'), ('b', 'BKK', 'operating'), ('c', 'NBI', 'operating'), ('f', 'BKK', 'operating'), ('g', 'CMI', 'construction'), ('e', 'PKT', 'operating')]
    cov, ev = classify(prev, cur, status)
    expect_cov = {'added': {'TH': 2, 'BKK': 1, 'CMI': 1}, 'removed': {'TH': 1, 'CMI': 1}, 'moved': {'TH': 1, 'NBI': 1}}
    expect_ev = {'opened': {'TH': 1, 'BKK': 1}, 'closed': {'TH': 1, 'BKK': 1}}
    fails = []
    if cov != expect_cov:
        fails.append(f'coverage {cov} != {expect_cov}')
    if ev != expect_ev:
        fails.append(f'evidenced {ev} != {expect_ev}')
    # A new record that arrives already open is coverage, never an opening; review → open is not an opening either.
    if ev['opened']['TH'] != 1:
        fails.append('only construction → operating counts as opened')
    cov2, ev2 = classify(prev, cur, None)
    if ev2 is not None or cov2 != expect_cov:
        fails.append('without a status rule the evidenced kind is None and coverage is unchanged')
    print('\n'.join(fails) if fails else 'PASS ledger change rules: coverage (added · removed · moved) and evidenced (opened · closed) kept apart')
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--sources', help='directory with a clone of every demo repository')
    ap.add_argument('--round', help='round id yyyy-mm')
    ap.add_argument('--ref', default='origin/main', help='ref of each demo repository to read (default origin/main)')
    ap.add_argument('--at', help='time of the read, ISO with offset (default now, Asia/Bangkok)')
    ap.add_argument('--add', action='store_true', help='read only the datasets the round lacks; the rest of the round stays')
    ap.add_argument('--check', action='store_true', help='re-read every round at its commits and compare bytes')
    ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if not a.sources:
        ap.error('--sources is required')
    rounds = load_rounds()
    if a.check:
        bad = []
        for i, rnd in enumerate(rounds):
            prev = rounds[i - 1] if i else None
            again = rebuild_round(a.sources, rnd, prev)
            if dump_round(again) != dump_round(rnd):
                bad.append(f"rounds/{rnd['round']}.json")
        bad += write_trends(rounds, check=True)
        print('\n'.join(f'DIFFERS {b}' for b in bad) if bad else f'OK ledger: {len(rounds)} round(s) re-read at their commits, {len(DATASETS)} trend files identical')
        return 1 if bad else 0
    if not a.round or len(a.round) != 7 or a.round[4] != '-':
        ap.error('--round yyyy-mm is required')
    taken = a.at or dt.datetime.now(ICT).strftime('%Y-%m-%dT%H:%M+07:00')
    earlier = [r for r in rounds if r['round'] < a.round]
    same = next((r for r in rounds if r['round'] == a.round), None)
    if a.add and same is None:
        ap.error(f'--add needs the round {a.round} in the ledger')
    rnd = (add_to_round(a.sources, a.ref, same, taken, earlier[-1] if earlier else None) if a.add
           else take_round(a.sources, a.ref, a.round, taken, earlier[-1] if earlier else None))
    ROUNDS.mkdir(parents=True, exist_ok=True)
    (ROUNDS / f'{a.round}.json').write_text(dump_round(rnd), 'utf-8')
    rounds = load_rounds()
    write_trends(rounds)
    total = sum(e['total'] for e in rnd['datasets'])
    print(f"round {a.round}: {len(rnd['datasets'])} datasets · {total:,} records · {len(rounds)} round(s) in the ledger")
    return 0


def rebuild_round(sources, rnd, prev):
    """The same round again, each dataset read at the commit the round names, the area index at its own commit."""
    idx = rnd['areaIndex']
    idx_repo = Repo(sources, idx['repository'].split('/')[1], idx['commit'])
    A = Areas(idx_repo.json(AREA_INDEX[1]))
    datasets = []
    for e in rnd['datasets']:
        repo, result, meta = read_dataset(sources, e['commit'], e['id'], A)
        summary, rows = summarise(result)
        datasets.append({
            'id': e['id'], 'name': DATASETS[e['id']][1], 'definition': DEFINITION,
            'repository': f'{OWNER}/{repo.repo}', 'commit': repo.commit, 'version': version_of(repo, e['id']),
            'dataDates': data_dates(meta), 'reads': repo.reads, **summary,
            'statusRule': DATASETS[e['id']][5],
            'changes': changes_for(e['id'], prev, rows, sources, A),
            **({'takenAt': e['takenAt']} if 'takenAt' in e else {}),
        })
    return {**{k: rnd[k] for k in ('schema', 'round', 'takenAt', 'about')},
            'areaIndex': {'repository': idx['repository'], 'commit': idx_repo.commit, 'reads': idx_repo.reads},
            'datasets': datasets}


if __name__ == '__main__':
    sys.exit(main())
