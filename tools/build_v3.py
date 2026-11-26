"""v0.3 data build: adds the OpenBible.info places (tools/places_v3.py) and the journeys to data/locations.json,
and writes data/mentions/<id>.json for each new place. Run after tools/build_data.py.
Needs the OpenBible geocoding data (CC BY 4.0) in tools/sources/obgeo:
  git clone --depth 1 https://github.com/openbibleinfo/Bible-Geocoding-Data tools/sources/obgeo
Usage: python3 tools/build_v3.py [path/to/eng-kjv_vpl.txt]"""
import json, re, sys, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from places_v3 import P, OB_EXISTING
ROOT = pathlib.Path(__file__).resolve().parent.parent
KJV = sys.argv[1] if len(sys.argv) > 1 else '/workspace/fullbible/raw/kjv/kjv/eng-kjv_vpl.txt'
OB = ROOT / 'tools/sources/obgeo/data/ancient.jsonl'
CANON = ['GEN','EXO','LEV','NUM','DEU','JOS','JDG','RUT','1SA','2SA','1KI','2KI','1CH','2CH','EZR','NEH','EST','JOB','PSA','PRO',
 'ECC','SOL','ISA','JER','LAM','EZE','DAN','HOS','JOE','AMO','OBA','JON','MIC','NAH','HAB','ZEP','HAG','ZEC','MAL',
 'MAT','MAR','LUK','JOH','ACT','ROM','1CO','2CO','GAL','EPH','PHI','COL','1TH','2TH','1TI','2TI','TIT','PHM','HEB','JAM',
 '1PE','2PE','1JO','2JO','3JO','JUD','REV']
USX = ['GEN','EXO','LEV','NUM','DEU','JOS','JDG','RUT','1SA','2SA','1KI','2KI','1CH','2CH','EZR','NEH','EST','JOB','PSA','PRO',
 'ECC','SNG','ISA','JER','LAM','EZK','DAN','HOS','JOL','AMO','OBA','JON','MIC','NAM','HAB','ZEP','HAG','ZEC','MAL',
 'MAT','MRK','LUK','JHN','ACT','ROM','1CO','2CO','GAL','EPH','PHP','COL','1TH','2TH','1TI','2TI','TIT','PHM','HEB','JAS',
 '1PE','2PE','1JN','2JN','3JN','JUD','REV']
NAMES = ['Genesis','Exodus','Leviticus','Numbers','Deuteronomy','Joshua','Judges','Ruth','1 Samuel','2 Samuel','1 Kings','2 Kings',
 '1 Chronicles','2 Chronicles','Ezra','Nehemiah','Esther','Job','Psalms','Proverbs','Ecclesiastes','Song of Solomon','Isaiah',
 'Jeremiah','Lamentations','Ezekiel','Daniel','Hosea','Joel','Amos','Obadiah','Jonah','Micah','Nahum','Habakkuk','Zephaniah',
 'Haggai','Zechariah','Malachi','Matthew','Mark','Luke','John','Acts','Romans','1 Corinthians','2 Corinthians','Galatians',
 'Ephesians','Philippians','Colossians','1 Thessalonians','2 Thessalonians','1 Timothy','2 Timothy','Titus','Philemon','Hebrews',
 'James','1 Peter','2 Peter','1 John','2 John','3 John','Jude','Revelation']
U2C = dict(zip(USX, CANON)); N2C = dict(zip(NAMES, CANON)); C2N = dict(zip(CANON, NAMES)); ORD = {c: i for i, c in enumerate(CANON)}
ERA_OF = {}
for c in CANON:
    i = ORD[c]
    ERA_OF[c] = 'patriarchs' if c in ('GEN', 'JOB') else 'exodus' if i <= 5 else 'kingdoms' if c in ('JDG','RUT','1SA','2SA','1KI','2KI','1CH','2CH','PSA','PRO','ECC','SOL') else 'nt' if i >= 39 else 'prophets'

def clean(t): return re.sub(r'\s+', ' ', t.replace('¶', '').replace('[', '').replace(']', '')).strip()
K = {}
for l in open(KJV, encoding='utf-8-sig'):
    if l.strip():
        b, cv, t = l.rstrip('\n').split(' ', 2)
        if b in ORD: K[(b, cv)] = clean(t)
def word_re(terms):
    alt = '|'.join(re.escape(t) for t in sorted(set(terms), key=len, reverse=True))
    return re.compile(r'(?<![A-Za-zÀ-ÿ\-])(' + alt + r')(?![A-Za-zÀ-ÿ\-])')
def parse_ref(r):
    bk, cv = r.rsplit(' ', 1); return N2C[bk], cv
def snippet(t, kw, limit=78):
    parts = re.split(r'(?<=[,;:.?!])\s+', t)
    k = next((j for j, c in enumerate(parts) if kw in c), 0)
    frag = parts[k]
    if len(frag) < 34 and k + 1 < len(parts): frag += ' ' + parts[k + 1]
    if len(frag) < 34 and k > 0: frag = parts[k - 1] + ' ' + frag; k -= 1
    lead = '…' if k > 0 else ''
    frag = frag.rstrip(',;:')
    if len(frag) > limit:
        # keep the keyword inside the cut
        i = frag.find(kw)
        if i + len(kw) > limit - 4:
            start = max(0, i - 30); frag = frag[start:]; frag = frag[frag.find(' ') + 1:] if start else frag; lead = '…'
        if len(frag) > limit: return lead + frag[:limit].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return lead + frag + ('' if frag.endswith(('.', '?', '!')) else '…')

A = {}; ALIAS = collections.defaultdict(list)
for l in open(OB):
    a = json.loads(l); A[a['friendly_id']] = a
for a in A.values():
    ids = a.get('identifications') or []
    if not ids: continue
    top = max(ids, key=lambda i: i['score'].get('time_total', 0))
    m = re.match(r'another name for <ancient id="(\w+)">', top['description'])
    if m: ALIAS[m.group(1)].append(a)
def top_ident(a): return max(a['identifications'], key=lambda i: i['score'].get('time_total', 0))
def conf(a):
    s = top_ident(a)['score'].get('time_total', 0)
    return {'score': min(s, 1000), 'level': 'high' if s >= 800 else 'medium' if s >= 500 else 'low'}
def kjv_verses(a):
    """OpenBible's disambiguated verse list for this place, limited to verses where the KJV text names it."""
    names = set(a.get('translation_name_counts', {})) | {re.sub(r' \d+$', '', a['friendly_id'])}
    names |= {n.replace('ae', 'æ') for n in names}
    rx = word_re(names); out = []
    for v in a.get('verses', []):
        if 'kjv' not in v.get('translations', []): continue
        b, cv = v['usx'].split(' ')
        if b not in U2C: continue
        t = K.get((U2C[b], cv))
        if t and rx.search(t): out.append((U2C[b], cv, t, rx.findall(t)))
    out.sort(key=lambda x: (ORD[x[0]], int(x[1].split(':')[0]), int(x[1].split(':')[1])))
    return out
