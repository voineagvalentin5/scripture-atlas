"""Scripture Atlas biblical intelligence engine — data build (v0.4).
Writes data/engine/engine.json (entities + relations), data/engine/original/<book>.json (Hebrew/Greek words for
key verses), data/engine/kjv/<book>.json (KJV text) and prints a verification report. Deterministic: no network
needed when the source caches exist, no language model anywhere. Exit code 1 if any curated item fails a check.
Run after build_data.py, build_v3.py, build_geo.py and build_extras.py.

Sources (see docs/DATA_PROVENANCE.md):
  KJV text (public domain) .............................. /workspace/fullbible/raw/kjv/kjv/eng-kjv_vpl.txt
  OpenBible.info Bible Geocoding Data (CC BY 4.0) ........ tools/sources/obgeo/data/{ancient,modern,source}.jsonl
  STEPBible TIPNR, TAHOT, TAGNT (CC BY 4.0) .............. tools/sources/stepbible/TIPNR.txt, /workspace/fullbible/raw/TA*.txt
  Wikidata (CC0) ......................................... tools/sources/wikidata/<QID>.json (fetched once, cached)
  historical-basemaps (GPL-3.0) + own approximations ..... data/geo.json"""
import json, re, sys, pathlib, collections, urllib.request, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent / 'engine'))
import tipnr, curated
from shapely.geometry import Polygon, Point
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'data/engine'; OUT.mkdir(parents=True, exist_ok=True)
SRC = ROOT / 'tools/sources'
KJV_PATH = '/workspace/fullbible/raw/kjv/kjv/eng-kjv_vpl.txt'
STEP_RAW = pathlib.Path('/workspace/fullbible/raw')
VERSION = '1.0.0'
problems = []
def fail(*a): problems.append(' '.join(map(str, a))); print('PROBLEM', *a)

# ---------------- books & references ----------------
loc = json.loads((ROOT / 'data/locations.json').read_text())
NAMES = loc['books']; SCRIBE = [loc['scribe'][n] for n in NAMES]
VPL = ['GEN','EXO','LEV','NUM','DEU','JOS','JDG','RUT','1SA','2SA','1KI','2KI','1CH','2CH','EZR','NEH','EST','JOB','PSA','PRO','ECC','SOL','ISA','JER','LAM',
       'EZE','DAN','HOS','JOE','AMO','OBA','JON','MIC','NAH','HAB','ZEP','HAG','ZEC','MAL','MAT','MAR','LUK','JOH','ACT','ROM','1CO','2CO','GAL','EPH','PHI',
       'COL','1TH','2TH','1TI','2TI','TIT','PHM','HEB','JAM','1PE','2PE','1JO','2JO','3JO','JUD','REV']
N2I = {n: i for i, n in enumerate(NAMES)}; N2I['Psalm'] = N2I['Psalms']; S2I = {s: i for i, s in enumerate(SCRIBE)}; V2I = {v: i for i, v in enumerate(VPL)}
def clean(t): return re.sub(r'\s+', ' ', t.replace('¶', '').replace('[', '').replace(']', '')).strip()
KJV = {}   # (bi, c, v) -> text
for l in open(KJV_PATH, encoding='utf-8-sig'):
    if l.strip():
        b, cv, t = l.rstrip('\n').split(' ', 2)
        if b in V2I:
            c, v = cv.split(':'); KJV[(V2I[b], int(c), int(v))] = clean(t)
def vid(k): return f'{SCRIBE[k[0]]}.{k[1]}.{k[2]}'
def vkey_id(s):
    b, c, v = s.split('.'); return (S2I[b], int(c), int(v))
def ref_label(k): return f'{NAMES[k[0]]} {k[1]}:{k[2]}'
def parse_refs(r):
    """'Genesis 12:1-5' / 'Genesis 12:1' -> list of keys (must exist in KJV)"""
    m = re.match(r'^(.+?) (\d+):(\d+)(?:-(\d+))?$', r.strip())
    if not m or m.group(1) not in N2I: fail('bad ref', r); return []
    b, c, v1 = N2I[m.group(1)], int(m.group(2)), int(m.group(3)); v2 = int(m.group(4) or v1)
    ks = [(b, c, v) for v in range(v1, v2 + 1)]
    for k in ks:
        if k not in KJV: fail('ref not in KJV', r, k)
    return [k for k in ks if k in KJV]
