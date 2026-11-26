"""Offline data check (v0.4): every place is populated, plus regression checks for the Cosmo Bible scripture
reviews (round 1: /workspace/atlas-bible-review/findings.md, round 2: findings-journeys-r2.md).
Every check below names the review item it guards. Exit code 1 on any problem."""
import json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT / 'data/locations.json').read_text()); bad = []
for l in d['locations']:
    m = json.loads((ROOT / f"data/mentions/{l['id']}.json").read_text())
    probs = [k for k, ok in [('description', 20 <= len(l['description']) <= 460), ('eras', bool(l['eras'])), ('verses', len(l.get('quotes', [])) >= 2 or l['mentions'] < 2),
                             ('quotes', len(l.get('quotes', [])) >= 1), ('mentions', m['groups'][0]['count'] == l['mentions'] and l['mentions'] > 0), ('site', bool(l['site'])), ('layer', 'layer' in l),
                             ('conf', bool((l.get('conf') or {}).get('level')))] if not ok]
    if probs: bad.append((l['id'], probs))
L = d['locations']; P = {l['id']: l for l in L}; J = {j['id']: j for j in d['journeys']}
def chk(item, ok, msg=''):
    if not ok: bad.append((item, msg))
def stops(j): return [(s['place'], s['ref']) for s in J[j]['stops']]
def stop(j, ref, place=None): return next((s for s in J[j]['stops'] if s['ref'] == ref and (place is None or s['place'] == place)), None)
def near(s, la, ln, tol=0.02): return s and abs(s['lat'] - la) < tol and abs(s['lng'] - ln) < tol
# ---- generic regressions ----
for l in L:   # M4: no OpenBible build artifacts in the site line
    chk('M4', not re.search(r'\b\w+ \d+$|another name for|within \d+ k?m of|Identified with \w+ \d+\b', l['site']), f"{l['id']}: {l['site']}")
    chk('S18', not ((l.get('conf') or {}).get('level') == 'low' and re.search(r'\b(often|usually) identified\b|\bIdentified with\b', l['description'] + ' ' + l['site'], re.I)) or 'but uncertain' in l['description'], f"{l['id']} low confidence but says identified")
for j in d['journeys']:   # every stop text names its ref, and stops at the same point as their place pin unless captioned
    for s in j['stops']:
        chk('stops', s.get('text'), f"{j['id']} {s['ref']} has no text")
        if s['place'] in P and not s.get('caption'):
            chk('pins', near(s, P[s['place']]['lat'], P[s['place']]['lng'], 0.001), f"{j['id']} {s['ref']} moved without caption")
        chk('R2-S5', s['certainty'] in ('secure', 'probable', 'uncertain'), j['id'])
        if s['place'] in P and (P[s['place']].get('conf') or {}).get('level') == 'medium': chk('R2-S5', s['certainty'] != 'secure', f"{j['id']} {s['place']}")
for g in [m for m in (ROOT / 'data/mentions').glob('*.json')]:
    for grp in json.loads(g.read_text())['groups']:
        chk('M5/S17', grp['note'] != 'another name for the same place (OpenBible.info)' or grp['count'] > 1 or g.stem not in ('midian',), g.stem)
# ---- round 1 must-fix ----
chk('M1', [p for p, _ in stops('paul1')][9:12] == ['lystra', 'iconium', 'antioch-pisidia'], stops('paul1'))
chk('M2', stop('abraham', 'Genesis 12:7', 'shechem') is not None and 'altar' in stop('abraham', 'Genesis 12:7')['text'])
chk('M3', near(P['persia'], 29.935, 52.891) and not near(P['persia'], P['media']['lat'], P['media']['lng'], 1), P['persia'])
for i, s in [('moab', 'The plateau east of the Dead Sea (modern Jordan)'), ('gilead', 'The hill country east of the Jordan (north-western Jordan)'), ('judea', 'The region around Jerusalem (Roman Judaea)'),
             ('cush', 'The Nile lands south of Egypt (ancient Nubia, modern Sudan)'), ('sidon', 'Saida, Lebanon'), ('mitylene', 'Mytilene, on the island of Lesbos, Greece')]:
    chk('M4', P[i]['site'] == s, i)
