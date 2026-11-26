"""Offline data check for v0.3: every place is populated (description, eras, 2+ KJV verses, mentions file)."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
d = json.loads((ROOT / 'data/locations.json').read_text()); bad = []
for l in d['locations']:
    m = json.loads((ROOT / f"data/mentions/{l['id']}.json").read_text())
    probs = [k for k, ok in [('description', 20 <= len(l['description']) <= 420), ('eras', bool(l['eras'])), ('verses', len(l.get('quotes', [])) >= 2 or l['mentions'] < 2),
                             ('quotes', len(l.get('quotes', [])) >= 1), ('mentions', m['groups'][0]['count'] == l['mentions'] and l['mentions'] > 0), ('site', bool(l['site'])), ('layer', 'layer' in l)] if not ok]
    if probs: bad.append((l['id'], probs))
L = d['locations']
print(json.dumps({'places': len(L), 'new_v03': sum(1 for l in L if l.get('ver') == '0.3'), 'populated': len(L) - len(bad), 'low_confidence': [l['name'] for l in L if l.get('conf', {}).get('level') == 'low'],
                  'medium_confidence': sum(1 for l in L if l.get('conf', {}).get('level') == 'medium'), 'one_verse_only': [l['id'] for l in L if len(l.get('quotes', [])) < 2],
                  'journeys': {j['id']: len(j['stops']) for j in d['journeys']}, 'problems': bad}, ensure_ascii=False, indent=1))
sys.exit(1 if bad else 0)