def label_to_key(r):
    m = re.match(r'^(.+) (\d+):(\d+)$', r); return (N2I[m.group(1)], int(m.group(2)), int(m.group(3)))
def slug(s): return re.sub(r'[^a-z0-9]+', '-', s.lower().replace('’', '').replace("'", '')).strip('-')

# ---------------- sources ----------------
SOURCES = {
 'kjv': {'name': 'King James Version (1769)', 'license': 'Public domain', 'url': 'https://ebible.org/find/details.php?id=eng-kjv'},
 'openbible': {'name': 'OpenBible.info Bible Geocoding Data', 'license': 'CC BY 4.0', 'url': 'https://github.com/openbibleinfo/Bible-Geocoding-Data'},
 'tipnr': {'name': 'STEPBible TIPNR (Translators Individualised Proper Names with all References), Tyndale House Cambridge', 'license': 'CC BY 4.0', 'url': 'https://github.com/STEPBible/STEPBible-Data',
           'changes': 'Reformatted; only structured columns used (names, Strong’s numbers, Hebrew/Greek forms, references, family links, description category, gender).'},
 'tahot': {'name': 'STEPBible TAHOT (Translators Amalgamated Hebrew OT)', 'license': 'CC BY 4.0', 'url': 'https://github.com/STEPBible/STEPBible-Data'},
 'tagnt': {'name': 'STEPBible TAGNT (Translators Amalgamated Greek NT)', 'license': 'CC BY 4.0', 'url': 'https://github.com/STEPBible/STEPBible-Data'},
 'wikidata': {'name': 'Wikidata', 'license': 'CC0 1.0', 'url': 'https://www.wikidata.org/'},
 'hb': {'name': 'historical-basemaps (A. Ourednik)', 'license': 'GPL-3.0', 'url': 'https://github.com/aourednik/historical-basemaps'},
 'approx': {'name': 'Scripture Atlas hand-drawn approximations', 'license': 'Own work, Codex Hive Labs (outlines live in data/geo.json, GPL-3.0)', 'url': ''},
 'curated': {'name': 'Scripture Atlas curated list, checked against KJV/TIPNR at build time', 'license': 'Own work', 'url': ''},
 'conventional': {'name': 'Conventional historical chronology (dates labelled with their basis)', 'license': '-', 'url': ''},
}

# ---------------- OpenBible ----------------
OBA = {}; OBM = {}; OBS = {}
for l in open(SRC / 'obgeo/data/ancient.jsonl'): a = json.loads(l); OBA[a['id']] = a
for l in open(SRC / 'obgeo/data/modern.jsonl'): m = json.loads(l); OBM[m['id']] = m
for l in open(SRC / 'obgeo/data/source.jsonl'): s = json.loads(l); OBS[s['id']] = s
LD = {'s3b25cf': 'tipnr', 's7cc8b2': 'wikidata', 's454643': 'dare', 'sb3fe88': 'odb'}
PLEIADES = next((k for k, s in OBS.items() if s.get('display_name', '').startswith('Pleiades')), None)
if PLEIADES: LD[PLEIADES] = 'pleiades'

# ---------------- TIPNR ----------------
TIP = tipnr.parse(tipnr.load(SRC / 'stepbible/TIPNR.txt')); TIDX = tipnr.by_name(TIP); TBYU = {r['uname']: r for r in TIP}
def tk(k): return k   # TIPNR keys use the same canonical book order as NAMES (checked below)
assert len(tipnr.BOOKS) == len(NAMES) == 66

# transliteration for Strong's numbers, from TAHOT / TAGNT (first occurrence)
TR = {}
def tah():
    for f in ['TAHOT_Gen-Deu.txt', 'TAHOT_Jos-Est.txt', 'TAHOT_Job-Sng.txt', 'TAHOT_Isa-Mal.txt']:
        for line in open(STEP_RAW / f, encoding='utf-8'):
            if '#' not in line[:25] or line.startswith('#'): continue
            c = line.rstrip('\n').split('\t')
            m = re.match(r'^([1-3]?[A-Z][a-z]+)\.(\d+)\.(\d+)(?:\([\d.]+\))?#(\d+)=', c[0])
            if not m or len(c) < 5: continue
            yield ('H', m, c)
