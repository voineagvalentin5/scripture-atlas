"""v0.4 Scribe reader + full-state URL checks (imported by browser_test.py, runnable alone for a quick check)."""
import asyncio, json, os, sys
SLOW = float(os.environ.get('SA_SLOW', '1'))

SCRIBE = 'https://scribe.codex-hive.com'
STATE = """() => { const c = __atlas.camera.position; return {sel: __atlas.selected && __atlas.selected.id, panel: __atlas.panelOpen, era: __atlas.era, layer: __atlas.layer, year: __atlas.year,
    journey: __atlas.journey, cam: [c.x, c.y, c.z].map(v => Math.round(v * 10) / 10), tab: [...document.querySelectorAll('.tabs [role=tab]')].find(t => t.getAttribute('aria-selected') === 'true')?.id, url: location.href}; }"""

async def reader_checks(page, ctx, url, out, mobile):
    r = {}
    async def settle(ms=2600): await page.wait_for_timeout(ms * SLOW)   # SA_SLOW=2 on a busy machine (software GL)
    # a place panel with a non-default era + tab, then open a verse
    await page.evaluate("__atlas.closePanel()"); await page.click('.chip[data-era=prophets]'); await settle(400)
    await page.evaluate("__atlas.select('babylon')"); await settle()
    await page.click('#tab-overview'); await settle(300)
    before = await page.evaluate(STATE)
    link = await page.evaluate("(() => { const a = document.querySelector('#p-verses a.v-ref'); return {href: a.href, text: a.textContent}; })()")
    await page.click('#p-verses a.v-ref'); await settle(600)
    r['afterClick'] = await page.evaluate("""() => ({open: __atlas.readerOpen, ref: document.querySelector('#r-ref').textContent, src: document.querySelector('#r-frame').src,
        openHref: document.querySelector('#r-open').href, openTarget: document.querySelector('#r-open').target, pages: 1, url: location.href})""")
    r['afterClick']['pages'] = len(ctx.pages)
    # wait for Scribe to load inside the frame and land on the verse's chapter
    fr = None
    for _ in range(40):
        fr = next((f for f in page.frames if f.url.startswith(SCRIBE)), None)
        if fr:
            try:
                txt = await fr.evaluate("document.body ? document.body.innerText.slice(0, 4000) : ''")
                if len(txt) > 200: break
            except Exception: pass
        await page.wait_for_timeout(500)
    r['frame'] = {'url': fr.url if fr else None, 'loaded': bool(fr), 'textSample': (await fr.evaluate("document.body.innerText.slice(0, 300)")) if fr else None,
                  'hasVerseWords': bool(fr) and await fr.evaluate("document.body.innerText.includes('Jehoiachin') || document.body.innerText.includes('carried away')")}
    await page.wait_for_timeout(1500)
    await page.screenshot(path=out + ('mobile-v04-reader.png' if mobile else 'v04-reader.png'))
    # Open in Scribe = a real new tab; the Atlas tab stays put
    async with ctx.expect_page() as np:
        await page.click('#r-open')
    newp = await np.value; await newp.wait_for_load_state('domcontentloaded')
    r['newTab'] = {'url': newp.url, 'atlasUrlUnchanged': page.url == r['afterClick']['url']}
    await newp.close()
    # Back to map restores exactly the same state
    await page.click('#r-back'); await settle(600)
    after = await page.evaluate(STATE)
    same = {k: before[k] == after[k] for k in before}
    same['cam'] = max(abs(a - b) for a, b in zip(before['cam'], after['cam'])) < 1.5   # OrbitControls damping may settle a hair
    r['restore'] = {'before': before, 'after': after, 'same': same}
    # Escape closes the reader (not the panel); Read full chapter opens it too
    await page.click('#p-verses a.v-ch'); await settle(500)
    r['fullChapter'] = await page.evaluate("({open: __atlas.readerOpen, ref: document.querySelector('#r-ref').textContent, src: document.querySelector('#r-frame').src})")
    await page.keyboard.press('Escape'); await settle(500)
    r['escape'] = await page.evaluate("({reader: __atlas.readerOpen, panel: __atlas.panelOpen})")
    # from a journey step: reader keeps the journey and its current step
    await page.evaluate("__atlas.startJourney('paul1')"); await settle(3500)
    await page.evaluate("__atlas.goStep(4)"); await settle(1800)
    jb = await page.evaluate(STATE)
    await page.click('#j-steps li.on a'); await settle(1200)
    r['journeyReader'] = await page.evaluate("({open: __atlas.readerOpen, ref: document.querySelector('#r-ref').textContent})")
    await page.click('#r-back'); await settle(600)
    ja = await page.evaluate(STATE)
    r['journeyRestore'] = {'before': jb['journey'], 'after': ja['journey'], 'camSame': max(abs(a - b) for a, b in zip(jb['cam'], ja['cam'])) < 1.5, 'url': ja['url']}
    # mentions list links open the reader too
    await page.evaluate("__atlas.select('nineveh')"); await settle(); await page.click('#tab-mentions'); await page.wait_for_selector('#m-list a'); await settle(300)
    await page.click('#m-list a'); await settle(500)
    r['mentionsReader'] = await page.evaluate("({open: __atlas.readerOpen, ref: document.querySelector('#r-ref').textContent})")
    await page.click('#r-back'); await settle(500)
    # Scribe -> Atlas bridge (postMessage from scribe origin only)
    await page.evaluate("window.dispatchEvent(new MessageEvent('message', {origin: 'https://evil.example', data: {type: 'hive-atlas:open', place: 'rome'}}))"); await settle(300)
    r['bridgeForeignIgnored'] = await page.evaluate("__atlas.selected && __atlas.selected.id") != 'rome'
    await page.evaluate("__atlas.openReader('https://scribe.codex-hive.com/#jonah.1.3')"); await settle(300)
    await page.evaluate(f"window.dispatchEvent(new MessageEvent('message', {{origin: '{SCRIBE}', data: {{type: 'hive-atlas:open', place: 'joppa'}}}}))"); await settle()
    r['bridge'] = await page.evaluate("({sel: __atlas.selected && __atlas.selected.id, reader: __atlas.readerOpen, url: location.hash})")
    # full-state URLs: boot and paste
    tests = {'#place-babylon&era=prophets&tab=people': "({sel: __atlas.selected && __atlas.selected.id, era: __atlas.era, tab: document.querySelector('#tab-people').getAttribute('aria-selected')})",
             '#journey-paul2&step=3': "({j: __atlas.journey})",
             '#era-kingdoms&cam=32.00,35.50,180': "({era: __atlas.era, layer: __atlas.layer, panel: __atlas.panelOpen, dist: Math.round(__atlas.camera.position.length())})",
             '#year=-600&cam=33.00,44.00,200': "({year: __atlas.year, era: __atlas.era, layer: __atlas.layer})"}
    boot, paste = {}, {}
    for i, (h, js) in enumerate(tests.items()):
        await page.goto(url + f'?state={i}' + h); await page.wait_for_selector('#loader.done', state='attached', timeout=60000); await settle(4000)
        boot[h] = await page.evaluate(js)
    await page.evaluate("location.hash = '#place-ur&era=patriarchs&tab=history'"); await settle()
    paste['ur'] = await page.evaluate("({sel: __atlas.selected && __atlas.selected.id, era: __atlas.era, tab: document.querySelector('#tab-history').getAttribute('aria-selected')})")
    await page.evaluate("location.hash = '#era-nt&cam=38.00,25.00,220'"); await settle()
    paste['era'] = await page.evaluate("({era: __atlas.era, panel: __atlas.panelOpen, dist: Math.round(__atlas.camera.position.length()), hash: location.hash})")
    r['boot'], r['paste'] = boot, paste
    # the address bar follows the state (so a copied URL reopens the same view)
    await page.evaluate("__atlas.select('corinth')"); await settle(); await page.click('#tab-sources'); await settle(500)
    r['liveHash'] = await page.evaluate('location.hash')
    b = boot
    r['ok'] = bool(r['afterClick']['open'] and r['afterClick']['src'].startswith(SCRIBE) and link['href'].split('#')[1] in r['afterClick']['src']
        and r['afterClick']['openTarget'] == '_blank' and r['afterClick']['pages'] == 1 and r['newTab']['url'].startswith(SCRIBE) and r['newTab']['atlasUrlUnchanged']
        and all(r['restore']['same'].values()) and r['fullChapter']['open'] and not r['escape']['reader'] and r['escape']['panel']
        and r['journeyReader']['open'] and r['journeyRestore']['before'] == r['journeyRestore']['after'] and r['journeyRestore']['camSame']
        and r['mentionsReader']['open'] and r['bridgeForeignIgnored'] and r['bridge']['sel'] == 'joppa' and not r['bridge']['reader']
        and b['#place-babylon&era=prophets&tab=people'] == {'sel': 'babylon', 'era': 'prophets', 'tab': 'true'} and b['#journey-paul2&step=3']['j']['id'] == 'paul2' and b['#journey-paul2&step=3']['j']['step'] == 2
        and b['#era-kingdoms&cam=32.00,35.50,180']['era'] == 'kingdoms' and not b['#era-kingdoms&cam=32.00,35.50,180']['panel'] and abs(b['#era-kingdoms&cam=32.00,35.50,180']['dist'] - 180) < 3
        and b['#year=-600&cam=33.00,44.00,200']['year'] == -600 and paste['ur'] == {'sel': 'ur', 'era': 'patriarchs', 'tab': 'true'} and paste['era']['era'] == 'nt' and abs(paste['era']['dist'] - 220) < 3
        and r['liveHash'].startswith('#place-corinth&tab=sources') and r['frame']['loaded'])
    return r

if __name__ == '__main__':
    from playwright.async_api import async_playwright
    import pathlib
    URL = sys.argv[1]; OUT = str(pathlib.Path(__file__).resolve().parent.parent / 'preview') + '/'
    async def main():
        async with async_playwright() as p:
            for mobile in (False, True):
                b = await p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
                vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
                ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
                page = await ctx.new_page(); errs = []
                page.on('pageerror', lambda e: SCRIBE not in (e.stack or '') and errs.append(str(e)))   # Scribe's own page errors are not the Atlas's
                page.on('console', lambda m: m.type == 'error' and not (m.location or {}).get('url', '').startswith(SCRIBE) and errs.append(m.text))
                await page.goto(URL); await page.wait_for_selector('#loader.done', state='attached', timeout=60000); await page.wait_for_timeout(3000)
                res = await reader_checks(page, ctx, URL, OUT, mobile); res['errors'] = errs
                print(json.dumps(res, indent=1, ensure_ascii=False)[:6000]); await b.close()
    asyncio.run(main())
