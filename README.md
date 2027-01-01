# Scripture Atlas — v0.4

An interactive 3D globe of the places of the Bible, by Codex Hive Labs.
Spin the Earth, tap a glowing marker, and the camera flies there and opens a panel
with the place's name, era, a short description and key verse references.

Everything (Three.js, fonts, Earth imagery, data) is bundled in this folder, so it runs fully offline.

**New in v0.4** (details in `docs/`):
- **Biblical intelligence engine** (`js/engine.js`, `data/engine/`): 1,389 entities (202 places, 284 modern sites,
  777 people, 64 events, 16 periods, 33 polities, 13 journeys) and 6,567 sourced relations. No LLM, no generated facts.
  Schema and API: `docs/ENGINE.md`.
- **Universal search**: places, people, events, periods, kingdoms, journeys, verse references (`Dan 1:1`), KJV spellings,
  former names, Hebrew, Greek, Strong's numbers; typo-tolerant.
- **Pages for people, events, periods, kingdoms, passages and years** with permanent links (`#person-daniel`,
  `#passage-gen.12.1`, `#year--160`). The passage page shows the KJV text, the Hebrew/Greek words with transliteration,
  and the places, people, events and journeys of the verse, and exports a Hive Academy lesson seed (Markdown/JSON).
- **Time as a dimension**: 14 period maps (now with Judges, Alexander, Ptolemaic, Seleucid, Maccabean, Hasmonean),
  chosen by year; place names change with the year (Jebus before David); each map says how certain it is.
- **Archaeology and Geography tabs**: identification candidates, Pleiades and Wikidata records; elevation with its
  source (or “no reliable data”), nearby rivers, distance to Jerusalem, who ruled it in each period.
- **Journeys** show land, sea and uncertain legs differently, no line between separate trips, a certainty badge per
  stop, and an illustrative terrain profile per leg.
- **Map styles**: geographic, historical, archaeological (candidate sites as pins) and Codex.
- **Territories** have organic smoothed edges, a soft gradient fill and a feathered inner edge; hand-drawn borders
  stay dashed.
- Blueprint palette and type (Cinzel, Inter, Crimson Pro; Noto Serif Hebrew/Greek).

