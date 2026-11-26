# Data provenance

Every data item names its source. Nothing is generated. All sources are free; nothing is fetched at runtime
(except the Hive Scribe reader, on click).

| Data | Source | License | Where | Fetched |
|---|---|---|---|---|
| Bible text | King James Version 1769 (eBible.org) | Public domain | `data/engine/kjv/`, mentions, quotes | build time |
| Place identifications, modern sites, coordinates (177 places) | OpenBible.info Bible Geocoding Data | CC BY 4.0 | `data/locations.json`, `data/archaeology.json`, engine `site:` | build time |
| 25 original places | Hand-placed, Codex Hive Labs; checked against OpenBible | own work | `data/locations.json` | — |
| People, family, original-language names | STEPBible TIPNR, Tyndale House Cambridge | CC BY 4.0 | engine `person:` | build time |
| Hebrew / Greek words of key verses | STEPBible TAHOT / TAGNT | CC BY 4.0 | `data/engine/original/` | build time |
| Events (64), periods (16), names over time | Curated list, each verified against KJV/TIPNR at build time; 6 events cross-checked with Wikidata | own work / CC0 | `tools/engine/`, engine | build time |
| Territories, 14 period maps | historical-basemaps (A. Ourednik) + hand-drawn approximations | GPL-3.0 (separable: `data/geo.json` only) | `data/geo.json` | build time |
| Elevation (164 places), terrain profiles (137 legs) | AWS Terrain Tiles / Mapzen terrarium (SRTM, ETOPO1, GMTED, others — tilezen/joerd attribution) | open, attribution required | `data/geography.json` | build time (180 tiles cached) |
| Second elevation opinion (58 places) | Wikidata P2044 | CC0 | `data/geography.json` | build time |
| Gazetteer records (57 places) | Pleiades | CC BY 3.0 | `data/archaeology.json` | build time |
| Site classes, heritage designations | Wikidata P31 / P1435 | CC0 | `data/archaeology.json` | build time |
| Rivers | Natural Earth | Public domain | `data/geography.json` (distances) | build time |
| Globe imagery | NASA Blue Marble NG (imagery + GEBCO_08-based relief image), clouds | Public domain (NASA) | `assets/` | vendored |
| Fonts | Inter, Cinzel, Cormorant Garamond, Crimson Pro, Noto Serif (+ Hebrew, Greek) | SIL OFL 1.1 | `vendor/fonts/` | vendored |
| Code libraries | Three.js r170 | MIT | `vendor/` | vendored |

Full attribution text: `NOTICE.txt` (also inlined in the standalone file). Source caches: `tools/sources/`.
