# Routes and extension hooks

## Permanent URLs (hash router)

The Atlas is a static app opened from disk or any static server, so it uses **hash routes** (they need no server
rewrites and work in the single-file build). Blueprint section 08's path routes (`/atlas/places/babylon`) map 1:1 and
can be added by a server later.

| Route | Opens | Blueprint equivalent |
|---|---|---|
| `#place-babylon` | place panel (tab via `&tab=archaeology`) | `/atlas/places/babylon` |
| `#person-daniel` | person page | `/atlas/people/daniel` |
| `#event-call-of-abram` | event page | `/atlas/events/…` |
| `#period-maccabean` | period page | `/atlas/periods/…` |
| `#polity-kingdom-of-judah` | polity page with territory | — |
| `#passage-gen.12.1` | passage page (KJV, Hebrew/Greek, places, people, export) | `/atlas/bible/genesis/12/1` |
| `#journey-paul1` | animated journey | `/atlas/journeys/paul-first` |
| `#year--160` | year view (negative = BC) | `/atlas/time/-160` |
| `#era-kingdoms` | era filter | — |

Extra parameters combine with any route: `&year=-600`, `&layer=babylonia`, `&mode=historical|archaeological|codex|geographic`,
`&cam=lat,lng,dist`. Old v0.3 links keep working. IDs are the engine's stable ids (docs/ENGINE.md).

## `window.__atlasHooks` (round 9)

| Hook | Status | Contract |
|---|---|---|
| `registerReconstruction({place, url, license, author, title})` | hook only; nothing registered | rejects an item without `place`, `url` and `license`; a future Reconstructions panel reads `hooks.reconstructions`. Candidates: RECONSTRUCTIONS.md |
| `comparison` | hook only (`null`) | planned: two years / layers side by side (split globe) |
| `academyExport` | hook (`null`); export itself works | the passage page already exports a Hive Academy lesson seed (`engine.exportLesson`, Markdown / JSON, schema `hive-academy-lesson-seed` 0.1). Assign a function here to send it to Academy instead of downloading |
| immersive mode | hook only | `setMode` accepts only the four built modes; immersive (first-person / VR) is not started |

## Test hook

`window.__atlas` (used by tests and screenshots): `engine`, `loadEngine`, `openEntity(type, id)`, `setMode`, `mode`,
`entity`, `focus`, `geog`, `journeyMeshes`, plus the v0.3 helpers.
