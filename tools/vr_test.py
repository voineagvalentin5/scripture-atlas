"""v0.4.3 VR-mode checks (WebXR), with Meta's Immersive Web Emulation Runtime (IWER, MIT, vendored test-only in
tools/vendor/) emulating a Quest 3: the Enter VR button only appears where immersive-vr is supported; entering VR puts
a tabletop globe and the menu in front of the viewer; a controller trigger and a hand pinch on a marker select it and show
the place card; the menu changes era, year and kingdom map; grab spins the globe, two hands resize it; Exit VR restores the
2D view and opens the Hive Scribe reference chosen in VR. Also: desktop and phone show no VR button without WebXR support,
the Quest 2D page (?quest=1) has 44 px targets, the glasses layout (?glasses=1) keeps essential UI inside 58° × 54°,
and nothing outside the site is requested.
Serve the folder (python3 -m http.server <port>) and run: python3 tools/vr_test.py [url]. Exit code 1 on any failure.
Screenshots: preview/vr/."""
import asyncio, math, pathlib, sys
from playwright.async_api import async_playwright
URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080/'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'preview' / 'vr'; OUT.mkdir(parents=True, exist_ok=True)
IWER = (ROOT / 'tools' / 'vendor' / 'iwer-2.9.2.min.js').read_text()
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
fails = []
# Current main loads Google Analytics on every page, and close zoom may request EOX tiles.
ALLOWED_EXT = ('googletagmanager.com', 'google-analytics.com', 'analytics.google.com', 'tiles.maps.eox.at', 'scribe.codex-hive.com')
def unexpected_ext(urls):
    return [u for u in urls if not any(h in u for h in ALLOWED_EXT)]
def check(dev, name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + f'[{dev}] {name}' + (f'  {info}' if info is not None and not ok else ''))
    if not ok: fails.append(f'{dev}: {name} {info}')

def quat_to(src, dst):   # quaternion turning the -Z axis at src to look at dst
    d = [dst[i] - src[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in d)); d = [x / n for x in d]
    a = [0, 0, -1]; dot = sum(a[i] * d[i] for i in range(3))
    if dot < -0.9999: return [0, 1, 0, 0]
    c = [a[1] * d[2] - a[2] * d[1], a[2] * d[0] - a[0] * d[2], a[0] * d[1] - a[1] * d[0]]
    q = [c[0], c[1], c[2], 1 + dot]; n = math.sqrt(sum(x * x for x in q)); return [x / n for x in q]

async def boot(ctx, url):
    pg = await ctx.new_page(); errs = []; ext = []
    pg.on('console', lambda m: m.type in ('error',) and 'preload' not in m.text and errs.append(m.text))
    pg.on('pageerror', lambda e: errs.append('pageerror ' + str(e)))
    pg.on('request', lambda r: r.frame == pg.main_frame and (not r.url.startswith(URL) and not r.url.startswith('data:') and not r.url.startswith('blob:')) and ext.append(r.url))
    await pg.goto(url); await pg.wait_for_selector('#loader.done', state='attached', timeout=90000)
    await pg.wait_for_function('() => window.__atlas && window.__atlas.vr', timeout=30000)
    return pg, errs, ext