def site_text(a, override=None):
    """Wording follows OpenBible's confidence: only high-confidence sites are stated as identified."""
    if override: return override
    d = re.sub(r'\s+\d+$', '', re.sub(r'<[^>]+>', '', top_ident(a)['description']).strip())
    lvl = conf(a)['level']
    # Raw OpenBible relation phrases are never shown (Cosmo review M4): such places need a hand-written 'site' override.
    if d.startswith('another name for') or re.search(r'within \d+ (km|m) of', d): raise SystemExit('site override needed for ' + a['friendly_id'])
    if d[:1].islower():   # "in the Valley of Siddim", "within 1 km of …", "region around …"
        if d.startswith(('region around', 'about ')): d = 'in the ' + d if d.startswith('region') else d
        return {'high': 'Located ', 'medium': 'Usually placed ', 'low': 'Placed by some '}[lvl] + d
    return {'high': 'Identified with ', 'medium': 'Often identified with ', 'low': 'One proposed identification: '}[lvl] + d

ALIAS_NOTE = {'Mount Hor 2': 'The northern “mount Hor” of Numbers 34:7–8 (Israel’s northern border) is sometimes proposed as Hermon; this is only a possible identification.'}
ALIAS_LABEL = {'Mount Hor 2': 'Mount Hor (Numbers 34)'}
# (place id, OpenBible alias name) -> hand-checked note / label (Cosmo Bible review M5, S17, N14). None = drop the group.
GROUP_NOTE = {
 ('midian', 'Ephah'): 'Ephah was a son of Midian (Genesis 25:4); here a Midianite tribe or land named alongside Midian.',
 ('gibeon', 'Geba'): 'In 2 Samuel 5:25 “Geba” is paralleled by “Gibeon” in 1 Chronicles 14:16; elsewhere Geba is a separate town of Benjamin.',
 ('ai', 'Ayyah'): 'In 1 Chronicles 7:28 the KJV reads “Gaza”; the Hebrew here is often read “Ayyah”, possibly Ai. This is not Philistine Gaza.',
 ('cyprus', 'Kittim'): 'Chittim is usually linked with Cyprus (Kition); in Daniel 11:30 many take it more broadly as western sea powers.',
 ('sardis', 'Sepharad'): 'possibly Sardis; the identification is uncertain',
 ('zoar', 'Zair'): 'possibly the same place; Zair is in an Edom campaign, and its site is uncertain',
 ('edom', 'Dumah'): 'Many read “Dumah” here as a name for Edom, since the oracle calls “out of Seir”; Dumah is also a town of Judah (Joshua 15:52).',
 ('sheba', 'Naamah'): None,
 ('kadesh', 'Meribah'): 'Meribah-Kadesh (Numbers 20:13; Deuteronomy 32:51). A different Meribah is at Rephidim (Exodus 17:7); Psalm 81:7 may refer to either.',
 ('midian', 'Cushan'): 'possibly; Cushan stands in parallel with Midian',
 ('egypt', 'Ham'): 'poetic name for Egypt in the Psalms, “the land of Ham” (Mizraim was a son of Ham, Genesis 10:6)',
 ('megiddo', 'Armageddon'): 'Armageddon (Revelation 16:16) is commonly understood as “mount of Megiddo”; its meaning is debated',
}
GROUP_LABEL = {('cyprus', 'Kittim'): 'Chittim (Kittim)'}
loc = json.loads((ROOT / 'data/locations.json').read_text())
existing = {l['id'] for l in loc['locations']}
for l in loc['locations']:
    a = A.get(OB_EXISTING.get(l['id']))
    if a: l['conf'] = conf(a); l['ob'] = a['id']
    l['tier'] = 1; l['kind'] = 'place'
    if l['id'] == 'goshen': l['conf'] = {**l['conf'], 'level': 'medium', 'override': True, 'obLevel': l['conf']['level']}   # approximate region (review S5)
    if l['id'] == 'galilee': l['kind'] = 'water'
    if l['id'] == 'ararat': l['conf'] = {'score': None, 'level': 'low', 'override': True, 'obLevel': None}   # traditional peak only (review N10); OpenBible gives no score
    l.setdefault('ver', '0.2')