def tag():
    for f in ['TAGNT_Mat-Jhn.txt', 'TAGNT_Act-Rev.txt']:
        for line in open(STEP_RAW / f, encoding='utf-8'):
            if '#' not in line[:25] or line.startswith('#'): continue
            c = line.rstrip('\n').split('\t')
            m = re.match(r'^([1-3]?[A-Z][a-z]+)\.(\d+)\.(\d+)#(\d+)=', c[0])
            if not m or len(c) < 4: continue
            yield ('G', m, c)
WORDS = collections.defaultdict(list)   # key -> [[orig, translit, gloss, strong]]
for lang, m, c in tah():
    b = tipnr.BIDX.get(m.group(1));
    if b is None: continue
    k = (b, int(m.group(2)), int(m.group(3)))
    segs, trs, sts = c[1].split('/'), c[2].split('/'), c[4].split('/')
    main = next((i for i, s in enumerate(sts) if s.startswith('{')), len(sts) - 1)
    strong = re.sub(r'[{}]', '', sts[main]).split('\\')[0]
    if strong and strong not in TR and main < len(trs): TR[strong] = re.sub(r'[\\-]+$', '', trs[main])
    WORDS[k].append([c[1].replace('/', '').replace('\\', ''), c[2].replace('/', '').replace('\\', ''), c[3].replace('/ ', ' ').replace('/', ' '), strong])
for lang, m, c in tag():
    b = tipnr.BIDX.get(m.group(1));
    if b is None: continue
    k = (b, int(m.group(2)), int(m.group(3)))
    mm = re.match(r'^(.*?)\s*\((.*?)\)', c[1]); strong = c[3].split('=')[0]
    if not mm: continue
    if strong and strong not in TR: TR[strong] = mm.group(2)
    WORDS[k].append([mm.group(1), mm.group(2), c[2], strong])
def translit(strong):
    return TR.get(strong) or TR.get(strong[:5]) or next((v for s, v in TR.items() if s[:5] == strong[:5]), None)
def lang_of(form):
    if form['strong'].startswith('G'): return 'grc'
    return 'arc' if form['sig'].startswith('Aramaic') else 'heb'
def orig_names(rec, forms=None):
    out, seen = [], set()
    for f in rec['forms']:
        if forms and f['strong'] not in forms: continue
        if not f['orig'] or f['sig'].startswith(('(same', 'LXX', 'Group')): continue
        for text in [x.strip() for x in f['orig'].split(',') if x.strip()][:1]:
            key = (text, f['strong'])
            if key in seen: continue
            seen.add(key); out.append({'lang': lang_of(f), 'text': text, 'strong': f['strong'], 'translit': translit(f['strong']), 'en': f['name'], 'count': len(f['refs'])})
    return out