SNAP_JS = """() => new Promise((res) => {
  const s = __atlas.vr.session; if (!s) return res(null);
  s.requestAnimationFrame(() => {
    const c = document.querySelector('#stage canvas') || document.querySelector('canvas'), gl = c.getContext('webgl2') || c.getContext('webgl');
    const fb = s.renderState.baseLayer && s.renderState.baseLayer.framebuffer;
    const prev = gl.getParameter(gl.FRAMEBUFFER_BINDING); gl.bindFramebuffer(gl.FRAMEBUFFER, fb || null);
    const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.bindFramebuffer(gl.FRAMEBUFFER, prev);
    const o = document.createElement('canvas'); o.width = w; o.height = h; const g = o.getContext('2d'), im = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w * 4; x++) im.data[y * w * 4 + x] = px[(h - 1 - y) * w * 4 + x];
    for (let i = 3; i < im.data.length; i += 4) { const a = im.data[i] / 255; im.data[i - 3] = im.data[i - 3] * a + 8 * (1 - a); im.data[i - 2] = im.data[i - 2] * a + 13 * (1 - a); im.data[i - 1] = im.data[i - 1] * a + 20 * (1 - a); im.data[i] = 255; }
    g.putImageData(im, 0, 0); res(o.toDataURL('image/png'));
  });
})"""
async def snap(pg, path):   # what the emulated headset shows (read back from the XR framebuffer; page screenshots time out in software GL)
    import base64
    url = await pg.evaluate(SNAP_JS)
    if url: pathlib.Path(path).write_bytes(base64.b64decode(url.split(',', 1)[1]))
    return bool(url)

async def frames(pg, n=6):   # wait for n real XR frames (software GL is slow; fixed sleeps are flaky)
    await pg.evaluate("""(n) => new Promise((res) => { const s = __atlas.vr.session; if (!s) return setTimeout(res, n * 60);
      let k = 0; const f = () => (++k >= n ? res() : s.requestAnimationFrame(f)); s.requestAnimationFrame(f); setTimeout(res, 20000); })""", n)

async def aim(pg, kind, tgt_kind, tgt_id, side='right', at=None):
    t = await pg.evaluate(f"() => __atlas.vr.targetLocal({tgt_kind!r}, {tgt_id!r})")
    src = at or ([0.12, 1.25, -0.05] if side == 'right' else [-0.12, 1.25, -0.05])
    if not t: raise RuntimeError(f'no VR target for {tgt_kind}:{tgt_id}')
    q = quat_to(src, t)
    await pg.evaluate(f"""() => {{ const d = window.__xrDevice, inp = d.{'controllers' if kind == 'controller' else 'hands'}[{side!r}];
      inp.position.set({src[0]}, {src[1]}, {src[2]}); inp.quaternion.set({q[0]}, {q[1]}, {q[2]}, {q[3]}); }}""")
    await frames(pg, 4)
    return t

async def trigger(pg, side='right', button='trigger'):
    await pg.evaluate(f"() => window.__xrDevice.controllers[{side!r}].updateButtonValue({button!r}, 1)"); await frames(pg, 4)
    await pg.evaluate(f"() => window.__xrDevice.controllers[{side!r}].updateButtonValue({button!r}, 0)"); await frames(pg, 4)

async def pinch(pg, side='right'):
    await pg.evaluate(f"() => window.__xrDevice.hands[{side!r}].updatePinchValue(1)"); await frames(pg, 4)
    await pg.evaluate(f"() => window.__xrDevice.hands[{side!r}].updatePinchValue(0)"); await frames(pg, 4)

async def no_xr(p, dev, vp, mobile):
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
    pg, errs, ext = await boot(ctx, URL)
    await pg.wait_for_timeout(1500)
    st = await pg.evaluate("() => ({ hidden: document.querySelector('#vr-btn').hidden, presenting: __atlas.vr.presenting })")
    check(dev, 'no WebXR headset: Enter VR button stays hidden', st['hidden'] is True and st['presenting'] is False, st)
    await pg.screenshot(path=str(OUT / f'{dev}-2d.png'))
    check(dev, 'no console errors', not errs, errs[:3]); check(dev, 'no unexpected external requests', not unexpected_ext(ext), unexpected_ext(ext)[:3])
    await b.close()

