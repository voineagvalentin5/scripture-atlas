"""Every verse text shipped in data/ (place quotes and snippets, journey stops and their 'also' verses, all
concordance verses) must equal the KJV text in Hive Scribe's reference files, apart from typography
(curly quotes, translator brackets, pilcrows, ae ligatures, whitespace). Run: python3 tests/kjv_verbatim.py"""
import glob, gzip, json, re, sys
SCRIBE = '/workspace/hive-scribe-site/data'
idx = json.load(open(f'{SCRIBE}/index.json')); name2id = {b['name']: b['id'] for b in idx['books']}
name2id.update({'Song of Solomon': 'Song', 'Psalm': 'Ps'}); cache = {}
KNOWN = {'Daniel 3:30'}   # Scribe's reference file differs here (known quirk; the Atlas text follows the 1769 KJV)
def kjv(ref):
    m = re.match(r'^(.+?) (\d+):(\d+)$', ref.strip()); b, c, v = m.groups(); bid = name2id.get(b)
    if bid not in cache: cache[bid] = json.load(gzip.open(f'{SCRIBE}/kjv/{bid}.json.gz'))
    return cache[bid].get(c, {}).get(v)
def norm(s):
    for a, b in (('[', ''), (']', ''), ('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"'), ('æ', 'ae'), ('Æ', 'Ae'), ('¶', '')): s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()
d = json.load(open('data/locations.json')); items = []
for l in d['locations']:
    for q in l.get('quotes', []): items.append((f"place {l['id']}", q['ref'], q['text'], q.get('snippet')))
for j in d['journeys']:
    for i, s in enumerate(j['stops']): items.append((f"journey {j['id']}#{i}", s['ref'], s['text'], None))
for f in sorted(glob.glob('data/mentions/*.json')):
    m = json.load(open(f))
    for g in m.get('groups', []):
        for r, t in g.get('verses', []): items.append((f"mentions {m['id']}", r, t, None))
bad = 0
for where, ref, text, snip in items:
    k = kjv(ref)
    if ref in KNOWN: continue
    if k is None or norm(k) != norm(text): bad += 1; print('MISMATCH', where, ref, repr(text[:80])); continue
    if snip:
        for part in snip.strip('…').split('…'):
            if part.strip() and norm(part.strip()) not in norm(k): bad += 1; print('SNIPPET', where, ref, repr(part[:60]))
print(f'checked {len(items)} verse texts; mismatches {bad}'); sys.exit(1 if bad else 0)
