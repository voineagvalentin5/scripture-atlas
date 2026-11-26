# v0.4 progress log

Times are America/Detroit (ET).

- Rounds 1–7: done (engine, search, timeline, Archaeology/Geography, segments and profiles, hash-routed pages).
- Rounds 8–9: hooks and research only (docs/HOOKS.md, docs/RECONSTRUCTIONS.md).
- Cosmo review rounds 1 and 2: guarded by checks in check_data.py and by tests/check_data_mutation.py (7/7 pass). Status of each item is in docs/REVIEW_FIXES.md.
- Territory fills (Valentin t269u): done. Screenshots are in preview/territories/before-* and after-*.
- 15:00: full data pipeline rebuilt with 0 problems. N7 and N11 fixed and given checks.
- 15:02: docs/ written: AUDIT, ENGINE, HOOKS, DECISIONS, DATA_PROVENANCE, LIMITATIONS, MVP_CHECKLIST, PRODUCTION_READINESS, REVIEW_FIXES, RECONSTRUCTIONS. README updated.
- 15:03: standalone rebuilt (10.1 MB).
- 15:05: standalone_test passes on desktop and phone with no network requests or errors; it now also checks the engine, passage page and Geography tab.
- 15:10: browser_test_v04 passes on 1440, 1024, 768 and 390 with 0 failures. Node tests: 12/12 pass.
- Next: full legacy browser_test.py, then the zip.
- 15:20: the legacy browser_test timed out on a screenshot because the box was under heavy load from an unrelated job (load 15). Raised its page timeout to 120 s and re-running it.
- 15:42: legacy browser_test passes on desktop and mobile. Its reader/URL block was flaky under load (the camera was still moving, and the journey step was read before it applied). With SA_SLOW=2, reader_checks passes on desktop and mobile with no errors. Next: zip.
- 15:43: zip rebuilt as /workspace/scripture-atlas.zip (46 MB, 447 files). It holds the app, docs, tests, the standalone build and the preview/territories and preview/v04 screenshots. Source caches and other previews are left out. v0.4 is complete.