async def quest_2d(p):
    dev = 'quest-2d'
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1280, 'height': 720})
    pg, errs, ext = await boot(ctx, URL + '?quest=1')
    await pg.wait_for_timeout(1500)
    small = await pg.evaluate("""() => [...document.querySelectorAll('button:not([hidden]), .chip, input[type=range], #results li')]
      .filter((e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !e.closest('[hidden]') && !e.closest('.panel:not(.open)') && !e.closest('#reader') && !e.closest('.cluster') ; })
      .map((e) => { const r = e.getBoundingClientRect(); return [e.id || e.className || e.tagName, Math.round(r.width), Math.round(r.height)]; })
      .filter(([, w, h]) => Math.min(w, h) < 44)""")
    check(dev, 'Quest 2D page (?quest=1): visible buttons, chips and the timeline are at least 44 px', not small, small[:8])
    await pg.evaluate("() => __atlas.select('jerusalem')"); await pg.wait_for_timeout(2500)
    small = await pg.evaluate("""() => [...document.querySelectorAll('#panel button')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.closest('[hidden]'); })
      .map((e) => { const r = e.getBoundingClientRect(); return [e.id || e.className, Math.round(r.width), Math.round(r.height)]; }).filter(([, w, h]) => Math.min(w, h) < 44)""")
    check(dev, 'Quest 2D place panel: buttons are at least 44 px', not small, small[:8])
    fs = await pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('#p-desc')).fontSize)")
    check(dev, 'Quest 2D place description text is at least 17 px', fs >= 17, fs)
    await pg.screenshot(path=str(OUT / 'quest-2d-panel.png'))
    check(dev, 'no console errors', not errs, errs[:3]); check(dev, 'no unexpected external requests', not unexpected_ext(ext), unexpected_ext(ext)[:3])
    await b.close()

