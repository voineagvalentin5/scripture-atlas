"""Builds the single-file, offline Scripture Atlas: ../scripture-atlas-standalone/Scripture_Atlas.html

Everything is inlined (code, fonts, images, data, credits + GPL text), so the file opens straight
from file:// with no server and no network. Needs Node + esbuild (pass the node_modules dir that
contains esbuild as the first argument; default /workspace/sa-node/node_modules).
"""
import base64, gzip, json, re, subprocess, sys, tempfile, html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / 'scripture-atlas-standalone' / 'Scripture_Atlas.html'
NM = Path(sys.argv[1] if len(sys.argv) > 1 else '/workspace/sa-node/node_modules')
MIME = {'.png': 'image/png', '.webp': 'image/webp', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.ico': 'image/x-icon'}
uri = lambda p: f'data:{MIME[p.suffix]};base64,' + base64.b64encode(p.read_bytes()).decode()

with tempfile.TemporaryDirectory() as td:
    js_out = Path(td) / 'app.js'
    subprocess.run(['node', str(ROOT / 'tools/standalone/bundle.mjs'), str(NM), str(js_out)], check=True)
    js = js_out.read_text()

css = (ROOT / 'css/style.css').read_text()
css = re.sub(r'url\(\.\./(vendor/fonts/[^)]+\.woff2)\)', lambda m: f'url({uri(ROOT / m[1])})', css)

# data: every JSON file the app fetches
data = {'data/locations.json': json.loads((ROOT / 'data/locations.json').read_text()),
        'data/geo.json': json.loads((ROOT / 'data/geo.json').read_text())}
for f in sorted((ROOT / 'data/mentions').glob('*.json')): data[f'data/mentions/{f.name}'] = json.loads(f.read_text())
# v0.4 engine, KJV/original-language verse files, geography and archaeology: large, so stored gzip+base64 and
# unpacked on first use with the browser's DecompressionStream (no extra library)
big = {'data/geography.json': json.loads((ROOT / 'data/geography.json').read_text()), 'data/archaeology.json': json.loads((ROOT / 'data/archaeology.json').read_text())}
big['data/detail.json'] = json.loads((ROOT / 'data/detail.json').read_text())   # v0.4.2 close-zoom coast, rivers, lakes
for f in sorted((ROOT / 'data/engine').rglob('*.json')): big[str(f.relative_to(ROOT))] = json.loads(f.read_text())
packed = base64.b64encode(gzip.compress(json.dumps(big, ensure_ascii=False, separators=(',', ':')).encode(), 9)).decode()
# images: 4K globe textures only (keeps the file to a few MB); 8K keys fall back to 4K
assets = {k: uri(ROOT / k) for k in ('assets/earth-4k.jpg', 'assets/relief-4k.jpg', 'assets/clouds-2k.jpg')}
assets['assets/earth-8k.jpg'] = assets['assets/earth-4k.jpg']; assets['assets/relief-8k.jpg'] = assets['assets/relief-4k.jpg']
# v0.4.2 terrain shading for close zoom works offline too (the online-only Sentinel-2 tiles are never inlined)
for k in ('assets/detail/hillshade-region.jpg', 'assets/detail/hillshade-core.jpg'): assets[k] = uri(ROOT / k)

h = (ROOT / 'index.html').read_text()
h = re.sub(r'<script type="importmap">.*?</script>\n', '', h, flags=re.S)
h = re.sub(r'<link rel="preload"[^>]*>\n', '', h)
h = h.replace('<link rel="stylesheet" href="css/style.css">', '<style>\n' + css + '\n</style>')
# v0.4.2 brand: the single file carries its own icons (favicon ico/32/16, apple-touch 180, header marks) as data: URLs;
# no separate manifest file can travel with one file, and link-preview crawlers never read a local file, so the manifest link and
# the og/twitter image tags (a 445 KB picture) are left out here; titles and descriptions stay
h = re.sub(r'<link rel="manifest"[^>]*>\n', '', h)
h = re.sub(r'<meta (?:property|name)="(?:og|twitter):image[^"]*"[^>]*>\n', '', h)
h = re.sub(r'assets/brand/[\w.-]+\.(?:png|webp|ico)', lambda m: uri(ROOT / m[0]), h)
h = h.replace('<a href="./" aria-current="page">', '<a href="#" aria-current="page">')
bar = '\n\n' + '=' * 72 + '\n'
notice = (ROOT / 'NOTICE.txt').read_text()
for title, f in (('LICENSE-geo.txt (GNU GPL-3.0, applies to the historical-boundary data in this file)', 'LICENSE-geo.txt'),
                 ('three.js (MIT License)', 'vendor/three/LICENSE'), ('Inter (SIL Open Font License 1.1)', 'vendor/fonts/Inter-OFL-LICENSE.txt'),
                 ('Cormorant Garamond (SIL Open Font License 1.1)', 'vendor/fonts/CormorantGaramond-OFL-LICENSE.txt'),
                 ('Cinzel (SIL Open Font License 1.1)', 'vendor/fonts/Cinzel-OFL-LICENSE.txt'), ('Crimson Pro (SIL Open Font License 1.1)', 'vendor/fonts/CrimsonPro-OFL-LICENSE.txt'),
                 ('Noto Serif (SIL Open Font License 1.1)', 'vendor/fonts/NotoSerif-OFL-LICENSE.txt'), ('Noto Serif Hebrew (SIL Open Font License 1.1)', 'vendor/fonts/NotoSerifHebrew-OFL-LICENSE.txt')):
    notice += bar + title + bar.rstrip('\n').lstrip('\n') + '\n\n' + (ROOT / f).read_text()
safe = lambda s: s.replace('</', '<\\/')
boot = f'''<dialog id="sa-notice" class="sa-notice"><form method="dialog"><button aria-label="Close">✕</button></form><pre>{html.escape(notice)}</pre></dialog>
<style>.sa-notice{{width:min(860px,94vw);height:min(80vh,900px);padding:0;border:1px solid var(--line);border-radius:16px;background:#0a0e18;color:var(--parch)}}
.sa-notice::backdrop{{background:rgba(0,0,0,.6)}}.sa-notice pre{{margin:0;padding:22px;height:100%;box-sizing:border-box;overflow:auto;white-space:pre-wrap;font:12px/1.5 ui-monospace,Menlo,monospace}}
.sa-notice form{{position:sticky;top:0;float:right;margin:10px}}.sa-notice form button{{width:32px;height:32px;border-radius:50%;border:1px solid var(--line);background:#0a0e18;color:var(--honey);cursor:pointer}}</style>
<script type="application/json" id="sa-data">{safe(json.dumps(data, ensure_ascii=False, separators=(',', ':')))}</script>
<script type="text/plain" id="sa-big">{packed}</script>
<script>
// single-file build: data and images are inlined; fetch() of data/* is answered from the page itself
window.__SA_INLINE = true;
window.__SA_ASSETS = {safe(json.dumps(assets))};
(function () {{
  var D = null, B = null, real = window.fetch ? window.fetch.bind(window) : null;
  function big() {{
    if (!B) B = (typeof DecompressionStream === 'undefined') ? Promise.resolve({{}}) : (function () {{
      var s = atob(document.getElementById('sa-big').textContent.trim()), u8 = new Uint8Array(s.length);
      for (var i = 0; i < s.length; i++) u8[i] = s.charCodeAt(i);
      return new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('gzip'))).text().then(JSON.parse);
    }})();
    return B;
  }}
  var ok = function (v) {{ return new Response(JSON.stringify(v), {{ status: 200, headers: {{ 'Content-Type': 'application/json' }} }}); }};
  window.fetch = function (u, o) {{
    var k = String(u).replace(/^\\.\\//, '');
    if (/^data\\//.test(k)) {{
      if (!D) D = JSON.parse(document.getElementById('sa-data').textContent);
      if (D[k]) return Promise.resolve(ok(D[k]));
      return big().then(function (b) {{ return b[k] ? ok(b[k]) : new Response('not found', {{ status: 404 }}); }});
    }}
    return real ? real(u, o) : Promise.reject(new Error('offline'));
  }};
  document.addEventListener('click', function (e) {{
    var a = e.target.closest && e.target.closest('a[href="NOTICE.txt"]');
    if (a) {{ e.preventDefault(); document.getElementById('sa-notice').showModal(); }}
  }});
}})();
</script>
<script>
{safe(js)}
</script>'''
h = h.replace('<script type="module" src="js/app.js"></script>', boot)
for bad in ('src="js/', 'href="css/', '"assets/brand/', ' assets/brand/'):
    i = h.split('<dialog id="sa-notice"')[0].find(bad); assert i < 0, (bad, h[max(0, i - 120):i + 80])
h = h.replace('<title>Scripture Atlas · Codex Hive Labs</title>', '<title>Scripture Atlas · Codex Hive Labs</title>\n<!-- Single-file offline build of Scripture Atlas. Credits and licenses: open "Credits & licenses" in the footer. -->')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(h)
print(f'{OUT}  {OUT.stat().st_size / 1e6:.1f} MB')
