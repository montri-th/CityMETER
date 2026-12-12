#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make the public copy of the CityMETER time-series plan (owner decisions OD-T19, OD-T20 and OD-T21).

    python3 make_public_plan.py <internal-plan.json> <output plan.json>

The internal plan keeps material that does not belong in a public repo. This copy replaces it with markers:
the owner's words and quotations of them, chat links, Google Drive file IDs, and everything named in the internal
plan's `publicCopyRules`: private repositories with their paths, file names and commits, the team forum, the owner's
name, the production API address, an internal system (its section, phase, tasks, surface, decisions and every
mention), the new-demo roadmap (its entries, per-demo tasks, names and dates), and the names of services that are
not public (`privateTerms`, OD-T25). `publicCopyRules` itself is
dropped, so neither this script nor its output contains those names. A `publicCopy` block names the source file, its
revision and SHA-256. Every other field is copied unchanged. The script stops if anything it should remove is still
in the output, so a passing run is the check.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

MARK_WORDS = '[ตัดออกในฉบับสาธารณะ: คำพูดของเจ้าของ]'
MARK_CHAT = '[ตัดออกในฉบับสาธารณะ: ลิงก์แชต]'
MARK_DRIVE = '[ตัดออกในฉบับสาธารณะ: รหัสไฟล์ Drive]'
MARK_QUOTE = '[ตัดออก]'
MARK_REPO = '[ตัดออกในฉบับสาธารณะ: ชื่อ repo ภายใน]'
MARK_PATH = '[ตัดออกในฉบับสาธารณะ: path ใน repo ภายใน]'
MARK_FILE = '[ตัดออกในฉบับสาธารณะ: ชื่อไฟล์ใน repo ภายใน]'
MARK_COMMIT = '[ตัดออกในฉบับสาธารณะ: commit ของ repo ภายใน]'
MARK_FORUM = '[ตัดออกในฉบับสาธารณะ: ชื่อฟอรัมของทีม]'
MARK_API = '[ตัดออกในฉบับสาธารณะ: ที่อยู่ API ของ production]'
MARK_SYSTEM = '[ตัดออกในฉบับสาธารณะ: ระบบภายใน]'
MARK_DEMO = '[ตัดออกในฉบับสาธารณะ: เดโมใหม่]'
MARK_DATE = '[ตัดออกในฉบับสาธารณะ: วันที่ของเดโมใหม่]'
MARK_PRIVATE = '[ตัดออกในฉบับสาธารณะ: ชื่อบริการที่ไม่เปิดสาธารณะ]'
REMOVED_LABEL = 'REMOVED_IN_PUBLIC_COPY'
MARKS = {MARK_WORDS, MARK_CHAT, MARK_DRIVE, MARK_REPO, MARK_PATH, MARK_FILE, MARK_COMMIT, MARK_FORUM, MARK_API,
         MARK_SYSTEM, MARK_DEMO, MARK_DATE, MARK_PRIVATE, REMOVED_LABEL}

CHAT_RE = re.compile(r'https?://(?:www\.)?chat(?:gpt)?\.(?:com|openai\.com)/[^\s"“”\'<>)\]]+')
# A Drive or Sheets file ID: 26-44 URL-safe characters starting with 1. Commit hashes and UUIDs
# (lower-case hex and dashes only) are not file IDs.
DRIVE_RE = re.compile(r'(?<![A-Za-z0-9_-])1[A-Za-z0-9_-]{25,43}(?![A-Za-z0-9_-])')
QUOTE_RES = (re.compile(r'“([^”]{2,300})”'), re.compile(r'"([^"]{2,300})"'))
TH_DATE_RE = re.compile(r'\d{1,2} (?:ม\.ค\.|ก\.พ\.|มี\.ค\.|เม\.ย\.|พ\.ค\.|มิ\.ย\.|ก\.ค\.|ส\.ค\.|ก\.ย\.|ต\.ค\.|พ\.ย\.|ธ\.ค\.) \d{4}')
ISO_DATE_RE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')
STOP = r'[^\s"\'`)\]·,]'      # characters that may continue a path
KEEP_QUOTED = {'เลิก', 'ขั้น A'}  # a data label and a step name that also occur in the owner's words
TASK_KEEP = {'id', 'phase', 'priority', 'estimateDays', 'estimateLabel', 'ownerDecision', 'dependsOn', 'template',
             'surfaces', 'problemRefs', 'status'}