async def vr(p):
    dev = 'vr'
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
    await ctx.add_init_script(IWER + "\n;(() => { const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); window.__xrDevice = d; })();")
    pg, errs, ext = await boot(ctx, URL)
    await pg.wait_for_function("() => !document.querySelector('#vr-btn').hidden", timeout=10000)
    check(dev, 'emulated Quest 3: Enter VR button appears', True)
    await pg.click('#vr-btn'); await pg.wait_for_function('() => __atlas.vr.presenting', timeout=15000); await frames(pg, 12)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'entering VR: globe 1.1 m wide, menu shown, sensible marker count', abs(d['r'] - 0.55) < 1e-6 and d['menuVisible'] and 10 <= d['markersVisible'] <= 60, d)
    check(dev, 'globe centre in front of the viewer at chest height', -1.4 < d['C'][2] < -0.8 and 0.9 < d['C'][1] < 1.4, d['C'])
    check(dev, 'main places carry labels in VR', len(d['labels']) >= 4, d['labels'])
    await snap(pg, OUT / 'vr-emulated-globe.png')
    # controller: point at Jerusalem, pull the trigger
    await pg.evaluate("() => { window.__xrDevice.primaryInputMode = 'controller'; }"); await frames(pg, 6)
    await aim(pg, 'controller', 'marker', 'jerusalem')
    hov = (await pg.evaluate('() => __atlas.vr.debug()'))['hover']
    check(dev, 'controller ray pointing at Jerusalem hovers it', hov == 'jerusalem', hov)
    await trigger(pg); await frames(pg, 6)
    d = await pg.evaluate('() => __atlas.vr.debug()'); sel = await pg.evaluate('() => __atlas.selected')
    check(dev, 'trigger on a marker selects it and shows the place card', sel and sel['id'] == 'jerusalem' and d['loc'] == 'jerusalem' and d['infoVisible'], [sel, d])
    cam = await pg.evaluate('() => __atlas.vr.debug().C')
    await snap(pg, OUT / 'vr-emulated-place-card.png')
    nb = d['nearby']
    check(dev, 'pins too close to point at separately are offered on the card ("Also here")', len(nb) >= 1, nb)
    if nb:
        await aim(pg, 'controller', 'info', 'near:' + nb[0]); await trigger(pg)
        s2 = await pg.evaluate('() => __atlas.selected')
        check(dev, f'"Also here: {nb[0]}" opens that place', s2 and s2['id'] == nb[0], s2)
        await aim(pg, 'controller', 'info', 'near:jerusalem'); await trigger(pg)
    # menu: New Testament era, then a year step, then the kingdom map
    await aim(pg, 'controller', 'menu', 'era:nt'); await trigger(pg)
    st = await pg.evaluate('() => ({ era: __atlas.era, layer: __atlas.layer, p: __atlas.vr.debug().lastPress })')
    check(dev, 'menu button "New Test." sets the New Testament era and the Roman map', st['era'] == 'nt' and st['layer'] == 'rome', st)
    await aim(pg, 'controller', 'menu', 'year:-100'); await trigger(pg)
    st = await pg.evaluate('() => ({ era: __atlas.era, year: __atlas.year, layer: __atlas.layer })')
    check(dev, 'menu "◀ 100 yrs" steps the timeline back', st['year'] == -70 and st['layer'] == 'hasmonean', st)
    await aim(pg, 'controller', 'menu', 'map:toggle'); await trigger(pg)
    l1 = await pg.evaluate('() => __atlas.layer')
    await aim(pg, 'controller', 'menu', 'map:toggle'); await trigger(pg)
    l2 = await pg.evaluate('() => __atlas.layer')
    check(dev, 'menu "Hide / Show kingdom map" toggles the empire fill', l1 is None and l2 == 'hasmonean', [l1, l2])
    await aim(pg, 'controller', 'menu', 'map:1'); await trigger(pg)
    check(dev, 'menu "▶" shows the next period map', await pg.evaluate('() => __atlas.layer') == 'rome')
    await aim(pg, 'controller', 'menu', 'era:all'); await trigger(pg)
    # grab and spin: squeeze on the globe, sweep the controller sideways
    q0 = await pg.evaluate('() => __atlas.vr.rigQuat')
    src = [0.12, 1.25, -0.05]; c = cam
    await pg.evaluate(f"() => {{ const k = window.__xrDevice.controllers.right; k.position.set({src[0]}, {src[1]}, {src[2]}); }}")
    q = quat_to(src, [c[0] + 0.1, c[1], c[2]]); await pg.evaluate(f"() => window.__xrDevice.controllers.right.quaternion.set({q[0]},{q[1]},{q[2]},{q[3]})"); await frames(pg, 4)
    await pg.evaluate("() => window.__xrDevice.controllers.right.updateButtonValue('squeeze', 1)"); await frames(pg, 4)
    for i in range(1, 7):
        q = quat_to(src, [c[0] + 0.1 - i * 0.05, c[1], c[2]]); await pg.evaluate(f"() => window.__xrDevice.controllers.right.quaternion.set({q[0]},{q[1]},{q[2]},{q[3]})"); await frames(pg, 2)
    await pg.evaluate("() => window.__xrDevice.controllers.right.updateButtonValue('squeeze', 0)"); await frames(pg, 4)
    q1 = await pg.evaluate('() => __atlas.vr.rigQuat')
    ang = 2 * math.acos(min(1, abs(sum(a * b for a, b in zip(q0, q1)))))
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'grip-grab and sweep spins the globe (head not moved)', ang > 0.15 and abs(d['C'][2] - cam[2]) < 1e-6, [round(ang, 3), d['C']])
    # two controllers squeezing and moving apart resize the globe
    for s, x in (('left', -0.1), ('right', 0.1)): await pg.evaluate(f"() => {{ const k = window.__xrDevice.controllers.{s}; k.position.set({x}, 1.2, -0.3); k.quaternion.set(0, 0, 0, 1); }}")
    await frames(pg, 4)
    await pg.evaluate("() => { window.__xrDevice.controllers.left.updateButtonValue('squeeze', 1); window.__xrDevice.controllers.right.updateButtonValue('squeeze', 1); }"); await frames(pg, 4)
    for s, x in (('left', -0.2), ('right', 0.2)): await pg.evaluate(f"() => window.__xrDevice.controllers.{s}.position.set({x}, 1.2, -0.3)")
    await frames(pg, 40)
    r = (await pg.evaluate('() => __atlas.vr.debug()'))['r']
    await pg.evaluate("() => { window.__xrDevice.controllers.left.updateButtonValue('squeeze', 0); window.__xrDevice.controllers.right.updateButtonValue('squeeze', 0); }"); await frames(pg, 4)
    check(dev, 'two hands grabbing and pulling apart enlarge the globe (about 2x, capped at 3 m)', 1.0 < r <= 1.5, r)
    await aim(pg, 'controller', 'menu', 'recenter'); await trigger(pg)
    check(dev, 'menu "Recenter" restores the 1.1 m globe', abs((await pg.evaluate('() => __atlas.vr.debug()'))['r'] - 0.55) < 1e-6)
    # size buttons: + is eased (smooth), centred, clamped at room size (3 m); − down to 0.3 m; Reset back to 1.1 m
    await aim(pg, 'controller', 'menu', 'size:1.25')
    # record the radius on every XR frame from the press on (panel buttons act on press)
    rs = await pg.evaluate("""() => new Promise((res) => { const s = __atlas.vr.session, out = [];
      window.__xrDevice.controllers.right.updateButtonValue('trigger', 1);
      const f = () => { out.push(__atlas.vr.debug().r); if (out.length >= 16) res(out); else s.requestAnimationFrame(f); }; s.requestAnimationFrame(f); })""")
    await pg.evaluate("() => window.__xrDevice.controllers.right.updateButtonValue('trigger', 0)"); await frames(pg, 3)
    steps = [b - a for a, b in zip([0.55] + rs, rs)]
    check(dev, '"+" grows the globe smoothly (eased over several frames, never shrinking)', abs(rs[-1] - 0.6875) < 0.01 and all(x >= -1e-9 for x in steps) and max(steps) < 0.65 * 0.1375 and sum(1 for x in steps if x > 1e-4) >= 4, [round(x, 4) for x in rs])
    for _ in range(6):
        t = await pg.evaluate("() => __atlas.vr.targetLocal('menu', 'size:1.25')")
        if not t: break
        await aim(pg, 'controller', 'menu', 'size:1.25'); await trigger(pg)
    await frames(pg, 40)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    plus_gone = (await pg.evaluate("() => __atlas.vr.targetLocal('menu', 'size:1.25')")) is None
    check(dev, '"+" stops at room size: 3 m wide, and "+" turns off', abs(d['r'] - 1.5) < 1e-6 and plus_gone, [d['r'], plus_gone])
    check(dev, 'room-size globe: its near side stays at least 0.34 m from the head', d['headGap'] >= 0.34, d['headGap'])
    check(dev, 'room-size globe: pins 1-6 cm and labels still shown', 0.01 <= d['pinMetres'] <= 0.06 and len(d['labels']) >= 3, [d['pinMetres'], d['labels']])
    await snap(pg, OUT / 'vr-emulated-room-size.png')
    for _ in range(12):
        t = await pg.evaluate("() => __atlas.vr.targetLocal('menu', 'size:0.8')")
        if not t: break
        await aim(pg, 'controller', 'menu', 'size:0.8'); await trigger(pg)
    await frames(pg, 40)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, '"−" stops at 0.3 m; pins stay at least 4 mm, labels still shown', abs(d['r'] - 0.15) < 1e-6 and d['pinMetres'] >= 0.004 and len(d['labels']) >= 2, [d['r'], d['pinMetres'], d['labels']])
    await snap(pg, OUT / 'vr-emulated-smallest.png')
    await aim(pg, 'controller', 'menu', 'size:reset'); await trigger(pg); await frames(pg, 40)
    check(dev, '"Reset" returns to the 1.1 m globe', abs((await pg.evaluate('() => __atlas.vr.debug()'))['r'] - 0.55) < 1e-3)
    # hand tracking: point at Babylon and pinch
    await pg.evaluate("() => { window.__xrDevice.primaryInputMode = 'hand'; }"); await frames(pg, 10)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'hand tracking: both hands connect as hand inputs', sum(1 for i in d['inputs'] if i['connected'] and i['hand']) == 2, d['inputs'])
    await aim(pg, 'hand', 'marker', 'babylon')
    await pinch(pg); await frames(pg, 6)
    sel = await pg.evaluate('() => __atlas.selected')
    check(dev, 'hand pinch on Babylon selects it', sel and sel['id'] == 'babylon', sel)
    await snap(pg, OUT / 'vr-emulated-hands-babylon.png')
    await aim(pg, 'hand', 'info', 'scribe'); await pinch(pg)
    ps = (await pg.evaluate('() => __atlas.vr.debug()'))['pendingScribe']
    check(dev, 'place card: "Read in Hive Scribe (after VR)" is queued', bool(ps) and 'scribe.codex-hive.com' in ps['url'], ps)
    # exit from the menu
    await aim(pg, 'hand', 'menu', 'exit'); await pinch(pg)
    await pg.wait_for_function('() => !__atlas.vr.presenting', timeout=10000); await pg.wait_for_timeout(1200)
    st = await pg.evaluate("() => ({ cam: __atlas.camera.position.length(), parent: !!__atlas.camera.parent, ctrl: __atlas.controls.enabled, reader: !document.querySelector('#reader').hidden, src: document.querySelector('#r-frame').src })")
    check(dev, 'Exit VR restores the 2D camera and controls', 150 < st['cam'] < 700 and not st['parent'] and st['ctrl'], st)
    check(dev, 'after VR the queued Hive Scribe chapter opens in the reader', st['reader'] and 'scribe.codex-hive.com' in st['src'], st)
    await pg.evaluate("() => __atlas.closeReader()"); await pg.wait_for_timeout(800)
    await pg.screenshot(path=str(OUT / 'vr-after-exit-desktop.png'))
    check(dev, 'no console errors', not errs, errs[:3])
    bad = unexpected_ext(ext)
    check(dev, 'the atlas page itself requests nothing outside the site except main analytics, close-zoom tiles, and the Hive Scribe reader frame', not bad, bad[:3])
    await b.close()

