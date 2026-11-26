"""Builds the Scripture Atlas app icons and social preview from Valentin's official logo
(assets/brand/scripture-atlas-logo.png, 1254x1254 RGBA). Run: python3 tools/build_brand.py
Outputs to assets/brand/: favicon-16/32.png, favicon.ico (16/32/48), apple-touch-icon-180.png (on navy, Apple fills transparency
with black), icon-192/512.png (web manifest), sa-mark-48/96/144.png and .webp (header marks), og-image.png (1200x630, logo on navy)."""
import json, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = pathlib.Path(__file__).resolve().parent.parent
B = ROOT / 'assets/brand'
NAVY, NAVY2, GOLD, CREAM = (8, 13, 20), (17, 29, 46), (232, 188, 101), (245, 227, 183)
src = Image.open(B / 'scripture-atlas-logo.png').convert('RGBA')
src = src.crop(src.getbbox())                      # trim the transparent margin
side = max(src.size); sq = Image.new('RGBA', (side, side)); sq.paste(src, ((side - src.width) // 2, (side - src.height) // 2)); src = sq
def fit(n): return src.resize((n, n), Image.LANCZOS)
def on_navy(n, pad):
    bg = Image.new('RGBA', (n, n), NAVY + (255,)); m = fit(n - 2 * pad); bg.alpha_composite(m, (pad, pad)); return bg
fit(16).save(B / 'favicon-16.png', optimize=True); fit(32).save(B / 'favicon-32.png', optimize=True)
fit(48).save(B / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
on_navy(180, 12).convert('RGB').save(B / 'apple-touch-icon-180.png', optimize=True)
fit(192).save(B / 'icon-192.png', optimize=True); fit(512).save(B / 'icon-512.png', optimize=True)
for n in (48, 96, 144):
    m = fit(n); m.save(B / f'sa-mark-{n}.png', optimize=True); m.save(B / f'sa-mark-{n}.webp', quality=90, method=6)
# social preview: logo on the navy theme with a soft gold glow, tagline in Cormorant Garamond (OFL)
W, H = 1200, 630
og = Image.new('RGBA', (W, H), NAVY + (255,))
g = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(g)
for i in range(60):                                   # vertical navy gradient
    d.rectangle([0, int(H * i / 60), W, int(H * (i + 1) / 60)], fill=tuple(int(a + (b - a) * i / 59) for a, b in zip(NAVY, NAVY2)) + (255,))
og.alpha_composite(g)
glow = Image.new('RGBA', (W, H)); ImageDraw.Draw(glow).ellipse([70, 45, 610, 585], fill=GOLD + (70,)); og.alpha_composite(glow.filter(ImageFilter.GaussianBlur(70)))
L = 540; og.alpha_composite(fit(L), (70, (H - L) // 2))
def font(sz):
    for p in ('/usr/share/fonts/truetype/sand-box/google/Cormorant Garamond/CormorantGaramond-VariableFont_wght.ttf',):
        try:
            f = ImageFont.truetype(p, sz)
            try: f.set_variation_by_name('SemiBold')
            except Exception: pass
            return f
        except OSError: pass
    return ImageFont.load_default()
d = ImageDraw.Draw(og)
d.text((680, 230), 'Map the story', font=font(58), fill=CREAM + (255,))
d.text((680, 300), 'Discover the land', font=font(58), fill=GOLD + (255,))
d.line([(682, 392), (1110, 392)], fill=GOLD + (150,), width=2)
f30, lines, cur = font(30), [], ''
for w in 'An interactive 3D globe of the places of the Bible, with every verse that names them'.split():   # wrap to 460 px
    t = (cur + ' ' + w).strip()
    if d.textlength(t, font=f30) > 460 and cur: lines.append(cur); cur = w
    else: cur = t
lines.append(cur)
for i, t in enumerate(lines): d.text((680, 410 + 38 * i), t, font=f30, fill=(214, 206, 188, 255))
og.convert('RGB').save(B / 'og-image.png', optimize=True)
man = {'name': 'Scripture Atlas', 'short_name': 'Scripture Atlas', 'description': 'An interactive 3D globe of the places of the Bible.',
       'start_url': './', 'scope': './', 'display': 'standalone', 'background_color': '#080D14', 'theme_color': '#080D14',
       'icons': [{'src': 'assets/brand/icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                 {'src': 'assets/brand/icon-512.png', 'sizes': '512x512', 'type': 'image/png'}]}
(ROOT / 'manifest.webmanifest').write_text(json.dumps(man, indent=1) + '\n')
for p in sorted(B.glob('*')): print(f'{p.name:32} {p.stat().st_size:>9}')