mdir = ROOT / 'data/mentions'; bad = 0; new = []
KIND = lambda a: 'water' if set(a['types']) & {'river', 'body of water', 'sea', 'lake'} else 'region' if set(a['types']) & {'region'} and 'settlement' not in a['types'] else 'mountain' if set(a['types']) & {'mountain', 'hill', 'mountain range'} else 'place'
for obk, pid, name, desc, refs, opt in P:
    assert pid not in existing, pid
    a = A[obk]; ident = top_ident(a)
    lng, lat = map(float, ident['resolutions'][0]['lonlat'].split(','))
    if 'lat' in opt: lat, lng = opt['lat'], opt['lng']   # hand-set pin (review fix), documented in places_v3.py
    main = kjv_verses(a); groups_extra = []
    base = re.sub(r' \d+$', '', obk)
    for al in ALIAS.get(a['id'], []):
        vs = kjv_verses(al); aname = re.sub(r' \d+$', '', al['friendly_id'])
        if not vs: continue
        if aname == base or aname == name:
            seen = {(b, cv) for b, cv, _, _ in main}; main += [v for v in vs if (v[0], v[1]) not in seen]
            main.sort(key=lambda x: (ORD[x[0]], int(x[1].split(':')[0]), int(x[1].split(':')[1])))
        else: groups_extra.append((aname, vs, conf(al)['score'], al['friendly_id']))
    if opt.get('dropTerms'): main = [v for v in main if set(v[3]) - set(opt['dropTerms'])]
    split = []
    for term, snote in (opt.get('splitTerms') or {}).items():
        vs = [v for v in main if set(v[3]) <= {term}]; main = [v for v in main if not set(v[3]) <= {term}]
        if vs: split.append({'label': term, 'terms': [term], 'note': snote, 'verses': vs})
    byref = {(b, cv): (t, hits) for b, cv, t, hits in main}
    quotes = []
    for r in refs:
        b, cv = parse_ref(r)
        if (b, cv) in byref:
            t, hits = byref[(b, cv)]; quotes.append({'ref': r, 'snippet': snippet(t, hits[0]), 'text': t})
        elif r in opt.get('allow', []) and K.get((b, cv)) and base in K[(b, cv)]:
            t = K[(b, cv)]; quotes.append({'ref': r, 'snippet': snippet(t, base), 'text': t})
        else:
            bad += 1; print('KEY REF NOT A KJV MENTION:', pid, r, (K.get((b, cv)) or 'MISSING')[:90])
    if len(quotes) < 2:      # fall back to the first mentions so every place has 2+ verses
        for b, cv, t, hits in main:
            r = f'{C2N[b]} {cv}'
            if len(quotes) >= 2: break
            if all(q['ref'] != r for q in quotes): quotes.append({'ref': r, 'snippet': snippet(t, hits[0]), 'text': t, 'auto': True})
    for q in quotes:   # every snippet fragment must be verbatim KJV
        for part in q['snippet'].strip('…').split('…'):
            if part.strip() and part.strip().rstrip('.') not in q['text']: bad += 1; print('SNIPPET MISMATCH', pid, q['ref'], part)
    eras = []
    dist = collections.Counter(ERA_OF[b] for b, _, _, _ in main)
    for q in quotes:
        e = ERA_OF[parse_ref(q['ref'])[0]]
        if e not in eras: eras.append(e)
    for e, n in dist.items():
        if n >= 3 and n / max(1, len(main)) >= 0.25 and e not in eras: eras.append(e)
    order = ['patriarchs', 'exodus', 'kingdoms', 'prophets', 'nt']; eras.sort(key=order.index)
    prim = max(eras, key=lambda e: (dist.get(e, 0), -order.index(e)))
    books = collections.Counter(b for b, _, _, _ in main if ERA_OF[b] == prim)
    if opt.get('layer'): layer = opt['layer']
    elif prim == 'patriarchs': layer = 'patriarchs'
    elif prim == 'exodus': layer = 'exodus'
    elif prim == 'kingdoms': layer = 'united' if sum(books[x] for x in ('JDG', 'RUT', '1SA', '2SA')) * 2 >= sum(books.values()) else 'divided'
    elif prim == 'prophets':
        layer = 'babylonia' if sum(books[x] for x in ('DAN', 'EZE')) * 2 > sum(books.values()) else 'persia' if sum(books[x] for x in ('EZR', 'NEH', 'EST', 'HAG', 'ZEC', 'MAL')) * 2 > sum(books.values()) else 'assyria'
    else: layer = 'rome'
    terms = sorted({h for _, _, _, hits in main for h in hits})
    groups = [{'id': 'main', 'label': name, 'terms': terms, 'note': '', 'count': len(main), 'verses': [[f'{C2N[b]} {cv}', t] for b, cv, t, _ in main]}]
    for k, g in enumerate(split):
        groups.append({'id': f'split{k}', 'label': g['label'], 'terms': g['terms'], 'note': g['note'], 'count': len(g['verses']), 'verses': [[f'{C2N[b]} {cv}', t] for b, cv, t, _ in g['verses']]})
    groups_extra = [g for g in groups_extra if GROUP_NOTE.get((pid, g[0]), '') is not None]
    for i, (aname, vs, sc, fid) in enumerate(groups_extra, 1):
        note = GROUP_NOTE.get((pid, aname)) or ALIAS_NOTE.get(fid) or ('another name for the same place (OpenBible.info)' if sc >= 800 else
               'probably another name for this place (OpenBible.info)' if sc >= 500 else
               'possibly the same place; the identification is uncertain (OpenBible.info)')
        label = GROUP_LABEL.get((pid, aname)) or (ALIAS_LABEL.get(fid, aname) + ('' if sc >= 500 or (pid, aname) in GROUP_NOTE else ' (possible)'))
        groups.append({'id': f'rel{i}', 'label': label, 'terms': sorted({h for *_, hits in vs for h in hits}), 'note': note, 'count': len(vs), 'verses': [[f'{C2N[b]} {cv}', t] for b, cv, t, _ in vs]})
    if not main: bad += 1; print('NO MENTIONS', pid)
    (mdir / f'{pid}.json').write_text(json.dumps({'id': pid, 'groups': groups}, ensure_ascii=False, separators=(',', ':')))
    c = conf(a)
    if opt.get('conf'): c = {**c, 'level': opt['conf'], 'override': True, 'obLevel': c['level']}
    new.append({'id': pid, 'name': name, 'lat': round(lat, 4), 'lng': round(lng, 4), 'eras': eras, 'site': site_text(a, opt.get('site')), 'description': desc,
                'verses': [q['ref'] for q in quotes], 'quotes': [{k: v for k, v in q.items() if k != 'auto'} for q in quotes],
                'mentions': len(main), 'layer': layer, 'conf': c, 'ob': a['id'], 'tier': 1 if len(main) >= 40 else 2, 'kind': opt.get('kind') or KIND(a), 'ver': '0.3'})
    if any(q.get('auto') for q in quotes): print('  (auto verse added)', pid)
loc['locations'] += new
byid = {l['id']: l for l in loc['locations']}

