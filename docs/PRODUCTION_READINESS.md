# Production-readiness checklist (separate from the MVP)

The local MVP is **not** production-ready. Nothing has been deployed (by instruction).

| Area | Item | Status |
|---|---|---|
| Content | Theological / scholarly review of all 202 place texts and 64 events (Cosmo has reviewed the 13 journeys and selected places) | ◐ |
| Content | Deferred review items (REVIEW_FIXES.md) decided | ✗ |
| Content | Chronology policy approved (single reading vs. switchable) | ✗ |
| Licensing | GPL-3.0 territory data: keep separable or replace with own outlines if the app is closed-source | ✗ decision needed |
| Licensing | Legal check of CC BY / CC BY-SA attribution display in-app | ◐ (NOTICE + Sources tab) |
| Performance | Real-GPU measurements: 60 fps desktop / 30 fps mid phone, < 3 s first render (blueprint 15) | ✗ (software GL only) |
| Performance | Texture tiling / KTX2 compression; 8K textures are ~heavy on phones | ✗ |
| Performance | engine.json (1.6 MB) split or served compressed | ◐ (gzip in standalone) |
| Accessibility | Automated checks pass (labels, focus, contrast spot checks, reduced motion); full WCAG 2.2 AA audit with screen readers | ◐ |
| Accessibility | Keyboard-only path through journeys and entity pages reviewed by a user | ✗ |
| Platform | Path routes (`/atlas/places/babylon`) + server rewrites + SEO pages | ✗ (hash router now) |
| Platform | Error reporting (privacy-respecting), no trackers | ✗ |
| Platform | CI running all tests on each change | ✗ |
| Platform | Browser matrix (Safari iOS, Firefox, older Android) | ◐ (Chromium only) |
| Security | CSP, iframe sandbox for Scribe reader and any reconstruction embed | ◐ (reader iframe only) |
| Data | Repeatable source refresh (STEPBible, OpenBible, Pleiades, Wikidata) with diff review | ◐ (scripts + caches) |
| Data | Blueprint production stack (CesiumJS/MapLibre, PostGIS, API) decision | ✗ |
| Ops | Hosting, backups, domain | ✗ (not requested) |
| Platform | Close-up tiles from a free, no-SLA endpoint (EOX); ask EOX or self-host before heavy traffic | ◐ |
| Platform | Absolute og:image URL once a domain exists | ✗ (relative now) |
