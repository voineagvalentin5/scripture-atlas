"""v0.4 browser checks (engine search, entity pages, passage demo + lesson export, time, journey legs, modes,
Archaeology/Geography tabs, a11y basics, no external requests) on desktop, tablet (768, 1024) and phone.
Serve the folder (python3 -m http.server 8080) and run: python3 tools/browser_test_v04.py [url]. Exit code 1 on any failure."""
import os, re, asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'preview' / 'v04'
OUT.mkdir(parents=True, exist_ok=True)
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
DEVICES = [('desktop', {'width': 1440, 'height': 900}, False), ('tablet-1024', {'width': 1024, 'height': 768}, True),
           ('tablet-768', {'width': 768, 'height': 1024}, True), ('phone', {'width': 390, 'height': 844}, True)]
fails = []
def check(dev, name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + f'[{dev}] {name}' + (f'  {info}' if info is not None and not ok else ''))
    if not ok: fails.append(f'{dev}: {name} {info}')

async def boot(ctx, h=''):
    pg = await ctx.new_page(); errs = []; ext = []
    pg.on('console', lambda m: m.type in ('error', 'warning') and 'preload' not in m.text and errs.append(m.text))
    pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.on('request', lambda r: (not r.url.startswith(URL) and not r.url.startswith('data:') and not r.url.startswith('blob:')) and ext.append(r.url))
    await pg.goto(URL + h); await pg.wait_for_selector('#loader.done', state='attached', timeout=90000)
    await pg.wait_for_function('() => window.__atlas && window.__atlas.engine && window.__atlas.geog', timeout=30000)
    return pg, errs, ext