DECISION_TEXT = ('question', 'options', 'recommendation', 'decision', 'meaning', 'openRisk', 'rejectedAlternatives',
                 'scopeBasis', 'authorChoice')
MIN_QUOTE = 5      # shorter quoted fragments are common words, not quotations
MIN_LINE = 12      # final check: no line of the owner's words this long may remain
MIN_STEM = 8       # file names taken from removed paths: only distinctive ones are searched for elsewhere


def is_drive_id(token):
    return not re.fullmatch(r'[0-9a-f-]+', token)


def norm(s):
    return re.sub(r'\s+', ' ', s).strip()


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def owner_words(plan):
    dec = plan['decision']
    words = []
    for entry in dec.get('ownerLog', []):
        words += as_list(entry.get('words'))
    for entry in dec.get('ownerDecisions', []):
        words += as_list(entry.get('ownerWords'))
    words += as_list(dec.get('ownerQuotedCautions', {}).get('words'))
    words += as_list(plan['document'].get('request', {}).get('words'))
    return [norm(w) for w in words if isinstance(w, str) and w.strip()]


def texts(node):
    """Every string in the tree, keys included."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from texts(v)
    elif isinstance(node, list):
        for v in node:
            yield from texts(v)
    elif isinstance(node, str):
        yield node


def alternation(items):
    return '|'.join(re.escape(i) for i in sorted(items, key=len, reverse=True))


def get_path(plan, dotted):
    node = plan
    for part in dotted.split('.'):
        node = node.get(part, {}) if isinstance(node, dict) else {}
    return node


def stub(obj, mark, date_mark, keep):
    out = {}
    for k, v in obj.items():
        if k in keep:
            out[k] = v
        elif k in ('earliestStart', 'earliestFinish', 'start'):
            out[k] = date_mark
        elif isinstance(v, dict):
            out[k] = {kk: mark for kk in v}
        elif isinstance(v, list):
            out[k] = [mark] if v else []
        elif isinstance(v, str):
            out[k] = mark
        else:
            out[k] = v
    return out


def main(src_path, out_path):
    raw = Path(src_path).read_bytes()
    plan = json.loads(raw.decode('utf-8'))
    rules = plan.pop('publicCopyRules', None)
    assert rules, 'the internal plan has no publicCopyRules'
    repos = [r for r in rules.get('privateRepos', []) if r]
    roots = [r for r in rules.get('privatePathRoots', []) if r]
    forums = [f for f in rules.get('forumNames', []) if f]
    names = [n for n in rules.get('ownerNames', []) if n]
    role = rules.get('ownerRole', 'owner')
    apis = [re.sub(r'^https?://', '', a).rstrip('/') for a in rules.get('apiBases', []) if a]
    privates = [t for t in rules.get('privateTerms', []) if t]
    system = rules.get('internalSystem', {})
    roadmap = rules.get('roadmap', {})
    words = owner_words(plan)
    counts = dict.fromkeys(['ownerWords', 'quotedFragments', 'chatLinks', 'driveIds', 'repoNames', 'repoPaths',
                            'repoFileNames', 'repoCommits', 'forumNames', 'ownerName', 'apiAddress', 'systemStubs',
                            'systemMentions', 'demoStubs', 'demoNames', 'demoDates', 'privateTerms'], 0)

    # names that follow from the rules: commits pinned for the private repos, file names in their paths,
    # and the names of the new demos in the roadmap section
    commits = {s['commit'] for s in plan['document'].get('sources', []) if s.get('ref') in repos and s.get('commit')}
    commits |= {pin['commit'] for name, pin in plan.get('repo', {}).get('pins', {}).items()
                if name in repos and isinstance(pin, dict) and pin.get('commit')}
    repo_path_re = re.compile(rf'(?:{alternation(repos)}):{STOP}+') if repos else None
    root_path_re = re.compile(rf'(?<![\w/.-])(?:{alternation(roots)}){STOP}*') if roots else None
    repo_re = re.compile(alternation(repos)) if repos else None
    forum_re = re.compile(rf'(?<![A-Za-z0-9-])#?(?:{alternation(forums)})(?![A-Za-z0-9])') if forums else None
    name_re = re.compile(rf'(?<![A-Za-z])(?:{alternation(names)})(?![A-Za-z-])') if names else None
    api_re = re.compile(rf'(?:https?://)?(?:{alternation(apis)})') if apis else None
    private_re = re.compile(alternation(privates), re.I) if privates else None
    terms = system.get('terms', [])
    system_re = re.compile(rf'(?<![A-Za-z])(?:{alternation(terms)})(?![A-Za-z])', re.I) if terms else None
    stems = set()
    for s in texts(plan):
        for rx in (repo_path_re, root_path_re):
            for m in (rx.finditer(s) if rx else ()):
                stem = os.path.splitext(m.group(0).rstrip('/').rsplit('/', 1)[-1])[0]
                if len(stem) >= MIN_STEM and (stem.lower() != stem or '-' in stem):
                    stems.add(stem)
    stem_re = re.compile(rf'(?<![\w/.-])(?:{alternation(stems)})(?:\.[A-Za-z]{{1,4}})?(?![\w-])') if stems else None
    planned = get_path(plan, roadmap['section']) if roadmap.get('section') else []
    demo_en = sorted({e['en'] for e in planned if e.get('en')})
    demo_th = sorted({e['th'] for e in planned if e.get('th')})
    demo_repos = sorted({e['repo'] for e in planned if e.get('repo')})
    demo_tasks = {e['task'] for e in planned if e.get('task')}
    demo_en_re = re.compile(rf'(?<![A-Za-z])(?:{alternation(demo_en)})(?![A-Za-z])') if demo_en else None
    demo_repo_re = re.compile(alternation(demo_repos)) if demo_repos else None

    # 1. the owner's words in their own fields
    dec = plan['decision']
    for entry in dec.get('ownerLog', []):
        if entry.get('words'):
            entry['words'] = MARK_WORDS
            entry['label'] = REMOVED_LABEL
            counts['ownerWords'] += 1
    for entry in dec.get('ownerDecisions', []):
        if entry.get('ownerWords'):
            entry['ownerWords'] = MARK_WORDS
            counts['ownerWords'] += 1
    cautions = dec.get('ownerQuotedCautions')
    if cautions and cautions.get('words'):
        counts['ownerWords'] += len(as_list(cautions['words']))
        cautions['words'] = [MARK_WORDS]
        cautions['label'] = REMOVED_LABEL
    request = plan['document'].get('request')
    if request and request.get('words'):
        request['words'] = MARK_WORDS
        request['label'] = REMOVED_LABEL
        counts['ownerWords'] += 1

    # 2. the internal system: its section, phase, tasks, gate, surface and the decisions that only block those tasks
    for key in system.get('sections', []):
        if key in plan:
            plan[key] = MARK_SYSTEM
            counts['systemStubs'] += 1
    sys_phases = set(system.get('phases', []))
    plan['phases'] = [stub(p, MARK_SYSTEM, MARK_SYSTEM, {'id', 'days', 'taskDays'}) if p['id'] in sys_phases else p
                      for p in plan.get('phases', [])]
    sys_tasks = {t['id'] for t in plan.get('tasks', []) if t.get('phase') in sys_phases}
    counts['systemStubs'] += len(sys_phases & {p['id'] for p in plan.get('phases', [])}) + len(sys_tasks)
    plan['tasks'] = [stub(t, MARK_SYSTEM, MARK_SYSTEM, TASK_KEEP) if t['id'] in sys_tasks else t
                     for t in plan.get('tasks', [])]
    for g in plan.get('gates', []):
        if g.get('phase') in sys_phases:
            g['criteria'] = [MARK_SYSTEM]
            counts['systemStubs'] += 1
    for sfc in plan.get('surfaces', []):
        if sfc.get('id') in system.get('surfaces', []):
            sfc.update(stub(sfc, MARK_SYSTEM, MARK_SYSTEM, {'id'}))
            counts['systemStubs'] += 1
    for od in dec.get('ownerDecisions', []):
        if od.get('blocks') and set(od['blocks']) <= sys_tasks:
            for k in DECISION_TEXT:
                if isinstance(od.get(k), str):
                    od[k] = MARK_SYSTEM
                elif isinstance(od.get(k), list):
                    od[k] = [MARK_SYSTEM] if od[k] else []
            counts['systemStubs'] += 1

    # 3. the new-demo roadmap: entries, per-demo tasks, dates of its phases, names and dates in its decisions
    if planned:
        keep = set(roadmap.get('keep', []))
        stubbed = []
        for e in planned:
            stubbed.append(dict({k: v for k, v in e.items() if k in keep}, removed=MARK_DEMO))
            counts['demoStubs'] += 1
        section = roadmap['section'].split('.')
        parent = get_path(plan, '.'.join(section[:-1])) if len(section) > 1 else plan
        parent[section[-1]] = stubbed
    road_phases = set(roadmap.get('phases', []))
    new_tasks = []
    for t in plan.get('tasks', []):
        if t['id'] in demo_tasks:
            t = stub(t, MARK_DEMO, MARK_DATE, TASK_KEEP)
            counts['demoStubs'] += 1
            counts['demoDates'] += sum(1 for k in ('earliestStart', 'earliestFinish') if k in t)
        elif t.get('phase') in road_phases:
            for k in ('earliestStart', 'earliestFinish'):
                if k in t:
                    t[k] = MARK_DATE
                    counts['demoDates'] += 1
        new_tasks.append(t)
    plan['tasks'] = new_tasks
    for p in plan.get('phases', []):
        if p['id'] in road_phases and 'start' in p:
            p['start'] = MARK_DATE
            counts['demoDates'] += 1
    demo_th_re = re.compile(alternation(demo_th)) if demo_th else None
    for od in dec.get('ownerDecisions', []):
        if od.get('id') in roadmap.get('decisions', []):
            for k in DECISION_TEXT:
                vals = od.get(k)
                if not isinstance(vals, (str, list)):
                    continue
                out = []
                for v in as_list(vals):
                    for rx in (demo_en_re, demo_th_re, demo_repo_re):
                        if rx and isinstance(v, str):
                            v, n = rx.subn(MARK_DEMO, v)
                            counts['demoNames'] += n
                    for rx in (TH_DATE_RE, ISO_DATE_RE):
                        if isinstance(v, str):
                            v, n = rx.subn(MARK_DATE, v)
                            counts['demoDates'] += n
                    out.append(v)
                od[k] = out if isinstance(vals, list) else out[0]

    # 4. everything else, in every string and key
    def sub(rx, mark, key, s):
        if rx is None:
            return s
        s2, n = rx.subn(mark, s)
        counts[key] += n
        return s2

    def quoted(match):
        q = norm(match.group(1))
        if len(q) >= MIN_QUOTE and q not in KEEP_QUOTED and any(q in w for w in words):
            counts['quotedFragments'] += 1
            return match.group(0)[0] + MARK_QUOTE + match.group(0)[-1]
        return match.group(0)

    def drive(match):
        if not is_drive_id(match.group(0)):
            return match.group(0)
        counts['driveIds'] += 1
        return MARK_DRIVE

    def clean_str(s, quotes=True):
        if s in MARKS:
            return s
        if quotes:
            for rx in QUOTE_RES:
                s = rx.sub(quoted, s)
        s = sub(CHAT_RE, MARK_CHAT, 'chatLinks', s)
        s = DRIVE_RE.sub(drive, s)
        for c in commits:
            counts['repoCommits'] += s.count(c)
            s = s.replace(c, MARK_COMMIT)
        s = sub(repo_path_re, MARK_PATH, 'repoPaths', s)
        s = sub(root_path_re, MARK_PATH, 'repoPaths', s)
        s = sub(repo_re, MARK_REPO, 'repoNames', s)
        s = sub(stem_re, MARK_FILE, 'repoFileNames', s)
        s = sub(forum_re, MARK_FORUM, 'forumNames', s)
        s = sub(api_re, MARK_API, 'apiAddress', s)
        s = sub(private_re, MARK_PRIVATE, 'privateTerms', s)
        s = sub(system_re, MARK_SYSTEM, 'systemMentions', s)
        s = sub(name_re, role, 'ownerName', s)
        s = sub(demo_repo_re, MARK_DEMO, 'demoNames', s)
        s = sub(demo_en_re, MARK_DEMO, 'demoNames', s)
        return s

    def clean(node):
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                k2 = clean_str(k, quotes=False)
                if any(t.lower() in k.lower() for t in terms):
                    if k2 == k:
                        k2 = MARK_SYSTEM
                    out_v = MARK_SYSTEM
                    counts['systemStubs'] += 1
                else:
                    out_v = clean(v)
                while k2 in out:
                    k2 += ' ·'
                out[k2] = out_v
            return out
        if isinstance(node, list):
            return [clean(v) for v in node]
        if isinstance(node, str):
            return clean_str(node)
        return node

    plan = clean(plan)

    # 5. checks: nothing removed may remain
    found = [norm(s) for s in texts(plan)]
    banned = repos + roots + forums + apis + sorted(commits) + sorted(stems) + demo_repos + list(terms) + privates
    for s in found:
        assert not CHAT_RE.search(s) and 'chatgpt.com' not in s, s[:80]
        assert not any(is_drive_id(m.group(0)) for m in DRIVE_RE.finditer(s)), s[:80]
        low = s.lower()
        assert not any(b.lower() in low for b in banned), s[:80]
        assert not (name_re and name_re.search(s)), s[:80]
        assert not (demo_en_re and demo_en_re.search(s)), s[:80]
        for rx in QUOTE_RES:
            for m in rx.finditer(s):
                q = norm(m.group(1))
                assert not (len(q) >= MIN_QUOTE and q not in KEEP_QUOTED and any(q in w for w in words)), q
    for w in words:
        for line in re.split(r'\s*\n\s*|(?<=[.!?])\s+', w):
            line = norm(line)
            if len(line) >= MIN_LINE:
                assert not any(line in s for s in found), line[:60]
    for p in plan.get('phases', []):
        if p['id'] in road_phases:
            assert p.get('start') in (MARK_DATE, None), p['id']
    for t in plan.get('tasks', []):
        if t.get('phase') in road_phases:
            assert all(t.get(k) in (MARK_DATE, None) for k in ('earliestStart', 'earliestFinish')), t['id']
    for od in plan['decision'].get('ownerDecisions', []):
        if od.get('id') in roadmap.get('decisions', []):
            blob = json.dumps({k: od.get(k) for k in DECISION_TEXT}, ensure_ascii=False)
            assert not TH_DATE_RE.search(blob) and not ISO_DATE_RE.search(blob), od['id']
            assert not any(n in blob for n in demo_th), od['id']

    doc = plan['document']
    removed = [
        ('คำพูดของเจ้าของ', 'ownerWords', MARK_WORDS),
        ('ข้อความในเครื่องหมายคำพูดที่ยกจากคำพูดของเจ้าของ', 'quotedFragments', '“' + MARK_QUOTE + '”'),
        ('ลิงก์แชต ChatGPT', 'chatLinks', MARK_CHAT),
        ('รหัสไฟล์ Google Drive และ Google Sheets', 'driveIds', MARK_DRIVE),
        ('ชื่อ repo ภายในของ production', 'repoNames', MARK_REPO),
        ('path ใน repo ภายในของ production', 'repoPaths', MARK_PATH),
        ('ชื่อไฟล์ใน repo ภายในของ production ที่พบนอก path', 'repoFileNames', MARK_FILE),
        ('commit ของ repo ภายในของ production', 'repoCommits', MARK_COMMIT),
        ('ชื่อฟอรัมของทีม', 'forumNames', MARK_FORUM),
        ('ที่อยู่ API ของ production', 'apiAddress', MARK_API),
        ('แผนของระบบภายใน: ช่อง ระยะ งาน ด่าน ผิว และคำตัดสินที่ขวางเฉพาะงานเหล่านั้น', 'systemStubs', MARK_SYSTEM),
        ('ชื่อระบบภายในในข้อความ', 'systemMentions', MARK_SYSTEM),
        ('รายการและงานรายเดโมของเดโมใหม่', 'demoStubs', MARK_DEMO),
        ('ชื่อเดโมใหม่ในข้อความ', 'demoNames', MARK_DEMO),
        ('วันที่ของเดโมใหม่', 'demoDates', MARK_DATE),
        ('ชื่อบริการที่ไม่เปิดสาธารณะ', 'privateTerms', MARK_PRIVATE),
        ('ชื่อเจ้าของ', 'ownerName', role),
    ]
    public = {
        'publicCopy': {
            'of': doc.get('file', '') + '.json',
            'documentId': doc.get('id'),
            'version': doc.get('version'),
            'revision': doc.get('revision'),
            'sourceBytes': len(raw),
            'sourceSha256': hashlib.sha256(raw).hexdigest(),
            'decisions': rules.get('decisions', []),
            'generatedBy': 'docs/time-series/make_public_plan.py',
            'removed': [{'what': what, 'count': counts[key], 'marker': mark} for what, key, mark in removed] + [
                {'what': 'กติกาการตัดของแผนฉบับภายใน (มีชื่อที่ตัด)', 'count': 1, 'marker': 'ตัดช่อง publicCopyRules ทั้งช่อง'}],
            'ownerWordFields': ['decision.ownerLog[].words', 'decision.ownerDecisions[].ownerWords',
                                'decision.ownerQuotedCautions.words', 'document.request.words'],
            'note': ('ฉบับนี้ไม่เท่ากับ JSON ของแผนฉบับภายในทุกไบต์ · นอกจากรายการใน removed ทุกช่องเหมือนต้นฉบับ · '
                     'ป้าย VERBATIM หรือ PARTIAL ของช่องที่ตัดเปลี่ยนเป็น ' + REMOVED_LABEL + ' · ชื่อเจ้าของแทนด้วยคำว่า ' + role + ' · '
                     'ตรวจกับต้นฉบับด้วย sourceSha256 แล้วรันสคริปต์นี้ซ้ำ ผลต้องเท่าไฟล์นี้ทุกไบต์'),
        }
    }
    public.update(plan)
    text = json.dumps(public, ensure_ascii=False, indent=1) + '\n'
    low = text.lower()
    assert not any(b.lower() in low for b in banned), 'banned name in output'
    Path(out_path).write_text(text, encoding='utf-8')
    print(json.dumps({'out': out_path, 'bytes': len(text.encode('utf-8')), **counts}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
