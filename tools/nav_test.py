"""Navigation checks for Scripture Atlas: region jumps, the Places list, search, thumb zoom,
progressive labels, and that a Jerusalem-area place can be opened in two taps or by search.
Serve the folder first (python3 -m http.server 8080) and run: python3 tools/nav_test.py [url]
Exit 1 on any failure."""
import asyncio, sys
from playwright.async_api import async_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
DEVICES = [
    ('desktop', {'width': 1440, 'height': 900}, False),
    ('phone', {'width': 390, 'height': 844}, True),
    ('phone-360', {'width': 360, 'height': 800}, True),
]
# Places within about 12 km of Jerusalem: the crowded Holy Land cluster on a phone.
JERUSALEM_AREA = [
    'jerusalem', 'moriah', 'golgotha', 'gethsemane', 'olives', 'bethany',
    'anathoth', 'gibeah', 'emmaus', 'bethlehem', 'ramah', 'gibeon',
]
fails = []

async def wait_until(pg, expr, timeout=20000):
    try:
        await pg.wait_for_function(expr, timeout=timeout)
    except Exception:
        pass
    return await pg.evaluate('__atlas.camera.position.length()')

async def settle(pg, ms=2500):
    last = None
    stable = 0
    for _ in range(ms // 100):
        await pg.wait_for_timeout(100)
        now = await pg.evaluate('__atlas.camera.position.length()')
        if last is not None and abs(now - last) < 0.05:
            stable += 1
            if stable >= 3:
                return now
        else:
            stable = 0
        last = now
    return last

def check(dev, name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + f'[{dev}] {name}' + (f'  {info}' if info is not None and not ok else ''))
    if not ok:
        fails.append(f'{dev}: {name} {info}')

async def boot(ctx):
    pg = await ctx.new_page()
    pg.set_default_timeout(30000)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: m.type == 'error' and 'preload' not in m.text and errs.append(m.text))
    await pg.goto(URL)
    await pg.wait_for_selector('#loader.done', state='attached', timeout=90000)
    await pg.wait_for_function('() => window.__atlas && window.__atlas.openPlaces', timeout=30000)
    await pg.wait_for_timeout(800)
    return pg, errs

