"""Builds data/geo.json: rivers + historical territory layers for Scripture Atlas.
Sources (downloaded to tools/sources/ on first run, not shipped):
  - aourednik/historical-basemaps (GeoJSON world_bcXXXX files), GPL-3.0  -> features marked source:"hb"
  - Natural Earth 10m rivers & lake centerlines, public domain             -> rivers
  - Hand-drawn approximate outlines (this file, own work)                    -> features marked source:"approx"
Usage: python3 tools/build_geo.py"""
NOTICE = "MODIFIED WORK. Territory shapes are derived from historical-basemaps by A. Ourednik (https://github.com/aourednik/historical-basemaps, GPL-3.0), modified by Codex Hive Labs for Scripture Atlas on 2026-11-26: clipped to the Near East / Mediterranean, simplified, renamed and recoloured, with some hand-drawn approximate outlines added (features with source 'approx'). This file is distributed under the GNU GPL v3.0; see LICENSE-geo.txt. Rivers: Natural Earth (public domain)."
import json, pathlib, urllib.request
from shapely.geometry import shape, mapping, Polygon, MultiPolygon, box, Point
from shapely.ops import unary_union
ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'tools/sources'; SRC.mkdir(exist_ok=True)
HB = 'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/world_{}.geojson'
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson'
REGION = (-14, 8, 82, 60)   # lng0, lat0, lng1, lat1 — the overlay texture covers this box
CLIP = box(*REGION)
TOL = 0.035

def get(name, url):
    p = SRC / name
    if not p.exists():
        for cand in (pathlib.Path('/tmp/hb') / name, pathlib.Path('/tmp/sa2') / name):
            if cand.exists(): p.write_bytes(cand.read_bytes()); break
        else: urllib.request.urlretrieve(url, p)
    return json.loads(p.read_text())
_hb = {}
def hb(year, name):
    if year not in _hb: _hb[year] = get(f'world_{year}.geojson', HB.format(year))
    gs = [shape(f['geometry']) for f in _hb[year]['features'] if f['geometry'] and f['properties'].get('NAME') == name]
    assert gs, (year, name)
    return unary_union(gs).buffer(0)

def approx(pts): return Polygon(pts).buffer(0)

# Hand-drawn approximate outlines, [lng, lat]. Deliberately simple; boundaries of the period are debated.
UNITED = [(34.55,31.6),(34.75,32.1),(34.9,32.6),(35.0,32.85),(35.15,33.1),(35.55,33.3),(35.85,33.3),(36.2,33.0),(36.5,32.6),(36.3,32.0),
          (36.0,31.4),(35.6,31.2),(35.4,30.9),(35.1,30.6),(34.75,30.5),(34.5,31.0)]
ISRAEL = [(34.8,32.0),(34.9,32.6),(35.0,32.85),(35.15,33.1),(35.55,33.3),(35.9,33.25),(36.2,32.9),(36.1,32.3),(35.75,31.95),(35.5,31.87),(35.25,31.95),(35.0,31.98)]
JUDAH = [(34.95,31.95),(35.25,31.95),(35.5,31.84),(35.45,31.5),(35.4,31.0),(35.15,30.6),(34.75,30.5),(34.6,30.95),(34.8,31.4),(34.85,31.75)]
NEO_ASSYRIA = [(34.4,31.4),(34.9,32.6),(35.2,33.6),(35.8,34.8),(35.9,36.2),(34.6,36.8),(33.5,36.3),(33.8,37.3),(36.5,37.9),(38.5,38.2),(40.5,38.0),
          (43.0,37.6),(44.5,37.0),(45.8,36.0),(46.8,35.0),(47.5,33.8),(47.0,32.5),(47.8,31.0),(48.0,30.2),(47.5,29.9),(46.5,30.4),(44.5,31.3),
          (42.5,33.2),(40.5,34.2),(39.0,34.3),(37.5,33.3),(36.6,32.0),(36.0,31.0),(35.5,30.5),(34.9,30.0),(34.3,31.0)]
NEO_BABYLON = [(34.3,31.2),(34.9,32.6),(35.2,33.6),(35.8,34.8),(35.9,36.2),(36.5,36.9),(38.0,37.1),(39.5,37.2),(41.5,36.9),(43.3,36.6),(44.5,35.6),
          (45.5,34.4),(46.5,33.0),(47.6,31.6),(48.2,30.3),(47.5,29.9),(46.3,30.6),(44.3,31.4),(42.3,33.0),(40.5,34.2),(38.8,33.8),(37.2,32.6),
          (36.4,31.2),(35.5,30.3),(34.9,29.8),(34.3,30.9)]
