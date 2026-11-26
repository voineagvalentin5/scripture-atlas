"""Playwright smoke test + screenshots for Scripture Atlas.
v0.3: also checks the OpenBible places, timeline, journeys and Webster's last-pass fixes.
v0.4: hash routing, clusters, zoom buttons, History/People/Sources tabs, saved places, place links.
Serve the folder first (python3 -m http.server 8080) and run: python3 tools/browser_test.py [url]"""
import asyncio, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from reader_checks import reader_checks, SCRIBE
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = str(ROOT / 'preview') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

def overlaps(rects):
    bad = []
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a['l'] < b['r'] - 1 and a['r'] > b['l'] + 1 and a['t'] < b['b'] - 1 and a['b'] > b['t'] + 1: bad.append((a['n'], b['n']))
    return bad
LABEL_RECTS = "() => [...document.querySelectorAll('.label.on,.tlabel.on')].map(e => { const r = e.getBoundingClientRect(); return {n: e.textContent, l: r.left, r: r.right, t: r.top, b: r.bottom}; })"

async def run(p, mobile):
    b = await p.chromium.launch(args=ARGS)
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    await ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin=URL.rstrip('/'))
    page = await ctx.new_page(); page.set_default_timeout(120000); errs = []   # software GL on a shared, busy box
    # the Scribe reader frames scribe.codex-hive.com on demand; its own requests/logs are tracked separately
    page.on('console', lambda m: m.type in ('error', 'warning') and not (m.location or {}).get('url', '').startswith(SCRIBE) and errs.append(f'{m.type}: {m.text}'))
    page.on('pageerror', lambda e: SCRIBE not in (e.stack or '') and errs.append('pageerror: ' + str(e)))
    # v0.4.2 close-up tiles (EOxCloudless) load when the camera is low; requests the app cancels when the view moves are not errors
    EOX = 'https://tiles.maps.eox.at/'
    page.on('requestfailed', lambda r: not r.url.startswith(SCRIBE) and not (r.url.startswith(EOX) and 'ABORTED' in (r.failure or '')) and errs.append('reqfail: ' + r.url))
    ext, scribe_req = [], []
    in_scribe = lambda r: r.url.startswith(SCRIBE) or (r.frame and r.frame.url.startswith(SCRIBE))   # requests made by the framed Scribe page
    page.on('request', lambda r: (scribe_req if in_scribe(r) else ext).append(r.url) if (not r.url.startswith(URL.rstrip('/')) and not r.url.startswith('data:')) else None)
    pre = 'mobile' if mobile else 'desktop'
    r = {'name': pre}
    await page.goto(URL); await page.wait_for_selector('#loader.done', state='attached', timeout=60000); await page.wait_for_timeout(3500)
    await page.screenshot(path=OUT + f'{pre}.png')
    r['markers'] = await page.evaluate('__atlas.markers.length')
    r['fx'] = await page.evaluate('({low: __atlas.lowFx, big: __atlas.big})')
    r['clustersHome'] = await page.evaluate('__atlas.clusters')
    await page.screenshot(path=OUT + ('mobile-v04-clusters.png' if mobile else 'v04-clusters.png'))
    # zoom in past the cluster distance so Babylon is its own pin, then click it like a user
    await page.evaluate("() => { const m = __atlas.markers.find(m => m.loc.id === 'babylon'), v = m.group.position.clone().normalize(); v.y += 0.12; __atlas.camera.position.copy(v.normalize().multiplyScalar(190)); __atlas.camera.lookAt(0, 0, 0); __atlas.controls.update(); }"); await page.wait_for_timeout(900)
    pos = await page.evaluate("""() => { const m = __atlas.markers.find(m => m.loc.id === 'babylon'); const v = m.group.getWorldPosition(new m.group.position.constructor()); v.project(__atlas.camera); return {x: (v.x + 1) / 2 * innerWidth, y: (1 - v.y) / 2 * innerHeight}; }""")
    if mobile: await page.touchscreen.tap(pos['x'], pos['y'])
    else: await page.mouse.click(pos['x'], pos['y'])
    await page.wait_for_timeout(3200)
    r['panel'] = await page.evaluate("""() => ({open: __atlas.panelOpen, name: document.querySelector('#p-name').textContent, terr: document.querySelector('#p-terr span').textContent,
        layer: __atlas.layer, hl: __atlas.hl, tab: document.querySelector('#tab-mentions').textContent.trim(),
        links: [...document.querySelectorAll('#p-verses a')].map(a => [a.textContent, a.href, a.target])})""")
    await page.screenshot(path=OUT + ('mobile-panel.png' if mobile else 'v2-desktop-babylon.png'))
    if not mobile: await page.screenshot(path=OUT + 'overlay-babylonian.png')
    await page.click('#p-explore'); await page.wait_for_selector('#m-list li', timeout=10000); await page.wait_for_timeout(500)
    r['mentions'] = await page.evaluate("""() => ({title: document.querySelector('#m-title').textContent, status: document.querySelector('#m-status').textContent,
        rendered: document.querySelectorAll('#m-list li').length, marks: document.querySelectorAll('#m-list mark').length,
        groups: [...document.querySelectorAll('#m-groups button')].map(b => b.textContent), books: document.querySelectorAll('#m-books button').length,
        firstLink: document.querySelector('#m-list a').href, more: document.querySelector('#m-more').textContent})""")
    await page.screenshot(path=OUT + ('mobile-mentions.png' if mobile else 'mentions-babylon.png'))
    await page.fill('#m-q', 'Daniel'); await page.wait_for_timeout(400)
    r['mentionsFilter'] = await page.text_content('#m-status')
    await page.fill('#m-q', ''); await page.wait_for_timeout(300)
    await page.click('#m-books button[data-b="Jeremiah"]'); await page.wait_for_timeout(300)
    r['bookFilter'] = await page.text_content('#m-status')
    await page.click('#m-list .m-book > button'); await page.wait_for_timeout(200)
    r['collapsed'] = await page.evaluate("document.querySelector('#m-list .m-book').classList.contains('closed')")
    await page.click('#m-groups button[data-g="rel2"]'); await page.wait_for_timeout(300)
    r['relatedGroup'] = await page.text_content('#m-title')
    await page.evaluate("__atlas.select('jerusalem')"); await page.wait_for_timeout(2600)
    await page.click('#tab-mentions'); await page.wait_for_selector('#m-list li'); await page.wait_for_timeout(300)
    t0 = await page.evaluate('performance.now()'); await page.click('#m-more'); t1 = await page.evaluate('performance.now()')
    r['jerusalem'] = {'title': await page.text_content('#m-title'), 'rendered': await page.evaluate("document.querySelectorAll('#m-list li').length"), 'showMoreMs': round(t1 - t0)}
    await page.keyboard.press('Escape'); await page.wait_for_timeout(500)
    r['escClosed'] = not await page.evaluate('__atlas.panelOpen')
    out = {}
    for era in ['patriarchs', 'exodus', 'kingdoms', 'prophets', 'nt', 'all']:
        await page.click(f'.chip[data-era={era}]'); await page.wait_for_timeout(500)
        out[era] = await page.evaluate('__atlas.layer')
        if era == 'nt' and not mobile:
            await page.evaluate("""() => { const c = __atlas.camera, v = {lat: 39, lng: 24}; const phi = (90 - v.lat) * Math.PI / 180, th = (v.lng + 180) * Math.PI / 180, d = 235;
               c.position.set(-d * Math.sin(phi) * Math.cos(th), d * Math.cos(phi), d * Math.sin(phi) * Math.sin(th)); c.lookAt(0,0,0); __atlas.controls.update(); }""")
            await page.wait_for_timeout(1500)
            await page.screenshot(path=OUT + 'overlay-roman.png')
    r['eraLayers'] = out
    await page.click('#layers-btn'); await page.wait_for_timeout(300)
    await page.click('#layers-pop input[value=persia]'); await page.wait_for_timeout(300)
    r['popover'] = {'layer': await page.evaluate('__atlas.layer'), 'legend': await page.text_content('#legend h4')}
    await page.click('#layers-pop input[value=""]'); await page.wait_for_timeout(300)
    r['popoverOff'] = await page.evaluate('__atlas.layer')
    await page.keyboard.press('Escape')
    await page.fill('#search', 'ephe'); await page.press('#search', 'Enter'); await page.wait_for_timeout(2600)
    r['search'] = await page.text_content('#p-name')
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    await page.click('.chip[data-era=exodus]'); await page.wait_for_timeout(300)
    r['exodusVisible'] = await page.evaluate('__atlas.markers.filter(m => m.group.visible).map(m => m.loc.id)')
    await page.click('.chip[data-era=all]'); await page.wait_for_timeout(300)
    await page.evaluate("__atlas.select('galilee')"); await page.wait_for_timeout(2800)
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    for d in (118, 108):
        await page.evaluate(f"() => {{ const c = __atlas.camera; c.position.setLength({d}); __atlas.controls.update(); }}"); await page.wait_for_timeout(700)
        rects = await page.evaluate(LABEL_RECTS)
        r[f'labelsAt{d}'] = {'shown': [x['n'] for x in rects], 'overlaps': overlaps(rects)}
    await page.screenshot(path=OUT + f'{pre}-labels-zoom.png')
    # ---------------- v0.3 ----------------
    await page.evaluate("__atlas.closePanel()"); await page.click('.chip[data-era=all]'); await page.wait_for_timeout(300)
    # a populated new place (OpenBible) and a low-confidence one
    for pid, shot in (('shechem', 'place-shechem'), ('sodom', 'place-uncertain-sodom')):
        await page.evaluate(f"__atlas.select('{pid}')"); await page.wait_for_timeout(3000)
        r['place_' + pid] = await page.evaluate("""() => ({name: document.querySelector('#p-name').textContent, desc: document.querySelector('#p-desc').textContent.length,
            conf: document.querySelector('#p-conf').hidden ? null : document.querySelector('#p-conf').textContent, site: document.querySelector('#p-site span').textContent,
            eras: [...document.querySelectorAll('#p-eras .pill')].map(e => e.textContent), verses: [...document.querySelectorAll('#p-verses a')].map(a => a.textContent + ' ' + a.href),
            tab: document.querySelector('#tab-mentions').textContent.trim(), terr: document.querySelector('#p-terr').hidden ? null : document.querySelector('#p-terr span').textContent})""")
        await page.screenshot(path=OUT + (f'mobile-{shot}.png' if mobile else f'{shot}.png'))
    await page.click('#tab-mentions'); await page.wait_for_selector('#m-list li'); await page.wait_for_timeout(300)
    r['sodomMentions'] = {'title': await page.text_content('#m-title'), 'marks': await page.evaluate("document.querySelectorAll('#m-list mark').length")}
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    r['uncertainLabels'] = await page.evaluate("document.querySelectorAll('.label.unc').length")
    # timeline: slider -> era + overlay, chips -> slider
    tl = {}
    for y in (-1900, -1400, -1000, -850, -700, -600, -450, -200, 30):
        await page.evaluate(f"() => {{ const r = document.querySelector('#tl-range'); r.value = {y}; r.dispatchEvent(new Event('input', {{bubbles: true}})); }}"); await page.wait_for_timeout(250)
        tl[y] = await page.evaluate("({era: __atlas.era, layer: __atlas.layer, shown: __atlas.markers.filter(m => m.shown).length, label: document.querySelector('#tl-label').textContent, chip: document.querySelector('.chip[aria-pressed=true]')?.dataset.era || null})")
        if y == -1000:
            await page.evaluate("() => { const c = __atlas.camera; c.position.set(0,0,0); }")
            await page.evaluate("""() => { const c = __atlas.camera, phi = (90 - 32) * Math.PI / 180, th = (36 + 180) * Math.PI / 180, d = mobileD;
               c.position.set(-d * Math.sin(phi) * Math.cos(th), d * Math.cos(phi), d * Math.sin(phi) * Math.sin(th)); c.lookAt(0,0,0); __atlas.controls.update(); }""".replace('mobileD', '330' if mobile else '215'))
            await page.wait_for_timeout(1500)
            await page.screenshot(path=OUT + ('mobile-timeline.png' if mobile else 'timeline-united.png'))
    r['timeline'] = tl
    sync = {}
    for era in ('patriarchs', 'exodus', 'kingdoms', 'prophets', 'nt', 'all'):
        await page.click(f'.chip[data-era={era}]'); await page.wait_for_timeout(250)
        sync[era] = await page.evaluate("({year: __atlas.year, slider: +document.querySelector('#tl-range').value, layer: __atlas.layer})")
    r['chipToTimeline'] = sync
    # journeys
    js = {}
    await page.click('#journeys-btn'); await page.wait_for_timeout(300)
    r['journeyMenu'] = await page.evaluate("[...document.querySelectorAll('#journeys-pop .jgrp')].map(g => ({t: g.dataset.t, n: g.querySelectorAll('.jopt').length, fits: document.querySelector('#journeys-pop').getBoundingClientRect().right <= innerWidth + 1}))")
    await page.screenshot(path=OUT + ('mobile-journeys-menu.png' if mobile else 'journeys-menu.png'))
    await page.click('#journeys-btn'); await page.wait_for_timeout(200)
    JIDS = await page.evaluate("fetch('data/locations.json').then(r => r.json()).then(d => d.journeys.map(j => [j.id, j.era, j.layer, j.year, j.stops.length]))")
    SHOTS = {'jacob', 'joseph', 'elijah', 'jonah', 'exile', 'return', 'jesus', 'paul2', 'paul3', 'rome', 'abraham', 'exodus', 'paul1'} if not mobile else {'exodus', 'jesus', 'rome', 'elijah'}
    for jid, jera, jlayer, jyear, nst in JIDS:
        await page.click('#journeys-btn'); await page.wait_for_timeout(250)
        await page.click(f'#journeys-pop .jopt[data-j={jid}]'); await page.wait_for_timeout(4800)
        info = await page.evaluate("""() => ({j: __atlas.journey, title: document.querySelector('#p-name').textContent, note: document.querySelector('#j-note').textContent,
            steps: document.querySelectorAll('#j-steps li').length, stopMarkers: document.querySelectorAll('.jstop').length, layer: __atlas.layer, era: __atlas.era})""")
        info['expect'] = {'era': jera, 'layer': jlayer, 'year': jyear, 'stops': nst}
        info['year'] = await page.evaluate('__atlas.year')
        info['ok'] = info['era'] == jera and info['layer'] == jlayer and info['year'] == jyear and info['steps'] == nst and info['j']['stops'] == nst
        info['uncSteps'] = await page.evaluate("document.querySelectorAll('#j-steps li.unc').length")
        if jid in SHOTS: await page.screenshot(path=OUT + (f'mobile-journey-{jid}.png' if mobile else f'journey-{jid}.png'))
        await page.click('#j-steps li[data-i="2"] > button'); await page.wait_for_timeout(1800)
        info['step3'] = await page.evaluate("""() => { const li = document.querySelector('#j-steps li.on'); return li && {i: li.dataset.i, text: li.querySelector('.j-body').textContent.slice(0, 90), link: li.querySelector('a').href}; }""")
        await page.evaluate("document.querySelector('.jstop').click()"); await page.wait_for_timeout(600)
        info['stopClick'] = await page.evaluate('__atlas.journey.step')
        await page.click('#j-next'); await page.wait_for_timeout(400)
        info['next'] = await page.evaluate('__atlas.journey.step')
        js[jid] = info
    await page.click('#j-steps li.on .j-open'); await page.wait_for_timeout(2500)
    r['journeys'] = js; r['openPlaceFromJourney'] = await page.evaluate("({journey: __atlas.journey, panel: __atlas.panelOpen, name: document.querySelector('#p-name').textContent})")
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    # hash routing: pasted URLs and back/forward switch journeys like boot does
    hr = {}
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    await page.evaluate("location.hash = '#journey-jonah'"); await page.wait_for_timeout(1500)
    hr['pastedJonah'] = await page.evaluate("({j: __atlas.journey && __atlas.journey.id, name: document.querySelector('#p-name').textContent, layer: __atlas.layer, year: __atlas.year})")
    await page.evaluate("location.hash = '#journey-paul2'"); await page.wait_for_timeout(1500)
    hr['pastedPaul2'] = await page.evaluate("({j: __atlas.journey && __atlas.journey.id, name: document.querySelector('#p-name').textContent, layer: __atlas.layer, year: __atlas.year})")
    await page.go_back(); await page.wait_for_timeout(1500)
    hr['back'] = await page.evaluate("({hash: location.hash, j: __atlas.journey && __atlas.journey.id, name: document.querySelector('#p-name').textContent})")
    await page.go_forward(); await page.wait_for_timeout(1500)
    hr['forward'] = await page.evaluate("({hash: location.hash, j: __atlas.journey && __atlas.journey.id})")
    await page.evaluate("location.hash = '#babylon'"); await page.wait_for_timeout(2000)
    hr['toPlace'] = await page.evaluate("({j: __atlas.journey, sel: __atlas.selected && __atlas.selected.id})")
    hr['ok'] = hr['pastedJonah']['j'] == 'jonah' and hr['pastedPaul2']['j'] == 'paul2' and hr['back']['j'] == 'jonah' and hr['forward']['j'] == 'paul2' and hr['toPlace']['j'] is None
    r['hashRouting'] = hr
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    # ---------------- v0.4 ----------------
    v4 = {}
    await page.evaluate("__atlas.resetView()"); await page.wait_for_timeout(2200)
    v4['clusters'] = await page.evaluate('__atlas.clusters')
    d0 = await page.evaluate('__atlas.camera.position.length()')
    big = await page.evaluate("(() => { const b = [...document.querySelectorAll('.cluster:not([hidden])')].sort((a, b) => +b.firstChild.textContent - +a.firstChild.textContent)[0]; const r = b.getBoundingClientRect(); return {x: r.left + r.width / 2, y: r.top + r.height / 2, n: +b.firstChild.textContent, name: b.lastChild.textContent}; })()")
    if mobile: await page.touchscreen.tap(big['x'], big['y'])
    else: await page.mouse.click(big['x'], big['y'])
    await page.wait_for_timeout(2200)
    v4['clusterTap'] = {'bubble': big, 'distBefore': round(d0), 'distAfter': round(await page.evaluate('__atlas.camera.position.length()')), 'clustersAfter': len(await page.evaluate('__atlas.clusters'))}
    await page.screenshot(path=OUT + ('mobile-v04-cluster-zoomed.png' if mobile else 'v04-cluster-zoomed.png'))
    zs = []
    for btn in ('#zoom-in', '#zoom-in', '#zoom-out', '#zoom-reset'):
        await page.click(btn); await page.wait_for_timeout(1300 if btn == '#zoom-reset' else 700)
        zs.append(round(await page.evaluate('__atlas.camera.position.length()')))
    v4['zoomButtons'] = zs
    # History / People / Sources tabs
    await page.evaluate("location.hash = '#place-babylon'"); await page.wait_for_timeout(2600)
    v4['placeHash'] = await page.evaluate("({sel: __atlas.selected && __atlas.selected.id, hash: location.hash})")
    TABJS = """(t) => { const b = document.querySelector('#x-' + t); return { text: b.textContent.slice(0, 160), bars: b.querySelectorAll('.x-bars li').length,
        people: [...b.querySelectorAll('.x-pn')].map(e => e.firstChild.textContent.trim()).slice(0, 6), links: [...b.querySelectorAll('a')].map(a => a.href).slice(0, 4),
        terr: b.querySelectorAll('.x-terr button').length, visible: !document.querySelector('#view-' + t).hidden }; }"""
    tabs = {}
    for t in ('history', 'people', 'sources'):
        await page.click(f'#tab-{t}'); await page.wait_for_selector(f'#x-{t} .x-lead, #x-{t} .x-h'); await page.wait_for_timeout(400)
        tabs[t] = await page.evaluate(TABJS, t)
        await page.screenshot(path=OUT + (f'mobile-v04-{t}-babylon.png' if mobile else f'v04-{t}-babylon.png'))
    await page.click('#tab-people'); await page.wait_for_timeout(300)
    await page.click('#x-people .x-more'); await page.wait_for_timeout(900)
    tabs['peopleToMentions'] = await page.evaluate("({tab: document.querySelector('#tab-mentions').getAttribute('aria-selected'), q: document.querySelector('#m-q').value, status: document.querySelector('#m-status').textContent})")
    v4['tabs'] = tabs
    # save + saved list + persistence across reload, copy link, deep links
    await page.click('#tab-overview'); await page.click('#p-save'); await page.wait_for_timeout(300)
    v4['saveBtn'] = await page.evaluate("[document.querySelector('#p-save').getAttribute('aria-pressed'), document.querySelector('#p-save').textContent.trim()]")
    await page.evaluate("__atlas.select('jericho')"); await page.wait_for_timeout(2400)
    await page.click('#p-save'); await page.wait_for_timeout(300)
    await page.click('#p-copy'); await page.wait_for_timeout(500)
    v4['copied'] = await page.evaluate("({u: window.__lastCopied, toast: document.querySelector('#toast').textContent})")
    await page.click('#menu-btn'); await page.wait_for_timeout(400)
    v4['menu'] = await page.evaluate("[...document.querySelectorAll('#menu-pop .s-go b')].map(b => b.textContent)")
    await page.screenshot(path=OUT + ('mobile-v04-saved-menu.png' if mobile else 'v04-saved-menu.png'))
    await page.click('#menu-pop .s-go[data-id=babylon]'); await page.wait_for_timeout(2500)
    v4['savedGo'] = await page.evaluate("__atlas.selected && __atlas.selected.id")
    await page.goto(URL + '?boot=1#place-jericho'); await page.wait_for_selector('#loader.done', state='attached', timeout=60000); await page.wait_for_timeout(3500)
    v4['deepLinkBoot'] = await page.evaluate("({sel: __atlas.selected && __atlas.selected.id, name: document.querySelector('#p-name').textContent, saved: __atlas.getSaved()})")
    await page.evaluate("location.hash = '#place-nineveh'"); await page.wait_for_timeout(2500)
    v4['deepLinkHashchange'] = await page.evaluate("__atlas.selected && __atlas.selected.id")
    await page.evaluate("location.hash = '#jerusalem'"); await page.wait_for_timeout(2500)
    v4['legacyHash'] = await page.evaluate("__atlas.selected && __atlas.selected.id")
    await page.click('#menu-btn'); await page.wait_for_timeout(300)
    for _ in range(2): await page.click('#menu-pop .s-del'); await page.wait_for_timeout(250)
    v4['afterRemove'] = await page.evaluate('__atlas.getSaved()')
    await page.keyboard.press('Escape'); await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    v4['ok'] = bool(len(v4['clusters']) > 0 and v4['clusterTap']['distAfter'] < v4['clusterTap']['distBefore'] and zs[0] > zs[1] and zs[2] > zs[1]
        and tabs['history']['bars'] > 0 and tabs['people']['people'] and any('openbible.info/geo/ancient/' in u for u in tabs['sources']['links'])
        and v4['saveBtn'][0] == 'true' and (v4['copied']['u'] or '').endswith('#place-jericho') and v4['menu'][:2] == ['Jericho', 'Babylon'] and v4['savedGo'] == 'babylon'
        and v4['deepLinkBoot']['sel'] == 'jericho' and v4['deepLinkBoot']['saved'] == ['jericho', 'babylon'] and v4['deepLinkHashchange'] == 'nineveh'
        and v4['legacyHash'] == 'jerusalem' and v4['afterRemove'] == [])
    r['v04'] = v4
    # 390px: search placeholder and timeline label not cut off; journey dates labelled
    r['notCutOff'] = await page.evaluate("""() => { const s = document.querySelector('#search'), c = document.createElement('canvas').getContext('2d'), cs = getComputedStyle(s);
        c.font = cs.fontSize + ' ' + cs.fontFamily; const pad = parseFloat(cs.paddingLeft) + parseFloat(cs.paddingRight);
        const l = document.querySelector('#tl-label');
        return {placeholder: s.placeholder, phFits: c.measureText(s.placeholder).width <= s.clientWidth - pad + 1, tlLabel: l.textContent, tlFits: l.scrollWidth <= l.clientWidth + 1}; }""")
    for y in (-1000, -600, 30):
        await page.evaluate(f"() => {{ const r = document.querySelector('#tl-range'); r.value = {y}; r.dispatchEvent(new Event('input', {{bubbles: true}})); }}"); await page.wait_for_timeout(200)
        r['notCutOff'][f'tl{y}'] = await page.evaluate("(() => { const l = document.querySelector('#tl-label'); return [l.textContent, l.scrollWidth <= l.clientWidth + 1]; })()")
    if mobile: await page.screenshot(path=OUT + 'mobile-390-timeline-search.png')
    await page.click('.chip[data-era=all]'); await page.wait_for_timeout(200)
    r['journeyDates'] = await page.evaluate("fetch('data/locations.json').then(r => r.json()).then(d => d.journeys.map(j => j.date))")
    r['hermonHor'] = await page.evaluate("fetch('data/mentions/hermon.json').then(r => r.json()).then(d => d.groups.filter(g => g.label.startsWith('Mount Hor')).map(g => [g.label, g.note]))")
    # Webster checks: footer names, credit visible, legend not truncated, Zion group
    r['footer'] = await page.evaluate("""() => { const c = document.querySelector('.foot-credit').getBoundingClientRect(), h = document.querySelector('#help').getBoundingClientRect(), t = document.querySelector('#timeline').getBoundingClientRect();
        return {apps: [...document.querySelectorAll('.foot-apps a')].map(a => a.textContent), creditVisible: c.width > 0 && c.bottom <= innerHeight && getComputedStyle(document.querySelector('.foot-credit')).display !== 'none',
          creditText: document.querySelector('.foot-credit').textContent.trim(), helpOverCredit: !(h.bottom <= c.top || h.top >= c.bottom || h.right <= c.left || h.left >= c.right),
          timelineOverCredit: !(t.bottom <= c.top + 1), helpOverTimeline: !(h.bottom <= t.top + 1 || h.top >= t.bottom)}; }""")
    trunc = {}
    for lay in ('exodus', 'divided', 'rome'):
        await page.evaluate(f"__atlas.setLayer('{lay}')"); await page.wait_for_timeout(250)
        trunc[lay] = await page.evaluate("[...document.querySelectorAll('#legend li span, #legend .sib button')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)")
    await page.evaluate("__atlas.setLayer('divided')"); await page.wait_for_timeout(300)
    await page.screenshot(path=OUT + ('mobile-legend.png' if mobile else 'legend-divided.png'))
    await page.evaluate("__atlas.setLayer(null)")
    r['legendTruncated'] = trunc
    r['zionHasDeut448'] = await page.evaluate("fetch('data/mentions/jerusalem.json').then(r => r.json()).then(d => d.groups.find(g => g.label.startsWith('Zion')).verses.some(v => v[0] === 'Deuteronomy 4:48'))")
    # zoomed-out home view: labels shouldn't overlap, and a rough frame rate (software GL here, so only indicative)
    await page.evaluate("() => { const c = __atlas.camera; c.position.setLength(290); __atlas.controls.update(); }"); await page.wait_for_timeout(800)
    rects = await page.evaluate(LABEL_RECTS); r['labelsHome'] = {'shown': len(rects), 'overlaps': overlaps(rects)}
    r['fps'] = await page.evaluate("new Promise(res => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 2000) requestAnimationFrame(f); else res(Math.round(n / ((performance.now() - t0) / 1000))); }; requestAnimationFrame(f); })")
    r['scribeRequestsBeforeReader'] = len(scribe_req)
    r['reader'] = await reader_checks(page, ctx, URL, OUT, mobile)
    r['scribeRequestsAfterReader'] = len(scribe_req)
    r['scribeFrameThirdParty'] = sorted({u.split('?')[0] for u in scribe_req if not u.startswith(SCRIBE)})
    r['eoxTileRequests'] = len({u for u in ext if u.startswith(EOX)})
    r['externalRequests'] = sorted({u for u in ext if not u.startswith(EOX)}); r['errors'] = errs
    print(json.dumps(r, indent=1, ensure_ascii=False)); await b.close()
    return r

async def main():
    async with async_playwright() as p:
        await run(p, False); await run(p, True)
asyncio.run(main())
