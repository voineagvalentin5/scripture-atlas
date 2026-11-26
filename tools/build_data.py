"""Builds data/locations.json and checks every verse reference against a local KJV text.
Each reference carries a keyword that must appear in that verse (KJV spelling) as a sanity check.
Usage: python3 tools/build_data.py [path/to/eng-kjv_vpl.txt]"""
import json, sys, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = {'Genesis':'GEN','Exodus':'EXO','Joshua':'JOS','1 Samuel':'1SA','2 Samuel':'2SA','1 Kings':'1KI','2 Kings':'2KI',
 '2 Chronicles':'2CH','Nehemiah':'NEH','Esther':'EST','Psalm':'PSA','Isaiah':'ISA','Jeremiah':'JER','Daniel':'DAN','Jonah':'JON',
 'Micah':'MIC','Nahum':'NAH','Matthew':'MAT','Mark':'MAR','Luke':'LUK','John':'JOH','Acts':'ACT','Romans':'ROM',
 '1 Corinthians':'1CO','2 Corinthians':'2CO','Galatians':'GAL','Ephesians':'EPH','1 Thessalonians':'1TH','Revelation':'REV'}
# (id, name, lat, lng, eras, note, description, [(ref, keyword)])
L = [
 ('ararat','Mount Ararat',39.7019,44.2983,['patriarchs'],'Traditional identification; Genesis names only "the mountains of Ararat"',
  'The ark came to rest "upon the mountains of Ararat," a region later known as Urartu in eastern Anatolia. The peak shown is the traditional identification.',
  [('Genesis 8:4','Ararat'),('Jeremiah 51:27','Ararat')]),
 ('ur','Ur of the Chaldees',30.9625,46.1031,['patriarchs'],'Commonly identified with Tell el-Muqayyar, an ancient Sumerian city near the Euphrates in southern Iraq; a northern location near Haran has also been proposed',
  'Named in Genesis as the city Terah and Abram set out from: “they went forth with them from Ur of the Chaldees” (Genesis 11:31).',
  [('Genesis 11:31','Ur'),('Genesis 15:7','Ur'),('Nehemiah 9:7','Ur')]),
 ('haran','Haran',36.8667,39.0317,['patriarchs'],'Harran, southeastern Turkey',
  'A trading city in upper Mesopotamia where Abram’s family settled before he continued to Canaan; Jacob later fled there to Laban.',
  [('Genesis 11:31','came unto Haran'),('Genesis 12:4','Haran'),('Genesis 28:10','Haran')]),
 ('bethel','Bethel',31.9285,35.2386,['patriarchs','kingdoms'],'Usually identified with Beitin, north of Jerusalem',
  'Where Jacob dreamed of a ladder reaching to heaven and named the place Bethel, “house of God.” Jeroboam later set up a golden calf there.',
  [('Genesis 12:8','Bethel'),('Genesis 28:19','Bethel'),('1 Kings 12:29','Bethel')]),
 ('hebron','Hebron',31.5326,35.0998,['patriarchs','kingdoms'],'Hebron, southern Judean hills',
  'Abram “dwelt in the plain of Mamre, which is in Hebron” (Genesis 13:18), and Sarah was buried nearby. David first reigned as king from Hebron.',
  [('Genesis 13:18','Hebron'),('Genesis 23:2','Hebron'),('2 Samuel 5:3','Hebron')]),
 ('goshen','Goshen (Egypt)',30.6,31.9,['patriarchs','exodus'],'Approximate: eastern Nile Delta; exact extent uncertain',
  'The region of the eastern Nile Delta where Jacob’s family settled in Egypt and where Israel lived until the Exodus.',
  [('Genesis 45:10','Goshen'),('Genesis 47:27','Goshen'),('Exodus 9:26','Goshen')]),
 ('sinai','Mount Sinai',28.5392,33.9750,['exodus'],'Traditional site (Jebel Musa); location debated',
  'The mountain where Moses received the Law. The traditional site is Jebel Musa in the southern Sinai Peninsula, though several other locations have been proposed. Paul places “mount Sinai in Arabia” (Galatians 4:25), and Moses first came to Horeb while keeping Jethro’s flock in Midian (Exodus 3:1), so some place it in north-west Arabia instead.',
  [('Exodus 19:1','Sinai'),('Exodus 19:20','Sinai'),('Exodus 31:18','Sinai')]),
 ('jericho','Jericho',31.8710,35.4440,['exodus','nt'],'Tell es-Sultan, near modern Jericho',
  'The first city Israel took in Canaan under Joshua, when “the wall fell down flat” (Joshua 6:20). Jesus later passed through and met Zacchaeus there.',
  [('Joshua 2:1','Jericho','…Go view the land, even Jericho.'),('Joshua 6:20','wall'),('Luke 19:1','Jericho')]),
 ('jerusalem','Jerusalem',31.7767,35.2345,['kingdoms','prophets','nt'],'Jerusalem',
  'Captured by David and made his capital; Solomon built the Temple on Mount Moriah. Central to the prophets and to the death and resurrection of Jesus.',
  [('2 Samuel 5:7','Zion'),('2 Chronicles 3:1','Jerusalem'),('Luke 19:28','Jerusalem')]),
 ('bethlehem','Bethlehem',31.7054,35.2024,['kingdoms','prophets','nt'],'Bethlehem, south of Jerusalem',
  'Hometown of David, named by Micah as the birthplace of a coming ruler, and the birthplace of Jesus in the Gospels.',
  [('Micah 5:2','Bethlehem','But thou, Beth-lehem Ephratah… out of thee shall he come forth unto me that is to be ruler in Israel'),('Matthew 2:1','Bethlehem'),('Luke 2:4','Bethlehem','…unto the city of David, which is called Bethlehem')]),
 ('samaria','Samaria',32.2763,35.1959,['kingdoms','prophets','nt'],'Sebastia, West Bank',
  'Capital of the northern kingdom of Israel, founded by King Omri. “In the ninth year of Hoshea the king of Assyria took Samaria” (2 Kings 17:6), commonly dated to 722 BC. Philip later preached there.',
  [('1 Kings 16:24','Samaria'),('2 Kings 17:6','Samaria'),('Acts 8:5','Samaria')]),
 ('carmel','Mount Carmel',32.6290,35.0880,['prophets'],'Traditional site of Elijah’s contest: El-Muhraqa',
  'The coastal mountain ridge where Elijah challenged the prophets of Baal.',
  [('1 Kings 18:19','Carmel'),('1 Kings 18:20','Carmel')]),
 ('nineveh','Nineveh',36.3594,43.1528,['kingdoms','prophets'],'Opposite modern Mosul, northern Iraq',
  'Great capital of the Assyrian Empire. Jonah was sent to preach there, and Nahum prophesied its fall.',
  [('Jonah 1:2','Nineveh'),('Jonah 3:3','Nineveh'),('Nahum 1:1','Nineveh')]),
 ('babylon','Babylon',32.5364,44.4208,['kingdoms','prophets'],'Near Hillah, central Iraq',
  'Capital of Nebuchadnezzar’s empire, which conquered Judah and carried its people into exile, where Daniel served.',
  [('2 Kings 24:15','Babylon'),('Psalm 137:1','Babylon'),('Daniel 1:1','Babylon','…came Nebuchadnezzar king of Babylon unto Jerusalem, and besieged it.')]),
 ('susa','Susa (Shushan)',32.1894,48.2575,['prophets'],'Shush, southwestern Iran',
  'A royal city of the Persian Empire; the setting of Esther and the place where Nehemiah served the king.',
  [('Nehemiah 1:1','Shushan'),('Esther 1:2','Shushan','…the throne of his kingdom, which was in Shushan the palace'),('Daniel 8:2','Shushan')]),
 ('damascus','Damascus',33.5138,36.2765,['kingdoms','prophets','nt'],'Damascus, Syria',
  'Ancient capital of Aram, addressed by the prophets. On the road to Damascus, Saul of Tarsus saw “a light from heaven” (Acts 9:3).',
  [('Isaiah 17:1','Damascus','Behold, Damascus is taken away from being a city, and it shall be a ruinous heap.'),('Acts 9:3','Damascus','…he came near Damascus: and suddenly there shined round about him a light from heaven'),('Galatians 1:17','Damascus')]),
 ('nazareth','Nazareth',32.6996,35.3035,['nt'],'Nazareth, Lower Galilee',
  'The village in Galilee where Jesus grew up and where he read from Isaiah in the synagogue.',
  [('Luke 1:26','Nazareth','…sent from God unto a city of Galilee, named Nazareth'),('Matthew 2:23','Nazareth'),('Luke 4:16','Nazareth')]),
 ('galilee','Sea of Galilee',32.8231,35.5831,['nt'],'Lake Kinneret, northern Israel',
  'The freshwater lake, also called the sea of Tiberias and the lake of Gennesaret, beside which Jesus called his first disciples and where he stilled the storm. The region of Galilee is a separate entry.',
  [('Matthew 4:18','sea of Galilee'),('John 6:1','sea of Galilee'),('Mark 1:16','sea of Galilee')]),
 ('tarsus','Tarsus',36.9177,34.8928,['nt'],'Tarsus, southern Turkey',
  'A major city of Cilicia and the birthplace of the apostle Paul.',
  [('Acts 9:11','Tarsus','…enquire in the house of Judas for one called Saul, of Tarsus'),('Acts 21:39','Tarsus'),('Acts 22:3','Tarsus')]),
 ('antioch','Antioch (Syria)',36.2021,36.1600,['nt'],'Antakya, southern Turkey',
  'Where followers of Jesus were first called Christians, and the base for Paul’s missionary journeys.',
  [('Acts 11:26','Antioch','…the disciples were called Christians first in Antioch.'),('Acts 13:1','Antioch'),('Galatians 2:11','Antioch')]),
 ('ephesus','Ephesus',37.9395,27.3417,['nt'],'Near Selçuk, western Turkey',
  'A leading city of Roman Asia where Paul taught for over two years; recipient of Ephesians and one of the seven churches in Revelation.',
  [('Acts 19:1','Ephesus'),('Ephesians 1:1','Ephesus'),('Revelation 2:1','Ephesus')]),
 ('patmos','Patmos',37.3200,26.5450,['nt'],'Island in the Dodecanese, Greece',
  'A small Aegean island where John received the visions recorded in Revelation.',
  [('Revelation 1:9','Patmos')]),
 ('athens','Athens',37.9715,23.7257,['nt'],'Athens, Greece (Areopagus)',
  'The intellectual center of the Greek world, where Paul addressed the council on the Areopagus (Mars’ Hill).',
  [('Acts 17:16','Athens'),('Acts 17:22','Mars'),('1 Thessalonians 3:1','Athens')]),
 ('corinth','Corinth',37.9057,22.8794,['nt'],'Ancient Corinth, Peloponnese, Greece',
  'A wealthy port city where Paul stayed eighteen months and founded a church, later receiving his letters to the Corinthians.',
  [('Acts 18:1','Corinth'),('1 Corinthians 1:2','Corinth'),('2 Corinthians 1:1','Corinth')]),
 ('rome','Rome',41.8925,12.4853,['nt'],'Rome, Italy',
  'Capital of the Roman Empire. Paul wrote his letter to the Roman believers and later arrived there as a prisoner.',
  [('Romans 1:7','Rome'),('Acts 23:11','Rome'),('Acts 28:16','Rome','And when we came to Rome…')]),
]
ERAS = [('patriarchs','Patriarchs'),('exodus','Exodus'),('kingdoms','Kingdoms'),('prophets','Prophets'),('nt','New Testament')]
def load(p):
    d = {}
    for l in open(p, encoding='utf-8-sig'):
        if l.strip():
            b, cv, t = l.rstrip('\n').split(' ', 2); d[(b, cv)] = t
    return d