PROV = {
 'Italia':    [(7.5,43.8),(7.0,45.8),(10.5,46.6),(13.7,46.5),(13.8,45.6),(12.3,44.3),(13.6,43.5),(15.0,42.0),(16.2,41.4),(18.5,40.1),(17.2,40.5),
               (16.6,39.6),(17.1,39.0),(16.0,38.0),(15.6,38.0),(15.7,39.4),(14.9,40.4),(14.0,40.8),(12.5,41.6),(11.2,42.4),(10.2,43.9),(8.8,44.4)],
 'Macedonia': [(19.4,40.4),(19.5,41.8),(21.0,42.2),(23.0,41.8),(24.5,41.3),(25.0,40.9),(24.0,40.2),(23.4,39.9),(22.6,40.5),(22.6,39.6),(22.0,39.5),(20.7,39.3),(20.0,39.6)],
 'Achaia':    [(20.7,39.3),(22.0,39.5),(23.4,39.2),(24.2,38.4),(24.05,37.65),(23.4,37.85),(23.15,37.3),(23.2,36.45),(22.4,36.4),(21.7,36.8),(21.1,37.8),(21.3,38.4)],
 'Asia':      [(26.2,40.3),(27.5,40.4),(29.0,40.2),(30.5,39.8),(31.0,38.6),(30.0,37.5),(29.4,36.7),(28.0,36.6),(27.3,37.0),(26.8,38.0),(26.3,38.5),(26.6,39.2),(26.1,39.5)],
 'Cilicia':   [(33.6,36.2),(33.9,37.2),(35.2,37.5),(36.3,37.1),(36.2,36.6),(35.8,36.7),(35.2,36.6),(34.6,36.8),(34.0,36.3)],
 'Syria':     [(35.1,33.1),(35.6,33.9),(35.9,35.0),(35.8,36.2),(36.2,36.6),(36.3,37.1),(37.8,37.0),(38.3,36.6),(38.8,35.9),(38.0,34.3),(36.9,33.4),(36.6,32.7),(36.0,32.6),(35.65,33.25)],
 'Judaea':    [(34.3,31.3),(34.6,31.7),(34.85,32.4),(34.95,32.7),(35.2,32.55),(35.55,32.4),(35.55,31.8),(35.4,31.0),(35.0,30.9),(34.5,31.0)],
 'Galilee':   [(35.05,32.85),(35.1,33.1),(35.6,33.2),(35.65,32.7),(35.55,32.55),(35.2,32.55)],
}
GOLD, TEAL, ROSE, VIOLET, SAND, BLUE, GREEN = '#F2A900', '#3fc1b5', '#e0705a', '#a48cf0', '#e6c58a', '#5aa0ff', '#8fd16a'
def F(name, geom, color, source, sub=False, label_at=None):
    return dict(name=name, geom=geom, color=color, source=source, sub=sub, label_at=label_at)
