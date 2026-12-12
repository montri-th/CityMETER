#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Production area ids → demo `at` addresses (plan.json task TS-04).

Production answers its /info endpoints keyed by area UUIDs; the demos address an area by the production path after
/v3/citymeter/, letter for letter (js/shell/area-path.js): BKK · BKK/D/1039 · BKK/S/103902 · CBI/M/03200701 ·
BKK/L/<uuid>. This script reads base/info/lv1 of each of the 77 provinces and writes one file per level (UUID → `at`) under
.cache/crosswalk/, outside the repository: the public copy of the plan leaves production's area ids out (OD-T21), so the
mapping is rebuilt wherever it is needed. The repository keeps docs/time-series/crosswalk-summary.json: the counts per
level and the bytes and SHA-256 of every raw response, without an id. It matches by code only, never by a name, and
reports any area it cannot place.

    python3 -I scripts/trend/build_area_crosswalk.py --fetch [--raw DIR]   # read the API (base from CITYMETER_API_BASE)
    python3 -I scripts/trend/build_area_crosswalk.py [--raw DIR]           # build from the raw responses
    python3 -I scripts/trend/build_area_crosswalk.py --check [--raw DIR]   # rebuild and compare byte for byte

The raw responses stay out of the repository too (.cache/base-lv1 by default). Province UUIDs for --fetch come from a
demo's data/area-index.json given with --provinces (Hotel's lists them), or from an earlier .cache/crosswalk/P.json.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '.cache/crosswalk'
SUMMARY = ROOT / 'docs/time-series/crosswalk-summary.json'
RAW = ROOT / '.cache/base-lv1'
ICT = dt.timezone(dt.timedelta(hours=7))
LEVELS = {  # key in the response, level letter, code pattern
    'districtInfos': ('D', re.compile(r'^\d{4}$')),
    'subdistrictInfos': ('S', re.compile(r'^\d{6}$')),
    'municipalityInfos': ('M', re.compile(r'^\d{5,10}$')),
    'localeInfos': ('L', None),
}
PROVINCE = re.compile(r'^[A-Z]{3}$')
UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I)
EXPECT = {'P': 77, 'D': 928}  # production base: 77 provinces, 928 districts (the demos' area index, P04)


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + '\n'


def build(raw_dir):
    files = sorted(Path(raw_dir).glob('*.json'))
    files = [f for f in files if not f.name.startswith('_')]
    reads = {}
    meta = Path(raw_dir) / '_reads.json'
    if meta.exists():
        reads = json.loads(meta.read_text('utf-8'))
    maps = {'P': {}, 'D': {}, 'S': {}, 'M': {}, 'L': {}}
    receipts, problems = [], []
    for f in files:
        raw = f.read_bytes()
        value = json.loads(raw.decode('utf-8'))['value']
        info = value['provinceInfo']
        prov, pcode, puuid = info.get('abbrEn'), info.get('code'), info.get('id')
        if not (prov and PROVINCE.match(prov) and UUID.match(puuid or '')):
            problems.append(f'{f.name}: province without a 3-letter code or a UUID')
            continue
        maps['P'][puuid] = prov
        districts = set()
        for key, (level, pattern) in LEVELS.items():
            for item in value.get(key) or []:
                uid, code = item.get('id'), item.get('code')
                if not UUID.match(uid or ''):
                    problems.append(f'{prov} {level}: an item without a UUID')
                    continue
                if level == 'L':
                    maps['L'][uid] = f'{prov}/L/{uid}'
                    continue
                if not pattern.match(code or ''):
                    problems.append(f'{prov} {level} {uid}: code {code!r} is not a {level} code')
                    continue
                if level in ('D', 'S') and not code.startswith(pcode):
                    problems.append(f'{prov} {level} {code}: not inside province code {pcode}')
                    continue
                if level == 'S' and code[:4] not in districts:
                    problems.append(f'{prov} S {code}: its district {code[:4]} is not in the province')
                    continue
                if level == 'D':
                    districts.add(code)
                maps[level][uid] = f'{prov}/{level}/{code}'
        receipts.append({'province': prov, 'route': 'base/info/lv1/{province id}', 'bytes': len(raw),
                         'sha256': hashlib.sha256(raw).hexdigest(),
                         'retrievedAt': reads.get(f.name) or dt.datetime.fromtimestamp(f.stat().st_mtime, ICT).isoformat(timespec='minutes')})
    for level, n in EXPECT.items():
        if len(maps[level]) != n:
            problems.append(f'{level}: {len(maps[level])} placed, expected {n}')
    for level, m in maps.items():
        if len(set(m.values())) != len(m):
            problems.append(f'{level}: two UUIDs share one address')
    outputs = {f'{level}.json': dump({'level': level, 'count': len(m), 'map': m}) for level, m in maps.items()}
    summary = dump({'about': 'Production area ids → demo addresses (time-series plan TS-04), built by '
                             'scripts/trend/build_area_crosswalk.py from base/info/lv1 of every province. The mapping and the raw '
                             'responses stay out of the repository (production ids are left out of the public copy, OD-T21); '
                             'this file keeps what proves a rebuild: the counts and the bytes and SHA-256 of each response. '
                             'Addresses follow js/shell/area-path.js (the production path, letter for letter), matched by code only.',
                    'counts': {level: len(m) for level, m in maps.items()}, 'problems': problems, 'reads': receipts})
    return outputs, summary, problems


def fetch(raw_dir, provinces_file):
    base = os.environ.get('CITYMETER_API_BASE', '').rstrip('/')
    if not base:
        sys.exit('set CITYMETER_API_BASE to the production API base (…/api/v2/citymeter-v3)')
    if provinces_file:
        idx = json.loads(Path(provinces_file).read_text('utf-8'))
        uuids = {p['id']: p['uuid'] for p in idx['provinces']}
    else:
        p = json.loads((OUT / 'P.json').read_text('utf-8'))['map']  # an earlier local build
        uuids = {prov: uid for uid, prov in p.items()}
    Path(raw_dir).mkdir(parents=True, exist_ok=True)
    reads = {}
    for prov, uid in sorted(uuids.items()):
        with urllib.request.urlopen(f'{base}/base/info/lv1/{uid}', timeout=60) as r:
            body = r.read()
        (Path(raw_dir) / f'{prov}.json').write_bytes(body)
        reads[f'{prov}.json'] = dt.datetime.now(ICT).isoformat(timespec='minutes')
    (Path(raw_dir) / '_reads.json').write_text(dump(reads), 'utf-8')
    print(f'fetched {len(uuids)} provinces into {raw_dir}')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--raw', default=str(RAW))
    ap.add_argument('--fetch', action='store_true')
    ap.add_argument('--provinces')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.fetch:
        fetch(a.raw, a.provinces)
    outputs, summary, problems = build(a.raw)
    if a.check:
        diff = [name for name, text in outputs.items() if (OUT / name).exists() and (OUT / name).read_text('utf-8') != text]
        if not SUMMARY.exists() or SUMMARY.read_text('utf-8') != summary:
            diff.append(SUMMARY.name)
        print('crosswalk is up to date' if not diff else f'differs from the raw responses: {", ".join(diff)}')
        if problems:
            print('\n'.join(problems))
        sys.exit(1 if diff or problems else 0)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in outputs.items():
        (OUT / name).write_text(text, 'utf-8')
    SUMMARY.write_text(summary, 'utf-8')
    counts = json.loads(summary)['counts']
    print(f'crosswalk written: {counts} · problems: {len(problems)}')
    for p in problems:
        print(' ', p)
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
