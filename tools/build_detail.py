"""v0.4.2 close-zoom detail (data/detail.json, assets/detail/hillshade-*.jpg). Run after build_geo.py:
  python3 tools/build_detail.py
Sources (all free, no keys, fetched once and cached under tools/sources/):
- Natural Earth 1:10m coastline, lakes and rivers (public domain), github.com/nvkelso/natural-earth-vector, for the wider
  region (Egypt, Mesopotamia, Asia Minor, Persia).
- OpenStreetMap (© OpenStreetMap contributors, ODbL 1.0) for the Levant core, where places sit closest together: the
  Mediterranean coastline (natural=coastline), the Sea of Galilee (relation 8630890), the Dead Sea (relation 9351124) and the
  Jordan River (relation 2246907). Fetched with Overpass queries saved beside the cache (tools/sources/osm/q_*.txt).
- Terrain shading: AWS Terrain Tiles / Mapzen Terrain (terrarium) at zoom 7 (region) and zoom 10 (Judea, Samaria and
  Galilee), turned into a grey hillshade (sun from the north-west, 45 degrees). Stored in Web Mercator like map tiles.
Geometry is simplified (Douglas-Peucker) and stored as integer deltas at 1e-4 degrees (about 11 m)."""
import io, json, math, pathlib, sys, time, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools/sources'
TERR = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'
UA = {'User-Agent': 'ScriptureAtlas-build/0.4.2 (offline atlas; one-time build fetch)'}
REGION = (22.0, 20.0, 52.0, 42.0)          # lon0, lat0, lon1, lat1: Natural Earth detail
LEVANT = (32.2, 29.4, 36.3, 36.3)          # OSM detail replaces Natural Earth inside this box
CORE = (34.15, 30.85, 36.15, 33.45)        # zoom-10 hillshade
bad = 0

def fetch(url, path):
    if path.exists(): return path.read_bytes()
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: b = r.read()
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(b); time.sleep(0.1); return b
        except Exception as e:
            if i == 3: print('fetch failed', url, e); return None
            time.sleep(2 + 3 * i)