kjv_path = sys.argv[1] if len(sys.argv) > 1 else '/workspace/fullbible/raw/kjv/kjv/eng-kjv_vpl.txt'
K = load(kjv_path) if pathlib.Path(kjv_path).exists() else None
import re as _re
def clean(t):
    t = t.replace('¶', '').replace('[', '').replace(']', '')
    return _re.sub(r'\s+', ' ', t).strip()
def snippet(t, kw, limit=78):
    # pick the clause containing the keyword, extend with the next clause if short, trim at a word boundary
    parts = _re.split(r'(?<=[,;:.?!])\s+', t)
    k = next((j for j, c in enumerate(parts) if kw.lower() in c.lower().replace('-', '')), 0)
    frag = parts[k]
    if len(frag) < 34 and k + 1 < len(parts): frag += ' ' + parts[k + 1]
    if len(frag) < 34 and k > 0: frag = parts[k - 1] + ' ' + frag; k -= 1
    lead = '…' if k > 0 else ''
    frag = frag.rstrip(',;:')
    if len(frag) > limit:
        cut = frag[:limit].rsplit(' ', 1)[0].rstrip(',;:'); return lead + cut + '…'
    tail = '' if frag.endswith(('.', '?', '!')) else '…'
    return lead + frag + tail
bad = 0; out = []
for i, n, la, ln, eras, note, desc, refs in L:
    quotes = []
    for ref in refs:
        r, kw = ref[0], ref[1]; override = ref[2] if len(ref) > 2 else None
        bk, cv = r.rsplit(' ', 1)
        if K is not None:
            t = K.get((BOOK[bk], cv))
            ok = t is not None and kw.lower() in t.lower().replace('-', '')
            if not ok: bad += 1
            print(('OK  ' if ok else 'FAIL'), r.ljust(22), (t or 'MISSING')[:110])
            if t:
                ct = clean(t); sn = override or snippet(ct, kw)
                for part in sn.strip('…').split('…'):          # every quoted fragment must be verbatim KJV
                    if part.strip() and part.strip().rstrip('.') not in ct:
                        bad += 1; print('SNIPPET MISMATCH', r, repr(part))
                quotes.append({'ref': r, 'snippet': sn, 'text': ct})
    o = {'id': i, 'name': n, 'lat': la, 'lng': ln, 'eras': eras, 'site': note, 'description': desc, 'verses': [x[0] for x in refs]}
    if quotes: o['quotes'] = quotes
    out.append(o)