# ---------------- journeys ----------------
# (place id, step title, ref, keyword that must be in that KJV verse)
J = [
 {'id': 'abraham', 'name': 'Abraham’s journey', 'testament': 'OT', 'year': -2000, 'era': 'patriarchs', 'layer': 'patriarchs', 'date': 'c. 2000 BC, traditional dating',
  'note': 'From Ur of the Chaldees through Haran into Canaan, down to Egypt in a famine, and back to Hebron (Genesis 11–13).',
  'stops': [('ur', 'Ur of the Chaldees: Terah’s family sets out', 'Genesis 11:31', 'Ur of the Chaldees', {'certainty': 'probable'}),
            ('haran', 'Haran: Abram departs, aged 75', 'Genesis 12:4', 'Haran'),
            ('shechem', 'Shechem (Sichem): first altar in Canaan', 'Genesis 12:7', 'altar'),
            ('bethel', 'Between Bethel and Hai: an altar', 'Genesis 12:8', 'Beth-el'),
            ('egypt', 'Egypt: a famine drives Abram south', 'Genesis 12:10', 'Egypt'),
            ('bethel', 'Back to Bethel', 'Genesis 13:3', 'Beth-el'),
            ('hebron', 'Hebron: the plain of Mamre', 'Genesis 13:18', 'Hebron')]},
 {'id': 'exodus', 'name': 'The Exodus', 'testament': 'OT', 'year': -1446, 'era': 'exodus', 'layer': 'exodus', 'date': 'c. 1446 BC (from 1 Kings 6:1’s 480 years) or c. 1260 BC (a later scholarly dating)',
  'note': 'One traditional reconstruction (the “southern route” via Jebel Musa). The actual route and most stopping places are uncertain and debated; the 38 years of wandering (Numbers 33:19–36) are not drawn.',
  'stops': [('rameses', 'Rameses: Israel sets out', 'Exodus 12:37', 'Rameses'),
            ('succoth-egypt', 'Succoth: the first camp', 'Numbers 33:5', 'Succoth'),
            ('etham', 'Etham, in the edge of the wilderness', 'Exodus 13:20', 'Etham', {'lat': 30.58, 'lng': 32.28, 'caption': 'illustrative; location unknown', 'unc': True}),
            ('pi-hahiroth', 'Pi-hahiroth, between Migdol and the sea', 'Exodus 14:2', 'Pi-hahiroth', {'lat': 30.05, 'lng': 32.50, 'caption': 'illustrative; location unknown', 'unc': True}),
            ('red-sea', 'Crossing the sea on dry ground', 'Exodus 14:22', 'dry ground', {'lat': 29.93, 'lng': 32.57, 'caption': 'illustrative; location unknown', 'unc': True}),
            ('marah', 'Marah: bitter water made sweet', 'Exodus 15:23', 'Marah'),
            ('elim', 'Elim: twelve wells and seventy palms', 'Exodus 15:27', 'Elim'),
            ('wilderness-sin', 'Wilderness of Sin: manna and quails', 'Exodus 16:1', 'Sin'),
            ('rephidim', 'Rephidim: water from the rock', 'Exodus 17:1', 'Rephidim'),
            ('sinai', 'Mount Sinai: the Law given', 'Exodus 19:2', 'Sinai'),
            ('kadesh', 'Kadesh: the spies return', 'Numbers 13:26', 'Kadesh', {'unc': True}),
            ('mount-hor', 'Mount Hor: Aaron dies', 'Numbers 33:38', 'mount Hor'),
            ('nebo', 'Mount Nebo: Moses sees the land', 'Deuteronomy 34:1', 'Nebo'),
            ('jordan', 'Crossing the Jordan under Joshua', 'Joshua 3:17', 'Jordan'),
            ('jericho', 'Jericho: the walls fall', 'Joshua 6:20', 'wall')]},
 {'id': 'paul1', 'name': 'Paul’s first missionary journey', 'testament': 'NT', 'year': 47, 'era': 'nt', 'layer': 'rome', 'date': 'c. AD 46–48, common dating',
  'note': 'Paul and Barnabas sent out from Antioch in Syria, through Cyprus and southern Asia Minor and back (Acts 13–14).',
  'stops': [('antioch', 'Antioch: Barnabas and Saul sent out (Acts 13:1–3)', 'Acts 13:1', 'Antioch'),
            ('seleucia', 'Seleucia: sailing for Cyprus', 'Acts 13:4', 'Seleucia'),
            ('salamis', 'Salamis: preaching in the synagogues', 'Acts 13:5', 'Salamis'),
            ('paphos', 'Paphos: Elymas and Sergius Paulus', 'Acts 13:6', 'Paphos'),
            ('perga', 'Perga: John returns to Jerusalem', 'Acts 13:13', 'Perga'),
            ('antioch-pisidia', 'Antioch in Pisidia: sermon in the synagogue', 'Acts 13:14', 'Antioch'),
            ('iconium', 'Iconium: a great multitude believe', 'Acts 14:1', 'Iconium'),
            ('lystra', 'Lystra: a lame man healed, Paul stoned', 'Acts 14:8', 'Lystra'),
            ('derbe', 'Derbe: many taught', 'Acts 14:20', 'Derbe'),
            ('lystra', 'Back to Lystra: confirming the disciples', 'Acts 14:21', 'Lystra'),
            ('iconium', 'Back to Iconium', 'Acts 14:21', 'Iconium'),
            ('antioch-pisidia', 'Back to Antioch: elders ordained in every church', 'Acts 14:23', 'elders'),
            ('perga', 'Perga: preaching the word', 'Acts 14:25', 'Perga'),
            ('attalia', 'Attalia: setting sail', 'Acts 14:25', 'Attalia'),
            ('antioch', 'Home to Antioch', 'Acts 14:26', 'Antioch')]},

 {'id': 'jacob', 'name': 'Jacob’s journeys', 'testament': 'OT', 'year': -1920, 'era': 'patriarchs', 'layer': 'patriarchs', 'date': 'c. 1930–1910 BC (from the biblical chronology; traditional)',
  'note': 'Jacob flees from Beer-sheba to his uncle Laban in Haran, dreaming at Bethel on the way, and returns twenty years later by Gilead, Mahanaim, Peniel and Succoth to Shechem, Bethel, the way to Ephrath and Hebron (Genesis 28–35).',
  'stops': [('beersheba', 'Beer-sheba: Jacob sets out toward Haran', 'Genesis 28:10', 'Beer-sheba'),
            ('bethel', 'Bethel: the ladder dream', 'Genesis 28:19', 'Beth-el'),
            ('haran', 'Haran: Laban’s household', 'Genesis 29:4', 'Haran'),
            ('gilead', 'Mount Gilead: Laban overtakes him', 'Genesis 31:25', 'Gilead', {'lat': 32.33, 'lng': 35.75, 'caption': 'illustrative; Scripture names only “the mount Gilead”', 'unc': True}),
            ('mahanaim', 'Mahanaim: the angels of God meet him', 'Genesis 32:2', 'Mahanaim'),
            ('penuel', 'Peniel: wrestling until daybreak', 'Genesis 32:30', 'Peniel'),
            ('succoth-jordan', 'Succoth: booths for his cattle', 'Genesis 33:17', 'Succoth'),
            ('shechem', 'Shalem, a city of Shechem (the Hebrew word shalem may also mean in peace)', 'Genesis 33:18', 'Shechem'),
            ('bethel', 'Bethel again: the altar El-beth-el', 'Genesis 35:7', 'El-beth-el'),
            ('bethlehem', 'The way to Ephrath (Beth-lehem): Rachel dies', 'Genesis 35:19', 'Beth-lehem'),
            ('hebron', 'Hebron: home to Isaac', 'Genesis 35:27', 'Hebron')]},
 {'id': 'joseph', 'name': 'Joseph into Egypt', 'testament': 'OT', 'year': -1890, 'era': 'patriarchs', 'layer': 'patriarchs', 'date': 'c. 1900–1875 BC (from the biblical chronology; traditional)',
  'note': 'Joseph is sent from Hebron to find his brothers, is sold at Dothan and taken to Egypt, and rises to rule; later Jacob’s family goes down by Beer-sheba to Goshen (Genesis 37–46).',
  'stops': [('hebron', 'Hebron: Jacob sends Joseph out', 'Genesis 37:14', 'Hebron'),
            ('shechem', 'Shechem: looking for his brothers', 'Genesis 37:14', 'Shechem'),
            ('dothan', 'Dothan: cast into a pit and sold', 'Genesis 37:17', 'Dothan'),
            ('egypt', 'Egypt: brought down as a slave', 'Genesis 37:28', 'Egypt'),
            ('egypt', 'Egypt: set over all the land', 'Genesis 41:41', 'Egypt'),
            ('hebron', 'Canaan (probably Hebron): the brothers bring word, Joseph is alive', 'Genesis 45:25', 'Canaan', {'unc': True}),
            ('beersheba', 'Beer-sheba: Jacob’s family sets out', 'Genesis 46:1', 'Beer-sheba'),
            ('goshen', 'Goshen: the family settles', 'Genesis 46:28', 'Goshen')]},
 {'id': 'elijah', 'name': 'Elijah', 'testament': 'OT', 'year': -860, 'era': 'kingdoms', 'layer': 'divided', 'date': 'c. 870–850 BC, common dating',
  'note': 'Elijah’s travels in the reigns of Ahab and Ahaziah, from Gilead to the brook Cherith, Zarephath, Carmel, Jezreel, Beer-sheba and Horeb, and from Gilgal by Beth-el and Jericho to his taking up beyond Jordan (1 Kings 17 – 2 Kings 2). Tishbe’s site is unknown, so he starts in Gilead.',
  'stops': [('gilead', 'Gilead: “Elijah the Tishbite” (Tishbe’s site unknown)', '1 Kings 17:1', 'Gilead', {'unc': True}),
            ('cherith', 'Brook Cherith: fed by ravens (location uncertain)', '1 Kings 17:3', 'Cherith'),
            ('zarephath', 'Zarephath: the widow’s meal and oil', '1 Kings 17:10', 'Zarephath'),
            ('carmel', 'Mount Carmel: “the fire of the LORD fell”', '1 Kings 18:38', 'the fire of the LORD fell'),
            ('jezreel', 'Jezreel: running before Ahab', '1 Kings 18:46', 'Jezreel'),
            ('beersheba', 'Beer-sheba: fleeing Jezebel', '1 Kings 19:3', 'Beer-sheba'),
            ('sinai', 'Horeb, the mount of God (traditionally Sinai; location debated)', '1 Kings 19:8', 'Horeb', {'unc': True}),
            ('gilgal', 'Gilgal: Elijah and Elisha set out (which Gilgal is uncertain)', '2 Kings 2:1', 'Gilgal', {'unc': True, 'caption': 'they “went down to Beth-el” (2:2), so probably not the Gilgal by Jericho shown here', 'break': True}),
            ('bethel', 'Beth-el: the sons of the prophets', '2 Kings 2:2', 'Beth-el'),
            ('jericho', 'Jericho', '2 Kings 2:4', 'Jericho'),
            ('jordan', 'Over Jordan: taken up by a whirlwind into heaven', '2 Kings 2:11', 'whirlwind', {'lat': 31.84, 'lng': 35.58, 'caption': 'east of the river: “they two went over on dry ground” (2:8); exact spot not stated', 'unc': True})]},
 {'id': 'jonah', 'name': 'Jonah', 'testament': 'OT', 'year': -760, 'era': 'prophets', 'layer': 'assyria', 'date': 'c. 780–750 BC (reign of Jeroboam II), common dating',
  'note': 'Jonah, of Gath-hepher, flees from Joppa toward Tarshish, is cast into the sea, and finally preaches in Nineveh. Where the storm struck and where he came ashore are not stated; the sea stop is only illustrative.',
  'stops': [('gath-hepher', 'Gath-hepher: Jonah’s home', '2 Kings 14:25', 'Gath-hepher'),
            ('joppa', 'Joppa: a ship going to Tarshish', 'Jonah 1:3', 'Joppa'),
            (None, 'At sea, bound for Tarshish: cast into the sea (place not stated)', 'Jonah 1:15', 'sea', {'lat': 32.6, 'lng': 33.2, 'name': 'At sea toward Tarshish', 'unc': True}),
            ('nineveh', 'Nineveh: “yet forty days”', 'Jonah 3:4', 'Yet forty days')]},
 {'id': 'exile', 'name': 'The exile to Babylon', 'testament': 'OT', 'year': -586, 'era': 'prophets', 'layer': 'babylonia', 'date': '586 BC (some date it 587), common dating',
  'note': 'Nebuchadnezzar besieges Jerusalem; King Zedekiah flees, is taken in the plains of Jericho, judged at Riblah and carried to Babylon, and the house of the LORD is burned (2 Kings 25). Earlier deportations (Daniel 1:1; 2 Kings 24:15, Jehoiachin) are not drawn. Lines are straight; the real road from Riblah to Babylon followed the Euphrates.',
  'stops': [('jerusalem', 'Jerusalem: the siege begins', '2 Kings 25:1', 'Jerusalem'),
            ('jericho', 'Plains of Jericho: Zedekiah overtaken', '2 Kings 25:5', 'Jericho'),
            ('riblah', 'Riblah: judgment before the king of Babylon', '2 Kings 25:6', 'Riblah'),
            ('babylon', 'Babylon: Zedekiah carried away in fetters', '2 Kings 25:7', 'Babylon'),
            ('babylon', 'Babylon: Jehoiachin released from prison', '2 Kings 25:27', 'Babylon')]},
 {'id': 'return', 'name': 'The return from exile', 'testament': 'OT', 'year': -500, 'era': 'prophets', 'layer': 'persia', 'date': 'c. 538–445 BC, common dating',
  'note': 'Three separate returns (no line is drawn between them): Zerubbabel’s company and the rebuilt temple, Ezra’s company, and Nehemiah from Shushan to rebuild the wall (Ezra 1–8, Nehemiah 1–6).',
  'stops': [('babylon', 'Babylon: Zerubbabel’s company returns (c. 538 BC)', 'Ezra 2:1', 'Babylon'),
            ('jerusalem', 'Jerusalem: the house of God begun', 'Ezra 3:8', 'Jerusalem'),
            ('babylon', 'Babylon: Ezra goes up (c. 458 BC)', 'Ezra 7:9', 'Babylon', {'break': True}),
            ('jerusalem', 'Jerusalem: Ezra’s company arrives', 'Ezra 8:32', 'Jerusalem'),
            ('susa', 'Shushan the palace: Nehemiah hears the news (c. 445 BC)', 'Nehemiah 1:1', 'Shushan', {'break': True}),
            ('jerusalem', 'Jerusalem: Nehemiah arrives', 'Nehemiah 2:11', 'Jerusalem'),
            ('jerusalem', 'Jerusalem: the wall finished', 'Nehemiah 6:15', 'wall')]},
 {'id': 'jesus', 'name': 'The life and ministry of Jesus', 'testament': 'NT', 'year': 28, 'era': 'nt', 'layer': 'rome', 'date': 'c. 5 BC – AD 30 or 33, common dating',
  'note': 'A simplified order of key places, harmonized from the four Gospels. This is a reconstruction: the Gospels arrange events differently. For example, stops 1–3 follow Matthew 2, while Luke 2:39 has the family return straight to Nazareth. The baptism site, Golgotha and Emmaus are uncertain.',
  'stops': [('bethlehem', 'Bethlehem: born in the days of Herod', 'Matthew 2:1', 'Bethlehem'),
            ('egypt', 'Egypt: the flight from Herod', 'Matthew 2:14', 'Egypt'),
            ('nazareth', 'Nazareth: brought up there', 'Matthew 2:23', 'Nazareth'),
            ('jordan', 'Jordan: baptized by John (site uncertain; John 1:28 names “Bethabara beyond Jordan”)', 'Matthew 3:13', 'Jordan', {'unc': True, 'also': ['John 1:28']}),
            ('cana', 'Cana: water made wine (probably Khirbet Qana; Kafr Kanna is the traditional site)', 'John 2:1', 'Cana', {'unc': True}),
            ('capernaum', 'Capernaum: his own city', 'Matthew 4:13', 'Capernaum'),
            ('galilee', 'Sea of Galilee: calling the fishermen', 'Matthew 4:18', 'Galilee'),
            ('caesarea-philippi', 'Caesarea Philippi: “Whom do men say that I the Son of man am?”', 'Matthew 16:13', 'Caesarea Philippi'),
            ('jericho', 'Jericho: Zacchaeus', 'Luke 19:1', 'Jericho'),
            ('bethany', 'Bethany: supper six days before the passover', 'John 12:1', 'Bethany'),
            ('jerusalem', 'Jerusalem: the last week', 'Matthew 21:10', 'Jerusalem'),
            ('gethsemane', 'Gethsemane: prayer and betrayal', 'Matthew 26:36', 'Gethsemane'),
            ('golgotha', 'Golgotha: the crucifixion (traditional site; location debated)', 'John 19:17', 'Golgotha', {'unc': True}),
            ('golgotha', 'The garden sepulchre: “He is not here: for he is risen”', 'Matthew 28:6', 'risen', {'unc': True, 'caption': 'John 19:41: “in the place where he was crucified there was a garden; and in the garden a new sepulchre”'}),
            ('emmaus', 'Emmaus road: the risen Jesus (site uncertain)', 'Luke 24:13', 'Emmaus'),
            ('olives', 'Mount of Olives, toward Bethany: carried up into heaven (Luke 24:50–51; Acts 1:12)', 'Luke 24:51', 'carried up into heaven')]},
 {'id': 'paul2', 'name': 'Paul’s second missionary journey', 'testament': 'NT', 'year': 50, 'era': 'nt', 'layer': 'rome', 'date': 'c. AD 49–52, common dating',
  'note': 'Paul and Silas revisit the churches, cross into Europe after the vision at Troas, and go on through Macedonia to Athens and Corinth (Acts 15:36 – 18:22). Regions are shown as single points; land routes are simplified.',
  'stops': [('antioch', 'Antioch: Paul chooses Silas and departs', 'Acts 15:40', 'Silas'),
            ('cilicia', 'Syria and Cilicia: confirming the churches', 'Acts 15:41', 'Cilicia'),
            ('derbe', 'Derbe', 'Acts 16:1', 'Derbe'),
            ('lystra', 'Lystra: Paul takes Timotheus with him (Acts 16:1–3)', 'Acts 16:1', 'Lystra'),
            ('phrygia', 'Phrygia and Galatia (route not stated)', 'Acts 16:6', 'Phrygia', {'unc': True}),
            ('mysia', 'Mysia: not suffered to go into Bithynia', 'Acts 16:7', 'Mysia'),
            ('troas', 'Troas: the man of Macedonia', 'Acts 16:8', 'Troas'),
            ('samothrace', 'Samothracia', 'Acts 16:11', 'Samothracia'),
            ('neapolis', 'Neapolis: landing in Europe', 'Acts 16:11', 'Neapolis'),
            ('philippi', 'Philippi: the chief city of that part of Macedonia', 'Acts 16:12', 'Philippi'),
            ('philippi', 'Philippi: Lydia “was baptized, and her household”; the jailer “was baptized, he and all his”', 'Acts 16:15', 'was baptized, and her household', {'also': ['Acts 16:33']}),
            ('amphipolis', 'Amphipolis', 'Acts 17:1', 'Amphipolis'),
            ('apollonia', 'Apollonia', 'Acts 17:1', 'Apollonia'),
            ('thessalonica', 'Thessalonica: three sabbath days', 'Acts 17:1', 'Thessalonica'),
            ('berea', 'Berea: searching the scriptures', 'Acts 17:10', 'Berea'),
            ('athens', 'Athens: Mars’ hill', 'Acts 17:15', 'Athens'),
            ('corinth', 'Corinth: eighteen months', 'Acts 18:1', 'Corinth'),
            ('cenchreae', 'Cenchrea: a vow', 'Acts 18:18', 'Cenchrea'),
            ('ephesus', 'Ephesus: a short stay', 'Acts 18:19', 'Ephesus'),
            ('caesarea', 'Caesarea: landing', 'Acts 18:22', 'Cæsarea'),
            ('jerusalem', '“gone up”: probably Jerusalem, saluting the church', 'Acts 18:22', 'gone up', {'unc': True}),
            ('antioch', 'Antioch: home', 'Acts 18:22', 'Antioch')]},
 {'id': 'paul3', 'name': 'Paul’s third missionary journey', 'testament': 'NT', 'year': 54, 'era': 'nt', 'layer': 'rome', 'date': 'c. AD 53–57, common dating',
  'note': 'From Antioch through Galatia and Phrygia to Ephesus, on to Macedonia and Greece, then by sea along the Aegean and the coast to Jerusalem (Acts 18:23 – 21:17). “Greece” is shown at Corinth, which is probable but not stated.',
  'stops': [('antioch', 'Antioch: setting out again', 'Acts 18:23', 'departed'),
            ('galatia', 'Galatia and Phrygia (route not stated)', 'Acts 18:23', 'Galatia', {'unc': True}),
            ('phrygia', 'Phrygia: strengthening all the disciples', 'Acts 18:23', 'Phrygia', {'unc': True}),
            ('ephesus', 'Ephesus: two years; the uproar', 'Acts 19:1', 'Ephesus'),
            ('ephesus', 'Ephesus: “they were baptized in the name of the Lord Jesus”; “the Holy Ghost came on them”', 'Acts 19:5', 'baptized in the name of the Lord Jesus', {'also': ['Acts 19:6']}),
            ('macedonia', 'Macedonia (cities not named)', 'Acts 20:1', 'Macedonia', {'lat': 40.9, 'lng': 23.5, 'caption': 'illustrative point near Philippi and Thessalonica', 'unc': True}),
            ('corinth', 'Greece: three months (probably Corinth)', 'Acts 20:2', 'Greece', {'unc': True}),
            ('philippi', 'Philippi: after the days of unleavened bread', 'Acts 20:6', 'Philippi'),
            ('troas', 'Troas: Eutychus', 'Acts 20:6', 'Troas'),
            ('assos', 'Assos: Paul goes on foot', 'Acts 20:13', 'Assos'),
            ('mitylene', 'Mitylene', 'Acts 20:14', 'Mitylene'),
            ('chios', 'Over against Chios', 'Acts 20:15', 'Chios'),
            ('samos', 'Samos', 'Acts 20:15', 'Samos'),
            ('trogyllium', 'Trogyllium', 'Acts 20:15', 'Trogyllium'),
            ('miletus', 'Miletus: farewell to the Ephesian elders', 'Acts 20:15', 'Miletus'),
            ('cos', 'Coos', 'Acts 21:1', 'Coos'),
            ('rhodes', 'Rhodes', 'Acts 21:1', 'Rhodes'),
            ('patara', 'Patara: a ship to Phenicia', 'Acts 21:1', 'Patara'),
            ('tyre', 'Tyre: seven days', 'Acts 21:3', 'Tyre'),
            ('ptolemais', 'Ptolemais', 'Acts 21:7', 'Ptolemais'),
            ('caesarea', 'Caesarea: Philip’s house; Agabus', 'Acts 21:8', 'Cæsarea'),
            ('jerusalem', 'Jerusalem: received gladly', 'Acts 21:17', 'Jerusalem')]},
 {'id': 'rome', 'name': 'Paul’s voyage to Rome', 'testament': 'NT', 'year': 60, 'era': 'nt', 'layer': 'rome', 'date': 'c. AD 59–60, common dating',
  'note': 'Paul, a prisoner, sails from Caesarea, is shipwrecked on Melita after a long storm, and reaches Rome (Acts 27–28). The ship’s drift between Clauda and Melita is not known; the shipwreck is traditionally placed at St Paul’s Bay, Malta.',
  'stops': [('caesarea', 'Caesarea: Paul kept as a prisoner; a ship of Adramyttium (Acts 27:1–2)', 'Acts 25:4', 'Cæsarea'),
            ('sidon', 'Sidon: Julius lets Paul visit friends', 'Acts 27:3', 'Sidon'),
            ('myra', 'Myra: a ship of Alexandria', 'Acts 27:5', 'Myra'),
            ('cnidus', 'Over against Cnidus', 'Acts 27:7', 'Cnidus'),
            ('fair-havens', 'The fair havens: Paul’s warning', 'Acts 27:8', 'fair havens'),
            ('clauda', 'Clauda: running under the island in the storm', 'Acts 27:16', 'Clauda'),
            ('malta', 'Melita (usually identified with Malta): shipwreck and the viper', 'Acts 28:1', 'Melita', {'unc': True}),
            ('syracuse', 'Syracuse: three days', 'Acts 28:12', 'Syracuse'),
            ('rhegium', 'Rhegium', 'Acts 28:13', 'Rhegium'),
            ('puteoli', 'Puteoli: brethren found', 'Acts 28:13', 'Puteoli'),
            ('appii-forum', 'Appii forum: met by the brethren', 'Acts 28:15', 'Appii forum'),
            ('three-taverns', 'The three taverns: “he thanked God”', 'Acts 28:15', 'three taverns'),
            ('rome', 'Rome: two whole years in his own hired house', 'Acts 28:30', 'two whole years')]},
]
# Sea legs (v0.4, round 6): (journey, from place, to place) -> KJV verse that states the leg was by ship.
# Every other leg is drawn as land (or "uncertain" when either end is uncertain). The verse must contain a sailing word.
SEA = {('paul1', 'seleucia', 'salamis'): 'Acts 13:4', ('paul1', 'paphos', 'perga'): 'Acts 13:13', ('paul1', 'attalia', 'antioch'): 'Acts 14:26',
 ('paul2', 'troas', 'samothrace'): 'Acts 16:11', ('paul2', 'samothrace', 'neapolis'): 'Acts 16:11', ('paul2', 'cenchreae', 'ephesus'): 'Acts 18:18',
 ('paul2', 'ephesus', 'caesarea'): 'Acts 18:21',
 ('paul3', 'philippi', 'troas'): 'Acts 20:6', ('paul3', 'assos', 'mitylene'): 'Acts 20:13', ('paul3', 'mitylene', 'chios'): 'Acts 20:15',
 ('paul3', 'chios', 'samos'): 'Acts 20:15', ('paul3', 'samos', 'trogyllium'): 'Acts 20:15', ('paul3', 'trogyllium', 'miletus'): 'Acts 20:15',
 ('paul3', 'miletus', 'cos'): 'Acts 21:1', ('paul3', 'cos', 'rhodes'): 'Acts 21:1', ('paul3', 'rhodes', 'patara'): 'Acts 21:1',
 ('paul3', 'patara', 'tyre'): 'Acts 21:3', ('paul3', 'tyre', 'ptolemais'): 'Acts 21:7',
 ('rome', 'caesarea', 'sidon'): 'Acts 27:2', ('rome', 'sidon', 'myra'): 'Acts 27:4', ('rome', 'myra', 'cnidus'): 'Acts 27:7',
 ('rome', 'cnidus', 'fair-havens'): 'Acts 27:7', ('rome', 'fair-havens', 'clauda'): 'Acts 27:13', ('rome', 'clauda', 'malta'): 'Acts 27:27',
 ('rome', 'malta', 'syracuse'): 'Acts 28:11', ('rome', 'syracuse', 'rhegium'): 'Acts 28:13', ('rome', 'rhegium', 'puteoli'): 'Acts 28:13',
 ('jonah', 'joppa', None): 'Jonah 1:3'}
