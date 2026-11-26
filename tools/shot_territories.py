"""Territory-overlay screenshots (desktop + phone) for visual review.
python3 tools/shot_territories.py URL PREFIX   -> preview/territories/PREFIX-*.png"""
import asyncio, sys, pathlib
from playwright.async_api import async_playwright
URL, PFX = sys.argv[1], sys.argv[2]
OUT = pathlib.Path(__file__).resolve().parent.parent / 'preview' / 'territories'
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
VIEWS = [('divided', 'divided', 32.2, 35.6, 150), ('rome', 'rome', 36.0, 28.0, 215), ('judges', 'judges', 32.0, 35.4, 128)]
# set state through the window.__atlas test hook (works on old and new builds alike)
JS = '''([lay, lat, lng, d]) => { const A = window.__atlas; A.setLayer(lay);
  const phi = (90 - lat) * Math.PI / 180, th = (lng + 180) * Math.PI / 180;
  A.camera.position.set(-Math.sin(phi) * Math.cos(th), Math.cos(phi), Math.sin(phi) * Math.sin(th)).multiplyScalar(d);
  A.camera.lookAt(0, 0, 0); A.controls.autoRotate = false; A.controls.update(); }'''
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=ARGS)
        for dev, vp, mob in [('desktop', {'width': 1440, 'height': 900}, False), ('phone', {'width': 390, 'height': 844}, True)]:
            ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
            for name, lay, lat, lng, d in VIEWS:
                pg = await ctx.new_page()
                await pg.goto(URL); await pg.wait_for_selector('#loader.done', state='attached', timeout=90000)
                await pg.wait_for_timeout(1500)
                for _ in range(3):
                    await pg.evaluate(JS, [lay, lat, lng, d]); await pg.wait_for_timeout(700)
                await pg.wait_for_timeout(1500)
                await pg.screenshot(path=str(OUT / f'{PFX}-{name}-{dev}.png')); await pg.close()
            await ctx.close()
        await b.close()
asyncio.run(main())