# ---------------- places ----------------
E = {}; REL = []
def rel(s, p, o, **kw): REL.append([s, p, o, kw])
place_refs = {}
for l in loc['locations']:
    mf = json.loads((ROOT / f"data/mentions/{l['id']}.json").read_text())
    main = [label_to_key(r) for r, _ in mf['groups'][0]['verses']]
    place_refs[l['id']] = set(main)
    aliases = []
    for g in mf['groups'][1:]:
        aliases.append({'name': g['label'], 'note': g['note'], 'refs': [vid(label_to_key(r)) for r, _ in g['verses']]})
    a = OBA.get(l.get('ob')) if l.get('ob') else None
    links = {}; tip = None
    if a:
        links['openbible'] = a['url_slug']
        for sk, v in (a.get('linked_data') or {}).items():
            if sk in LD and v.get('id'): links[LD[sk]] = v['id']
        if links.get('tipnr'):
            cand = [r for r in TIP if r['uname'].split('-')[0].split('=')[0] == links['tipnr'] or r['uname'].startswith(links['tipnr'] + '-') or r['uname'] == links['tipnr']]
            tip = cand[0] if cand else None
    names_orig = orig_names(tip) if tip else []
    kjv_terms = sorted({t for g in mf['groups'][:1] for t in g['terms']})
    e = {'type': 'place', 'id': 'place:' + l['id'], 'slug': l['id'], 'name': l['name'], 'kind': l.get('kind', 'place'), 'lat': l['lat'], 'lng': l['lng'],
         'confidence': (l.get('conf') or {}).get('level'), 'score': (l.get('conf') or {}).get('score'), 'site': l['site'], 'description': l['description'],
         'eras': l['eras'], 'layer': l.get('layer'), 'kjvTerms': kjv_terms, 'aliases': aliases, 'orig': names_orig, 'links': links,
         'tipnr': tip['uname'] if tip else None, 'refs': [vid(k) for k in main], 'keyRefs': [vid(label_to_key(r)) for r in l['verses']], 'src': ['openbible', 'kjv'] + (['tipnr'] if tip else [])}
    # identification candidates (OpenBible): each is a site entity
    if a:
        cands = []
        for i, ident in enumerate(sorted(a.get('identifications') or [], key=lambda x: -x['score'].get('time_total', 0))[:5]):
            sc = ident['score'].get('time_total', 0); mid = ident.get('id') if ident.get('id_source') == 'modern' else None
            m = OBM.get(mid) if mid else None
            label = re.sub(r'<[^>]+>', '', ident['description']).strip()
            res = (ident.get('resolutions') or [{}])[0]
            c = {'label': label, 'score': sc, 'level': 'high' if sc >= 800 else 'medium' if sc >= 500 else 'low', 'class': ident.get('class'), 'types': ident.get('types')}
            if res.get('lonlat'): c['lng'], c['lat'] = [round(float(x), 4) for x in res['lonlat'].split(',')]
            if m:
                c['site'] = 'site:' + mid; cs = m.get('coordinates_source') or {}
                if mid not in E:
                    E['site:' + mid] = {'type': 'site', 'id': 'site:' + mid, 'name': m['friendly_id'], 'siteType': m.get('type'), 'class': m.get('class'),
                                        'lat': round(float(m['lonlat'].split(',')[1]), 4) if m.get('lonlat') else None, 'lng': round(float(m['lonlat'].split(',')[0]), 4) if m.get('lonlat') else None,
                                        'precision': (m.get('precision') or {}).get('description'), 'coordSource': {'type': cs.get('type'), 'id': cs.get('id')} if cs else None,
                                        'openbible': m.get('url_slug'), 'src': ['openbible']}
                rel(e['id'], 'identified_with', 'site:' + mid, score=sc, level=c['level'], src='openbible', rank=i)
            cands.append(c)
        e['candidates'] = cands
    E[e['id']] = e
print('places', sum(1 for x in E.values() if x['type'] == 'place'), 'sites', sum(1 for x in E.values() if x['type'] == 'site'),
      'with TIPNR', sum(1 for x in E.values() if x['type'] == 'place' and x['tipnr']), 'with Hebrew/Greek', sum(1 for x in E.values() if x['type'] == 'place' and x['orig']))

# time-dependent names
for pid, name, when, year, ref, note in curated.NAMES:
    ks = parse_refs(ref)
    if 'place:' + pid not in E: fail('NAMES: no place', pid); continue
    if not ks or name.split()[0].replace('-', '') not in KJV[ks[0]].replace('-', ''): fail('NAMES: name not in verse', name, ref); continue
    E['place:' + pid].setdefault('names', []).append({'name': name, when: year, 'ref': vid(ks[0]), 'note': note})

# ---------------- persons ----------------
def personal_refs(r):
    forms = curated.PERSON_FORMS.get(r['uname'])
    ks = set()
    for f in r['forms']:
        if f['sig'] == 'Group': continue
        if forms and f['strong'] not in forms: continue
        ks.update(f['refs'])
    return ks
persons = [r for r in TIP if r['kind'].startswith('PERSON') and r['gender'] in ('Male', 'Female')]
PREFS = {r['uname']: personal_refs(r) for r in persons}
verse_places = collections.defaultdict(set)
for pid, ks in place_refs.items():
    for k in ks: verse_places[k].add(pid)
wanted = set()
need_people = [p for ev in curated.EVENTS for p in ev['people']] + [p for ps in curated.JOURNEY_PEOPLE.values() for p in ps]
resolved = {}
for name, ref in need_people:
    try: resolved[(name, ref)] = tipnr.resolve(TIDX, name, ref)['uname']; wanted.add(resolved[(name, ref)])
    except KeyError as ex: fail(str(ex))
for r in persons:
    ks = PREFS[r['uname']]
    if len(ks) >= 15 or any(verse_places.get(k) for k in ks): wanted.add(r['uname'])
TIME = [(cat, [p['id'] for p in curated.PERIODS if cat in p['tipnr']]) for cat in
        ['before the Flood', 'the Patriarchs', 'Egypt and Wilderness', 'Conquest', "before Israel's Monarchy", 'United Monarchy', 'Divided Monarchy', 'Exile and Return', 'the New Testament']]