SAIL = re.compile(r'\b(sail\w*|ship\w*|loos\w+|launched|course|sea|Adria|wind)\b')
used_sea = set()
def quote_in(qt, verse):
    """A quotation is verbatim if it appears in the verse exactly, or with only its first letter's case changed
    (the usual quoting convention: "yet forty days" for KJV "Yet forty days"). Nothing else is tolerated."""
    return bool(qt) and (qt in verse or (qt[0].swapcase() + qt[1:]) in verse)

journeys = []
for j in J:
    stops = []
    for st in j['stops']:
        pid, title, ref, kw = st[:4]; ex = st[4] if len(st) > 4 else {}
        b, cv = parse_ref(ref); t = K.get((b, cv)) or ''
        ok = kw in t and (pid in byid or (pid is None and 'lat' in ex))
        if not ok: bad += 1
        print(('OK  ' if ok else 'FAIL'), j['id'], ref.ljust(18), pid, t[:80])
        p = byid.get(pid) or ex
        lvl = (byid[pid].get('conf') or {}).get('level', 'high') if pid in byid else 'low'
        unc = bool(ex.get('unc')) or lvl == 'low'
        stop = {'place': pid, 'name': p.get('name') if pid is None else p['name'], 'title': title, 'ref': ref, 'text': t,
                'lat': ex.get('lat', p['lat']), 'lng': ex.get('lng', p['lng']), 'unc': unc,
                'certainty': 'uncertain' if unc else ex.get('certainty') or ('probable' if lvl == 'medium' else 'secure')}
        if ex.get('caption'): stop['caption'] = ex['caption']
        if ex.get('also'):   # further verses shown with the stop, verbatim KJV
            stop['also'] = [{'ref': r, 'text': K.get(parse_ref(r)) or ''} for r in ex['also']]
            for a_ in stop['also']:
                if not a_['text']: bad += 1; print('ALSO REF MISSING', j['id'], a_['ref'])
        # quotations in a stop title should be verbatim in the cited verse or its "also" verses
        for qt in re.findall(r'“([^”]+)”', title):
            if not any(quote_in(qt, v) for v in [t] + [a_['text'] for a_ in stop.get('also', [])]):
                bad += 1; print('TITLE QUOTE NOT IN VERSE', j['id'], ref, qt)   # strict for every stop since v0.4.2 (no exceptions)
        if ex.get('break'): stop['breakBefore'] = True     # no line is drawn into this stop (separate trip)
        stops.append(stop)
    for k in range(1, len(stops)):
        key = (j['id'], stops[k - 1]['place'], stops[k]['place'])
        if key in SEA:
            vr = SEA[key]; vt = K.get(parse_ref(vr)) or ''
            if not SAIL.search(vt): bad += 1; print('SEA LEG NOT SUPPORTED', key, vr, vt[:80])
            stops[k]['via'] = 'sea'; stops[k]['viaRef'] = vr; used_sea.add(key)
    jj = {**{k: v for k, v in j.items() if k != 'stops'}, 'stops': stops}
    # v0.4.1 (Valentin): the apostles' journeys are emphasized in the New Testament era. Derived, not asserted:
    # a journey is "apostolic" when every stop cites the Acts of the Apostles.
    if all(st['ref'].startswith('Acts ') for st in stops): jj['apostles'] = True
    journeys.append(jj)