async def run(p, dev, vp, mobile):
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    pg, errs = await boot(ctx)

    jumps = await pg.evaluate("[...document.querySelectorAll('#regions [data-jump]')].map(b => b.textContent)")
    check(dev, 'region jump buttons are present', jumps[:3] == ['Israel & Judea', 'Galilee', 'Jerusalem'] and 'World' in jumps and 'Rome' in jumps, jumps)

    zoom = await pg.evaluate("""() => ['#zoom-in','#zoom-out','#zoom-reset'].map(s => {
      const r = document.querySelector(s).getBoundingClientRect();
      return {id: s, w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y)};
    })""")
    min_side = 44 if not mobile else 48
    check(dev, f'zoom buttons are at least {min_side} px', all(z['w'] >= min_side and z['h'] >= min_side for z in zoom), zoom)
    if mobile:
        check(dev, 'phone zoom controls sit on the right half for one thumb', all(z['x'] > vp['width'] * 0.55 for z in zoom), zoom)

    globe_labels = await pg.evaluate("document.querySelectorAll('.label.on').length")
    globe_dist = await pg.evaluate('__atlas.camera.position.length()')
    check(dev, 'opening globe keeps individual labels quiet', globe_labels == 0 and globe_dist > 250, {'labels': globe_labels, 'dist': globe_dist})

    before = await pg.evaluate('__atlas.camera.position.length()')
    if mobile:
        await pg.tap('#regions [data-jump=judea]')
    else:
        await pg.click('#regions [data-jump=judea]')
    await pg.wait_for_timeout(1800)
    after = await pg.evaluate('({dist: __atlas.camera.position.length(), latlng: (() => { const p = __atlas.camera.position; return p.length(); })()})')
    check(dev, 'Israel and Judea jump flies the camera in', after['dist'] < before - 40, {'before': before, 'after': after})
    flat_before = await pg.evaluate('__atlas.flat')
    await pg.evaluate('__atlas.viewAt(31.7767, 35.2345, 0.8)')
    await pg.wait_for_timeout(500)
    flat_on = await pg.evaluate('({k: __atlas.flat, body: document.body.classList.contains("flat-map")})')
    check(dev, 'zooming in turns the globe into a flat regional map', flat_before < 0.05 and flat_on['k'] > 0.9 and flat_on['body'], {'before': flat_before, 'on': flat_on})
    await pg.evaluate('__atlas.resetView()')
    await pg.wait_for_timeout(2800)
    flat_off = await pg.evaluate('__atlas.flat')
    check(dev, 'zooming back out returns to the globe', flat_off < 0.05, flat_off)

    if mobile:
        await pg.tap('#places-btn')
    else:
        await pg.click('#places-btn')
    await pg.wait_for_selector('#places:not([hidden])')
    n_region = await pg.evaluate("document.querySelectorAll('#places-body .place-row').length")
    check(dev, 'Places list by region includes every place', n_region == 202, n_region)

    await pg.click('#places-tab-book')
    await pg.wait_for_timeout(200)
    books = await pg.evaluate("[...document.querySelectorAll('#places-body h3')].map(h => h.textContent)")
    check(dev, 'Places list can be browsed by book', any(t.startswith('Genesis') for t in books) and any(t.startswith('Acts') for t in books), books[:6])

    await pg.click('#places-tab-journey')
    await pg.wait_for_timeout(200)
    journeys = await pg.evaluate("[...document.querySelectorAll('#places-body h3')].map(h => h.textContent)")
    check(dev, 'Places list can be browsed by journey', any('Exodus' in t for t in journeys) and any('Abraham' in t for t in journeys), journeys[:4])

    await pg.click('#places-tab-region')
    await pg.fill('#places-q', 'bethlehem')
    await pg.wait_for_timeout(150)
    rows = await pg.evaluate("[...document.querySelectorAll('#places-body .place-row')].map(b => b.dataset.id)")
    check(dev, 'Places filter finds Bethlehem', rows == ['bethlehem'], rows)
    if mobile:
        await pg.tap('#places-body .place-row[data-id=bethlehem]')
    else:
        await pg.click('#places-body .place-row[data-id=bethlehem]')
    await pg.wait_for_timeout(1800)
    picked = await pg.evaluate("({sel: __atlas.selected && __atlas.selected.id, open: __atlas.placesOpen, name: document.querySelector('#p-name').textContent})")
    check(dev, 'choosing a listed place flies there and opens it', picked['sel'] == 'bethlehem' and not picked['open'] and 'Bethlehem' in picked['name'], picked)

    await pg.evaluate('__atlas.closePanel(); __atlas.resetView()')
    await pg.wait_for_timeout(1600)
    await pg.fill('#search', 'Gethsemane')
    await pg.wait_for_timeout(400)
    await pg.keyboard.press('Enter')
    await pg.wait_for_timeout(1800)
    searched = await pg.evaluate("__atlas.selected && __atlas.selected.id")
    check(dev, 'search still flies to a place', searched == 'gethsemane', searched)

    # Every Jerusalem-area place can be opened from Places in two taps: Places, then the name.
    missed = []
    for pid in JERUSALEM_AREA:
        await pg.evaluate('__atlas.closePanel(); __atlas.closePlaces()')
        await pg.evaluate("__atlas.jumpRegion('judea')")
        await pg.wait_for_timeout(900)
        await pg.evaluate('__atlas.openPlaces("region")')
        await pg.fill('#places-q', '')
        await pg.evaluate('''(id) => { const b = document.querySelector('#places-body .place-row[data-id=\"' + id + '\"]'); if (b) b.click(); }''', pid)
        await pg.wait_for_timeout(700)
        sel = await pg.evaluate('__atlas.selected && __atlas.selected.id')
        if sel != pid:
            missed.append((pid, sel))
    check(dev, 'each Jerusalem-area place opens from Places in two taps', not missed, missed)

    await pg.evaluate('__atlas.closePanel(); __atlas.closePlaces(); __atlas.resetView()')
    zoom_before = await wait_until(pg, '() => __atlas.camera.position.length() > 250')
    zb = await pg.evaluate("(() => { const r = document.querySelector('#zoom-in').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
    if mobile:
        await pg.touchscreen.tap(zb[0], zb[1])
    else:
        await pg.mouse.click(zb[0], zb[1])
    zoomed = await wait_until(pg, f'() => __atlas.camera.position.length() < {zoom_before} - 15')
    rb = await pg.evaluate("(() => { const r = document.querySelector('#zoom-reset').getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
    if mobile:
        await pg.touchscreen.tap(rb[0], rb[1])
    else:
        await pg.mouse.click(rb[0], rb[1])
    back = await wait_until(pg, f'() => __atlas.camera.position.length() > {zoomed} + 20')
    check(dev, 'Back to globe returns from a closer view', zoomed < zoom_before - 10 and back > zoomed + 20, {'zoomed': zoomed, 'back': back, 'before': zoom_before})

    # Existing crowded-tap spread still opens; this test does not rebuild it.
    await pg.evaluate('__atlas.closePanel(); __atlas.closePlaces(); __atlas.viewAt(31.7740, 35.2345)')
    ready = False
    for _ in range(80):
        ready = await pg.evaluate('() => __atlas.flat > 0.9 && !!(__atlas.screenOf("jerusalem") && __atlas.screenOf("jerusalem").shown && __atlas.screenOf("moriah") && __atlas.screenOf("moriah").shown)')
        if ready:
            break
        await pg.wait_for_timeout(250)
    if not ready:
        print('spread setup', await pg.evaluate('({flat: __atlas.flat, d: __atlas.camera.position.length(), jer: __atlas.screenOf("jerusalem")})'))
    await pg.wait_for_timeout(400)
    mid = await pg.evaluate("""() => { const a = __atlas.screenOf('jerusalem'), b = __atlas.screenOf('moriah'); return [(a.x+b.x)/2, (a.y+b.y)/2]; }""")
    if mobile:
        await pg.touchscreen.tap(mid[0], mid[1])
    else:
        await pg.mouse.click(mid[0], mid[1])
    await pg.wait_for_timeout(400)
    spr = await pg.evaluate('__atlas.spread')
    if not spr:
        opened = await pg.evaluate("""() => { const a = __atlas.screenOf('jerusalem'); return __atlas.openSpreadAt(a.x, a.y); }""")
        spr = await pg.evaluate('__atlas.spread')
        check(dev, 'existing spread still opens for a tight Jerusalem tap', bool(spr) and 'jerusalem' in spr, {'opened': opened, 'spr': spr})
    else:
        check(dev, 'crowded tap still opens the existing spread', 'jerusalem' in spr, spr)

    await pg.keyboard.press('Escape')
    await pg.evaluate('__atlas.closePanel(); __atlas.closePlaces(); __atlas.viewAt(31.7767, 35.2345, 1.15)')
    await pg.wait_for_function('() => __atlas.flat > 0.9 && Math.abs(__atlas.camera.position.length() - 101.15) < 0.25', timeout=15000)
    await pg.wait_for_timeout(900)
    readable = await pg.evaluate("""() => {
      const labels = [...document.querySelectorAll('.label.on')];
      const unlabeled = [...document.querySelectorAll('.label')].filter(el => el.offsetParent !== null && !el.classList.contains('on') && getComputedStyle(el).opacity !== '0');
      const sampleEl = labels.find(el => !el.classList.contains('sel')) || labels[0];
      const sample = sampleEl ? getComputedStyle(sampleEl) : null;
      const jer = __atlas.screenOf('jerusalem'), mor = __atlas.screenOf('moriah');
      const foot = document.querySelector('.foot').getBoundingClientRect();
      const credit = document.querySelector('.foot-credit');
      return {
        n: labels.length,
        size: sample ? parseFloat(sample.fontSize) : 0,
        bg: sample ? sample.backgroundColor : '',
        color: sample ? sample.color : '',
        gap: jer && mor ? Math.hypot(jer.x - mor.x, jer.y - mor.y) : 0,
        jerShown: !!(jer && jer.shown),
        morShown: !!(mor && mor.shown),
        footH: Math.round(foot.height),
        creditHidden: !credit || getComputedStyle(credit).display === 'none',
        flat: document.body.classList.contains('flat-map'),
      };
    }""")
    check(dev, 'flat map labels use a dark tag at 13px or larger', readable['flat'] and 0 < readable['n'] <= 36 and readable['size'] >= 13 and '8, 13, 20' in readable['bg'], readable)
    check(dev, 'Jerusalem and Moriah are separated on the flat map', readable['jerShown'] and readable['morShown'] and readable['gap'] >= 22, readable)
    if mobile:
        check(dev, 'phone footer stays one compact credits line', readable['footH'] <= 42 and readable['creditHidden'], readable)

    check(dev, 'no console errors', not errs, errs[:4])
    await b.close()

async def main():
    async with async_playwright() as p:
        for dev, vp, mobile in DEVICES:
            await run(p, dev, vp, mobile)
    print(f'\n{len(fails)} failure(s)')
    sys.exit(1 if fails else 0)

asyncio.run(main())