LAYERS = [
 dict(id='patriarchs', era='patriarchs', name='Age of the Patriarchs', date='c. 2000 BC', features=[
   F('Egypt (Middle Kingdom)', hb('bc2000','Egypt'), GOLD, 'hb'), F('Canaan', hb('bc2000','Canaan'), TEAL, 'hb'),
   F('Sumer & Akkad (Ur III)', hb('bc2000','Ur'), ROSE, 'hb'), F('Elam', hb('bc2000','Elam'), VIOLET, 'hb')]),
 dict(id='exodus', era='exodus', name='Egypt and Canaan', date='c. 1400 BC', features=[
   F('Egypt (New Kingdom)', hb('bc1500','Egypt'), GOLD, 'hb'), F('Canaan', hb('bc2000','Canaan'), TEAL, 'hb'),
   F('Hittite Empire', hb('bc1500','Hittites'), VIOLET, 'hb'), F('Babylonia (Kassite)', hb('bc1500','Babylonia'), ROSE, 'hb'),
   F('Assyria', hb('bc1500','Assyria'), SAND, 'hb')]),
 dict(id='united', era='kingdoms', name='United Kingdom of Israel', date='c. 1000 BC', features=[
   F('United Kingdom of Israel', approx(UNITED), GOLD, 'approx'), F('Egypt', hb('bc1000','Egypt'), SAND, 'hb'),
   F('Assyria', hb('bc1000','Assyria'), ROSE, 'hb'), F('Babylonia', hb('bc1000','Babylonia'), VIOLET, 'hb')]),
 dict(id='divided', era='kingdoms', name='Kingdoms of Israel and Judah', date='c. 850 BC', features=[
   F('Kingdom of Israel', approx(ISRAEL), TEAL, 'approx', True), F('Kingdom of Judah', approx(JUDAH), GOLD, 'approx', True),
   F('Egypt', hb('bc1000','Egypt'), SAND, 'hb'), F('Assyria', hb('bc1000','Assyria'), ROSE, 'hb'), F('Babylonia', hb('bc1000','Babylonia'), VIOLET, 'hb')]),
 dict(id='assyria', era='prophets', name='Neo-Assyrian Empire', date='c. 670 BC', features=[
   F('Neo-Assyrian Empire', approx(NEO_ASSYRIA), ROSE, 'approx', label_at=(41.5, 35.4)), F('Egypt', hb('bc700','Egypt'), SAND, 'hb'),
   F('Urartu', hb('bc700','Urartu'), VIOLET, 'hb'), F('Elam', hb('bc700','Elam'), TEAL, 'hb')]),
 dict(id='babylonia', era='prophets', name='Neo-Babylonian Empire', date='c. 560 BC', features=[
   F('Neo-Babylonian Empire', approx(NEO_BABYLON), GOLD, 'approx', label_at=(41.0, 33.8)), F('Egypt', hb('bc700','Egypt'), SAND, 'hb')]),
 dict(id='persia', era='prophets', name='Persian (Achaemenid) Empire', date='c. 500 BC', features=[
   F('Achaemenid Persian Empire', hb('bc500','Achaemenid Empire'), VIOLET, 'hb', label_at=(54.0, 33.0))]),
 dict(id='rome', era='nt', name='Roman Empire', date='c. AD 60', features=[
   F('Roman Empire', hb('bc1','Roman Empire'), GOLD, 'hb', label_at=(16.0, 47.0)),
   F('Nabataean Kingdom', hb('bc1','Nabatean Kingdom'), SAND, 'hb')] +
   [F(n, approx(p), TEAL if n in ('Judaea', 'Galilee') else GOLD, 'approx', True) for n, p in PROV.items()]),
]
def rings(g):
    g = g.intersection(CLIP).simplify(TOL, preserve_topology=True)
    polys = [g] if isinstance(g, Polygon) else [p for p in getattr(g, 'geoms', []) if isinstance(p, Polygon)]
    out = []
    for p in polys:
        if p.area < 0.02: continue
        out.append([[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords]] + [[[round(x, 3), round(y, 3)] for x, y in r.coords] for r in p.interiors])
    return out
res = {'_notice': NOTICE, 'region': REGION, 'layers': [], 'rivers': []}
for L in LAYERS:
    feats = []
    for f in L['features']:
        g = f['geom']; clipped = g.intersection(CLIP)
        la = f['label_at'] or (lambda c: (round(c.x, 2), round(c.y, 2)))(max(getattr(clipped, 'geoms', [clipped]), key=lambda p: p.area).representative_point())
        feats.append({'name': f['name'], 'color': f['color'], 'source': f['source'], 'sub': f['sub'], 'label': la, 'polys': rings(g)})
    res['layers'].append({k: L[k] for k in ('id', 'era', 'name', 'date')} | {'features': feats})
ne = get('rivers10.geojson', NE)
for f in ne['features']:
    n = f['properties'].get('name')
    if n in ('Tigris', 'Euphrates', 'Al Furat', 'Nile', 'Jordan'):
        g = shape(f['geometry']).intersection(CLIP).simplify(0.01)
        lines = [g] if g.geom_type == 'LineString' else list(getattr(g, 'geoms', []))
        res['rivers'].append({'name': 'Euphrates' if n == 'Al Furat' else n,
                              'lines': [[[round(x, 3), round(y, 3)] for x, y in l.coords] for l in lines if l.geom_type == 'LineString' and len(l.coords) > 1]})
(ROOT / 'data/geo.json').write_text(json.dumps(res, separators=(',', ':')))
# report which territory each place falls in for its layer
locs = json.loads((ROOT / 'data/locations.json').read_text())['locations']
for loc in locs:
    lay = next((l for l in res['layers'] if l['id'] == loc.get('layer')), None)
    hit = None
    if lay:
        for sub in (True, False):
            for f in lay['features']:
                if f['sub'] == sub and any(Polygon(p[0], p[1:]).contains(Point(loc['lng'], loc['lat'])) for p in f['polys']): hit = f['name']; break
            if hit: break
    print(f"{loc['name']:<22} {loc.get('layer') or '-':<11} {hit}")
print('geo.json', (ROOT / 'data/geo.json').stat().st_size, 'bytes')
