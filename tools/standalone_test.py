"""Opens the single-file build straight from file:// (no server) on desktop and phone and checks it works offline."""
import asyncio, json, sys, pathlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
FILE = (ROOT.parent / 'scripture-atlas-standalone' / 'Scripture_Atlas.html').as_uri()
OUT = str(ROOT / 'preview') + '/'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']

async def run(p, mobile):
    b = await p.chromium.launch(args=ARGS)
    vp = {'width': 390, 'height': 844} if mobile else {'width': 1280, 'height': 800}
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile, offline=True)
    page = await ctx.new_page(); errs, net = [], []
    page.on('console', lambda m: m.type in ('error', 'warning') and errs.append(f'{m.type}: {m.text}'))
    page.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    page.on('request', lambda r: not r.url.startswith(('file:', 'data:', 'blob:')) and net.append(r.url))
    r = {'name': 'standalone-' + ('mobile' if mobile else 'desktop')}
    await page.goto(FILE + '#place-babylon'); await page.wait_for_selector('#loader.done', state='attached', timeout=90000); await page.wait_for_timeout(4000)
    r['boot'] = await page.evaluate("({markers: __atlas.markers.length, sel: __atlas.selected && __atlas.selected.id, err: !!document.querySelector('.err'), journeys: document.querySelectorAll('#journeys-pop').length})")
    await page.screenshot(path=OUT + f'standalone-{"mobile" if mobile else "desktop"}-babylon.png')
    # offline: a verse opens the reader, which says Scribe needs a connection and offers a new tab; Back to map returns
    await page.click('#p-verses a.v-ref'); await page.wait_for_timeout(600)
    r['readerOffline'] = await page.evaluate("({open: __atlas.readerOpen, msg: document.querySelector('#r-msg').hidden ? null : document.querySelector('#r-msg').textContent.slice(0, 80)})")
    await page.screenshot(path=OUT + f'standalone-{"mobile" if mobile else "desktop"}-reader-offline.png')
    await page.click('#r-back'); await page.wait_for_timeout(500)
    r['readerBack'] = await page.evaluate("({reader: __atlas.readerOpen, sel: __atlas.selected && __atlas.selected.id})")
    await page.click('#tab-mentions'); await page.wait_for_selector('#m-list li', timeout=10000)
    r['mentions'] = await page.text_content('#m-status')
    await page.click('#tab-people'); await page.wait_for_selector('#x-people .x-pn'); r['people'] = await page.evaluate("document.querySelectorAll('#x-people .x-pn').length")
    await page.evaluate("__atlas.closePanel()"); await page.evaluate("location.hash = '#journey-rome'"); await page.wait_for_timeout(5000)
    r['journey'] = await page.evaluate('__atlas.journey')
    await page.screenshot(path=OUT + f'standalone-{"mobile" if mobile else "desktop"}-journey-rome.png')
    # v0.4: engine, passage page, search and the Geography tab work from file:// (gzip-packed data)
    await page.evaluate("__atlas.closePanel()"); await page.evaluate("location.hash = '#passage-gen.12.1'")
    await page.wait_for_function("document.querySelector('#e-body') && document.querySelector('#e-body').textContent.includes('Get thee out')", timeout=30000)
    r['passage'] = await page.evaluate("(() => { const t = document.querySelector('#e-body').textContent; return {kjv: t.includes('Get thee out'), hebrew: /[\u0590-\u05FF]/.test(t), haran: /Haran/.test(t)}; })()")
    await page.screenshot(path=OUT + f'standalone-{"mobile" if mobile else "desktop"}-passage.png')
    r['search'] = await page.evaluate("__atlas.engine.search('Dan 1:1', {limit: 3}).map((x) => x.id || (x.entity && x.entity.id) || x.type)")
    await page.evaluate("location.hash = '#place-jerusalem&tab=geography'"); await page.wait_for_function("document.querySelector('#x-geography') && /745/.test(document.querySelector('#x-geography').textContent)", timeout=20000)
    r['geography'] = True
    await page.evaluate("__atlas.closePanel()"); await page.wait_for_timeout(300)
    await page.evaluate("document.querySelector('.foot a[href=\"NOTICE.txt\"]').click()"); await page.wait_for_timeout(400)
    r['credits'] = await page.evaluate("(() => { const d = document.querySelector('#sa-notice'); return {open: d.open, gpl: d.textContent.includes('GNU GENERAL PUBLIC LICENSE'), openbible: d.textContent.includes('OpenBible.info')}; })()")
    r['errors'] = errs; r['network'] = net
    r['ok'] = r['passage']['kjv'] and r['passage']['hebrew'] and r['geography'] and r['boot']['markers'] == 202 and r['boot']['sel'] == 'babylon' and not r['boot']['err'] and r['people'] > 0 and r['journey'] and r['journey']['id'] == 'rome' and r['credits']['open'] and r['credits']['gpl'] and not errs and not net and r['readerOffline']['open'] and r['readerOffline']['msg'] and not r['readerBack']['reader'] and r['readerBack']['sel'] == 'babylon'
    print(json.dumps(r, indent=1)); await b.close(); return r

async def main():
    async with async_playwright() as p:
        res = [await run(p, False), await run(p, True)]
    sys.exit(0 if all(x['ok'] for x in res) else 1)
asyncio.run(main())