def dp(pts, tol):                           # Douglas-Peucker, iterative
    if len(pts) < 3: return pts
    a = np.asarray(pts, float); keep = np.zeros(len(a), bool); keep[0] = keep[-1] = True; st = [(0, len(a) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1: continue
        p, q = a[i], a[j]; d = q - p; L = math.hypot(*d)
        seg = a[i + 1:j] - p
        dist = np.abs(seg[:, 0] * d[1] - seg[:, 1] * d[0]) / L if L > 0 else np.hypot(seg[:, 0], seg[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol: keep[i + 1 + k] = True; st += [(i, i + 1 + k), (i + 1 + k, j)]
    return a[keep].tolist()

def pip(x, y, ring):
    ins = False; j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]; xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: ins = not ins
        j = i
    return ins
def inbox(x, y, b): return b[0] <= x <= b[2] and b[1] <= y <= b[3]
def clip_lines(line, b, inside=True):
    """split a polyline into runs whose points are inside (or outside) box b"""
    out, cur = [], []
    for x, y in line:
        if inbox(x, y, b) == inside: cur.append([x, y])
        else:
            if len(cur) > 1: out.append(cur)
            cur = []
    if len(cur) > 1: out.append(cur)
    return out
def enc(line):
    r, px, py = [], 0, 0
    for x, y in line:
        ix, iy = round(x * 1e4), round(y * 1e4); r += [ix - px, iy - py]; px, py = ix, iy
    return r
def lines_of(g):
    t, c = g['type'], g['coordinates']
    return [c] if t == 'LineString' else c if t == 'MultiLineString' else [r for r in c] if t == 'Polygon' else [r for p in c for r in p]

# ---------- Natural Earth, wider region ----------
def ne(name):
    p = SRC / f'{name}.geojson'
    b = fetch(f'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{name}.geojson', p)
    return json.loads(b)
coast, rivers, lakes = [], [], []
for f in ne('ne_10m_coastline')['features']:
    for l in lines_of(f['geometry']):
        for run in clip_lines(l, REGION):
            for r2 in clip_lines(run, LEVANT, inside=False): coast.append(dp(r2, 0.004))
for f in ne('ne_10m_rivers_lake_centerlines')['features']:
    p = f['properties']
    if p.get('featurecla') != 'River' or p.get('name') == 'Jordan': continue
    for l in lines_of(f['geometry']):
        for run in clip_lines(l, REGION):
            if len(run) > 1: rivers.append({'n': p.get('name') or '', 'l': dp(run, 0.003)})
for f in ne('ne_10m_lakes')['features']:
    p = f['properties']
    if p.get('name') in ('Sea of Galilee', 'Dead Sea'): continue
    for ring in lines_of(f['geometry'])[:1] if f['geometry']['type'] == 'Polygon' else [pp[0] for pp in f['geometry']['coordinates']]:
        if all(inbox(x, y, REGION) for x, y in ring): lakes.append({'n': p.get('name') or '', 'r': dp(ring, 0.002), 'src': 'ne'})

# ---------- OpenStreetMap, Levant core ----------
def osm(name):
    d = json.loads((SRC / 'osm' / name).read_text())
    assert 'ODbL' in d.get('osm3s', {}).get('copyright', ''), name
    return d['elements']
def join(ways):                              # chain way geometries into rings / lines by shared end points
    segs = [[(round(p['lon'], 7), round(p['lat'], 7)) for p in w] for w in ways if len(w) > 1]; out = []
    while segs:
        cur = segs.pop(0); grown = True
        while grown:
            grown = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]: cur += s[1:]
                elif s[-1] == cur[-1]: cur += s[::-1][1:]
                elif s[-1] == cur[0]: cur = s[:-1] + cur
                elif s[0] == cur[0]: cur = s[::-1][:-1] + cur
                else: continue
                segs.pop(i); grown = True; break
        out.append([list(p) for p in cur])
    return out
osm_coast = join([e['geometry'] for e in osm('coast.json') if e['type'] == 'way'])
for l in osm_coast:
    for run in clip_lines(l, LEVANT): coast.append(dp(run, 0.0005))
for e in osm('water.json'):
    nm = e['tags'].get('name:en')
    rings = join([m['geometry'] for m in e['members'] if m.get('role') == 'outer' and m.get('geometry')])
    for r in rings:
        if len(r) > 20: lakes.append({'n': nm, 'r': dp(r, 0.0003), 'src': 'osm', 'id': e['id']})
for e in osm('jordan.json'):
    if e['type'] != 'relation': continue
    main = [m['geometry'] for m in e['members'] if m['type'] == 'way' and m.get('role') in ('main_stream', '', 'main') and m.get('geometry')]
    for l in join(main):
        # the relation runs on through the Sea of Galilee; a river line is drawn only where there is river, not across the lake
        runs, cur = [], []
        for pt in l:
            if any(pip(pt[0], pt[1], lk['r']) for lk in lakes if lk['src'] == 'osm'):
                if len(cur) > 1: runs.append(cur)
                cur = []
            else: cur.append(pt)
        if len(cur) > 1: runs.append(cur)
        for r in runs: rivers.append({'n': 'Jordan', 'l': dp(r, 0.0003), 'src': 'osm', 'id': e['id']})
gal = [l for l in lakes if l['n'] == 'Sea of Galilee']; dea = [l for l in lakes if l['n'] == 'Dead Sea']; jor = [r for r in rivers if r['n'] == 'Jordan']
if not gal or not dea or not jor: bad += 1; print('MISSING OSM FEATURE', len(gal), len(dea), len(jor))
# the Jordan must run from the Sea of Galilee region (north of 32.7) to the Dead Sea's north end (about 31.76)
jl = [p for r in jor for p in r['l']]
if jl and not (max(y for _, y in jl) > 32.7 and min(y for _, y in jl) < 31.85): bad += 1; print('JORDAN EXTENT ODD', max(y for _, y in jl), min(y for _, y in jl))

detail = {'version': 1, 'region': REGION, 'levant': LEVANT,
          'sources': {'ne': 'Natural Earth 1:10m (public domain)', 'osm': '© OpenStreetMap contributors, ODbL 1.0',
                      'terrain': 'AWS Terrain Tiles / Mapzen Terrain (SRTM, ETOPO1, GMTED2010 and others)'},
          'coast': [enc(l) for l in coast if len(l) > 1],
          'rivers': [{'n': r['n'], 'osm': r.get('src') == 'osm', 'p': enc(r['l'])} for r in rivers],
          'lakes': [{'n': l['n'], 'osm': l['src'] == 'osm', 'p': enc(l['r'])} for l in lakes]}

# ---------- hillshade ----------
def merc_px(lat, lng, z):
    n = 2 ** z * 256
    return (lng + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
def hillshade(box, z, exag, name, q):
    x0, y0 = merc_px(box[3], box[0], z); x1, y1 = merc_px(box[1], box[2], z)
    tx0, ty0, tx1, ty1 = int(x0 // 256), int(y0 // 256), int(x1 // 256), int(y1 // 256)
    H = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.float32)
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            b = fetch(TERR.format(z=z, x=tx, y=ty), SRC / 'terrain' / str(z) / str(tx) / f'{ty}.png')
            if not b: raise SystemExit('terrain tile missing')
            a = np.asarray(Image.open(io.BytesIO(b)).convert('RGB'), np.float32)
            H[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    H = np.maximum(H, -450)                          # keep the Dead Sea floor flat-ish; bathymetry is not shaded
    lat_mid = (box[1] + box[3]) / 2; m = 156543.03 * math.cos(math.radians(lat_mid)) / 2 ** z
    gy, gx = np.gradient(H * exag, m)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    az, alt = math.radians(315), math.radians(45)
    hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - math.pi / 2 - aspect)
    hs = np.clip(hs / math.sin(alt) * 0.5, 0, 1)
    # the open sea stays flat grey (no bathymetry): mask with the Natural Earth 1:10m land polygons
    mask = Image.new('L', (H.shape[1], H.shape[0]), 0); md = ImageDraw.Draw(mask)
    def px(lng, lat): X, Y = merc_px(max(-85, min(85, lat)), lng, z); return (X - tx0 * 256, Y - ty0 * 256)
    for f in LAND:
        g = f['geometry']; polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for poly in polys:
            if not any(box[0] - 2 <= x <= box[2] + 2 and box[1] - 2 <= y <= box[3] + 2 for x, y in poly[0][::5]): continue
            md.polygon([px(x, y) for x, y in poly[0]], fill=255)
            for hole in poly[1:]: md.polygon([px(x, y) for x, y in hole], fill=0)
    land = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    hs = 0.5 + (hs - 0.5) * land
    crop = (int(x0) - tx0 * 256, int(y0) - ty0 * 256, int(x1) - tx0 * 256, int(y1) - ty0 * 256)
    img = Image.fromarray((hs * 255).astype(np.uint8), 'L').crop(crop)
    out = ROOT / 'assets/detail' / f'hillshade-{name}.jpg'; out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=q, optimize=True, progressive=True)
    # exact bounds of the cropped pixels, back in degrees (the mesh maps v linearly in Mercator y)
    n = 2 ** z * 256
    lon = lambda px: px / n * 360 - 180
    lat = lambda py: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * py / n))))
    b = [lon(int(x0)), lat(int(y1)), lon(int(x1)), lat(int(y0))]
    print(f'hillshade-{name}: z{z} {img.size[0]}x{img.size[1]} {out.stat().st_size // 1024} KB, tiles {(tx1 - tx0 + 1) * (ty1 - ty0 + 1)}')
    return {'file': f'assets/detail/hillshade-{name}.jpg', 'bounds': [round(v, 6) for v in b], 'z': z, 'size': img.size}
LAND = ne('ne_10m_land')['features']
detail['hillshade'] = [hillshade(REGION, 7, 2.2, 'region', 80), hillshade(CORE, 10, 1.4, 'core', 78)]
pts = sum(len(l) // 2 for l in detail['coast']) + sum(len(r['p']) // 2 for r in detail['rivers']) + sum(len(l['p']) // 2 for l in detail['lakes'])
(ROOT / 'data/detail.json').write_text(json.dumps(detail, separators=(',', ':')))
print(f"detail.json: {len(detail['coast'])} coast lines, {len(detail['rivers'])} rivers, {len(detail['lakes'])} lakes, {pts} points, "
      f"{(ROOT / 'data/detail.json').stat().st_size // 1024} KB; problems: {bad}")
sys.exit(1 if bad else 0)
