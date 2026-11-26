"""v0.4.2 brand checks: the Scripture Atlas logo as favicon (ico/32/16), apple-touch-icon 180, web-manifest icons 192/512,
og:image / twitter:image 1200x630, and the header marks (desktop 1440 and 390 px phone), plus the standalone's embedded icons.
Serve the folder (python3 -m http.server 8080) and run: python3 tools/brand_test.py [url]. Screenshots: preview/brand/. Exit 1 on failure."""
import asyncio, io, json, pathlib, re, sys, urllib.request
from urllib.parse import urljoin
from PIL import Image
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'preview' / 'brand'; OUT.mkdir(parents=True, exist_ok=True)
STANDALONE = ROOT.parent / 'scripture-atlas-standalone' / 'Scripture_Atlas.html'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
fails = []
def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  {info}' if info is not None and not ok else ''))
    if not ok: fails.append(f'{name} {info}')
def fetch(u):
    with urllib.request.urlopen(u, timeout=20) as r: return r.status, r.headers.get('content-type', ''), r.read()
def img_size(b): return Image.open(io.BytesIO(b)).size

async def page_checks(p, dev, vp, mobile):
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    pg = await ctx.new_page()
    await pg.goto(URL); await pg.wait_for_selector('#loader.done', state='attached', timeout=90000); await pg.wait_for_timeout(1200)
    head = await pg.evaluate("""() => ({
      icons: [...document.querySelectorAll('link[rel~=icon],link[rel=apple-touch-icon],link[rel=manifest]')].map(l => [l.rel, l.getAttribute('sizes'), l.href]),
      meta: Object.fromEntries([...document.querySelectorAll('meta[property^="og:"],meta[name^="twitter:"]')].map(m => [m.getAttribute('property') || m.name, m.content])) })""")
    if dev == 'desktop':
        want = {('icon', '48x48'): (48, 48), ('icon', '32x32'): (32, 32), ('icon', '16x16'): (16, 16), ('apple-touch-icon', '180x180'): (180, 180)}
        got = {(r, s): h for r, s, h in head['icons']}
        for k, size in want.items():
            h = got.get(k); ok = False
            if h: st, ct, body = fetch(h); ok = st == 200 and img_size(body) == size
            check(f'{k[0]} {k[1]} resolves to a {size[0]}x{size[1]} image', ok, h)
        man = next((h for r, s, h in head['icons'] if r == 'manifest'), None)
        st, ct, body = fetch(man); m = json.loads(body)
        check('manifest resolves and names Scripture Atlas', st == 200 and m.get('name') == 'Scripture Atlas', man)
        for ic in m.get('icons', []):
            st, ct, body = fetch(urljoin(man, ic['src'])); w, h = ic['sizes'].split('x')
            check(f'manifest icon {ic["sizes"]} resolves at that size', st == 200 and img_size(body) == (int(w), int(h)), ic['src'])
        check('manifest has 192 and 512 icons', sorted(i['sizes'] for i in m.get('icons', [])) == ['192x192', '512x512'])
        for k in ('og:image', 'twitter:image'):
            u = head['meta'].get(k); ok = False
            if u: st, ct, body = fetch(urljoin(URL, u)); ok = st == 200 and img_size(body) == (1200, 630)
            check(f'{k} resolves to a 1200x630 image', ok, u)
        check('og/twitter text tags present', all(head['meta'].get(k) for k in ('og:title', 'og:description', 'og:type', 'twitter:card', 'twitter:title')) and head['meta'].get('twitter:card') == 'summary_large_image', head['meta'])
    # header: the Scripture Atlas logo is the app mark, beside the small Codex Hive logo; nothing overflows at 390 px
    hd = await pg.evaluate("""() => { const vis = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).display !== 'none' ? [r.left, r.top, r.right, r.bottom] : null; };
      const sa = document.querySelector('.bc__sa'), ch = document.querySelector('.bc__item--home img'), bm = document.querySelector('.brand-mark');
      const list = document.querySelector('.bc__list');
      return { sa: vis(sa), saOk: !!sa && sa.complete && sa.naturalWidth > 0 && /sa-mark/.test(sa.currentSrc), ch: vis(ch), bm: vis(bm), bmSrc: bm && bm.currentSrc, bmOk: !!bm && bm.complete && bm.naturalWidth > 0,
        overflow: list.scrollWidth > list.clientWidth + 1, docOverflow: document.documentElement.scrollWidth > innerWidth + 1,
        old: !!document.querySelector('.brand img[src*="codex-hive-mark"]') }; }""")
    check(f'[{dev}] breadcrumb shows the Codex Hive logo and the Scripture Atlas mark', bool(hd['ch']) and bool(hd['sa']) and hd['saOk'], hd)
    check(f'[{dev}] the Scripture Atlas mark sits right of the Codex Hive logo', bool(hd['ch'] and hd['sa']) and hd['sa'][0] > hd['ch'][2], hd)
    check(f'[{dev}] header layout: no overflow', not hd['overflow'] and not hd['docOverflow'], hd)
    check(f'[{dev}] app mark is the Scripture Atlas logo, not the Codex Hive mark', not hd['old'] and (hd['bm'] is None or (hd['bmOk'] and 'sa-mark' in hd['bmSrc'])), hd)
    if dev == 'desktop': check('[desktop] large app mark shown beside the title', bool(hd['bm']), hd)
    await pg.screenshot(path=str(OUT / f'{dev}-header.png'), clip={'x': 0, 'y': 0, 'width': vp['width'], 'height': 140})
    await pg.screenshot(path=str(OUT / f'{dev}-full.png'))
    await b.close()

async def main():
    async with async_playwright() as p:
        await page_checks(p, 'desktop', {'width': 1440, 'height': 900}, False)
        await page_checks(p, 'phone', {'width': 390, 'height': 844}, True)
        # standalone: icons embedded as data URLs, nothing points at assets/brand/
        h = STANDALONE.read_text()
        links = re.findall(r'<link rel="(icon|apple-touch-icon)"[^>]*href="([^"]+)"', h)
        check('standalone embeds favicon and apple-touch icon as data: URLs', len(links) >= 4 and all(u.startswith('data:image/') for _, u in links) and any(r == 'apple-touch-icon' for r, _ in links), [(r, u[:30]) for r, u in links])
        check('standalone header mark is embedded', 'class="bc__sa" src="data:image/png;base64,' in h and 'class="brand-mark" src="data:image/png;base64,' in h)
        b = await p.chromium.launch(args=ARGS); ctx = await b.new_context(viewport={'width': 1440, 'height': 900}, offline=True); pg = await ctx.new_page()
        await pg.goto(STANDALONE.as_uri()); await pg.wait_for_selector('#loader.done', state='attached', timeout=120000)
        ok = await pg.evaluate("() => { const i = document.querySelector('.bc__sa'); return i.complete && i.naturalWidth > 0; }")
        check('standalone (offline) shows the Scripture Atlas mark', ok)
        await pg.screenshot(path=str(OUT / 'standalone-header.png'), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 140}); await b.close()
    Image.open(ROOT / 'assets/brand/og-image.png').save(OUT / 'og-image.png')
    print(f'\n{len(fails)} failure(s)'); sys.exit(1 if fails else 0)
asyncio.run(main())