def periods_of(desc):
    out = []
    for cat, ids in TIME:
        if cat in desc: out += [i for i in ids if i not in out]
    return out
pids = {}
ranked = sorted((TBYU[u] for u in wanted), key=lambda r: -len(PREFS[r['uname']]))
for r in ranked:
    base = slug(curated.PERSON_LABEL.get(r['uname'], r['uname'].split('@')[0]).split(',')[0].split(' (')[0])
    first = r['uname'].split('@')[1].split('-')[0] if '@' in r['uname'] else ''
    pid = 'person:' + base if 'person:' + base not in E else 'person:' + base + '-' + slug(first)
    n = 2
    while pid in E: pid = f'person:{base}-{slug(first)}-{n}'; n += 1
    pids[r['uname']] = pid
    ks = sorted(PREFS[r['uname']])
    E[pid] = {'type': 'person', 'id': pid, 'name': r['uname'].split('@')[0], 'label': curated.PERSON_LABEL.get(r['uname']), 'tipnr': r['uname'], 'gender': r['gender'],
              'description': r['desc'], 'periods': periods_of(r['desc']), 'orig': orig_names(r, curated.PERSON_FORMS.get(r['uname'])),
              'kjvNames': sorted({f['name'] for f in r['forms'] if f['sig'] in ('Named', 'Spelled', 'Greek', 'Aramaic')} | {x.split('=')[0].strip() for f in r['forms'] for x in f['translated'].replace(';', ',').split(',') if 'KJV' in x}),
              'refs': [vid(k) for k in ks if k in KJV], 'src': ['tipnr']}
    for per in E[pid]['periods']: rel(pid, 'in_period', 'period:' + per, src='tipnr')
for r in ranked:   # family links (TIPNR)
    pid = pids[r['uname']]
    for u in r['parents']:
        u2 = u.split('(')[0].strip()
        if u2 in pids: rel(pids[u2], 'parent_of', pid, src='tipnr', note='ancestor' if '(a)' in u else None)
    for u in r['partners']:
        u2 = u.split('(')[0].strip()
        if u2 in pids and pids[u2] < pid: rel(pids[u2], 'spouse_of', pid, src='tipnr')
# person <-> place: named in the same verse (KJV mention lists x TIPNR individual references)
nw = 0
for u, pid in pids.items():
    co = collections.defaultdict(list)
    for k in PREFS[u]:
        for pl in verse_places.get(k, ()): co[pl].append(k)
    for pl, ks in co.items():
        ks.sort(); rel(pid, 'named_with', 'place:' + pl, n=len(ks), refs=[vid(k) for k in ks[:12]], src='tipnr+openbible'); nw += 1
# rulers: "<Name> ... king of <X>" in one of the person's own verses
kingrx = re.compile(r'\bking of (the [A-Z][a-z]+|[A-Z][a-z]+)')
for u, pid in pids.items():
    names = {n for n in E[pid]['kjvNames'] if n and n[0].isupper()} | {E[pid]['name']}
    hits = collections.defaultdict(list)
    for k in sorted(PREFS[u]):
        t = KJV.get(k, '')
        for nm in names:
            # strict: "<Name> king of X" / "<Name> the king of X", not "the son of <Name> king of X" (ambiguous in the KJV)
            for m in re.finditer(r'(?<!son of )(?<!daughter of )\b' + re.escape(nm) + r' (the )?king of (the [A-Z][a-z]+|[A-Z][a-z]+)\b', t):
                if m.group(1) and t[:m.start()].endswith('year of '): continue   # "in the ninth year of Hoshea the king of Assyria took…"
                tgt = curated.KING_OF.get(m.group(2))
                if tgt == 'polity:kingdom-of-israel' and 'united' in E[pid]['periods'] and 'divided' not in E[pid]['periods']: tgt = 'polity:united-kingdom-of-israel'
                if tgt: hits[tgt].append(k)
    for tgt, ks in hits.items():
        rel(pid, 'ruled', tgt, n=len(set(ks)), refs=[vid(k) for k in sorted(set(ks))[:8]], src='kjv', note='verse calls this person king of the place')
print('persons', len(pids), 'named_with', nw, 'ruled', sum(1 for r in REL if r[1] == 'ruled'))