async def run(p, dev, vp, mobile):
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if dev == 'phone' else 1, is_mobile=mobile, has_touch=mobile, accept_downloads=True)
    pg, errs, ext = await boot(ctx)
    # universal search
    await pg.fill('#search', 'Daniel'); await pg.wait_for_timeout(400)
    types = await pg.evaluate("() => [...document.querySelectorAll('#results li .tbadge')].map(x => x.textContent)")
    check(dev, 'search "Daniel" returns person, book and events', types[:1] == ['Person'] and 'Book' in types and 'Event' in types, types)
    await pg.keyboard.press('Enter'); await pg.wait_for_timeout(2500)
    st = await pg.evaluate("() => ({e: __atlas.entity, h: location.hash, f: __atlas.focus, layer: __atlas.layer, txt: document.querySelector('#e-body').innerText})")
    check(dev, 'Daniel page: #person-daniel, places lit, territory layer set', st['h'] == '#person-daniel' and 'babylon' in (st['f'] or []) and st['layer'] in ('babylonia', 'persia'), st['h'])
    check(dev, 'Daniel page lists rulers, events and passages', all(k in st['txt'] for k in ('Nebuchadnezzar', 'Belshazzar', 'Cyrus', 'Daniel in the den of lions', 'PASSAGES')), st['txt'][:200])
    if dev in ('desktop', 'phone'): await pg.screenshot(path=str(OUT / f'{dev}-person-daniel.png'))
    for q, t in [('Daniel 1:1', 'Passage'), ('Jebus', 'Place'), ('lekh', None), ('H2771', 'Place'), ('Χαρράν', None)]:
        await pg.fill('#search', q); await pg.wait_for_timeout(350)
        r = await pg.evaluate("() => [...document.querySelectorAll('#results li')].map(x => x.textContent)")
        check(dev, f'search {q!r} finds something' + (f' ({t} first)' if t else ''), bool(r) and 'Nothing found' not in r[0] and (t is None or r[0].startswith(t)), r[:2])
    await pg.fill('#search', ''); await pg.keyboard.press('Escape')
    # passage demo
    await pg.evaluate("() => { location.hash = '#passage-gen.12.1' }"); await pg.wait_for_timeout(3000)
    st = await pg.evaluate("() => ({e: __atlas.entity, f: __atlas.focus, txt: document.querySelector('#e-body').innerText})")
    check(dev, 'gen.12.1: Haran + Canaan lit, lekh lekha, Abraham’s journey, Patriarchs', st['f'] == ['haran', 'canaan'] and 'lekh lekha' in st['txt'] and 'Abraham’s journey' in st['txt'] and 'The Patriarchs' in st['txt'], st)
    if dev in ('desktop', 'phone', 'tablet-768'): await pg.screenshot(path=str(OUT / f'{dev}-passage-gen-12-1.png'))
    async with pg.expect_download() as dl:
        await pg.click('#e-body [data-export=markdown]')
    d = await dl.value; path = await d.path(); md = pathlib.Path(path).read_text()
    check(dev, 'lesson export (Markdown) downloads with Haran and the Hebrew', md.startswith('# Genesis 12:1') and 'Haran' in md and 'לֶךְ' in md, md[:80])
    # time
    await pg.evaluate("() => { location.hash = '#year--160' }"); await pg.wait_for_timeout(2500)
    st = await pg.evaluate("() => ({e: __atlas.entity, layer: __atlas.layer, year: __atlas.year, txt: document.querySelector('#e-body').innerText})")
    check(dev, '#year--160 → Maccabean map and period, canon gap noted', st['layer'] == 'maccabean' and 'Maccab' in st['txt'] and 'No book of the Protestant canon' in st['txt'], st['layer'])
    await pg.evaluate("() => __atlas.closePanel()"); await pg.evaluate("() => __atlas.setYear(-1100)"); await pg.wait_for_timeout(500)
    lab = await pg.evaluate("() => { const m = __atlas.markers.find(m => m.loc.id === 'jerusalem'); return [m.el.textContent, m.el.classList.contains('oldname')]; }")
    check(dev, 'label of Jerusalem reads Jebus in 1100 BC', lab == ['Jebus', True], lab)
    await pg.evaluate("() => __atlas.setYear(-500)"); await pg.wait_for_timeout(300)
    lab = await pg.evaluate("() => __atlas.markers.find(m => m.loc.id === 'jerusalem').el.textContent")
    check(dev, '... and Jerusalem again in 500 BC', lab == 'Jerusalem', lab)
    # journeys: legs by mode
    for jid, want in [('paul3', {'sea', 'land'}), ('return', {'none'}), ('elijah', {'none', 'uncertain'})]:
        await pg.evaluate(f"() => __atlas.startJourney('{jid}')"); await pg.wait_for_timeout(1500)
        modes = await pg.evaluate("() => [...document.querySelectorAll('#j-legend li')].filter(l => !l.hidden).map(l => l.className)")
        m = {{'k-land': 'land', 'k-sea': 'sea', 'k-unc': 'uncertain', 'k-gap': 'none'}[x] for x in modes}
        check(dev, f'journey {jid}: legs drawn as {sorted(want)}', want <= m, modes)
    profs = await pg.evaluate("() => document.querySelectorAll('#j-steps .j-prof').length")
    check(dev, 'journey steps carry terrain profiles', profs > 3, profs)
    await pg.evaluate("() => __atlas.goStep(10)"); await pg.wait_for_timeout(1500)
    if dev in ('desktop', 'phone'): await pg.screenshot(path=str(OUT / f'{dev}-journey-elijah.png'))
    await pg.evaluate("() => __atlas.endJourney()")
    # place tabs
    await pg.evaluate("() => __atlas.select('ai')"); await pg.wait_for_timeout(1800)
    await pg.evaluate("() => __atlas.showTab('archaeology')"); await pg.wait_for_timeout(800)
    t = await pg.inner_text('#x-archaeology')
    check(dev, 'Archaeology tab: OpenBible candidates (Et Tell) and links', 'Et Tell' in t and 'OpenBible' in t, t[:120])
    await pg.evaluate("() => __atlas.select('jerusalem')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('geography')"); await pg.wait_for_timeout(800)
    t = await pg.inner_text('#x-geography')
    check(dev, 'Geography tab: elevation with source, river, rule by period', ' m above sea level' in t and 'Terrain Tiles' in t and 'Jordan' in t, t[:160])
    if dev in ('desktop', 'phone'): await pg.screenshot(path=str(OUT / f'{dev}-geography-jerusalem.png'))
    await pg.evaluate("() => __atlas.select('canaan')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('geography')"); await pg.wait_for_timeout(600)
    t = await pg.inner_text('#x-geography')
    check(dev, 'Geography tab says when there is no elevation (region)', 'no single elevation' in t, t[:100])
    # v0.4.1: Cosmo re-check fixes in the panel
    await pg.evaluate("() => __atlas.select('malta')"); await pg.wait_for_timeout(1500)
    t = await pg.inner_text('#p-conf')
    check(dev, 'Melita: "Probable location", adjusted level with OpenBible\'s own level', 'probable location' in t.lower() and 'Adjusted for this atlas: medium' in t and 'OpenBible.info: high' in t, t)
    await pg.evaluate("() => __atlas.select('ararat')"); await pg.wait_for_timeout(1500)
    t = await pg.inner_text('#p-conf')
    check(dev, 'Ararat: no OpenBible score shown', 'No OpenBible.info score' in t and '0%' not in t, t)
    await pg.evaluate("() => __atlas.select('persia')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('archaeology')"); await pg.wait_for_timeout(800)
    t = await pg.inner_text('#x-archaeology')
    check(dev, 'Persia archaeology: hand-placed pin explained, candidate not "shown on the map"', 'placed by hand' in t and 'shown on the map' not in t, t[:200])
    await pg.evaluate("() => __atlas.select('pi-hahiroth')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('archaeology')"); await pg.wait_for_timeout(800)
    t = await pg.inner_text('#x-archaeology')
    check(dev, 'archaeology labels are cleaned (no "within 1 km of", "another name for")', 'near Baal-zephon' in t and 'within' not in t and 'another name for' not in t, t[:200])
    await pg.evaluate("() => __atlas.select('jordan')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('geography')"); await pg.wait_for_timeout(600)
    t = await pg.inner_text('#x-geography')
    check(dev, 'Jordan: no 2,814 m Wikidata figure', '2,814' not in t and 'Wikidata gives' not in t, t[:160])
    await pg.evaluate("() => __atlas.select('engedi')"); await pg.wait_for_timeout(1500)
    await pg.evaluate("() => __atlas.showTab('geography')"); await pg.wait_for_timeout(600)
    t = await pg.inner_text('#x-geography')
    check(dev, 'En-gedi: Jordan not measured down the Dead Sea', not re.search(r'Jordan\s+[0-9](\.[0-9])? km', t), t[:200])
    # v0.4.1: the apostles' journeys are emphasized in the New Testament era (menu first + faint routes on the globe)
    await pg.evaluate("() => __atlas.closePanel()"); await pg.click('.chip[data-era=nt]'); await pg.wait_for_timeout(900)
    n = await pg.evaluate("() => __atlas.apostleRoutes")
    check(dev, 'NT era: faint routes of the apostles\' journeys on the globe', n > 20, n)
    await pg.click('#journeys-btn'); await pg.wait_for_timeout(400)
    first = await pg.evaluate("() => { const g = document.querySelector('#journeys-pop .jgrp'); return g && {cls: g.className, ids: [...g.querySelectorAll('.jopt')].map(b => b.dataset.j)}; }")
    check(dev, 'NT era: journeys menu leads with the apostles\' journeys (emphasized)', first and 'apostles' in first['cls'] and 'emph' in first['cls'] and first['ids'] == ['paul1', 'paul2', 'paul3', 'rome'], first)
    if dev in ('desktop', 'phone'): await pg.screenshot(path=str(OUT / f'{dev}-nt-apostles.png'))
    cut = await pg.evaluate("() => { const r = document.querySelector('#journeys-pop').getBoundingClientRect(); return [...document.querySelectorAll('#journeys-pop .jopt')].filter(b => b.getBoundingClientRect().right > r.right + 1 || [...b.children].some(c => c.scrollWidth > c.clientWidth + 1 || c.getBoundingClientRect().right > b.getBoundingClientRect().right + 1)).map(b => b.dataset.j); }")
    check(dev, 'journeys menu: no journey button or its text cut off', not cut, cut)
    await pg.keyboard.press('Escape'); await pg.mouse.click(5, vp['height'] // 2); await pg.wait_for_timeout(300)
    await pg.evaluate("() => __atlas.startJourney('paul2')"); await pg.wait_for_timeout(1200)
    n2 = await pg.evaluate("() => __atlas.apostleRoutes")
    check(dev, 'faint routes hide while a journey runs', n2 == 0, n2)
    t = await pg.evaluate("() => document.querySelector('#j-steps').textContent")
    check(dev, 'Philippi stop quotes Acts 16:15 and 16:33 verbatim', 'was baptized, and her household' in t and 'was baptized, he and all his' in t and 'Acts 16:33' in t, None)
    await pg.evaluate("() => __atlas.endJourney()"); await pg.evaluate("() => __atlas.select('ephesus')"); await pg.wait_for_timeout(1500)
    t = await pg.inner_text('#p-desc')
    check(dev, 'Ephesus description quotes Acts 19:5-6', 'they were baptized in the name of the Lord Jesus' in t and 'the Holy Ghost came on them' in t, t[-200:])
    await pg.evaluate("() => __atlas.closePanel()")
    await pg.evaluate("() => { __atlas.endJourney(); document.querySelector('.chip[data-era=all]').parentElement.scrollLeft = 0; }"); await pg.wait_for_timeout(300)   # a user swipes the chip row back
    await pg.evaluate("() => document.querySelector('.chip[data-era=all]').click()"); await pg.wait_for_timeout(500)   # DOM click: Playwright's scroll-into-view fights the chip row's smooth scroll on phones
    n3 = await pg.evaluate("() => __atlas.apostleRoutes")
    check(dev, 'faint routes hide outside the NT era', n3 == 0, n3)
    # modes
    for m in ('historical', 'archaeological', 'codex', 'geographic'):
        await pg.evaluate(f"() => __atlas.setMode('{m}')"); await pg.wait_for_timeout(500)
        if dev == 'desktop' and m != 'geographic': await pg.screenshot(path=str(OUT / f'{dev}-mode-{m}.png'))
        ok = await pg.evaluate(f"() => __atlas.mode === '{m}' && document.body.classList.contains('mode-{m}')")
        check(dev, f'map style {m}', ok)
    # a11y basics: every button / input has an accessible name; tabs wired
    unnamed = await pg.evaluate("""() => [...document.querySelectorAll('button, input, a')].filter(e => e.offsetParent !== null && !(e.getAttribute('aria-label') || e.textContent.trim() || e.title || (e.labels && e.labels.length))).map(e => e.outerHTML.slice(0, 80))""")
    check(dev, 'all visible controls have accessible names', not unnamed, unnamed[:3])
    over = await pg.evaluate("() => document.documentElement.scrollWidth > innerWidth + 1")
    check(dev, 'no horizontal overflow', not over)
    fps = await pg.evaluate("new Promise(res => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 2000) requestAnimationFrame(f); else res(Math.round(n / 2)); }; requestAnimationFrame(f); })")
    print(f'INFO [{dev}] fps (software GL) {fps}')
    check(dev, 'no console errors', not errs, errs[:3])
    check(dev, 'no requests outside the local site (Scribe reader not opened)', not ext, ext[:3])
    await b.close()

async def main():
    async with async_playwright() as p:
        for d in DEVICES:
            if os.environ.get('BT_ONLY') and d[0] != os.environ['BT_ONLY']: continue   # one size at a time when the box is busy
            await run(p, *d)
    print(json.dumps({'failures': fails}, indent=1))
    sys.exit(1 if fails else 0)
asyncio.run(main())