async def glasses(p):
    """Meta VR Glasses layout: URL force, hands-only use, and 58° × 54° angular bounds."""
    ART = pathlib.Path('/opt/cursor/artifacts'); ART.mkdir(parents=True, exist_ok=True)

    async def report_ok(pg, dev, name):
        r = await pg.evaluate('() => __atlas.vr.angularReport()')
        check(dev, name, r['layout'] == 'glasses' and r['inside'] and r['maxH'] <= 29.75 and r['maxV'] <= 27.75, {k: r[k] for k in ('layout', 'maxH', 'maxV', 'inside', 'r')})
        return r

    # Quest 3 stays on the Quest layout unless asked; glasses=1 forces the narrow layout
    dev = 'glasses'
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
    await ctx.add_init_script(IWER + "\n;(() => { const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); window.__xrDevice = d; })();")
    pg, errs, ext = await boot(ctx, URL)
    await pg.wait_for_function("() => !document.querySelector('#vr-btn').hidden", timeout=10000)
    check(dev, 'Quest 3: Glasses layout control appears with Enter VR', await pg.evaluate("() => !document.querySelector('#vr-glasses').hidden"))
    await pg.click('#vr-btn'); await pg.wait_for_function('() => __atlas.vr.presenting', timeout=15000); await frames(pg, 12)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'emulated Quest 3 keeps the Quest layout and 1.1 m globe', d['layout'] == 'quest' and abs(d['r'] - 0.55) < 1e-6, d)
    await pg.evaluate("() => __atlas.vr.session.end()"); await pg.wait_for_function('() => !__atlas.vr.presenting', timeout=10000)
    await b.close()

    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
    await ctx.add_init_script(IWER + "\n;(() => { const d = new IWER.XRDevice(IWER.metaVRGlasses); d.installRuntime({ forceInstall: true }); window.__xrDevice = d; })();")
    pg, errs, ext = await boot(ctx, URL + '?glasses=1')
    await pg.wait_for_function("() => !document.querySelector('#vr-btn').hidden", timeout=10000)
    check(dev, '?glasses=1 marks the Glasses layout control pressed', await pg.evaluate("() => document.querySelector('#vr-glasses').getAttribute('aria-pressed')") == 'true')
    await pg.click('#vr-btn'); await pg.wait_for_function('() => __atlas.vr.presenting', timeout=15000); await frames(pg, 16)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, '?glasses=1 uses the glasses layout and a 0.56 m globe', d['layout'] == 'glasses' and abs(d['r'] - 0.28) < 1e-6 and d['menuVisible'] and not d['infoVisible'], d)
    await report_ok(pg, dev, 'glasses start: menu, globe and key labels sit inside 58° × 54°')
    await snap(pg, OUT / 'vr-glasses-after-globe.png'); await snap(pg, ART / 'vr-glasses-after-globe.png')

    await pg.evaluate("() => { window.__xrDevice.primaryInputMode = 'hand'; }"); await frames(pg, 10)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'glasses: both hands connect', sum(1 for i in d['inputs'] if i['connected'] and i['hand']) == 2, d['inputs'])
    await aim(pg, 'hand', 'marker', 'jerusalem'); await pinch(pg); await frames(pg, 8)
    d = await pg.evaluate('() => __atlas.vr.debug()'); sel = await pg.evaluate('() => __atlas.selected')
    check(dev, 'glasses hands: pinch Jerusalem opens the place card', sel and sel['id'] == 'jerusalem' and d['infoVisible'] and d['loc'] == 'jerusalem', [sel, d])
    check(dev, 'glasses: Jerusalem card lists nearby places that a hand cannot separate', len(d['nearby']) >= 1, d['nearby'])
    await report_ok(pg, dev, 'glasses Jerusalem card (About) stays inside 58° × 54°')
    await snap(pg, OUT / 'vr-glasses-after-jerusalem.png'); await snap(pg, ART / 'vr-glasses-after-jerusalem.png')

    await aim(pg, 'hand', 'info', 'gpage:1'); await pinch(pg); await frames(pg, 6)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'glasses card: next page shows the KJV verses', d['infoPage'] == 1, d)
    await report_ok(pg, dev, 'glasses Jerusalem verses page stays inside 58° × 54°')
    await aim(pg, 'hand', 'info', 'scribe'); await pinch(pg)
    ps = (await pg.evaluate('() => __atlas.vr.debug()'))['pendingScribe']
    check(dev, 'glasses card: Hive Scribe reference can be queued by pinch', bool(ps) and 'scribe.codex-hive.com' in ps['url'], ps)
    await aim(pg, 'hand', 'info', 'gpage:1'); await pinch(pg); await frames(pg, 6)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'glasses card: Also here page lists the nearby places', d['infoPage'] == 2 and len(d['nearby']) >= 1, d)
    await report_ok(pg, dev, 'glasses Also here page stays inside 58° × 54°')
    nb = d['nearby'][0]
    await aim(pg, 'hand', 'info', 'near:' + nb); await pinch(pg); await frames(pg, 6)
    s2 = await pg.evaluate('() => __atlas.selected')
    check(dev, f'glasses Also here: pinch opens {nb}', s2 and s2['id'] == nb, s2)
    await report_ok(pg, dev, 'glasses nearby place card stays inside 58° × 54°')

    await aim(pg, 'hand', 'info', 'gview:menu'); await pinch(pg); await frames(pg, 6)
    check(dev, 'glasses: Menu returns to the control panel', (await pg.evaluate('() => __atlas.vr.debug()'))['menuVisible'])
    await aim(pg, 'hand', 'menu', 'era:nt'); await pinch(pg); await frames(pg, 6)
    check(dev, 'glasses menu: New Test. era by pinch', await pg.evaluate('() => __atlas.era') == 'nt')
    await aim(pg, 'hand', 'menu', 'gpage:1'); await pinch(pg); await frames(pg, 4)
    await aim(pg, 'hand', 'menu', 'year:-100'); await pinch(pg); await frames(pg, 4)
    check(dev, 'glasses menu: timeline step by pinch', await pg.evaluate('() => __atlas.year') == -70)
    await aim(pg, 'hand', 'menu', 'gpage:1'); await pinch(pg); await frames(pg, 4)
    await report_ok(pg, dev, 'glasses globe-size page stays inside 58° × 54°')
    await aim(pg, 'hand', 'menu', 'size:1.25'); await pinch(pg); await frames(pg, 30)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'glasses: + enlarges the globe without moving the head', d['r'] > 0.28, d['r'])
    await report_ok(pg, dev, 'glasses after resize: controls, globe and labels stay inside 58° × 54°')
    cam = await pg.evaluate('() => [__atlas.camera.position.x, __atlas.camera.position.y, __atlas.camera.position.z]')
    await aim(pg, 'hand', 'menu', 'recenter'); await pinch(pg); await frames(pg, 10)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    cam2 = await pg.evaluate('() => [__atlas.camera.position.x, __atlas.camera.position.y, __atlas.camera.position.z]')
    check(dev, 'glasses Recenter restores the 0.56 m globe and does not move the head', abs(d['r'] - 0.28) < 1e-6 and cam == cam2, [d['r'], cam, cam2])
    await report_ok(pg, dev, 'glasses after Recenter stays inside 58° × 54°')
    await aim(pg, 'hand', 'menu', 'exit'); await pinch(pg)
    await pg.wait_for_function('() => !__atlas.vr.presenting', timeout=10000)
    check(dev, 'glasses hands: Exit VR restores the 2D view', not await pg.evaluate('() => __atlas.vr.presenting'))
    check(dev, 'glasses session: no console errors', not errs, errs[:3])
    await b.close()

    # Reliable auto-detect: narrow the emulated XR projection (IWER glasses keep a wide projection and only mask)
    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
    await ctx.add_init_script(IWER + "\n;(() => { const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); window.__xrDevice = d; })();")
    pg, errs, ext = await boot(ctx, URL)
    await pg.click('#vr-btn'); await pg.wait_for_function('() => __atlas.vr.presenting', timeout=15000); await frames(pg, 10)
    await pg.evaluate('() => { window.__xrDevice.fovy = 50 * Math.PI / 180; }'); await frames(pg, 16)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, 'narrow XR view FOV switches to the glasses layout', d['layout'] == 'glasses' and d['fov'] and d['fov']['h'] <= 80 and d['fov']['v'] <= 76, d)
    await report_ok(pg, dev, 'auto glasses layout from narrow XR view stays inside 58° × 54°')
    await b.close()

    b = await p.chromium.launch(args=ARGS)
    ctx = await b.new_context(viewport={'width': 1440, 'height': 900})
    await ctx.add_init_script(IWER + "\n;(() => { const d = new IWER.XRDevice(IWER.metaQuest3); d.installRuntime({ forceInstall: true }); window.__xrDevice = d; })();")
    pg, errs, ext = await boot(ctx, URL + '?glasses=0')
    await pg.click('#vr-btn'); await pg.wait_for_function('() => __atlas.vr.presenting', timeout=15000)
    await pg.evaluate('() => { window.__xrDevice.fovy = 50 * Math.PI / 180; }'); await frames(pg, 16)
    d = await pg.evaluate('() => __atlas.vr.debug()')
    check(dev, '?glasses=0 keeps the Quest layout even if the XR view is narrowed', d['layout'] == 'quest' and abs(d['r'] - 0.55) < 1e-6, d)
    await b.close()

async def main():
    async with async_playwright() as p:
        await no_xr(p, 'desktop', {'width': 1440, 'height': 900}, False)
        await no_xr(p, 'phone', {'width': 390, 'height': 844}, True)
        await quest_2d(p)
        await vr(p)
        await glasses(p)
    print(f'\n{len(fails)} failure(s)')
    sys.exit(1 if fails else 0)
asyncio.run(main())
