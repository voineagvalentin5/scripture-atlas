# Known limitations (v0.4)

- **Chronology is conventional and disputed.** Patriarchal, Exodus and Judges dates follow one reading (labelled with
  its basis); the 13 journeys' dates follow the same reading.
- **Territories are approximate.** Hand-drawn layers (Patriarchs, Exodus, Judges, United/Divided kingdoms where
  marked) are dashed; smoothing adds a small deterministic wobble (≤ ~0.1°) for an organic edge — it is not data.
- **Pre-monarchy borders have no reliable data**; the legend says so (“How certain is this map?”).
- **Elevation is for the pin**, not the whole site, and the DEM grid is ~150 m at zoom 10 (profiles: ~600 m at zoom 8).
  38 places have no tile elevation (regions, seas, rivers): shown as “no single elevation / no reliable data”.
- **Profiles follow straight lines**, not ancient roads; labelled illustrative.
- **People coverage**: 777 TIPNR people who appear in Atlas-relevant verses; not every biblical person. Namesakes are
  separated by TIPNR, but the People tab's “named with” relation means “named in the same verse”, not “was there”.
- **Rulers** come only from explicit “king of X” verses or event co-participants, so some rulers are missing.
- **Hebrew/Greek** is shown for the 1,452 key verses only (not the whole Bible) to keep the build small.
- **Archaeology tab** lists identification proposals (OpenBible) and gazetteer records; it has no excavation
  reports, periods of occupation or bibliography.
- **Reconstructions, comparison mode, immersive mode** are hooks only.
- **Performance** was measured on software WebGL (1–10 fps); real-GPU numbers are still needed.
- **Standalone file** needs a browser with `DecompressionStream` (Chrome/Edge 80+, Firefox 113+, Safari 16.4+).
- **Search** is local and typo-tolerant but not semantic; it doesn't understand questions.
- Round-1/2 review items marked *Deferred* in `REVIEW_FIXES.md`.

## v0.4.2 close-up detail
- **EOX tiles have no SLA**: the free EOxCloudless endpoint is fair-use and may be slow, rate-limited or change. If it fails the app quietly keeps the Blue Marble base (paused 60 s after 4 failures). A public launch with heavy traffic should ask EOX or self-host the 2016 mosaic.
- **The imagery is modern (2016)**: roads, towns and reservoirs of today, not the ancient landscape. The same is true of the OSM coastline and lakes (the Dead Sea has shrunk a lot in the last 60 years; the 2016 imagery and today's OSM outline show the shrunken sea).
- **Tiles are Web Mercator**; near the poles they would be stretched, but the atlas area (20–42 N) is fine. Tiles stop at z12 on phones and z14 on desktop (about 10 m/px at best).
- **Natural Earth 10m** outside the southern Levant is about 1 km precise; OSM inside it is better but simplified (≈30 m tolerance) to stay small. The Hula valley Jordan is the modern canal.
- **Pins** keep their source coordinates; at 13 km altitude the uncertainty of many identifications (often several km) is larger than what you see. Uncertain pins stay dashed.
- **Software-GL testing**: tiles, pins and fan-out were tested in headless Chromium with SwiftShader only; real phones still need a check (frame rate while tiles stream).
- **og:image is a relative URL** (`assets/brand/og-image.png`); when the site is deployed it should be made absolute (some social sites ignore relative URLs). The manifest and og tags are left out of the standalone file.
- **Rebuild ordering noise**: build_engine/build_extras can order a few equal-rank relations and name variants differently between runs (same content); the committed data was kept.