(ROOT / 'data').mkdir(exist_ok=True)
(ROOT / 'data/locations.json').write_text(json.dumps({'eras': [{'id': a, 'label': b} for a, b in ERAS], 'locations': out}, ensure_ascii=False, indent=1))
print(len(out), 'locations;', 'verse check failures:', bad if K is not None else 'skipped (no KJV file)')


# ======================================================================================
# v0.2 — full concordance ("All mentions") per place, written to data/mentions/<id>.json
# Whole-word, case-sensitive matching of KJV proper-noun spellings. A hyphen counts as part
# of a word, so "Beth-lehem-judah" or "El-beth-el" only match when listed explicitly.
# "main" = the place itself; "related" groups are separate (never merged into the count).
# EXCLUDE lists verses where the same word is a person or a different place.
# ======================================================================================
CANON = ['GEN','EXO','LEV','NUM','DEU','JOS','JDG','RUT','1SA','2SA','1KI','2KI','1CH','2CH','EZR','NEH','EST','JOB','PSA','PRO',
 'ECC','SOL','ISA','JER','LAM','EZE','DAN','HOS','JOE','AMO','OBA','JON','MIC','NAH','HAB','ZEP','HAG','ZEC','MAL',
 'MAT','MAR','LUK','JOH','ACT','ROM','1CO','2CO','GAL','EPH','PHI','COL','1TH','2TH','1TI','2TI','TIT','PHM','HEB','JAM',
 '1PE','2PE','1JO','2JO','3JO','JUD','REV']
