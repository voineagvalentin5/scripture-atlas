"""Round 5/6 data: elevation, rivers, terrain profiles (data/geography.json) and archaeology records (data/archaeology.json).

Every number comes from a named source; where a source has nothing the output says so (null + reason). Nothing is estimated by hand.
  * Elevation: AWS Terrain Tiles ("terrarium" encoding: elevation_m = R*256 + G + B/256 - 32768), sampled bilinearly.
    The tiles are a mosaic of SRTM, ETOPO1, GMTED and other public datasets (attribution list:
    https://github.com/tilezen/joerd/blob/master/docs/attribution.md). Place elevations at zoom 10 (~150 m pixels),
    route profiles at zoom 8 (~600 m pixels).
  * Wikidata elevation above sea level (P2044) and instance-of (P31) / heritage designation (P1435): CC0.
  * Pleiades gazetteer place records: CC BY 3.0 ("Copyright © The Contributors").
  * Rivers: the Natural Earth lines already in data/geo.json (public domain).
Run: python3 tools/build_geography.py   (downloads into tools/sources/, which is git-ignored; reruns use the cache)
"""
import io, json, math, re, pathlib, sys, time, urllib.request, urllib.parse
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools' / 'sources'
UA = {'User-Agent': 'ScriptureAtlas-build/0.4 (local, non-commercial research build; contact via codex-hive.com)'}
TERR = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'

def fetch(url, path, binary=False):
    path = pathlib.Path(path)
    if path.exists(): return path.read_bytes() if binary else path.read_text()
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: data = r.read()
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(data); time.sleep(0.15)
            return data if binary else data.decode()
        except Exception as e:
            if i == 3: print('  fetch failed', url, e); return None
            time.sleep(2 + i * 3)

# ---------- terrain ----------
_tiles = {}
def tile(z, x, y):
    k = (z, x, y)
    if k not in _tiles:
        b = fetch(TERR.format(z=z, x=x, y=y), SRC / 'terrain' / str(z) / str(x) / f'{y}.png', binary=True)
        _tiles[k] = Image.open(io.BytesIO(b)).convert('RGB').load() if b else None
    return _tiles[k]
def elev(lat, lng, z):
    n = 2 ** z
    fx = (lng + 180) / 360 * n * 256
    fy = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n * 256
    x0, y0 = math.floor(fx - 0.5), math.floor(fy - 0.5); tx, ty = fx - 0.5 - x0, fy - 0.5 - y0
    def px(X, Y):
        t = tile(z, X // 256, Y // 256)
        if t is None: return None
        r, g, b = t[X % 256, Y % 256]; return r * 256 + g + b / 256 - 32768
    v = [px(x0, y0), px(x0 + 1, y0), px(x0, y0 + 1), px(x0 + 1, y0 + 1)]
    if any(a is None for a in v): return None
    return (v[0] * (1 - tx) + v[1] * tx) * (1 - ty) + (v[2] * (1 - tx) + v[3] * tx) * ty

def gc(a, b, f):   # point at fraction f along the great circle a->b ([lat,lng])
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    d = hav(a, b) / 6371.0
    if d < 1e-9: return a
    A, B = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
    x = A * math.cos(la1) * math.cos(lo1) + B * math.cos(la2) * math.cos(lo2)
    y = A * math.cos(la1) * math.sin(lo1) + B * math.cos(la2) * math.sin(lo2)
    zz = A * math.sin(la1) + B * math.sin(la2)
    return [math.degrees(math.atan2(zz, math.hypot(x, y))), math.degrees(math.atan2(y, x))]
def hav(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))
def seg_dist_km(p, a, b):   # distance from point p to segment a-b (local equirectangular; fine for < a few hundred km)
    k = math.cos(math.radians(p[0]))
    ax, ay, bx, by, px_, py_ = a[1] * k, a[0], b[1] * k, b[0], p[1] * k, p[0]
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px_ - ax) * dx + (py_ - ay) * dy) / L))
    return math.hypot(px_ - ax - t * dx, py_ - ay - t * dy) * 111.32

