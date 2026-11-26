"""v0.4.2 close-zoom checks on desktop (1440x900) and a 390 px phone:
- first load requests no tiles, no detail data and no hillshade, and is not slower than v0.4.1 (served on BASE41, optional)
- at close zoom over Jerusalem, Jerusalem, Bethlehem, Bethany, the Mount of Olives and Emmaus are each separately clickable
  (also a little off the dot), and a tap between pins packed closer than a fingertip opens a spread of 44 px buttons
- EOxCloudless tiles are requested (no keys, no cookies), render (edge detail rises), and the credit shows in the footer
- no two visible labels overlap in sample views; clusters split with an animation; wheel zoom stops at the minimum height
- the standalone file, offline, requests nothing and still draws the vector detail and hillshade
Screenshots: preview/zoom/after-*.png (the before-*.png shots were taken from v0.4.1). Serve the folder on :8080 first.
Run: python3 tools/zoom_test.py [url] [v0.4.1 url]. Exit 1 on any failure."""
import os, asyncio, io, json, pathlib, re, statistics, sys, time
from PIL import Image, ImageFilter, ImageStat
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
BASE41 = sys.argv[2] if len(sys.argv) > 2 else 'http://localhost:8081/'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'preview' / 'zoom'; OUT.mkdir(parents=True, exist_ok=True)
STANDALONE = ROOT.parent / 'scripture-atlas-standalone' / 'Scripture_Atlas.html'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
DEVICES = [('desktop', {'width': 1440, 'height': 900}, False), ('phone', {'width': 390, 'height': 844}, True)]
VIEWS = {'jerusalem': (31.762, 35.228), 'galilee': (32.83, 35.56)}
TILE_RX = re.compile(r'^https://tiles\.maps\.eox\.at/wmts/1\.0\.0/s2cloudless_3857/default/g/\d+/\d+/\d+\.jpg$')
fails, report = [], {}
def check(dev, name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + f'[{dev}] {name}' + (f'  {info}' if info is not None and not ok else ''))
    if not ok: fails.append(f'{dev}: {name} {info}')
def edges(png, box):
    im = Image.open(io.BytesIO(png)).convert('L').crop(box)
    return ImageStat.Stat(im.filter(ImageFilter.FIND_EDGES)).mean[0]
LABELS = """() => { const r = [];
  for (const e of document.querySelectorAll('.label.on, .tlabel.on, .cluster:not([hidden]), .cluster.cap span')) {
    if (getComputedStyle(e).visibility === 'hidden' || +getComputedStyle(e).opacity < 0.5 && !e.classList.contains('on')) continue;
    const b = e.getBoundingClientRect(); if (b.width < 1 || b.right < 0 || b.left > innerWidth || b.bottom < 0 || b.top > innerHeight) continue;
    r.push({t: e.textContent.trim().slice(0, 30), c: e.className, b: [b.left, b.top, b.right, b.bottom]}); }
  const o = []; for (let i = 0; i < r.length; i++) for (let j = i + 1; j < r.length; j++) { const a = r[i].b, b = r[j].b;
    if (r[i].c.includes('cluster') && r[j].c === '' ) continue;
    if (a[0] < b[2] - 1 && a[2] > b[0] + 1 && a[1] < b[3] - 1 && a[3] > b[1] + 1) o.push([r[i].t, r[j].t]); }
  return {n: r.length, overlaps: o}; }"""

async def wait_tiles(pg, t=45):
    st = None
    for _ in range(t * 2):
        await pg.wait_for_timeout(500); st = await pg.evaluate('__atlas.detail')
        if st['visible'] > 0 and st['inflight'] == 0 and st['detail']: break
    await pg.wait_for_timeout(800); return await pg.evaluate('__atlas.detail')