NAMES = ['Genesis','Exodus','Leviticus','Numbers','Deuteronomy','Joshua','Judges','Ruth','1 Samuel','2 Samuel','1 Kings','2 Kings',
 '1 Chronicles','2 Chronicles','Ezra','Nehemiah','Esther','Job','Psalms','Proverbs','Ecclesiastes','Song of Solomon','Isaiah',
 'Jeremiah','Lamentations','Ezekiel','Daniel','Hosea','Joel','Amos','Obadiah','Jonah','Micah','Nahum','Habakkuk','Zephaniah',
 'Haggai','Zechariah','Malachi','Matthew','Mark','Luke','John','Acts','Romans','1 Corinthians','2 Corinthians','Galatians',
 'Ephesians','Philippians','Colossians','1 Thessalonians','2 Thessalonians','1 Timothy','2 Timothy','Titus','Philemon','Hebrews',
 'James','1 Peter','2 Peter','1 John','2 John','3 John','Jude','Revelation']
BOOKNAME = dict(zip(CANON, NAMES))
# Hive Scribe book ids (scribe.codex-hive.com/#<id>.<chapter>.<verse>, lowercase), from hive-scribe-live/data/index.json
SCRIBE = dict(zip(NAMES, ['gen','exod','lev','num','deut','josh','judg','ruth','1sam','2sam','1kgs','2kgs','1chr','2chr','ezra','neh','esth',
 'job','ps','prov','eccl','song','isa','jer','lam','ezek','dan','hos','joel','amos','obad','jonah','mic','nah','hab','zeph','hag','zech','mal',
 'matt','mark','luke','john','acts','rom','1cor','2cor','gal','eph','phil','col','1thess','2thess','1tim','2tim','titus','phlm','heb','jas',
 '1pet','2pet','1john','2john','3john','jude','rev']))