for key in set(SEA) - used_sea: bad += 1; print('SEA LEG UNUSED', key)
# v0.4: "judges" era tag (Joshua, Judges, Ruth) derived from each place's KJV mentions; era list gains Judges and Between the Testaments
JBOOKS = ('Joshua', 'Judges', 'Ruth'); ORDER = ['patriarchs', 'exodus', 'judges', 'kingdoms', 'prophets', 'nt']
for l in loc['locations']:
    vs = json.loads((mdir / f"{l['id']}.json").read_text())['groups'][0]['verses']
    n = sum(1 for r, _ in vs if r.rsplit(' ', 1)[0] in JBOOKS)
    qs = any(r.rsplit(' ', 1)[0] in JBOOKS for r in l['verses'])
    if n >= 5 or (n >= 2 and n / max(1, len(vs)) >= 0.1) or qs:
        if 'judges' not in l['eras']: l['eras'] = sorted(l['eras'] + ['judges'], key=ORDER.index)
loc['eras'] = [{'id': 'patriarchs', 'label': 'Patriarchs'}, {'id': 'exodus', 'label': 'Exodus'}, {'id': 'judges', 'label': 'Judges'},
               {'id': 'kingdoms', 'label': 'Kingdoms'}, {'id': 'prophets', 'label': 'Prophets'}, {'id': 'between', 'label': 'Between the Testaments'},
               {'id': 'nt', 'label': 'New Testament'}]
