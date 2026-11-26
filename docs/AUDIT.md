# Scripture Atlas — v0.4 round 1 audit

Audit of the codebase as found at the start of v0.4 (v0.3.1 + the in-Atlas Hive Scribe reader), against
`/workspace/scripture-atlas-refs/codex-blueprint.pdf` (“Product design & engineering blueprint”, v1.0, Nov 2026)
and Valentin's v0.4 brief. Decision: **keep the codebase and extend it; no rebuild** (as instructed).

## What existed (v0.3.1)

| Area | State found | Blueprint section |
|---|---|---|
| Globe | Three.js r170 (vendored), custom shader on NASA Blue Marble 8K/4K + GEBCO relief, atmosphere, clouds, stars, fly-to, reset, zoom buttons, clustering, label collision | 03, 05 |
| Places | 200 places (25 hand-placed + 175 from OpenBible.info, CC BY 4.0), confidence badges, uncertain markers | 05, 12 |
| Panel | Overview / History / People / Sources / All mentions (KJV concordance per place), bottom sheet on phones | 07, 17 |
| Journeys | 13 journeys, animated route, step list, one colour; Exodus dashed as a whole | 09 |
| Time | Era chips (5 + All), timeline slider 2100 BC – AD 100, 8 period maps (historical-basemaps GPL-3.0 + hand-drawn) chosen by a hard-coded year table | 06 |
| Search | Places only (name, site, description, verse text substring) | 10 |
| URLs | `#place-…`, `#journey-…`, `#era-…&year=&layer=&cam=` hash routes | 08, 16 |
| Scribe | verse links + in-Atlas reader (iframe, loaded only on click) | 16 |
| Build | Python pipeline (`build_data → build_v3 → check_data → build_extras → build_geo → build_standalone`), single-file offline build via esbuild | 13, 15 |
| Tests | Playwright report script (`browser_test.py`), reader checks, standalone test, data check | 20 |

## Gaps against the blueprint and the v0.4 brief

1. **No entity model beyond places.** People, events, periods and polities existed only as text; “People” were matched
   by a hand list of names, so namesakes were conflated (blueprint 11, 13; brief round 2).
2. **Search covered places only**; no references (`Daniel 1:1`), people, events, aliases, Hebrew/Greek (blueprint 10).
3. **Time was a filter, not a dimension**: period maps chosen by a hard-coded table, no names over time, no
   Judges / Hellenistic / Maccabean / Hasmonean coverage, uncertainty not stated per layer (blueprint 06).
4. **No Archaeology or Geography tab**; no elevation data (blueprint 07, 18 “distance/elevation tools”).
5. **Journey legs not distinguished** (sea / land / inferred), trips that were never one journey drawn as lines (blueprint 09; Cosmo review round 2).
6. **Palette and type** differed from the blueprint (honey #F2A900 vs the Antique/Radiant Gold set; no Cinzel / Crimson Pro).
7. **Docs**: no schema/API docs, no decisions log, no MVP or production checklists.
8. **Scripture review**: 26 round-1 items (Cosmo, `findings.md`) and 28 round-2 items (`findings-journeys-r2.md`) open.

## Risks noted

- GPL-3.0 territory data must stay separable (only `data/geo.json` and `tools/build_geo.py`; documented in NOTICE).
- Offline rule: every new source must be sampled **at build time**; the app may not call any service at runtime
  (Scribe reader excepted, on click only).
- Software WebGL (CI/box) runs at 1–10 fps; real GPUs are needed for performance numbers (see PRODUCTION_READINESS.md).
- Blueprint suggests CesiumJS/React/PostGIS for production; for this local MVP the existing Three.js + static JSON
  stack is kept (blueprint 13: “Start with static JSON/GeoJSON”). See DECISIONS.md.

## Plan executed in v0.4 (rounds 2–9)

Rounds 2–4 fully (engine, search, time); 5–7 as far as solid data allowed (Archaeology/Geography tabs, terrain
profiles from a DEM, segment styles, hash-routed entity pages); 8–9 as documented hooks only. See the README and
`docs/MVP_CHECKLIST.md` for status.