async def first_load(p, url, vp, mobile, runs=3):
    times, ext = [], set()
    for _ in range(runs):
        b = await p.chromium.launch(args=ARGS); ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
        pg = await ctx.new_page(); reqs = []; pg.on('request', lambda r: reqs.append(r.url))
        t0 = time.perf_counter(); await pg.goto(url); await pg.wait_for_selector('#loader.done', state='attached', timeout=120000); dt = time.perf_counter() - t0
        await pg.wait_for_timeout(2500); times.append(dt); ext |= {u for u in reqs if 'eox' in u or 'data/detail.json' in u or 'hillshade' in u}
        await b.close()
    return statistics.median(times), ext

async def run(p, dev, vp, mobile):
    rep = report.setdefault(dev, {})
    # ---- first load: nothing extra, not slower than v0.4.1
    t42, extra = await first_load(p, URL, vp, mobile)
    check(dev, 'first load requests no tiles, detail data or hillshade', not extra, extra)
    try:
        t41, _ = await first_load(p, BASE41, vp, mobile)
        rep['firstLoad'] = {'v0.4.2_s': round(t42, 2), 'v0.4.1_s': round(t41, 2)}
        check(dev, f'first load not slower than v0.4.1 (median of 3: {t42:.2f}s vs {t41:.2f}s, 15% allowance)', t42 <= t41 * 1.15 + 0.3, rep['firstLoad'])
    except Exception as e:
        rep['firstLoad'] = {'v0.4.2_s': round(t42, 2), 'v0.4.1': f'not measured ({e.__class__.__name__})'}
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page(); errs, reqs, hdrs = [], [], []
    pg.on('console', lambda m: m.type == 'error' and 'preload' not in m.text and errs.append(m.text)); pg.on('pageerror', lambda e: errs.append(str(e)))
    def onreq(r):
        reqs.append(r.url)
        if 'eox' in r.url: hdrs.append(r.headers)
    pg.on('request', onreq)
    await pg.goto(URL); await pg.wait_for_selector('#loader.done', state='attached', timeout=120000)
    await pg.wait_for_function('() => window.__atlas && window.__atlas.viewAt', timeout=30000)
    minAlt = await pg.evaluate('__atlas.minAlt'); rep['minAltitude_km'] = round(minAlt * 63.71, 1)
    # ---- tiles
    la, ln = VIEWS['jerusalem']
    await pg.evaluate(f'__atlas.viewAt({la}, {ln})'); st = await wait_tiles(pg)
    rep['tiles'] = {k: st[k] for k in ('requested', 'loaded', 'failed', 'visible', 'z', 'cached')}
    eox = [u for u in reqs if 'eox' in u]
    check(dev, 'tiles requested from EOxCloudless 2016 (s2cloudless_3857) only', len(eox) > 0 and all(TILE_RX.match(u) for u in eox), eox[:3])
    check(dev, 'tile requests carry no key, query string or cookie', all('?' not in u for u in eox) and not any('cookie' in {k.lower() for k in h} for h in hdrs))
    check(dev, 'tiles loaded and visible', st['loaded'] > 0 and st['visible'] > 0, st)
    cfg = st['config']
    if mobile: check(dev, 'phone keeps it light: max zoom 12, 3 parallel loads, <= 16 tiles', cfg['maxZ'] == 12 and cfg['conc'] == 3 and cfg['maxTiles'] <= 16 and st['z'] <= 12, cfg)
    else: check(dev, 'desktop tile level reaches 13+', st['z'] >= 13, st['z'])
    ext = sorted({re.sub(r'^(https?://[^/]+).*', r'\1', u) for u in reqs if not u.startswith(URL) and not u.startswith('data:') and not u.startswith('blob:')})
    check(dev, 'no other external hosts', ext == ['https://tiles.maps.eox.at'], ext)
    cr = await pg.evaluate("(() => { const c = document.querySelector('#eox-credit'); const r = c.getBoundingClientRect(); return {hidden: c.hidden, text: c.textContent, w: r.width, h: r.height}; })()")
    check(dev, 'credit shown in the footer while tiles are on screen', not cr['hidden'] and cr['w'] > 0 and all(k in cr['text'] for k in ('EOxCloudless 2016', 'CC BY 4.0', 'Copernicus Sentinel data 2016')), cr)
    k = 2 if mobile else 1; box = (int(vp['width'] * 0.2 * k), int(vp['height'] * 0.25 * k), int(vp['width'] * 0.8 * k), int(vp['height'] * 0.6 * k))
    on = await pg.screenshot(); await pg.screenshot(path=str(OUT / f'after-{dev}-jerusalem.png'))
    await pg.evaluate('__atlas.tiles(false)'); await pg.wait_for_timeout(500); off = await pg.screenshot(); await pg.evaluate('__atlas.tiles(true)')
    e_on, e_off = edges(on, box), edges(off, box); rep['edgeDetail'] = {'tiles': round(e_on, 2), 'noTiles': round(e_off, 2)}
    check(dev, f'tiles render: edge detail {e_on:.1f} vs {e_off:.1f} without them', e_on > e_off * (1.25 if mobile else 1.5), rep['edgeDetail'])   # phones load one level coarser
    nl = await pg.evaluate(LABELS); rep.setdefault('labels', {})['jerusalem-close'] = nl
    check(dev, f'no overlapping labels, Jerusalem close-up ({nl["n"]} labels)', not nl['overlaps'], nl['overlaps'])
    # ---- the three (five) places are separately clickable
    shown = await pg.evaluate("['jerusalem','bethlehem','bethany'].map(id => __atlas.screenOf(id))")
    seps = [((a['x'] - b['x']) ** 2 + (a['y'] - b['y']) ** 2) ** 0.5 for a, b in ((shown[0], shown[1]), (shown[0], shown[2]), (shown[1], shown[2]))]
    rep['separation_px'] = {'jerusalem-bethlehem': round(seps[0]), 'jerusalem-bethany': round(seps[1]), 'bethlehem-bethany': round(seps[2])}
    check(dev, 'Jerusalem, Bethlehem and Bethany are at least 44 px apart at close zoom', min(seps) >= 44, rep['separation_px'])
    rep['clicks'] = {}
    for pid in ('jerusalem', 'bethlehem', 'bethany', 'olives', 'emmaus'):
        for off_px in (0, 12 if not mobile else 16):
            loc = await pg.evaluate(f"(() => {{ const m = __atlas.markers.find(m => m.loc.id === '{pid}').loc; return [m.lat, m.lng]; }})()")
            await pg.evaluate(f'__atlas.viewAt({loc[0] - 0.006}, {loc[1]})'); await pg.wait_for_timeout(1400 if mobile else 700)
            s = await pg.evaluate(f"__atlas.screenOf('{pid}')")
            x, y = s['x'] + off_px * 0.7, s['y'] + off_px * 0.7
            free = await pg.evaluate(f"document.elementFromPoint({x}, {y}) && document.elementFromPoint({x}, {y}).tagName")
            if mobile: await pg.touchscreen.tap(x, y)
            else: await pg.mouse.click(x, y)
            await pg.wait_for_timeout(700)
            sel = await pg.evaluate('__atlas.selected && __atlas.selected.id'); spr = await pg.evaluate('__atlas.spread')
            rep['clicks'][f'{pid}+{off_px}px'] = sel or ('spread:' + ','.join(spr) if spr else None)
            if off_px and spr and pid in spr:   # off the dot among close neighbours: the spread offers it as a large button
                bb = await pg.evaluate(f"(() => {{ const r = document.querySelector('.spread-b[data-id=\"{pid}\"]').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }})()")
                if mobile: await pg.touchscreen.tap(*bb)
                else: await pg.mouse.click(*bb)
                await pg.wait_for_timeout(600); sel = await pg.evaluate('__atlas.selected && __atlas.selected.id')
            check(dev, f'{pid} clickable at close zoom' + (f' ({off_px} px off the dot{", via the spread" if spr else ""})' if off_px else ''), sel == pid and free == 'CANVAS' and s['shown'], {'sel': sel, 'spread': spr, 'free': free, 'at': [round(x), round(y)], 's': s})
            await pg.evaluate('__atlas.closePanel()'); await pg.keyboard.press('Escape'); await pg.wait_for_timeout(250)
    # ---- spread for pins packed closer than a fingertip (Jerusalem / Temple Mount / Golgotha)
    await pg.evaluate('__atlas.viewAt(31.7740, 35.2345)'); await pg.wait_for_timeout(1500)
    j, mo = await pg.evaluate("['jerusalem','moriah'].map(id => __atlas.screenOf(id))")
    mx, my = (j['x'] + mo['x']) / 2 + 1, (j['y'] + mo['y']) / 2 + 3
    if mobile: await pg.touchscreen.tap(mx, my)
    else: await pg.mouse.click(mx, my)
    await pg.wait_for_timeout(500)
    spr = await pg.evaluate('__atlas.spread')
    bt = await pg.evaluate("[...document.querySelectorAll('.spread-b')].map(b => { const r = b.getBoundingClientRect(); return {id: b.dataset.id, b: [r.left, r.top, r.right, r.bottom]}; })")
    rep['spread'] = {'opened': spr, 'buttons': len(bt)}
    check(dev, 'tap between Jerusalem and the Temple Mount opens a spread with both', bool(spr) and 'jerusalem' in spr and 'moriah' in spr, spr)
    big = all(x['b'][2] - x['b'][0] >= 44 and x['b'][3] - x['b'][1] >= 44 for x in bt)
    inside = all(x['b'][0] >= 0 and x['b'][1] >= 0 and x['b'][2] <= vp['width'] and x['b'][3] <= vp['height'] for x in bt)
    sep = all(not (a['b'][0] < b['b'][2] and a['b'][2] > b['b'][0] and a['b'][1] < b['b'][3] and a['b'][3] > b['b'][1]) for i, a in enumerate(bt) for b in bt[i + 1:])
    check(dev, 'spread buttons are >= 44 px, on screen and do not overlap', bt and big and inside and sep, bt)
    await pg.screenshot(path=str(OUT / f'after-{dev}-spread.png'))
    tgt = next((x for x in bt if x['id'] == 'moriah'), None)
    if tgt:
        # buttons follow their pins every frame, so read the button where it is now
        cx, cy = await pg.evaluate("(() => { const r = document.querySelector('.spread-b[data-id=\"moriah\"]').getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; })()")
        tgt['hit'] = await pg.evaluate(f"(() => {{ const e = document.elementFromPoint({cx}, {cy}); return e ? (e.id || e.className || e.tagName) + '' : null; }})()")
        tgt['spread_now'] = await pg.evaluate('__atlas.spread')
        if mobile: await pg.touchscreen.tap(cx, cy)
        else: await pg.mouse.click(cx, cy)
        await pg.wait_for_timeout(600)
    got = await pg.evaluate('[__atlas.selected && __atlas.selected.id, __atlas.spread]')
    check(dev, 'choosing a spread button opens that place', got[0] == 'moriah' and not got[1], {'got': got, 'target': tgt})
    await pg.evaluate('__atlas.closePanel()'); await pg.wait_for_timeout(300)
    # ---- labels in sample views + after screenshots
    for name, (la, ln), alt, shot in (('galilee', VIEWS['galilee'], None, 'after-{d}-galilee.png'), ('levant-mid', (31.9, 35.3), 6, None),
                                      ('jerusalem-2.5', VIEWS['jerusalem'], 2.5, 'after-{d}-jerusalem-same-height.png'), ('galilee-2.5', VIEWS['galilee'], 2.5, 'after-{d}-galilee-same-height.png')):
        await pg.evaluate(f'__atlas.viewAt({la}, {ln}, {"null" if alt is None else alt} ?? undefined)'); await wait_tiles(pg, 30)
        nl = await pg.evaluate(LABELS); rep['labels'][name] = nl
        check(dev, f'no overlapping labels, {name} ({nl["n"]} labels)', not nl['overlaps'], nl['overlaps'])
        if shot: await pg.screenshot(path=str(OUT / shot.format(d=dev)))
    # ---- clusters split with an animation when zooming in
    await pg.evaluate('__atlas.viewAt(32.2, 35.6, 170)'); await pg.wait_for_timeout(1200)
    ncl = len(await pg.evaluate('__atlas.clusters'))
    await pg.evaluate('__atlas.viewAt(32.2, 35.6, 70)'); await pg.wait_for_timeout(260)
    anim = await pg.evaluate('__atlas.markers.filter(m => m.split).length'); await pg.wait_for_timeout(1800)
    done = await pg.evaluate('__atlas.markers.filter(m => m.split).length')
    rep['clusterSplit'] = {'clustersBefore': ncl, 'animating': anim, 'afterwards': done}
    check(dev, 'clusters split smoothly (pins glide out of the bubble)', ncl > 0 and anim > 0 and done == 0, rep['clusterSplit'])
    # ---- zoom by wheel / buttons stops at the minimum height
    await pg.evaluate('__atlas.viewAt(31.77, 35.23, 4)')
    if not mobile:
        await pg.mouse.move(vp['width'] / 2, vp['height'] / 2)
        for _ in range(14): await pg.mouse.wheel(0, -400); await pg.wait_for_timeout(60)
    else:
        for _ in range(8): await pg.click('#zoom-in'); await pg.wait_for_timeout(500)
    await pg.wait_for_timeout(1500)
    alt = await pg.evaluate('__atlas.camera.position.length() - 100')
    check(dev, f'zooming in stops at the minimum height ({alt * 63.71:.1f} km)', abs(alt - minAlt) < 0.02, alt)
    check(dev, 'no console errors', not errs, errs[:4])
    await b.close()
    # ---- standalone, offline
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, offline=True)
    pg = await ctx.new_page(); errs, reqs = [], []
    pg.on('console', lambda m: m.type == 'error' and errs.append(m.text)); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('request', lambda r: not r.url.startswith(('data:', 'blob:', 'file:')) and reqs.append(r.url))
    await pg.goto(STANDALONE.as_uri()); await pg.wait_for_selector('#loader.done', state='attached', timeout=120000)
    la, ln = VIEWS['jerusalem']; await pg.evaluate(f'__atlas.viewAt({la}, {ln})'); await pg.wait_for_timeout(6000)
    st = await pg.evaluate('__atlas.detail'); rep['standaloneOffline'] = {k: st[k] for k in ('requested', 'detail', 'hillshade', 'vectors')}
    check(dev, 'standalone offline: no tile requests, no network at all', st['requested'] == 0 and not reqs, reqs[:3])
    check(dev, 'standalone offline: coast/river/lake detail and hillshade still drawn', st['detail'] and st['vectors'] and st['hillshade'] >= 1, st)
    check(dev, 'standalone offline: no console errors', not errs, errs[:3])
    await pg.screenshot(path=str(OUT / f'after-{dev}-jerusalem-standalone-offline.png'))
    await b.close()

async def main():
    async with async_playwright() as p:
        for dev, vp, mobile in DEVICES:
            if os.environ.get('ZT_ONLY') and dev != os.environ['ZT_ONLY']: continue
            await run(p, dev, vp, mobile)
    (OUT / 'zoom_test_report.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1)[:3000])
    print(f'\n{len(fails)} failure(s)'); sys.exit(1 if fails else 0)
asyncio.run(main())