chk('M4', P['etham']['site'].startswith('Location unknown') and 'Pithom' not in P['etham']['site']); chk('M4', P['pi-hahiroth']['site'].startswith('Location unknown'))
mid = {g['label']: g for g in json.loads((ROOT / 'data/mentions/midian.json').read_text())['groups']}
chk('M5', 'son of Midian' in mid.get('Ephah', {}).get('note', ''), mid.get('Ephah'))
e = {s['place']: s for s in J['exodus']['stops']}
chk('M6', near(e['red-sea'], 29.93, 32.57) and e['red-sea']['unc'] and e['red-sea'].get('caption'), e['red-sea'])
chk('M6', e['etham']['lng'] > e['succoth-egypt']['lng'] and e['red-sea']['lat'] > e['marah']['lat'], 'exodus geometry')
# ---- round 1 should-fix ----
chk('S1', 'Ain Qadeis' in P['kadesh']['site'] and e['kadesh']['unc'])
chk('S2', 'near Haran' in P['ur']['site']); chk('S3', 'Galatians 4:25' in P['sinai']['description']); chk('S4', 'yam suph' in P['red-sea']['description'] and '1 Kings 9:26' in P['red-sea']['description'])
chk('S5', P['goshen']['conf']['level'] == 'medium'); chk('S6', P['gethsemane']['conf']['level'] == 'medium' and 'exact spot is not known' in P['gethsemane']['site'])
chk('S7', P['golgotha']['kind'] == 'place'); chk('S8', P['pi-hahiroth']['kind'] == 'place' and not near(P['pi-hahiroth'], P['tahpanhes']['lat'], P['tahpanhes']['lng'], 0.05))
chk('S9', P['etham']['lng'] > P['succoth-egypt']['lng'] or 'illustrative' in P['etham']['description'])
chk('S10', stop('exodus', 'Numbers 33:5', 'succoth-egypt') is not None)
chk('S11', 'home of Timothy' not in P['lystra']['description'] and 'Zoldera' in P['lystra']['site'])
chk('S12', P['derbe']['conf']['level'] == 'medium' and 'Ekinözü' in P['derbe']['site']); chk('S13', 'Often identified with Tell en-Nasbeh' in P['mizpah']['description'])
chk('S14', not near(P['tigris'], P['euphrates']['lat'], P['euphrates']['lng'], 0.5))
chk('S15', 'galilee-region' in P and P['galilee']['kind'] == 'water' and all('sea of Galilee' in v[1] for v in json.loads((ROOT / 'data/mentions/galilee.json').read_text())['groups'][0]['verses']))
chk('S16', '1 Chronicles 13:5' in P['kiriath-jearim']['description'] and 'until David' not in P['kiriath-jearim']['description'])
grp = lambda pid: {g['label']: g['note'] for g in json.loads((ROOT / f'data/mentions/{pid}.json').read_text())['groups']}
chk('S17', '1 Chronicles 14:16' in grp('gibeon').get('Geba', '1 Chronicles 14:16')); chk('S17', 'Chittim (Kittim)' in grp('cyprus')); chk('S17', 'Naamah' not in grp('sheba'))
chk('S17', 'Meribah-Kadesh' in grp('kadesh').get('Meribah', '')); chk('S17', 'possibly' in grp('sardis').get('Sepharad', 'possibly'))
chk('S18', 'One proposed site is Tell Hesban' in P['heshbon']['description'] and 'one proposed site is Tell el-Maskhuta' in P['succoth-egypt']['description'])
chk('S19', stop('exodus', 'Numbers 33:38', 'mount-hor') is not None and stop('paul1', 'Acts 13:1', 'antioch') is not None)
chk('S20', J['exodus']['date'].startswith('c. 1446 BC (from 1 Kings 6:1'))
chk('N6', P['malta']['site'].startswith('Usually identified')); chk('N10', P['ararat']['conf']['level'] == 'low')
for a, b in [('ammon', 'rabbah'), ('edom', 'bozrah'), ('gilead', 'penuel'), ('philistia', 'ashkelon'), ('elam', 'susa'), ('judea', 'jerusalem')]:
    if a in P and b in P: chk('N12', not near(P[a], P[b]['lat'], P[b]['lng'], 0.05), (a, b))
