# Data provenance

Every data item names its source. Nothing is generated. All sources are free. At runtime the app fetches only
the Hive Scribe reader (on click) and, since v0.4.2, close-up satellite tiles from EOX when you zoom in while
online (no key, no cookies, no referrer; the standalone file never needs them).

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
| Close-up imagery (v0.4.2) | EOxCloudless 2016 (`s2cloudless_3857`, EOX IT Services GmbH; contains modified Copernicus Sentinel data 2016) | CC BY 4.0 (the 2016 layer only; 2018+ layers are CC BY-NC-SA and are not used) | not stored; 256 px tiles from `tiles.maps.eox.at` | runtime, on zoom, online only |
| Close-up coastline, rivers, lakes (outside the southern Levant) | Natural Earth 1:10m | Public domain | `data/detail.json` | build time |
| Southern Levant coastline, Sea of Galilee (rel. 8630890), Dead Sea (rel. 9351124), Jordan (rel. 2246907) | OpenStreetMap via Overpass (queries in `tools/sources/osm/q_*.txt`) | ODbL 1.0, © OpenStreetMap contributors | `data/detail.json` (`src: osm`) | build time |
| Terrain shading (z7 region, z10 Judea–Galilee core) | AWS Terrain Tiles / terrarium (ETOPO1, SRTM, GMTED2010, EU-DEM) | open, attribution required | `assets/detail/hillshade-*.jpg` | build time |
| App logo, icons, social image | Valentin's Scripture Atlas logo; derivatives made by `tools/build_brand.py` | Codex Hive Labs brand asset (not open-licensed) | `assets/brand/` | vendored |
| Globe imagery | NASA Blue Marble NG (imagery + GEBCO_08-based relief image), clouds | Public domain (NASA) | `assets/` | vendored |
| Fonts | Inter, Cinzel, Cormorant Garamond, Crimson Pro, Noto Serif (+ Hebrew, Greek) | SIL OFL 1.1 | `vendor/fonts/` | vendored |
| Code libraries | Three.js r170 | MIT | `vendor/` | vendored |

Full attribution text: `NOTICE.txt` (also inlined in the standalone file). Source caches: `tools/sources/`.