SCRIBE['Psalm'] = 'ps'
# id: (main terms, [(related label, terms, note)], excluded "BOOK c:v" refs, note)
MENTIONS = {
 'ararat':   (['Ararat'], [('Armenia', ['Armenia'], 'KJV renders Hebrew “Ararat” as Armenia here')], [], ''),
 'ur':       (['Ur of the Chaldees'], [], ['1CH 11:35'], 'Only “Ur of the Chaldees”; the man named Ur (1 Chr 11:35) is excluded.'),
 'haran':    (['Haran', 'Charran'], [], ['GEN 11:26','GEN 11:27','GEN 11:28','GEN 11:29','1CH 2:46','1CH 23:9'],
              'Verses about people named Haran (Abram’s brother and others) are excluded; “Charran” is the New Testament spelling.'),
 'bethel':   (['Beth-el', 'Bethel'], [('Luz (earlier name)', ['Luz'], '')], [], ''),
 'hebron':   (['Hebron'], [('Kirjath-arba (earlier name)', ['Kirjath-arba'], ''), ('Mamre', ['Mamre'], '')],
              ['EXO 6:18','NUM 3:19','1CH 2:42','1CH 2:43','1CH 6:2','1CH 6:18','1CH 15:9','1CH 23:12','1CH 23:19','1CH 24:23','JOS 19:28'],
              'Verses about the Levite named Hebron and a town of Asher are excluded.'),
 'goshen':   (['Goshen'], [('Egypt', ['Egypt', 'Egyptian', 'Egyptians'], 'the wider land')], ['JOS 10:41','JOS 11:16','JOS 15:51'],
              'The Goshen in southern Judah (Joshua 10–15) is excluded.'),
 'sinai':    (['Sinai', 'Sina'], [('Horeb', ['Horeb'], 'often identified with Sinai')], [], '“Sina” is the New Testament spelling.'),
 'jericho':  (['Jericho'], [('City of palm trees', ['city of palm trees'], '')], [], ''),
 'jerusalem':(['Jerusalem'], [('Zion / Sion', ['Zion', 'Sion'], 'poetic and prophetic name for Jerusalem or its temple hill. Deuteronomy 4:48 (“mount Sion, which is Hermon”) is left out: that Sion is Mount Hermon, not Jerusalem.', ['DEU 4:48']), ('Salem', ['Salem'], '')], [], ''),
 'bethlehem':(['Beth-lehem', 'Bethlehem', 'Beth-lehem-judah', 'Beth-lehemite'], [('Ephratah / Ephrath', ['Ephratah', 'Ephrath'], '')], ['JOS 19:15'],
              'The Bethlehem in Zebulun (Joshua 19:15) is excluded.'),
 'samaria':  (['Samaria'], [('Samaritans', ['Samaritan', 'Samaritans'], '')], [], 'Includes both the city and the region of that name.'),
 'carmel':   (['Carmel'], [], ['JOS 15:55','1SA 15:12','1SA 25:2','1SA 25:5','1SA 25:7','1SA 25:40'],
              'The town of Carmel in Judah (Nabal and Abigail’s home) is excluded.'),
 'nineveh':  (['Nineveh', 'Ninevites'], [('Assyria / Asshur', ['Assyria', 'Assyrian', 'Assyrians', 'Asshur'], 'the empire it ruled')], [], ''),
 'babylon':  (['Babylon', 'Babylonians', 'Babylonish'], [('Babel', ['Babel'], ''), ('Chaldea / Chaldeans', ['Chaldea', 'Chaldeans', 'Chaldees', 'Chaldean'], ''),
              ('Shinar', ['Shinar'], 'the plain of Babylonia')], [], 'Revelation’s “Babylon” is included; it is usually read symbolically.'),
 'susa':     (['Shushan', 'Susanchites'], [], [], ''),
 'damascus': (['Damascus', 'Damascenes'], [], [], ''),
 'nazareth': (['Nazareth'], [('Nazarene', ['Nazarene', 'Nazarenes'], '')], [], ''),
 'galilee':  (['sea of Galilee'], [('Tiberias / Gennesaret', ['sea of Tiberias', 'lake of Gennesaret'], 'the lake’s other names'),
              ('Chinnereth', ['sea of Chinnereth', 'sea of Chinneroth'], 'Old Testament name of the lake')], [], 'Only verses naming the lake (“sea of Galilee”); verses about the region are under Galilee.'),
 'tarsus':   (['Tarsus'], [], [], ''),
 'antioch':  (['Antioch'], [], ['ACT 13:14','ACT 14:19','ACT 14:21','2TI 3:11'], 'Antioch in Pisidia (Acts 13–14, 2 Tim 3:11) is excluded.'),
 'ephesus':  (['Ephesus', 'Ephesians', 'Ephesian'], [], [], ''),
 'patmos':   (['Patmos'], [], [], ''),
 'athens':   (['Athens', 'Athenians'], [], [], ''),
 'corinth':  (['Corinth', 'Corinthians'], [], [], ''),
 'rome':     (['Rome'], [('Romans (people)', ['Roman', 'Romans'], 'Roman citizens or officials')], [], ''),
}
# historical layer each place belongs to "at its main era" (see data/territories.json)
LAYER = {'ararat':None,'ur':'patriarchs','haran':'patriarchs','bethel':'divided','hebron':'divided','goshen':'exodus','sinai':'exodus',
 'jericho':'exodus','jerusalem':'divided','bethlehem':'divided','samaria':'divided','carmel':'divided','nineveh':'assyria',
 'babylon':'babylonia','susa':'persia','damascus':'assyria','nazareth':'rome','galilee':'rome','tarsus':'rome','antioch':'rome',
 'ephesus':'rome','patmos':'rome','athens':'rome','corinth':'rome','rome':'rome'}

