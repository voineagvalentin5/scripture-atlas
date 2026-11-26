"""Scripture Atlas v0.4 extras: History / People / Sources data for every place.

Runs after build_data.py and build_v3.py. Everything is *derived* from data already in the
repo (the KJV concordance in data/mentions/*.json and OpenBible.info's ancient.jsonl) -
nothing is written by hand except the list of personal names to look for.

- history: verse counts per part of the Bible, first and last mention (canon order)
- people:  biblical figures *named in the same KJV verse* as the place, with refs
- sources: OpenBible.info id + confidence, modern site line, coordinates
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOC = json.loads((ROOT / 'data/locations.json').read_text())
BOOKS = LOC['books']
BI = {b: i for i, b in enumerate(BOOKS)}
SECTIONS = [('Law', 'Genesis', 'Deuteronomy'), ('History', 'Joshua', 'Esther'), ('Poetry & Wisdom', 'Job', 'Song of Solomon'),
            ('Prophets', 'Isaiah', 'Malachi'), ('Gospels', 'Matthew', 'John'), ('Acts', 'Acts', 'Acts'),
            ('Letters', 'Romans', 'Jude'), ('Revelation', 'Revelation', 'Revelation')]
NT0 = BI['Matthew']

# (display name, KJV spellings, scope, note). scope: OT / NT / both. Names that are also tribes,
# nations or places (Israel, Judah, Levi, Ephraim, Benjamin, Manasseh, Edom, Ham, Enoch …) are left out.
SHARED = 'several people share this name; the verse may refer to any of them'
PEOPLE = [
 ('Adam', ['Adam'], 'OT', ''), ('Eve', ['Eve'], 'both', ''), ('Cain', ['Cain'], 'both', ''), ('Abel', ['Abel'], 'both', ''),
 ('Noah', ['Noah', 'Noe'], 'both', ''), ('Shem', ['Shem'], 'OT', ''), ('Japheth', ['Japheth'], 'OT', ''), ('Nimrod', ['Nimrod'], 'OT', ''),
 ('Terah', ['Terah'], 'OT', ''), ('Abraham', ['Abraham', 'Abram'], 'both', ''), ('Sarah', ['Sarah', 'Sarai', 'Sara'], 'both', ''),
 ('Hagar', ['Hagar', 'Agar'], 'both', ''), ('Ishmael', ['Ishmael'], 'OT', SHARED), ('Lot', ['Lot'], 'both', ''), ('Isaac', ['Isaac'], 'both', ''),
 ('Rebekah', ['Rebekah', 'Rebecca'], 'both', ''), ('Esau', ['Esau'], 'both', ''), ('Jacob', ['Jacob'], 'both', ''),
 ('Rachel', ['Rachel', 'Rahel'], 'both', ''), ('Leah', ['Leah'], 'OT', ''), ('Laban', ['Laban'], 'OT', ''),
 ('Joseph (son of Jacob)', ['Joseph'], 'OT', ''), ('Reuben', ['Reuben'], 'OT', 'also the tribe named after him'),
 ('Pharaoh (royal title)', ['Pharaoh'], 'both', 'a title borne by several kings of Egypt'),
 ('Moses', ['Moses'], 'both', ''), ('Aaron', ['Aaron'], 'both', ''), ('Miriam', ['Miriam'], 'OT', ''), ('Jethro', ['Jethro'], 'OT', ''),
 ('Balaam', ['Balaam'], 'both', ''), ('Balak', ['Balak', 'Balac'], 'both', ''), ('Joshua', ['Joshua'], 'OT', SHARED), ('Caleb', ['Caleb'], 'OT', ''),
 ('Rahab', ['Rahab'], 'both', ''), ('Achan', ['Achan'], 'OT', ''), ('Deborah', ['Deborah'], 'OT', SHARED), ('Barak', ['Barak'], 'both', ''),
 ('Gideon', ['Gideon', 'Jerubbaal', 'Gedeon'], 'both', ''), ('Jephthah', ['Jephthah', 'Jephthae'], 'both', ''), ('Samson', ['Samson', 'Sampson'], 'both', ''),
 ('Delilah', ['Delilah'], 'OT', ''), ('Ruth', ['Ruth'], 'OT', ''), ('Naomi', ['Naomi'], 'OT', ''), ('Boaz', ['Boaz', 'Booz'], 'both', ''),
 ('Eli (priest)', ['Eli'], 'OT', ''), ('Hannah', ['Hannah'], 'OT', ''), ('Samuel', ['Samuel'], 'both', ''), ('Saul (king)', ['Saul'], 'OT', ''),
 ('Jonathan', ['Jonathan'], 'OT', SHARED), ('David', ['David'], 'both', ''), ('Goliath', ['Goliath'], 'OT', ''), ('Abner', ['Abner'], 'OT', ''),
 ('Joab', ['Joab'], 'OT', ''), ('Absalom', ['Absalom'], 'OT', ''), ('Bathsheba', ['Bathsheba'], 'OT', ''), ('Nathan', ['Nathan'], 'OT', SHARED),
 ('Solomon', ['Solomon'], 'both', ''), ('Hiram', ['Hiram', 'Huram'], 'OT', ''), ('Rehoboam', ['Rehoboam'], 'OT', ''), ('Jeroboam', ['Jeroboam'], 'OT', SHARED),
 ('Omri', ['Omri'], 'OT', ''), ('Ahab', ['Ahab'], 'OT', ''), ('Jezebel', ['Jezebel'], 'both', ''), ('Elijah', ['Elijah', 'Elias'], 'both', ''),
 ('Elisha', ['Elisha', 'Eliseus'], 'both', ''), ('Naaman', ['Naaman'], 'both', ''), ('Jehu', ['Jehu'], 'OT', SHARED),
 ('Jehoshaphat', ['Jehoshaphat'], 'OT', ''), ('Hezekiah', ['Hezekiah', 'Ezekias'], 'both', ''), ('Isaiah', ['Isaiah', 'Esaias'], 'both', ''),
 ('Sennacherib', ['Sennacherib'], 'OT', ''), ('Tiglath-pileser', ['Tiglath-pileser', 'Tilgath-pilneser'], 'OT', ''), ('Shalmaneser', ['Shalmaneser'], 'OT', ''),
 ('Josiah', ['Josiah', 'Josias'], 'both', ''), ('Jeremiah', ['Jeremiah', 'Jeremy', 'Jeremias'], 'both', ''),
 ('Nebuchadnezzar', ['Nebuchadnezzar', 'Nebuchadrezzar'], 'OT', ''), ('Zedekiah', ['Zedekiah'], 'OT', ''),
 ('Jehoiachin', ['Jehoiachin', 'Jeconiah', 'Coniah', 'Jechonias'], 'both', ''), ('Daniel', ['Daniel'], 'both', ''),
 ('Shadrach, Meshach and Abed-nego', ['Shadrach', 'Meshach', 'Abed-nego'], 'OT', ''), ('Belshazzar', ['Belshazzar'], 'OT', ''),
 ('Darius', ['Darius'], 'OT', SHARED), ('Cyrus', ['Cyrus'], 'OT', ''), ('Ezekiel', ['Ezekiel'], 'OT', ''), ('Ezra', ['Ezra'], 'OT', ''),
 ('Nehemiah', ['Nehemiah'], 'OT', ''), ('Zerubbabel', ['Zerubbabel', 'Zorobabel'], 'both', ''), ('Esther', ['Esther'], 'OT', ''),
 ('Mordecai', ['Mordecai'], 'OT', ''), ('Haman', ['Haman'], 'OT', ''), ('Ahasuerus', ['Ahasuerus'], 'OT', ''), ('Artaxerxes', ['Artaxerxes'], 'OT', ''),
 ('Jonah', ['Jonah', 'Jonas'], 'both', ''), ('Job', ['Job'], 'both', ''), ('Amos', ['Amos'], 'OT', ''), ('Hosea', ['Hosea'], 'OT', ''),
 ('Jesus', ['Jesus'], 'NT', ''), ('John', ['John'], 'NT', 'John the Baptist and the apostle John are not distinguished'),
 ('Mary', ['Mary'], 'NT', SHARED), ('Joseph (NT)', ['Joseph'], 'NT', SHARED), ('Peter', ['Peter', 'Cephas'], 'NT', ''),
 ('Andrew', ['Andrew'], 'NT', ''), ('James', ['James'], 'NT', SHARED), ('Philip', ['Philip'], 'NT', SHARED), ('Thomas', ['Thomas'], 'NT', ''),
 ('Matthew', ['Matthew'], 'NT', ''), ('Judas', ['Judas'], 'NT', SHARED), ('Nathanael', ['Nathanael'], 'NT', ''), ('Nicodemus', ['Nicodemus'], 'NT', ''),
 ('Lazarus', ['Lazarus'], 'NT', SHARED), ('Martha', ['Martha'], 'NT', ''), ('Zacchaeus', ['Zacchæus', 'Zacchaeus'], 'NT', ''),
 ('Herod', ['Herod'], 'NT', SHARED), ('Pilate', ['Pilate'], 'NT', ''), ('Caiaphas', ['Caiaphas'], 'NT', ''), ('Annas', ['Annas'], 'NT', ''),
 ('Zacharias', ['Zacharias'], 'NT', SHARED), ('Elisabeth', ['Elisabeth'], 'NT', ''),
 ('Paul (Saul of Tarsus)', ['Paul', 'Saul'], 'NT', ''), ('Barnabas', ['Barnabas'], 'NT', ''), ('Silas', ['Silas', 'Silvanus'], 'NT', ''),
 ('Timothy', ['Timothy', 'Timotheus'], 'NT', ''), ('Titus', ['Titus'], 'NT', ''), ('Mark (John Mark)', ['Mark', 'Marcus'], 'NT', ''),
 ('Luke', ['Luke', 'Lucas'], 'NT', ''), ('Stephen', ['Stephen'], 'NT', ''), ('Cornelius', ['Cornelius'], 'NT', ''), ('Lydia', ['Lydia'], 'NT', ''),
 ('Aquila', ['Aquila'], 'NT', ''), ('Priscilla', ['Priscilla', 'Prisca'], 'NT', ''), ('Apollos', ['Apollos'], 'NT', ''),
 ('Agrippa', ['Agrippa'], 'NT', ''), ('Festus', ['Festus'], 'NT', ''), ('Felix', ['Felix'], 'NT', ''), ('Gallio', ['Gallio'], 'NT', ''),
 ('Tabitha (Dorcas)', ['Tabitha', 'Dorcas'], 'NT', ''), ('Ananias', ['Ananias'], 'NT', SHARED), ('Sergius Paulus', ['Sergius'], 'NT', ''),
 ('Elymas', ['Elymas', 'Bar-jesus'], 'NT', ''), ('Gamaliel', ['Gamaliel'], 'NT', ''), ('Onesimus', ['Onesimus'], 'NT', ''),
 ('Tychicus', ['Tychicus'], 'NT', ''), ('Trophimus', ['Trophimus'], 'NT', ''), ('Erastus', ['Erastus'], 'NT', ''), ('Demetrius', ['Demetrius'], 'NT', SHARED),
]
WB = r'(?<![A-Za-zÀ-ÿæÆ\-])(?:%s)(?![A-Za-zÀ-ÿæÆ\-])'
PRX = [(n, re.compile(WB % '|'.join(map(re.escape, sp))), sc, note) for n, sp, sc, note in PEOPLE]

# OpenBible ids for the 25 original places (which predate the OpenBible import)
ANC = {}
for line in (ROOT / 'tools/sources/obgeo/data/ancient.jsonl').read_text().splitlines():
    a = json.loads(line); ANC[a['id']] = a
BYF = {a['friendly_id']: a for a in ANC.values()}
ORIG_OB = {'jerusalem': 'Jerusalem', 'babylon': 'Babylon', 'rome': 'Rome', 'sinai': 'Mount Sinai', 'nineveh': 'Nineveh', 'ur': 'Ur',
           'athens': 'Athens', 'ephesus': 'Ephesus', 'galilee': 'Sea of Galilee', 'bethlehem': 'Bethlehem 1', 'damascus': 'Damascus',
           'antioch': 'Antioch 1', 'corinth': 'Corinth', 'nazareth': 'Nazareth', 'samaria': 'Samaria 1', 'haran': 'Haran',
           'susa': 'Susa', 'tarsus': 'Tarsus', 'jericho': 'Jericho', 'patmos': 'Patmos', 'hebron': 'Hebron 1', 'bethel': 'Bethel 1',
           'goshen': 'Goshen 1', 'carmel': 'Mount Carmel', 'ararat': 'Ararat'}

def conf(a):
    ids = a.get('identifications') or []
    sc = max([i['score'].get('time_total', 0) for i in ids] or [0])
    return {'score': sc, 'level': 'high' if sc >= 800 else 'medium' if sc >= 500 else 'low'}

book = lambda ref: re.sub(r'\s+\d+:\d+$', '', ref)
def key(ref):
    m = re.match(r'^(.*\S)\s+(\d+):(\d+)$', ref); return (BI[m[1]], int(m[2]), int(m[3]))

bad = 0; summary = []
for loc in LOC['locations']:
    p = ROOT / f'data/mentions/{loc["id"]}.json'; d = json.loads(p.read_text())
    main = d['groups'][0]['verses']
    # same-place verses: main group + alias groups ("another name…"/"probably…"); not separate related terms
    same = {}
    for g in d['groups']:
        if g['id'] == 'main' or 'another name' in (g.get('note') or '') or 'probably' in (g.get('note') or ''):
            for ref, t in g['verses']: same.setdefault(ref, t)
    refs = sorted(same, key=key)
    secs = []
    for name, a, b in SECTIONS:
        n = sum(1 for r in refs if BI[a] <= key(r)[0] <= BI[b])
        if n: secs.append([name, n])
    hist = {'total': len(refs), 'sections': secs,
            'ot': sum(1 for r in refs if key(r)[0] < NT0), 'nt': sum(1 for r in refs if key(r)[0] >= NT0),
            'first': [refs[0], same[refs[0]]] if refs else None, 'last': [refs[-1], same[refs[-1]]] if len(refs) > 1 else None,
            'books': len({book(r) for r in refs})}
    own = {loc['name'].split(' (')[0]} | {t for g in d['groups'] for t in g['terms']}
    people = []
    for n, rx, sc, note in PRX:
        if any(rx.fullmatch(t) for t in own): continue      # e.g. a place that shares a person's name
        hits = [r for r in refs if (sc == 'both' or (sc == 'OT') == (key(r)[0] < NT0)) and rx.search(same[r])]
        if hits:
            spell = sorted({m for r in hits for m in rx.findall(same[r])}, key=lambda w: -sum(same[r].count(w) for r in hits))
            people.append({'name': n, 'count': len(hits), 'refs': hits[:4], 'note': note, 'q': ' or '.join(spell)})
    people.sort(key=lambda x: (-x['count'], x['name']))
    ob = loc.get('ob') or (BYF.get(ORIG_OB.get(loc['id'], ''), {}) or {}).get('id')
    src = {'site': loc['site'], 'lat': loc['lat'], 'lng': loc['lng'], 'ob': ob}
    if ob:
        a = ANC[ob]; src['obName'] = a['friendly_id']; src['conf'] = loc.get('conf') or conf(a)
    elif loc['id'] in ORIG_OB: print('no OpenBible match for', loc['id']); bad += 1
    d['history'] = hist; d['people'] = people[:12]; d['sources'] = src
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))
    summary.append((loc['id'], len(refs), len(people)))
print(f'{len(summary)} places: history+sources for all; people found for {sum(1 for s in summary if s[2])}')
print('examples:', [s for s in summary if s[0] in ('babylon', 'jerusalem', 'bethany', 'lystra', 'cherith')])
sys.exit(1 if bad else 0)