# ---- round 2 must-fix ----
jp = [p for p, _ in stops('jesus')]
chk('N7', 'Iconium' in P['galatia']['description'] and 'debated' in P['galatia']['description'], 'galatia')
chk('N11', all(x in P['golgotha']['description'] for x in ('John 19:20', 'Hebrews 13:12', 'Garden Tomb')), 'golgotha')
chk('R2-M1', all(x in jp for x in ('gethsemane', 'golgotha', 'olives')) and stop('jesus', 'Matthew 28:6') and stop('jesus', 'Luke 24:51', 'olives'), jp)
chk('R2-M2', [p for p, _ in stops('elijah')][-4:] == ['gilgal', 'bethel', 'jericho', 'jordan'] and stop('elijah', '2 Kings 2:1', 'gilgal')['unc'] and stops('elijah')[-1][1] == '2 Kings 2:11', stops('elijah'))
chk('R2-M3', 'two whole years' in J['rome']['stops'][-1]['text'] and J['rome']['stops'][-1]['ref'] == 'Acts 28:30')
chk('R2-M4', stop('jacob', 'Genesis 31:25', 'gilead') is not None and 'Laban overtook' in stop('jacob', 'Genesis 31:25')['text'])
# ---- round 2 should-fix ----
chk('R2-S1', stop('jacob', 'Genesis 33:17', 'succoth-jordan') is not None); chk('R2-S2', stop('jacob', 'Genesis 35:19', 'bethlehem') is not None)
chk('R2-S3', not near(stop('jacob', 'Genesis 31:25'), P['penuel']['lat'], P['penuel']['lng'], 0.05)); chk('R2-S4', stop('jacob', 'Genesis 35:7', 'bethel') is not None)
chk('R2-S5', stop('jesus', 'John 2:1', 'cana')['certainty'] == 'uncertain')
chk('R2-S6', stop('joseph', 'Genesis 45:25', 'hebron') is not None)
chk('R2-S7', 'Ahaziah' in J['elijah']['note']); chk('R2-S8', 'house of the LORD is burned' in J['exile']['note'] and 'not drawn' in J['exile']['note'])
chk('R2-S9', [s.get('breakBefore', False) for s in J['return']['stops']] == [False, False, True, False, True, False, False])
chk('R2-S10', 'reconstruction' in J['jesus']['note']); chk('R2-S11', stop('paul2', 'Acts 15:40', 'antioch') is not None)
chk('R2-S12', 'Timothy joins' not in str(J['paul2'])); chk('R2-S13', all(s['unc'] for s in J['paul3']['stops'] if s['place'] in ('galatia', 'phrygia')) and all(s['unc'] for s in J['paul2']['stops'] if s['place'] == 'phrygia'))
chk('R2-S14', stop('paul2', 'Acts 18:22', 'jerusalem') is not None); chk('R2-S15', stop('rome', 'Acts 28:1', 'malta')['unc'] and 'usually identified' in stop('rome', 'Acts 28:1')['title'])
chk('R2-S16', '1930' in J['jacob']['date'] and '1900' in J['joseph']['date']); chk('R2-S17', near(stop('paul3', 'Acts 20:1', 'macedonia'), 40.9, 23.5, 0.05))
print(json.dumps({'places': len(L), 'populated': len(L) - len([b for b in bad if b[0] in P]), 'low_confidence': sum(1 for l in L if l['conf']['level'] == 'low'),
                  'medium_confidence': sum(1 for l in L if l['conf']['level'] == 'medium'), 'journeys': {j['id']: len(j['stops']) for j in d['journeys']},
                  'review_checks': 'ok' if not bad else 'FAILED', 'problems': bad}, ensure_ascii=False, indent=1, default=str))
sys.exit(1 if bad else 0)