**v0.4.1** (Cosmo Bible's re-check, `docs/REVIEW_FIXES.md`): in the New Testament era the apostles' journeys (Paul's three
journeys and the voyage to Rome, whose every stop is in Acts) lead the Journeys menu and are traced faintly on the globe.
The Archaeology tab only says “shown on the map” when the pin really is that candidate. Confidence lines show
OpenBible.info's own level where the atlas adjusted it. River distances stop the Jordan at the Dead Sea. Jerusalem, Samaria, Caesarea and
Ephesus quote Acts on receiving the Holy Ghost and baptism in the name of the Lord Jesus (KJV, verbatim), and Paul's journeys
have matching stops at Philippi (Acts 16:15, 33) and Ephesus (Acts 19:5–6).

## How to open it

**Quickest:** open the single-file build, `../scripture-atlas-standalone/Scripture_Atlas.html`, straight from disk
(double-click it). Everything is inlined, so it works offline from `file://` with no server. It uses the 4K globe
imagery and compressed data to stay about 10 MB; the folder version below picks 8K imagery on capable desktops.

**Folder version:** the app uses JavaScript modules, so browsers won't run `index.html` straight from `file://`.
Serve the folder with any small local web server:

**Mac / Linux**
```sh
./start.sh            # or: python3 -m http.server 8080
```
**Windows**: double-click `start.bat` (uses Python if installed; otherwise Node's `npx serve`).
Or in a terminal inside this folder: `py -m http.server 8080` or `npx serve -l 8080 .`

Then open **http://localhost:8080** in a browser. To try it on a phone or a Quest on the same Wi-Fi,
open `http://<this-computer's-IP>:8080`.

**URLs keep the whole view.** The address bar follows what you see, so copying it (or Back / Forward, or pasting a
link into an open atlas) brings back the same view:

| URL hash | opens |
|---|---|
| `#place-babylon` | Babylon's panel (add `&tab=people`, `&era=prophets` or `&year=-600`) |
| `#journey-paul2&step=3` | Paul's second journey at stop 3 |
| `#era-kingdoms&cam=32.00,35.50,180` | an era (and its map) with the camera at lat, lng, distance |
| `#year=-600&layer=babylonia` | a timeline year, optionally a different map layer |
| `#person-daniel`, `#event-call-of-abram`, `#period-maccabean`, `#polity-kingdom-of-judah` | entity pages |
| `#passage-gen.12.1` | a passage page (Hive Scribe verse ids) |
| `#year--160` | everything the atlas knows about 160 BC |
| `…&mode=historical` | any of the above in a map style (geographic, historical, archaeological, codex) |

All routes are listed in `docs/HOOKS.md`. The atlas uses hash routes so it works from disk; see `docs/DECISIONS.md`.

The older `#jerusalem` form still works. Other apps (e.g. Hive Scribe) can link to `…/#place-<id>`.

## Using it
- **Drag** to rotate, **scroll / pinch** to zoom. The globe auto-rotates when idle (never while a panel is open).
- **Zoom buttons** (left on desktop, lower right on phones, large enough for a thumb): `+`, `−` and **Back to globe**.
- **Globe first.** The atlas opens on the globe. Zoom in on a region and the view eases into a flat regional map, where pins and labels are easier to pick, especially on a phone. Zoom out and the globe returns. The same places, search, region jumps and place panels work in both views. On the flat map the imagery darkens, pins grow a gold fill with a dark rim, and names sit on dark tags. Nearby pins that would overlap are fanned apart, and a pin whose name cannot fit is hidden until you zoom in.
- **Region jumps** under the era chips: Israel & Judea, Galilee, Jerusalem, Egypt & Sinai, Mesopotamia, Asia Minor & Greece, Rome, and World.
- **Places** opens a list of every place, grouped by region, Bible book or journey. Tap a name and the globe flies there.
  The search box still finds places, people, events and verses.
- **Clusters**: when zoomed out, nearby places merge into numbered gold bubbles (labelled with the main place when
  there is room). Tap a bubble to zoom in on that group.
- **202 places**: the original 25 plus 177 from OpenBible.info's Bible Geocoding Data. Main places have gold pins.
  Minor places get smaller pins, which shrink when you zoom out, and their names appear only when you zoom in.
  **Places whose location is uncertain** (OpenBible confidence below 50%) have a pale pin with a dashed ring and an
  italic name with “?”. Their panel says **Location uncertain** and gives the confidence.
- **Click / tap a pin**: the camera flies there and the panel opens (a bottom sheet on phones).
  - **Overview**: eras, a short description, the modern identification, location confidence, the territory it lay in
    at the time, and 2–3 key KJV verses (1 where the place is named only once). Every reference opens in **Hive Scribe**.
  - **History**: how often the place is named in each part of the Bible, its first and last mention, which power
    held it on each period map (approximate) and the journeys that pass through it.
  - **People**: biblical figures named in the same KJV verse as the place, with verse links and “All N →” to see
    them in context. People who share a name (John, Mary, Herod…) are only told apart where noted.
  - **Sources**: OpenBible.info confidence, the modern site and coordinates, and links to the place's OpenBible.info
    page, its first mention in Hive Scribe and OpenStreetMap.
  - **Verses open Hive Scribe inside the Atlas.** Tapping any verse reference (Overview, All mentions, People,
    History, journey steps) or **Read full chapter** slides in a Scribe reader (a full-height sheet on phones) at that
    verse in its chapter. **Back to map** (or Esc) closes it and you are exactly where you were: same place, tab,
    journey step, era, map and camera. **Open in Scribe ↗** opens the same verse in a new tab;
    Ctrl/⌘/Shift-click or middle-click on any verse does too.
  - **Save place** keeps it in this browser (localStorage). The **menu** button (☰) lists saved places, with reset
    view and credits. **Copy place link** copies a `#place-<id>` link.
  - **All mentions (N)**: every KJV verse naming the place, grouped by book, with the name highlighted, a filter box,
    book chips and paging. Other names for the place are listed as separate groups.
- **Timeline** (bottom): drag from c. 2100 BC to AD 100. It filters places by era and switches the territory map
  (Patriarchs → Exodus → Judges → United Kingdom → Israel & Judah → Assyria → Babylon → Persia → Alexander → Ptolemies → Seleucids → Maccabees → Hasmoneans → Rome).
  The era chips and the slider stay in sync, and “All eras” resets it. “Between the Testaments” covers c. 400 BC to
  the birth of Christ. The ⓘ button beside the timeline opens everything known about the chosen year.
- **Journeys** (route button beside search), grouped by Testament, 13 routes:
  Old Testament: Abraham, Jacob, Joseph into Egypt, the Exodus (one traditional reconstruction), Elijah,
  Jonah, the exile to Babylon, the return under Zerubbabel, Ezra and Nehemiah.
  New Testament: Jesus's ministry, Paul's first, second and third journeys, Paul's voyage to Rome.
  The route draws itself on the globe, numbered stops are clickable, and the panel lists every step with its KJV verse
  and a Hive Scribe link. Stops whose location is uncertain or traditional carry an “uncertain” tag. Each journey sets the
  era, timeline and map layer, and its date is labelled as common or traditional dating.
  Use Prev / Next (or ← →) and “Replay route”. “Open <place> →” jumps to that place.
- **Map layers** button: pick any period map, or turn rivers on and off. Boundaries are approximate
  (dashed = hand-drawn estimate).
- **Search** (press `/`): places, people, events, periods, kingdoms, journeys, verse references, Hebrew or Greek.
  Results show their type; Enter opens the first.
- **Archaeology / Geography tabs** in the place panel (see above). **Map style** is in the Layers popover.

## Files
```
index.html               page shell, breadcrumb, timeline, panel, footer
css/style.css            Codex Hive theme (blueprint palette: Midnight #080D14, gold #E8BC65 / #B89146; Cinzel, Inter, Crimson Pro), responsive
js/app.js                globe, markers, overlays, timeline, journeys, panel, mentions, search, entity pages, modes
js/engine.js             the biblical intelligence engine (no dependencies; also runs in Node)
data/engine/             engine.json + KJV text and Hebrew/Greek words by book (built by tools/build_engine.py)
data/geography.json      elevation, rivers, distances, terrain profiles (tools/build_geography.py)
data/archaeology.json    identification candidates, Pleiades and Wikidata records (tools/build_geography.py)
data/detail.json         close-up coast, rivers, lakes: Natural Earth 10m + OSM southern Levant (tools/build_detail.py)
assets/detail/           terrain hillshades (tools/build_detail.py)
assets/brand/            official logo, icons, header marks, social image (tools/build_brand.py)
js/detail.js             on-demand tiles, hillshade and vector detail
docs/                    audit, engine, routes/hooks, decisions, provenance, limitations, checklists, review fixes, reconstructions
data/locations.json      202 places + 13 journeys (built by the tools below)
data/mentions/<id>.json  per place: full KJV mention list + History / People / Sources data, loaded when needed
data/geo.json            territory layers + rivers (modified from historical-basemaps; GPL-3.0, see LICENSE-geo.txt)
assets/, vendor/         NASA imagery, brand marks, Three.js, fonts (all local; no network calls at runtime)
tools/build_data.py      the original 25 places: key verses + concordance, checked against the KJV
tools/places_v3.py       the 149 OpenBible places: our descriptions and key verse references
tools/build_v3.py        merges OpenBible data (coordinates, confidence, disambiguated verses) + journeys; verifies every ref
tools/check_data.py      checks every place is populated (description, eras, verses, mentions)
tools/build_extras.py    History / People / Sources data, derived from the concordance + OpenBible ids
tools/build_standalone.py  the single-file build (needs Node + esbuild: npm i esbuild, pass its node_modules dir)
tools/standalone_test.py   opens the single file from file:// (offline) on desktop and phone
tools/build_geo.py       builds geo.json (downloads sources into tools/sources/)
tools/browser_test.py    Playwright test + screenshots: python3 tools/browser_test.py http://localhost:8080/
tools/browser_test_v04.py  v0.4 assertions at 1440 / 1024 / 768 / 390 px (engine, search, pages, tabs, modes, a11y, perf)
tools/build_engine.py    builds data/engine/ (needs tools/sources/stepbible); fails on any unverified item
tools/build_geography.py builds geography/archaeology data (terrain tiles, Pleiades, Wikidata; cached in tools/sources/)
tools/build_detail.py    builds data/detail.json and the hillshades (NE 10m, OSM Overpass, terrain tiles; cached)
tools/build_brand.py     builds icons, header marks, og image and manifest from the official logo
tools/shot_territories.py  territory before/after screenshots
tests/                   node --test tests/engine.test.mjs tests/data.test.mjs; python3 tests/check_data_mutation.py
NOTICE.txt, LICENSE-geo.txt   credits & licenses
```

## Rebuilding data
```sh
git clone --depth 1 https://github.com/openbibleinfo/Bible-Geocoding-Data tools/sources/obgeo   # CC BY 4.0, build-time only
python3 tools/build_data.py [path/to/eng-kjv_vpl.txt]
python3 tools/build_v3.py   [path/to/eng-kjv_vpl.txt]
python3 tools/check_data.py
python3 tools/build_extras.py
python3 tools/build_geo.py
python3 tools/build_engine.py
python3 tools/build_geography.py
python3 tools/build_standalone.py [path/to/node_modules]   # optional: refresh Scripture_Atlas.html
```
For the new places, “All mentions” uses OpenBible’s disambiguated verse list, so Bethel 1 is kept apart from Bethel 2,
and the place Dan from the tribe. It is limited to verses where the KJV text actually names the place.
Key verses must be in that list, or the build fails. Every journey step’s verse is checked for its keyword.

## Zooming in (v0.4.2)
- Scroll, pinch or use + / − down to about 13 km (19 km on phones). Below about 1,650 km sharper EOxCloudless 2016
  imagery streams in for the visible area; below about 1,900 km a sharper coastline, the Jordan, the Sea of Galilee,
  the Dead Sea and terrain shading appear (OSM, Natural Earth 10m, Terrain Tiles; these also work offline).
- Pins sink to the ground, clusters split apart, and labels that would overlap give way to the more important place.
  Jerusalem, Bethlehem, Bethany, the Mount of Olives and Emmaus are separate targets; a tap between pins that are too
  close fans them out into large labelled buttons.
- Phones load fewer, coarser tiles (max z12, 3 at a time). Tests: `python3 tools/zoom_test.py` (screenshots in
  `preview/zoom/`), `python3 tools/brand_test.py` (`preview/brand/`), `python3 tests/kjv_verbatim.py`,
  `python3 tools/nav_test.py`.

## VR mode (v0.4.3 preview, Quest browser)
- On a headset browser that supports WebXR (Meta Quest 3 / 3S first), an **Enter VR** button appears under the zoom
  buttons. Elsewhere it stays hidden. Details and what to try: `docs/VR.md`.
- In VR the globe starts as a 1.1 m tabletop globe in front of you at chest height, against the starfield. Point and pinch
  (hands) or pull the trigger (controllers) on a light to open its card: name, eras, description and KJV references.
  Pinch-drag or grip-drag spins the globe; two hands pulling apart or together resize it from 0.3 m up to room size
  (3 m), as do − / + / Reset in the menu; the thumbstick spins and resizes too. A floating menu has the eras, a timeline (100-year steps), kingdom and empire maps, globe size, Recenter
  and Exit VR. A Hive Scribe reference picked in VR opens in the reader when you leave VR.
- Comfort: the app never moves your head (no flights in VR), stars stay still while the globe turns, 72 Hz target.
  Headsets get the 4K imagery, 42 main places (minor ones once an era is chosen) and no close-zoom tiles in VR.
- On a headset the 2D page has 44 px or larger targets and larger text (also with `?quest=1` on any browser).
- Test: `python3 tools/vr_test.py [url]` (emulates a Quest 3 with Meta's IWER, vendored test-only in `tools/vendor/`;
  screenshots in `preview/vr/`).
- **Integration preview (31 Dec 2026):** this unpublished branch brings the VR mode from draft PR #1 up to date with
  current main (journeys, field expeditions, study return, Hive Scribe links, easier globe navigation and the flat
  regional map). Entering VR from the flat map shows the tabletop globe; leaving VR restores the 2D view, including
  the flat map. Preview only: do not merge or deploy without Valentin's approval.
- **Glasses layout preview (1 Jan 2027):** unpublished. `?glasses=1` or **Glasses layout** keeps the VR globe, menu,
  place card and key labels inside Meta VR Glasses’ 58° × 54° design area. Quest stays the default. Preview only.

## Notes & limitations
Full list: `docs/LIMITATIONS.md`.
- Coordinates and confidence come from OpenBible.info’s top identification. Many sites are debated, and the pin
  shows one proposal. 25 places are marked uncertain (26 more are “probable”). Site lines follow the confidence:
  “Identified with” only for high confidence, “Often identified with” for medium, “One proposed identification”
  or “Traditional identification” for low.
- Descriptions are short and drawn from the KJV text, plus the modern location.
- Territory outlines are approximate; some are hand-drawn estimates (dashed).
- Journeys connect the named stops with simple arcs. They are not real roads or sea lanes, and the Exodus route is one
  traditional reconstruction.
- Regions (Egypt, Moab, Asia…) are shown as a single pin at a representative point.
- People come from STEPBible TIPNR, which tells namesakes apart. The People tab shows who is *named with* a place in
  the same verse, not proof they were there.
- Elevation is for the pin position (DEM grid ~150 m); regions and seas show no single elevation. Terrain profiles
  follow straight lines between stops and are illustrative.
- The single-file build needs a browser with DecompressionStream (Chrome/Edge 80+, Firefox 113+, Safari 16.4+).
- Saved places live in this browser only (localStorage), not in an account; clearing site data removes them.
- Clusters are recomputed as the globe turns, so a bubble's count can change while rotating.
- The Atlas uses Google Analytics (G-DW4D6JPPB4, the same as codex-hive.com) to count visits. Apart from that
  analytics tag, it makes no network requests on the whole-globe view. Whenever the camera
  is below about 1,650 km (including the view after you pick a place) it loads EOxCloudless 2016 satellite tiles (CC BY 4.0) from tiles.maps.eox.at, with no key, cookie or referrer, and the
  footer credits them; offline (and in the standalone file) it keeps the Blue Marble base. The Scribe reader loads
  scribe.codex-hive.com only when you open a verse (offline, it says so and offers a new tab). Not deployed anywhere.
- Hive Scribe also loads Google Analytics, so opening the reader brings Scribe's analytics into that frame, in
  addition to the Atlas page's own Google Analytics tag.
- Scribe is a cross-origin frame, so the browser stops it from navigating the Atlas away without a click. Scribe can send
  the Atlas to a place with `postMessage({type: 'hive-atlas:open', place: 'babylon'}, '*')` (or `journey: 'exodus'`);
  the Atlas accepts it only from https://scribe.codex-hive.com. Scribe reads its `#book.chapter.verse` route only on
  page load, so each verse reloads the frame.