def word_re(terms):
    alt = '|'.join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return re.compile(r'(?<![A-Za-zÀ-ÿ\-])(?:' + alt + r')(?![A-Za-zÀ-ÿ\-])')

if K is not None:
    import collections
    VERSES = []   # (book, ref, text) in canonical order, apocrypha excluded
    order = {b: i for i, b in enumerate(CANON)}
    for (b, cv), t in K.items():
        if b in order: VERSES.append((order[b], int(cv.split(':')[0]), int(cv.split(':')[1]), b, cv, clean(t)))
    VERSES.sort()
    mdir = ROOT / 'data/mentions'; mdir.mkdir(parents=True, exist_ok=True)
    counts = {}
    print('\nAll-mentions concordance (main | related):')
    for loc in out:
        main, rel, excl, note = MENTIONS[loc['id']]
        groups = []
        for gid, (label, terms, gnote, *gx) in enumerate([(loc['name'], main, note)] + list(rel)):
            rx = word_re(terms); vs = []; gex = set(gx[0]) if gx else set()
            for _, _, _, b, cv, t in VERSES:
                if gid == 0 and f'{b} {cv}' in excl: continue
                if f'{b} {cv}' in gex: continue
                if rx.search(t): vs.append([BOOKNAME[b] + ' ' + cv, t])
            groups.append({'id': 'main' if gid == 0 else f'rel{gid}', 'label': label, 'terms': terms, 'note': gnote, 'count': len(vs), 'verses': vs})
        (mdir / f"{loc['id']}.json").write_text(json.dumps({'id': loc['id'], 'groups': groups}, ensure_ascii=False, separators=(',', ':')))
        loc['mentions'] = groups[0]['count']; loc['layer'] = LAYER[loc['id']]
        counts[loc['id']] = (groups[0]['count'], {g['label']: g['count'] for g in groups[1:]})
        print(f"  {loc['name']:<22} {groups[0]['count']:>4} | " + ', '.join(f"{g['label']} {g['count']}" for g in groups[1:]))
    (ROOT / 'data/locations.json').write_text(json.dumps({'eras': [{'id': a, 'label': b} for a, b in ERAS], 'books': NAMES, 'scribe': SCRIBE, 'locations': out}, ensure_ascii=False, indent=1))

sys.exit(1 if bad else 0)
