# Biblical intelligence engine — schema and API (v1.0)

One deterministic knowledge base shared by the Atlas UI, the lesson export and any future Codex Hive app.
**No LLM and no generated facts**: every entity and relation comes from a named source or from a curated list that
the build verifies against the KJV and STEPBible TIPNR (a curated item without verses that name it fails the build).

* Data: `data/engine/engine.json` (schema `scripture-atlas-engine`, version `1.0.0`), plus lazily loaded
  `data/engine/kjv/<book>.json` (KJV text by chapter/verse) and `data/engine/original/<book>.json`
  (Hebrew/Greek words of the Atlas's 1,452 key verses: `[word, transliteration, gloss, Strong's]`).
* Code: `js/engine.js` (ES module, no dependencies, works in browsers and Node 18+).
* Build: `python3 tools/build_engine.py` (after `build_geo.py`); exits non-zero on any verification problem.

## IDs

Canonical, stable ids are `<type>:<slug>`: `place:babylon`, `person:daniel`, `event:call-of-abram`,
`period:maccabean`, `polity:kingdom-of-judah`, `journey:paul1`, `site:m297af3` (OpenBible modern-site id).
Place slugs are the Atlas's existing place ids, so old links keep working. Person slugs come from TIPNR's
unique names (`daniel`, `daniel-2` …). Verses use Hive Scribe ids: `gen.12.1`.

## Entity types (counts in this build)

| type | n | main fields | source |
|---|---:|---|---|
| place | 202 | name, kind, lat/lng, confidence, site, description, eras, layer, kjvTerms, aliases, names (time-dependent, on places that had another name: `{name, before, ref, note}`), orig (Hebrew/Greek forms), refs, keyRefs, candidates, links | OpenBible, KJV, TIPNR, curated (names) |
| site | 284 | name, siteType, class, lat/lng, precision, coordSource | OpenBible modern.jsonl |
| person | 777 | name, tipnr, gender, description (TIPNR category), periods, orig, kjvNames, refs | TIPNR |
| period | 16 | name, start, end, certainty, era, layer, note, books | curated (conventional chronology) |
| polity | 33 | name, labels, snapshots `{layer, from, to, source, sub}`, links | data/geo.json |
| event | 64 | name, refs, refLabels, start/end, dateLabel, certainty, period, places `{id, named}`, people, src | curated + KJV/TIPNR verification; 6 from Wikidata |
| journey | 13 | slug, name, date, year, note, period, people, layer, stops | data/locations.json |

## Relations (`[subject, predicate, object, {…}]`)

| predicate | n | meaning / evidence |
|---|---:|---|
| identified_with | 299 | place → site, with OpenBible score and level |
| in_period | 1354 | entity → period |
| parent_of / spouse_of | 395 / 58 | TIPNR family links |
| named_with | 1992 | person ↔ place named in the same verse (`n`, `refs`) |
| ruled | 72 | person called “king of X” in a verse (`refs`), strict regex, no “son of” |
| within | 1865 | place inside a polity on a period map (`layer`, `from`, `to`), point-in-polygon |
| active_in | 85 | person → period |
| at / participant_in | 150 / 118 | event → place / person → event, each with the verses that name them |
| visits / travelled | 153 / 26 | journey → place / person → journey |

## API (`createEngine(data, {load, layers})`)

`load(path)` must return a Promise of the parsed JSON for `kjv/<book>.json` / `original/<book>.json`.
Every entity carries `src` (source keys resolved in `engine.json → sources`, with license).
Local search over all 1,389 entities takes ≈7 ms per query in Node (blueprint target: < 150 ms).

| call | returns |
|---|---|
| `get(id)` | entity by full id or slug |
| `list(type)`, `relations(id, {predicate, dir})` | raw access |
| `parseRef('Dan 1:1')` | `{book, chapter, verse, id:'dan.1.1', label}` or `null` |
| `search(q, {limit, types})` | ranked results across all types: names, aliases, KJV spellings, former names, Hebrew, Greek, transliteration, Strong's, books, references; typo-tolerant (Damerau ≤1–2) |
| `atYear(y)` | periods, map layer, events (±40 y), journeys, people of the period, names in force, `canonGap` |
| `nameAt(place, y)`, `periodsAt(y)`, `layerAt(y)` | time helpers |
| `getPlaceContext(id, {year})` | people, rulers, events, journeys, polities by period, identification candidates |
| `getPersonContext(id)` | places, rulers of the time, events, journeys, family, passages by book, territories |
| `getEventContext(id)` | event with places, people, period |
| `await getPassageContext('gen.12.1')` | KJV text, original words + transliteration, places (named or via event), people, events, journeys, periods, polities, sources |
| `await exportLesson(ref, 'markdown'|'json')` | Hive Academy lesson seed (`hive-academy-lesson-seed` v0.1) |

Example (Node): see `tests/engine.test.mjs`. In the browser: `window.__atlas.engine`.

## Signature test

`getPassageContext('gen.12.1')` → Haran and Canaan (event “The call of Abram”, Genesis 12:1–5), Hebrew
`לֶךְ־ לְךָ֛` (TAHOT transliteration *lekh- le.Kha*, “go for yourself”) (STEPBible TAHOT, CC BY 4.0), Abraham's journey stops 1–3, the Patriarchs
period with its dating caveat, sources list; `#passage-gen.12.1` shows it in the Atlas with lesson export.
