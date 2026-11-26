# Known limitations (v0.4)

- **Chronology is conventional and disputed.** Patriarchal, Exodus and Judges dates follow one reading (labelled with
  its basis); the 13 journeys' dates follow the same reading.
- **Territories are approximate.** Hand-drawn layers (Patriarchs, Exodus, Judges, United/Divided kingdoms where
  marked) are dashed; smoothing adds a small deterministic wobble (≤ ~0.1°) for an organic edge — it is not data.
- **Pre-monarchy borders have no reliable data**; the legend says so (“How certain is this map?”).
- **Elevation is for the pin**, not the whole site, and the DEM grid is ~150 m at zoom 10 (profiles: ~600 m at zoom 8).
  38 places have no tile elevation (regions, seas, rivers): shown as “no single elevation / no reliable data”.
- **Profiles follow straight lines**, not ancient roads; labelled illustrative.
- **People coverage**: 777 TIPNR people who appear in Atlas-relevant verses; not every biblical person. Namesakes are
  separated by TIPNR, but the People tab's “named with” relation means “named in the same verse”, not “was there”.
- **Rulers** come only from explicit “king of X” verses or event co-participants, so some rulers are missing.
- **Hebrew/Greek** is shown for the 1,452 key verses only (not the whole Bible) to keep the build small.
- **Archaeology tab** lists identification proposals (OpenBible) and gazetteer records; it has no excavation
  reports, periods of occupation or bibliography.
- **Reconstructions, comparison mode, immersive mode** are hooks only.
- **Performance** was measured on software WebGL (1–10 fps); real-GPU numbers are still needed.
- **Standalone file** needs a browser with `DecompressionStream` (Chrome/Edge 80+, Firefox 113+, Safari 16.4+).
- **Search** is local and typo-tolerant but not semantic; it doesn't understand questions.
- Round-1/2 review items marked *Deferred* in `REVIEW_FIXES.md`.