for l in loc['locations']:
    m = re.fullmatch(r'Identified with ([^,;]+)', l['site'])
    if m and l['kind'] in ('region', 'water') and m.group(1).split(' (')[0].replace(' River', '') in l['name']:
        l['site'] = ('The whole river; the pin marks a representative point on it, not a single site' if l['kind'] == 'water'
                     else 'The whole region (no single site); the pin marks a representative point')
ACTS_NOTE = {
 'jerusalem': ' At Pentecost “they were all filled with the Holy Ghost, and began to speak with other tongues” (Acts 2:4), and Peter said, “Repent, and be baptized every one of you in the name of Jesus Christ for the remission of sins, and ye shall receive the gift of the Holy Ghost” (Acts 2:38).',
 'samaria': ' When they believed Philip, “they were baptized, both men and women” (Acts 8:12); “only they were baptized in the name of the Lord Jesus” (8:16). Peter and John came down, and “then laid they their hands on them, and they received the Holy Ghost” (8:17).',
 'caesarea': ' While Peter spoke, “the Holy Ghost fell on all them which heard the word” (Acts 10:44); “they heard them speak with tongues” (10:46), and he “commanded them to be baptized in the name of the Lord” (10:48).',
 'ephesus': ' Paul found disciples who knew only John’s baptism (Acts 19:3); “they were baptized in the name of the Lord Jesus” (19:5), and “the Holy Ghost came on them; and they spake with tongues, and prophesied” (19:6).',
}
for pid, note in ACTS_NOTE.items():
    l = byid[pid]
    if note.strip() not in l['description']: l['description'] = l['description'].rstrip() + note
    # verbatim check: each quotation must appear in the verse cited right after it (chapter carried over from the last full ref)
    book_ch = None
    for qt, rf in re.findall(r'“([^”]+)”\s*\(((?:Acts )?\d+:\d+)\)', note):
        if rf.startswith('Acts '): book_ch = rf.split(':')[0]
        else: rf = 'Acts ' + rf
        if not quote_in(qt, K.get(parse_ref(rf)) or ''): bad += 1; print('ACTS NOTE QUOTE NOT VERBATIM', pid, rf, qt)
    if len(l['description']) > 460: bad += 1; print('DESCRIPTION TOO LONG', pid, len(l['description']))
loc['journeys'] = journeys
(ROOT / 'data/locations.json').write_text(json.dumps(loc, ensure_ascii=False, indent=1))
L = loc['locations']
print(f"\n{len(L)} places ({len(new)} new); low confidence: {sum(1 for l in L if l.get('conf', {}).get('level') == 'low')}; "
      f"medium: {sum(1 for l in L if l.get('conf', {}).get('level') == 'medium')}; problems: {bad}")
for l in new: print(f"  {l['id']:<18} {l['mentions']:>4}  {l['conf']['level']:<6} {','.join(l['eras']):<32} {l['layer']}")
sys.exit(1 if bad else 0)