# ---------------- periods ----------------
for p in curated.PERIODS:
    E['period:' + p['id']] = {'type': 'period', 'id': 'period:' + p['id'], 'name': p['name'], 'start': p['start'], 'end': p['end'], 'certainty': p['certainty'],
                              'era': p['era'], 'layer': p.get('layer'), 'note': p['note'], 'books': p['books'], 'src': ['conventional' if p['certainty'] in ('conventional', 'secure') else 'curated']}

# ---------------- polities (map layers) ----------------
geo = json.loads((ROOT / 'data/geo.json').read_text())
def polity_id(n):
    base = re.sub(r'\s*\((approx\.|Middle Kingdom|New Kingdom|Kassite|Ur III|Seleucid, approx\.)\)', '', n).strip()
    return 'polity:' + slug(base.replace('Neo-Assyrian Empire', 'Assyria').replace('Sumer & Akkad', 'Sumer and Akkad')), base
WIKIPOL = {'polity:ptolemaic-kingdom': 'Q2320005', 'polity:seleucid-kingdom': 'Q93180', 'polity:achaemenid-persian-empire': 'Q389688', 'polity:neo-babylonian-empire': 'Q624887',
           'polity:assyria': 'Q10914393', 'polity:roman-empire': 'Q2277', 'polity:nabataean-kingdom': 'Q11029653', 'polity:kingdom-of-judah': 'Q48685', 'polity:kingdom-of-israel': 'Q230407',
           'polity:hasmonean-kingdom': 'Q496922', 'polity:empire-of-alexander': 'Q8409'}
for lay in geo['layers']:
    for f in lay['features']:
        pid, base = polity_id(f['name'])
        p = E.setdefault(pid, {'type': 'polity', 'id': pid, 'name': base, 'labels': [], 'snapshots': [], 'src': [], 'links': {}})
        if f['name'] not in p['labels']: p['labels'].append(f['name'])
        p['snapshots'].append({'layer': lay['id'], 'from': lay['from'], 'to': lay['to'], 'source': f['source'], 'sub': f['sub']})
        if f['source'] not in p['src']: p['src'].append(f['source'])
        if pid in WIKIPOL: p['links']['wikidata'] = WIKIPOL[pid]
for pid in ('polity:kingdom-of-israel', 'polity:kingdom-of-judah'): assert pid in E, pid
# place within polity, per layer (point in polygon on the simplified shapes)
SH = {lay['id']: [(polity_id(f['name'])[0], f['sub'], [Polygon(p[0], p[1:]) for p in f['polys']]) for f in lay['features']] for lay in geo['layers']}
LY = {lay['id']: lay for lay in geo['layers']}
nwin = 0
for e in [x for x in E.values() if x['type'] == 'place']:
    pt = Point(e['lng'], e['lat'])
    for lid, feats in SH.items():
        for sub in (True, False):
            hit = next((pid for pid, s, polys in feats if s == sub and any(pg.contains(pt) for pg in polys)), None)
            if hit: rel(e['id'], 'within', hit, layer=lid, **{'from': LY[lid]['from'], 'to': LY[lid]['to']}, src='geo'); nwin += 1; break
for p in [x for x in E.values() if x['type'] == 'polity']:
    for per in curated.PERIODS:
        if per['start'] is None: continue
        if any(s['from'] < per['end'] and s['to'] > per['start'] for s in p['snapshots']): rel(p['id'], 'active_in', 'period:' + per['id'], src='geo')
print('polities', sum(1 for x in E.values() if x['type'] == 'polity'), 'within', nwin)

# ---------------- events ----------------
def check_people(ev_id, people, keys):
    out = []
    for name, ref in people:
        u = resolved.get((name, ref))
        if not u: continue
        if not (PREFS[u] & set(keys)): fail('EVENT person not in event verses', ev_id, name, ref); continue
        out.append(pids[u])
    return out
