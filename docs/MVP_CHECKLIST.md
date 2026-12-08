# MVP checklist (local build)

✅ done · ◐ partial · ⏸ hook only · ✗ not done

| Round | Item | Status | Evidence |
|---|---|---|---|
| 1 | Audit against the blueprint | ✅ | docs/AUDIT.md |
| 2 | Entity database (place, site, person, period, polity, event, journey) | ✅ | engine.json: 1,389 entities; docs/ENGINE.md |
| 2 | Relationship engine | ✅ | 6,567 relations, 12 predicates; tests/engine.test.mjs |
| 2 | Original languages (Hebrew/Greek, transliteration, Strong's) | ✅ | passage page; key verses only |
| 3 | Universal search (places, people, events, periods, polities, journeys, references, Hebrew/Greek, typos) | ✅ | search box; ~7 ms/query |
| 4 | Timeline as a dimension: dynamic territories by year, names over time, uncertainty per layer | ✅ | 14 layers, `nameAt`, legend “How certain is this map?” |
| 4 | Judges / Hellenistic / Maccabean / Hasmonean coverage | ✅ | new layers and eras |
| 5 | Archaeology tab | ✅ | candidates, Pleiades, Wikidata, links |
| 5 | Geography tab (elevation with source, rivers, distance, rule by period) | ✅ | data/geography.json |
| 6 | Sea / land / uncertain segments; no line between separate trips | ✅ | journey legend |
| 6 | Terrain profiles | ✅ | 137 legs, illustrative |
| 7 | Permanent URLs; place / person / event / period / polity / passage / year pages | ✅ | hash router, docs/HOOKS.md |
| 8 | Reconstructions with verified licenses | ⏸ | docs/RECONSTRUCTIONS.md, `registerReconstruction` |
| 9 | Comparison mode | ⏸ | `__atlasHooks.comparison` |
| 9 | Academy lesson export | ◐ | export works (Markdown/JSON); Academy hand-off is a hook |
| — | Modes: geographic, historical, archaeological, Codex | ✅ | Layers → Map style |
| — | Immersive mode | ⏸ | |
| — | Blueprint palette and fonts | ✅ | css/style.css, vendor/fonts |
| — | Territory fills: organic edges, gradient, feather, dashed uncertain borders | ✅ | preview/territories/before-*/after-* |
| — | Keep branding, places (202), 13 journeys, attribution, Scribe links, standalone | ✅ | |
| — | Cosmo review rounds 1 and 2 + v0.4 re-check | ✅ must/should-fix; ◐ optional; N13/R2-N10 on hold | docs/REVIEW_FIXES.md |
| — | Apostles' journeys emphasized in the NT era (visual) | ✅ | v0.4.1 |
| — | Tests: desktop, tablet 1024 / 768, phone 390; accessibility; performance | ✅ (perf on software GL only) | tools/browser_test_v04.py |
| — | Docs: decisions, provenance, limitations, checklists | ✅ | docs/ |
| — | Offline; Google Analytics (G-DW4D6JPPB4) only, to count visits; no paid dependencies | ✅ | standalone test blocks the network |
| — | v0.4.2 close-up detail: EOX tiles on zoom, OSM/NE 10m Levant, hillshade, pins split/tap/fan-out, phones light | ✅ | tools/zoom_test.py, preview/zoom/ |
| — | v0.4.2 official logo: icons, manifest, social image, header mark, standalone | ✅ | tools/brand_test.py, preview/brand/ |