# ---------- Wikidata ----------
def wikidata(qids):
    out = {}
    need = [q for q in qids if not (SRC / 'wikidata' / f'{q}.json').exists()]
    for i in range(0, len(need), 40):
        chunk = need[i:i + 40]
        url = 'https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(chunk), 'props': 'claims|labels', 'languages': 'en', 'format': 'json'})
        txt = fetch(url, SRC / 'wikidata' / f'_batch_{chunk[0]}_{len(chunk)}.json')
        if not txt: continue
        for q, ent in json.loads(txt).get('entities', {}).items():
            (SRC / 'wikidata' / f'{q}.json').write_text(json.dumps({'entities': {q: ent}}))
    for q in qids:
        f = SRC / 'wikidata' / f'{q}.json'
        if f.exists(): out[q] = json.loads(f.read_text())['entities'].get(q) or next(iter(json.loads(f.read_text())['entities'].values()))
    return out
def labels(qids):
    qids = sorted(set(qids)); res = {}
    cache = SRC / 'wikidata' / '_labels.json'
    have = json.loads(cache.read_text()) if cache.exists() else {}
    need = [q for q in qids if q not in have]
    for i in range(0, len(need), 50):
        url = 'https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'ids': '|'.join(need[i:i + 50]), 'props': 'labels', 'languages': 'en', 'format': 'json'})
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: d = json.loads(r.read())
        for q, e in d.get('entities', {}).items(): have[q] = (e.get('labels', {}).get('en') or {}).get('value')
        time.sleep(0.2)
    cache.write_text(json.dumps(have, ensure_ascii=False))
    return {q: have.get(q) for q in qids}
def claims(ent, pid):
    return [c for c in (ent or {}).get('claims', {}).get(pid, []) if c.get('mainsnak', {}).get('snaktype') == 'value' and c.get('rank') != 'deprecated']

JORDAN_MOUTH_LAT = 31.76
def clean_label(t):
    """OpenBible candidate labels are raw build strings ("Moab 1", "another name for Pithom", "within 1 km of Baal-zephon");
    never show them raw (Cosmo review M4, recheck NEW-M1)."""
    t = (t or '').strip()
    t = re.sub(r'^another name for\s+', 'possibly the same as ', t)
    t = re.sub(r'^(?:within|about)\s+[\d.]+\s*k?m\s+(?:of|around)\s+', 'near ', t)
    t = re.sub(r'^region around\s+', 'the region around ', t)
    return re.sub(r"(?<=[A-Za-z’')])\s+\d+\b", '', t).strip()
def clean_candidate(c, p):
    c['label'] = clean_label(c.get('label'))
    if isinstance(c.get('lat'), (int, float)):
        c['pinKm'] = round(hav([c['lat'], c['lng']], [p['lat'], p['lng']]), 1)
        c['onMap'] = c['pinKm'] <= 2      # "shown on the map" only when the pin really is this candidate
    if p['slug'] == 'golgotha' and 'hill' in (c.get('types') or []):   # recheck NEW-N4: the "hill" idea is OpenBible's class, not Scripture's
        c['note'] = 'OpenBible.info classes this as a hill; Scripture says only “a place called the place of a skull” (John 19:17).'
    return c
