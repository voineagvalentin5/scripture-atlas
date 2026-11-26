# Decisions log (v0.4)

| # | Decision | Why | Alternatives considered |
|---|---|---|---|
| D1 | Keep the Three.js r170 + static JSON stack; no rebuild | Valentin: the codebase is the foundation. Blueprint 13 allows “start with static JSON/GeoJSON” | CesiumJS/MapLibre, React/TS, PostGIS (blueprint production stack) — kept for the production checklist |
| D2 | Engine is a separate dependency-free module (`js/engine.js`) over one JSON file | reusable by Atlas, Academy export and future Hive apps; testable in Node | SQLite/IndexedDB (overkill offline), graph DB (needs a server) |
| D3 | No LLM, no generated facts | Valentin's constraint. Every curated event/name is verified at build time against KJV/TIPNR | — |
| D4 | Typed stable ids `type:slug`; place slugs unchanged | old links keep working | numeric ids |
| D5 | Rulers only from verses that say “king of X” (strict regex) or co-event participants | avoids invented relationships | NER over descriptions (rejected: unverifiable) |
| D6 | Chronology: conventional dates, each with its basis (e.g. Exodus c. 1446 BC from 1 Kings 6:1, or c. 1260 BC); periods carry a certainty | dates are disputed; the app must say so | single “correct” chronology |
| D7 | Map layer chosen from each layer's `from/to` years instead of a hard-coded table; names in force by year (`nameAt`, e.g. Jebus before David) | time as a dimension (blueprint 06) | — |
| D8 | Territory outlines: densify → small deterministic meander → Chaikin ×2, radial gradient fill, feathered inner edge, outer glow; dashed for hand-drawn (approximate) borders | Valentin t269u: organic, not blocky; faithful shape (meander ≤ ~0.1°, deterministic so it never flickers) | plain Chaikin (turned coarse polygons into “balloons”) |
| D9 | Journey legs: land (solid), sea (long dash, for `via` sea legs), uncertain (dots, stop certainty or illustrative caption), and no line between separate trips (`breakBefore`) | Cosmo R2-S9; blueprint 09 | one style per journey |
| D10 | Terrain sampled **at build time** from AWS Terrain Tiles (zoom 10 places, zoom 8 profiles), tiles cached in `tools/sources/terrain` | offline rule; free, open attribution | runtime DEM (network), Cesium World Terrain (account) |
| D11 | Elevation shown only for points; regions/waters get “no single elevation”; low-confidence places warn that the value is for the pin; Wikidata disagreement > 150 m is shown | “never fabricate elevation” | — |
| D12 | Profiles follow the straight great-circle line between stops and are labelled “illustrative” | the real roads are unknown (blueprint: “illustrative, sampled from DEM”) | routing on modern roads (anachronistic) |
| D13 | Hash router (`#person-daniel`) instead of path routes | static/offline/file:// build; Valentin allowed it | History API (needs server rewrites) |
| D14 | Modes as a shader uniform + body class (geographic, historical, archaeological, Codex); immersive is a hook | one globe, no extra textures | separate scenes |
| D15 | Reconstructions: research and a registration hook only; nothing embedded | license rule; embedding needs a runtime call | bundling CC BY models now (size, and needs review) |
| D16 | Large data in the standalone file is gzip+base64, unpacked with `DecompressionStream` | keeps the file ≈ manageable | plain base64 (2× size) |
| D17 | Palette moved to the blueprint (Antique/Radiant gold, Midnight #080D14), Cinzel / Inter / Crimson Pro, all OFL and vendored | blueprint 04; no font CDN | — |
| D18 | Webster's branding fixes kept (full app names in footer, NASA credit at 390 px, untruncated legend); breadcrumb gold #e0a526 kept as Codex Hive branding | standing instruction | — |
| D19 | **GPL-3.0 map outlines stay for now** (Valentin, 26 Nov 2026). Codex Hive Labs will draw its own outlines later to replace `data/geo.json`'s historical-basemaps shapes; until then the GPL data stays separable (only `data/geo.json` + `tools/build_geo.py`, LICENSE-geo.txt) | licensing decision | replace now (deferred) |
| D20 | **Apostles' journeys emphasized in the New Testament era** (Valentin, v0.4.1). A journey is “apostolic” only when every stop cites Acts (derived at build time; today Paul's three journeys and the voyage to Rome). In the NT era they lead the Journeys menu (gold-framed group) and are traced faintly on the globe. Cosmo's R1-N13 / R2-N10 content was added after Valentin approved it (26 Nov, 3:56 PM): verbatim KJV quotations at Jerusalem, Samaria, Caesarea, Ephesus and two new stops (Philippi Acts 16:15/16:33, Ephesus Acts 19:5/19:6), checked word for word at build time | Valentin's decision; scripture-only wording | new “Peter in Acts 8–11” journey (not added: not requested) |
| D21 | OpenBible's own confidence is kept (`conf.obLevel`) whenever review changed the level; the UI says “Adjusted for this atlas” | never misattribute a source | — |
| D22 | Archaeology candidates: labels cleaned at build time; “shown on the map” only when the candidate is ≤ 2 km from the pin (`onMap`, `pinKm`); otherwise the panel says the pin was placed by hand and how far OpenBible's top candidate is | Cosmo recheck NEW-M1 | — |
| D23 | River distances: the Jordan line is clipped at the Dead Sea's north shore (31.76 N); no Wikidata elevation for rivers and seas (it is a source or one end); regions label it “a single summit or point” | Cosmo recheck NEW-S6/S7 | — |