for ev in curated.EVENTS:
    keys = [k for r in ev['refs'] for k in parse_refs(r)]
    eid = 'event:' + ev['id']
    pls = []
    for pl in ev['places']:
        basis = None
        if isinstance(pl, tuple): pl, basis = pl
        if 'place:' + pl not in E: fail('EVENT unknown place', ev['id'], pl); continue
        mf = json.loads((ROOT / f'data/mentions/{pl}.json').read_text())
        allk = {label_to_key(r) for g in mf['groups'] for r, _ in g['verses']}
        named = sorted(allk & set(keys))
        if named: pls.append({'id': 'place:' + pl, 'named': [vid(k) for k in named[:6]]})
        elif basis: pls.append({'id': 'place:' + pl, 'inferred': True, 'basis': vid(parse_refs(basis)[0])})
        else: fail('EVENT place not named in its verses', ev['id'], pl)
    ppl = check_people(ev['id'], ev['people'], keys)
    d0, d1, dl, cert = ev['date']
    E[eid] = {'type': 'event', 'id': eid, 'name': ev['name'], 'refs': [vid(k) for k in keys], 'refLabels': ev['refs'], 'start': d0, 'end': d1, 'dateLabel': dl,
              'certainty': cert, 'period': 'period:' + ev['period'], 'places': pls, 'people': ppl, 'src': ['kjv', 'tipnr', 'curated']}
    rel(eid, 'in_period', 'period:' + ev['period'], src='curated')
    for p in pls: rel(eid, 'at', p['id'], src='kjv' if not p.get('inferred') else 'curated', refs=p.get('named') or [p['basis']], inferred=p.get('inferred'))
    for p in ppl: rel(p, 'participant_in', eid, src='tipnr+kjv')
# historical events from Wikidata
WD = SRC / 'wikidata'; WD.mkdir(exist_ok=True)
def wikidata(q):
    p = WD / f'{q}.json'
    if not p.exists():
        req = urllib.request.Request(f'https://www.wikidata.org/wiki/Special:EntityData/{q}.json', headers={'User-Agent': 'ScriptureAtlasBuild/0.4 (offline app build; contact: Codex Hive Labs)'})
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return json.loads(p.read_text())['entities'][q]
def wd_year(ent, prop):
    for c in ent.get('claims', {}).get(prop, []):
        v = c['mainsnak'].get('datavalue', {}).get('value')
        if v and 'time' in v:
            y = int(v['time'][:v['time'].index('-', 1)]); return y if y > 0 else y   # Wikidata uses astronomical-ish signed years
    return None
for h in curated.HISTORY:
    ent = wikidata(h['wikidata']); lab = ent['labels'].get('en', {}).get('value')
    s = wd_year(ent, 'P580') or wd_year(ent, 'P585') or wd_year(ent, 'P571'); t = wd_year(ent, 'P582') or wd_year(ent, 'P576') or s
    if h['wikidata'] == 'Q51672': s, t = wd_year(ent, 'P2031') or None, wd_year(ent, 'P2032') or None   # Herod: floruit not reign; use reign below
    if s is None:
        # Herod the Great: position held (P39) start/end qualifiers
        for c in ent.get('claims', {}).get('P39', []):
            q = c.get('qualifiers', {})
            def qy(pp):
                for x in q.get(pp, []):
                    v = x.get('datavalue', {}).get('value')
                    if v and 'time' in v: return int(v['time'][:v['time'].index('-', 1)])
            if qy('P580') or qy('P1319'): s, t = qy('P580') or qy('P1319'), qy('P582'); break
    if s is None: fail('WIKIDATA no date', h['wikidata']); continue
    keys = [k for r in h.get('refs', []) for k in parse_refs(r)]
    eid = 'event:' + h['id']
    E[eid] = {'type': 'event', 'id': eid, 'name': h['name'], 'wikidataLabel': lab, 'refs': [vid(k) for k in keys], 'refLabels': h.get('refs', []), 'refNote': h.get('ref_note'),
              'start': s, 'end': t, 'dateLabel': f"{abs(s)} BC" + (f" – {abs(t)} BC" if t and t != s else '') + ' (Wikidata)', 'certainty': 'secure',
              'period': 'period:' + h['period'], 'places': [{'id': 'place:' + p, 'historical': True} for p in h['places'] if 'place:' + p in E], 'people': [],
              'links': {'wikidata': h['wikidata']}, 'src': ['wikidata'], 'historical': True}
    rel(eid, 'in_period', 'period:' + h['period'], src='curated')
    for p in E[eid]['places']: rel(eid, 'at', p['id'], src='wikidata', historical=True)
print('events', sum(1 for x in E.values() if x['type'] == 'event'))