def main():
    eng = json.loads((ROOT / 'data' / 'engine' / 'engine.json').read_text())
    E = eng['entities']; places = [e for e in E.values() if e['type'] == 'place']
    loc = json.loads((ROOT / 'data' / 'locations.json').read_text()); geo = json.loads((ROOT / 'data' / 'geo.json').read_text())
    jer = E['place:jerusalem']
    wd = wikidata(sorted({p['links']['wikidata'] for p in places if (p.get('links') or {}).get('wikidata')}))
    inst = {q: [c['mainsnak']['datavalue']['value']['id'] for c in claims(e, 'P31')] for q, e in wd.items()}
    herit = {q: [c['mainsnak']['datavalue']['value']['id'] for c in claims(e, 'P1435')] for q, e in wd.items()}
    lab = labels([x for v in list(inst.values()) + list(herit.values()) for x in v])

    G = {'_notice': 'Scripture Atlas geography data. Elevation: AWS Terrain Tiles (terrarium; SRTM, ETOPO1, GMTED and others, see '
         'https://github.com/tilezen/joerd/blob/master/docs/attribution.md); Wikidata P2044 (CC0). Rivers: Natural Earth (public domain). '
         'Distances are great-circle distances between marker positions. Profiles follow a straight great-circle line between stops, not the real road.',
         'places': {}, 'profiles': {}}
    A = {'_notice': 'Scripture Atlas archaeology data. Identification candidates and site coordinates: OpenBible.info Bible Geocoding Data (CC BY 4.0). '
         'Gazetteer records: Pleiades (CC BY 3.0, © The Contributors). Classes and heritage designations: Wikidata (CC0). '
         'Nothing here is a claim of Scripture Atlas; each item names its source.', 'places': {}}
    for p in places:
        sl = p['slug']; links = p.get('links') or {}
        g = {'kind': p['kind'], 'lat': p['lat'], 'lng': p['lng']}
        if p['kind'] in ('place', 'mountain'):
            e = elev(p['lat'], p['lng'], 10)
            g['elevation'] = None if e is None else {'m': round(e), 'source': 'terrain-tiles', 'note': 'sampled at the marker position (~150 m grid)'}
            if e is None: g['elevationNote'] = 'no reliable data: the terrain tile could not be read'
        else:
            g['elevation'] = None
            g['elevationNote'] = {'region': 'no single elevation: this is a region, not a point', 'water': 'no reliable data: a point sample over water gives the sea or lake bed, not the surface'}.get(p['kind'], 'no reliable data')
        q = links.get('wikidata')
        if q and q in wd:
            el = claims(wd[q], 'P2044')
            if el:
                v = el[0]['mainsnak']['datavalue']['value']; unit = v.get('unit', '').rsplit('/', 1)[-1]
                amt = float(v['amount']); m = amt * 0.3048 if unit == 'Q3710' else amt if unit in ('Q11573', '1') else None
                # a river's or sea's Wikidata elevation is usually its source or surface at one end (Jordan: 2,814 m near Hermon), so it is
                # not shown for water (Cosmo recheck NEW-S7); for a region it is one summit or point, and says so
                if m is not None and p['kind'] != 'water':
                    g['wikidataElevation'] = {'m': round(m), 'qid': q}
                    if p['kind'] == 'region': g['wikidataElevation']['note'] = 'a single summit or point, not the whole region'
        # rivers within 40 km
        near = []
        for r in geo['rivers']:
            segs = [(l[i], l[i + 1]) for l in r['lines'] for i in range(len(l) - 1)]
            # the Jordan ends at the Dead Sea's north shore (~31.76 N); Natural Earth's line runs on down the lake (Cosmo recheck NEW-S6)
            if r['name'] == 'Jordan': segs = [(a, b) for a, b in segs if min(a[1], b[1]) >= JORDAN_MOUTH_LAT]
            if not segs: continue
            d = min(seg_dist_km([p['lat'], p['lng']], [a[1], a[0]], [b[1], b[0]]) for a, b in segs)
            if d <= 40 and not any(n['name'] == r['name'] for n in near): near.append({'name': r['name'], 'km': round(d, 1)})
            elif d <= 40: n = next(n for n in near if n['name'] == r['name']); n['km'] = min(n['km'], round(d, 1))
        g['rivers'] = sorted(near, key=lambda x: x['km'])
        g['toJerusalemKm'] = round(hav([p['lat'], p['lng']], [jer['lat'], jer['lng']]))
        G['places'][sl] = g
        # archaeology
        a = {'candidates': [clean_candidate(dict(c), p) for c in p.get('candidates', [])], 'links': {k: links[k] for k in ('openbible', 'wikidata', 'pleiades', 'dare', 'odb') if k in links}}
        for c in a['candidates']:
            s = E.get(c.get('site') or '')
            if s: c['precision'] = s.get('precision'); c['coordSource'] = s.get('coordSource')
        if q and q in wd:
            a['wikidata'] = {'qid': q, 'instanceOf': [lab.get(x) or x for x in inst.get(q, [])][:6], 'heritage': [lab.get(x) or x for x in herit.get(q, [])][:4]}
        pl = links.get('pleiades')
        if pl:
            txt = fetch(f'https://pleiades.stoa.org/places/{pl}/json', SRC / 'pleiades' / f'{pl}.json')
            if txt:
                d = json.loads(txt)
                per = sorted({t.get('timePeriod') for l in d.get('locations', []) + d.get('names', []) for t in l.get('attestations', []) if t.get('timePeriod')})
                a['pleiades'] = {'id': pl, 'title': d.get('title'), 'description': d.get('description'), 'placeTypes': d.get('placeTypes', []),
                                 'periods': per, 'names': sorted({n.get('romanized') or n.get('attested') for n in d.get('names', []) if n.get('romanized') or n.get('attested')})[:12],
                                 'rights': 'CC BY 3.0, © The Contributors (Pleiades)'}
        A['places'][sl] = a
    # terrain profiles along journey legs (round 6)
    for j in loc['journeys']:
        legs = []
        st = j['stops']
        for i in range(1, len(st)):
            a, b = st[i - 1], st[i]
            if (a['lat'], a['lng']) == (b['lat'], b['lng']): continue
            km = hav([a['lat'], a['lng']], [b['lat'], b['lng']])
            mode = 'none' if b.get('breakBefore') else 'sea' if b.get('via') == 'sea' else 'uncertain' if (a.get('certainty') == 'uncertain' or b.get('certainty') == 'uncertain' or 'illustrative' in (a.get('caption') or '') + (b.get('caption') or '')) else 'land'
            leg = {'from': i - 1, 'to': i, 'mode': mode, 'km': round(km)}
            if mode in ('land', 'uncertain'):
                n = max(8, min(64, int(km / 4)))
                es = [elev(*gc([a['lat'], a['lng']], [b['lat'], b['lng']], k / n), 8) for k in range(n + 1)]
                if any(e is None for e in es): leg['profile'] = None; leg['note'] = 'no reliable data for part of this line'
                else:
                    es = [round(e) for e in es]
                    leg['profile'] = es; leg['min'] = min(es); leg['max'] = max(es)
                    leg['ascent'] = sum(max(0, es[k + 1] - es[k]) for k in range(n)); leg['descent'] = sum(max(0, es[k] - es[k + 1]) for k in range(n))
            legs.append(leg)
        G['profiles'][j['id']] = legs
    (ROOT / 'data' / 'geography.json').write_text(json.dumps(G, ensure_ascii=False, separators=(',', ':')))
    (ROOT / 'data' / 'archaeology.json').write_text(json.dumps(A, ensure_ascii=False, separators=(',', ':')))
    ne = sum(1 for g in G['places'].values() if g.get('elevation')); nw = sum(1 for g in G['places'].values() if g.get('wikidataElevation'))
    npl = sum(1 for a in A['places'].values() if a.get('pleiades'))
    print(json.dumps({'places': len(G['places']), 'elevation_tiles': ne, 'elevation_wikidata': nw, 'pleiades_records': npl,
                      'profiles': sum(len(v) for v in G['profiles'].values()), 'tiles_cached': len(_tiles)}))
main()