# ---------------- journeys ----------------
for j in loc['journeys']:
    jid = 'journey:' + j['id']
    ppl = []
    for name, ref in curated.JOURNEY_PEOPLE.get(j['id'], []):
        u = resolved.get((name, ref))
        stop_keys = {k for s in j['stops'] for k in parse_refs(s['ref'])} | {k for s in j['stops'] if s.get('viaRef') for k in parse_refs(s['viaRef'])}
        if u and PREFS[u] & {k for k in stop_keys}: ppl.append(pids[u])
        elif u:
            # participant named near the stops (same chapter) is accepted
            if any((k[0], k[1]) in {(x[0], x[1]) for x in stop_keys} for k in PREFS[u]): ppl.append(pids[u])
            else: fail('JOURNEY participant not in stop chapters', j['id'], name)
    E[jid] = {'type': 'journey', 'id': jid, 'slug': j['id'], 'name': j['name'], 'testament': j['testament'], 'year': j['year'], 'date': j['date'], 'note': j['note'],
              'period': 'period:' + curated.JOURNEY_PERIOD[j['id']], 'people': ppl, 'layer': j['layer'],
              'stops': [{k: s[k] for k in ('place', 'title', 'ref', 'lat', 'lng', 'unc', 'certainty', 'caption', 'breakBefore', 'via', 'viaRef') if k in s} for s in j['stops']], 'src': ['kjv', 'openbible', 'curated']}
    for s in E[jid]['stops']:
        k = parse_refs(s['ref']); s['vid'] = vid(k[0]) if k else None
    rel(jid, 'in_period', E[jid]['period'], src='curated')
    for i, s in enumerate(j['stops']):
        if s['place']: rel(jid, 'visits', 'place:' + s['place'], step=i, refs=[E[jid]['stops'][i]['vid']], src='kjv')
    for p in ppl: rel(p, 'travelled', jid, src='tipnr+kjv')
for e in [x for x in E.values() if x['type'] == 'place']:
    for era in e['eras']: pass

# ---------------- verify relation targets ----------------
for s, p, o, kw in REL:
    if s not in E: fail('relation subject missing', s, p, o)
    if o not in E: fail('relation object missing', s, p, o)

# ---------------- KJV + original words ----------------
kd = OUT / 'kjv'; kd.mkdir(exist_ok=True)
byb = collections.defaultdict(dict)
for (b, c, v), t in KJV.items(): byb[b].setdefault(str(c), {})[str(v)] = t
for b, chs in byb.items(): (kd / f'{SCRIBE[b]}.json').write_text(json.dumps(chs, ensure_ascii=False, separators=(',', ':')))
key_verses = set()
for e in E.values():
    if e['type'] == 'event': key_verses |= {vkey_id(x) for x in e['refs']}
    if e['type'] == 'journey': key_verses |= {vkey_id(s['vid']) for s in e['stops'] if s.get('vid')}
    if e['type'] == 'place': key_verses |= {vkey_id(x) for x in e['keyRefs']}
od = OUT / 'original'; od.mkdir(exist_ok=True)
for f in od.glob('*.json'): f.unlink()
orig = collections.defaultdict(dict); missing = 0
for k in sorted(key_verses):
    w = WORDS.get(k)
    if w: orig[k[0]][f'{k[1]}.{k[2]}'] = w
    else: missing += 1
for b, vs in orig.items(): (od / f'{SCRIBE[b]}.json').write_text(json.dumps(vs, ensure_ascii=False, separators=(',', ':')))
print('key verses', len(key_verses), 'with original words', len(key_verses) - missing)

# ---------------- write ----------------
counts = collections.Counter(e['type'] for e in E.values()); rcounts = collections.Counter(r[1] for r in REL)
books = [{'id': SCRIBE[i], 'name': NAMES[i], 'tipnr': tipnr.BOOKS[i], 'testament': 'OT' if i < 39 else 'NT', 'chapters': max(c for (b, c, v) in KJV if b == i)} for i in range(66)]
out = {'schema': 'scripture-atlas-engine', 'version': VERSION, 'built': datetime.date.today().isoformat(), 'counts': {'entities': dict(counts), 'relations': dict(rcounts)},
       'sources': SOURCES, 'books': books, 'entities': E, 'relations': [[s, p, o, {k: v for k, v in kw.items() if v not in (None, [], False)}] for s, p, o, kw in REL]}
(OUT / 'engine.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')))
print(json.dumps(out['counts'], indent=1))
print('engine.json', (OUT / 'engine.json').stat().st_size, 'bytes; problems:', len(problems))
sys.exit(1 if problems else 0)
