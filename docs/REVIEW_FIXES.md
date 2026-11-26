# Cosmo Bible scripture reviews — status

Round 1: `/workspace/atlas-bible-review/findings.md`. Round 2: `/workspace/atlas-bible-review/findings-journeys-r2.md`.
“Fixed” items are guarded by a named check in `tools/check_data.py` (the build fails if one regresses), unless
marked *(no check)*. `tests/check_data_mutation.py` re-introduces the round-2 must-fix problems and confirms each
check catches them.

## Round 1

| Item | Status | What changed |
|---|---|---|
| M1 paul1 return leg | **Fixed** | Lystra → Iconium → Antioch in Pisidia → Perga (Acts 14:21) |
| M2 abraham Shechem altar | **Fixed** | cites Genesis 12:7 |
| M3 persia pin | **Fixed** | moved to Persis (Fars) |
| M4 build artifacts in site lines | **Fixed** | site text rebuilt; regex check over all places |
| M5 Ephah note | **Fixed** | “Ephah was a son of Midian (Genesis 25:4)…” |
| M6 exodus crossing geometry | **Fixed** | crossing placed before Marah; no back-track |
| S1 kadesh | **Fixed** | disputed site wording; stop marked uncertain |
| S2 ur | **Fixed** | site line names the proposed northern location near Haran |
| S3 sinai | **Fixed** | Galatians 4:25 basis for Arabian proposals |
| S4 red-sea | **Fixed** | yam suph and Gulf of Aqaba view |
| S5 goshen | **Fixed** | medium confidence (approximate region) |
| S6 gethsemane | **Fixed** | traditional spot, not high confidence |
| S7 golgotha kind | **Fixed** | kind “place” |
| S8 pi-hahiroth | **Fixed** | kind and own pin |
| S9 etham | **Fixed** | pin east of Succoth |
| S10 exodus Succoth ref | **Fixed** | Exodus 12:37 → camp verse |
| S11 lystra | **Fixed** | “disciple was there… named Timotheus” wording |
| S12 derbe | **Fixed** | identification marked as proposed |
| S13 mizpah | **Fixed** | identification not stated as fact |
| S14 tigris | **Fixed** | own pin |
| S15 galilee | **Fixed** | lake (water) vs region separated |
| S16 kiriath-jearim | **Fixed** | the two time spans separated |
| S17 overstated mention notes | **Fixed** | hand-checked notes table (build_v3 `GROUP_NOTE`) |
| S18 low confidence + “often identified” | **Fixed** | regex check over all places |
| S19 stops whose verse doesn't name the place | **Fixed** | refs changed or captioned |
| S20 exodus date basis | **Fixed** | scriptural basis (1 Kings 6:1) first |
| N1 generic “Identified with Egypt” | **Fixed (v0.4.1)** | regions/rivers now read “The whole region (no single site); the pin marks a representative point”; check `RC-N6` |
| N2 abraham Genesis 20–22 | **Deferred** | journey still ends at Genesis 13:18 (Mamre); extension needs new stops reviewed |
| N3 Acts 7:2–4 at Haran | **Deferred** | |
| N4 exodus labels | **Fixed** (optional stops deferred) | “Crossing the Jordan under Joshua”; note says the 38 years are not drawn *(no check)* |
| N5 Perga title | **Fixed** *(no check)* | “John returns to Jerusalem” |
| N6 malta | **Fixed** | “Usually identified with Malta; Scripture names only ‘Melita’…” |
| N7 galatia | **Fixed (this pass)** | description says the province reached south to Iconium and Lystra; north/south debate noted (pin kept at the heartland) |
| N8 aliases | **Partly** | Chittim note and Gittah-hepher done; “Palestina” and the Mitsrayim/Mizraim note deferred |
| N9 mesopotamia pin | **Fixed** *(no check)* | 33.5, 43.5 |
| N10 ararat conf | **Fixed** | low |
| N11 golgotha clues | **Fixed (this pass)** | John 19:20, Hebrews 13:12, John 19:41; Garden Tomb named as another proposal |
| N12 overlapping pins | **Fixed** | region pins offset |
| N13 Apostolic emphasis (Holy Ghost / baptism notes) | **Done (v0.4.1, approved by Valentin 26 Nov, 3:56 PM)** | Jerusalem (Acts 2:4, 2:38), Samaria (8:12, 8:16, 8:17), Caesarea (10:44, 10:46, 10:48), Ephesus (19:3, 19:5, 19:6): plain sentences quoting the KJV verbatim, no commentary. Check `R1-N13` verifies each quotation against the KJV |
| N14 alias wording | **Fixed** *(no check)* | Ham and Armageddon notes as worded by the reviewer |
| N15 quotes that don't name the place | **Fixed** *(no check)* | patmos Revelation 1:9; jerusalem Luke 19:28 |
| N16 small wording | **Fixed** *(no check)* | sheba “usually placed”, engedi kind place, sodom northern view |

## Round 2

| Item | Status | What changed |
|---|---|---|
| R1 carry-overs (M1–M6, Rome 28:30) | **Fixed** | see round 1 |
| R2-M1 jesus passion | **Fixed** | Gethsemane, Golgotha, the tomb (Matthew 28:6), ascension from Olivet (Luke 24:50–51) |
| R2-M2 elijah 2 Kings 2 | **Fixed** | Gilgal → Bethel → Jericho → Jordan; last stop 2 Kings 2:11 |
| R2-M3 rome last stop | **Fixed** | Acts 28:30 |
| R2-M4 jacob Laban | **Fixed** | Genesis 31:25, illustrative Gilead point |
| R2-S1 jacob Succoth | **Fixed** | Genesis 33:17 |
| R2-S2 Rachel's death | **Fixed** | Genesis 35:19 |
| R2-S3 Gilead/Mahanaim/Peniel collapse | **Fixed** | separate points, Gilead captioned illustrative |
| R2-S4 Bethel arrival | **Fixed** | Genesis 35:7 |
| R2-S5 medium-confidence shown as certain | **Fixed** | per-stop certainty (secure / probable / uncertain) shown as badges; check ties it to place confidence |
| R2-S6 joseph Canaan step | **Fixed** | Genesis 45:25 stop (Canaan, probably Hebron; uncertain) |
| R2-S7 elijah note | **Fixed** | reign wording corrected |
| R2-S8 exile | **Fixed (as a note)** | note names the burning of the house of the LORD and the earlier deportations (Daniel 1:1; 2 Kings 24:15), which are not drawn as lines |
| R2-S9 return | **Fixed** | separate returns drawn without connecting lines (`breakBefore`) |
| R2-S10 jesus note | **Fixed** | says the order is a reconstruction |
| R2-S11 paul2 start | **Fixed** | Paul and Silas (Acts 15:40) |
| R2-S12 Timothy at Lystra | **Fixed** | wording follows Acts 16:1 |
| R2-S13 Galatia stop | **Fixed** | “Phrygia and Galatia (route not stated)”, stops marked uncertain |
| R2-S14 paul2 Jerusalem | **Fixed** | Acts 18:22 stop, uncertain |
| R2-S15 Melita | **Fixed (v0.4.1)** | stop probable/uncertain; place confidence now medium (“Probable location”), OpenBible's high kept as `obLevel`; check `RC-S15` |
| R2-S16 jacob/joseph dates | **Fixed** | dates follow the app's own chronology (Exodus c. 1446 BC basis) |
| R2-S17 paul3 Macedonia | **Fixed** | coastal point with caption |
| R2-N1 shalem | **Fixed** | in the stop title |
| R2-N2 joseph | **Fixed** *(no check)* | Shechem cites 37:14; Dothan retitled “cast into a pit and sold” |
| R2-N3 elijah | **Fixed** | Carmel title and citation now both 1 Kings 18:38 (v0.4.1, check `RC-S4`); Zarephath 1 Kings 17:10; Abel-meholah not added |
| R2-N6 Bethabara | **Fixed** *(no check)* | in the baptism stop title |
| R2-N8 paul3 start | **Fixed** *(no check)* | Acts 18:23 |
| R2-N9 rome | **Partly** *(no check)* | Adramyttium ship and Clauda title done; “under Cyprus” and Salmone not added |
| R2-N11 Sheshbazzar | **Deferred** | return stop 0 still names only Zerubbabel's company |
| R2-N4 jonah | No change needed | |
| R2-N5 exile straight lines | **Fixed** | note says lines are straight, the route followed the Euphrates |
| R2-N7 optional jesus stops | **Deferred** | optional |
| R2-N10 Apostolic emphasis (Ephesus / Philippi stops) | **Done (v0.4.1)** | new stops: paul3 “Ephesus: ‘they were baptized in the name of the Lord Jesus’; ‘the Holy Ghost came on them’” (Acts 19:5, with 19:6); paul2 “Philippi: Lydia ‘was baptized, and her household’; the jailer ‘was baptized, he and all his’” (Acts 16:15, with 16:33). Check `R2-N10` (verbatim text and title quotes) |

## v0.4.1 — Cosmo's re-check of v0.4 (`recheck-v04.md`)

Cosmo verified 46 of 47 round-1/2 items fixed and R2-S15 partly fixed; all are now fixed. Each item below has a check in
`tools/check_data.py` (and several are re-introduced by `tests/check_data_mutation.py` to prove the check fires).

| Item | Status | What changed | Check |
|---|---|---|---|
| R2-S15 Melita badge | **Fixed** | conf medium (“Probable location”) | RC-S15 |
| NEW-M1 “shown on the map” | **Fixed** | only when the candidate is ≤ 2 km from the pin; otherwise “The map pin was placed by hand …; OpenBible.info's top candidate, X, is N km from it” (persia, euphrates, mesopotamia, tigris, pi-hahiroth, elam, judea, etham, ammon, goshen, edom, gilead, and carmel, philistia, damascus, antioch) | RC-M1 |
| NEW-M1 raw labels | **Fixed** | “Moab 1” → “Moab”; “another name for X” → “possibly the same as X”; “within/about N km of/around X” → “near X” | RC-M1 |
| NEW-S1 confidence line | **Fixed** | “Adjusted for this atlas: medium. OpenBible.info: high (100%)” for goshen, gethsemane, kadesh, malta; Ararat “No OpenBible.info score” | RC-S1 |
| NEW-S2 mesopotamia | **Fixed** | site line uses Cosmo's wording (Aram-naharaim in Gen 24:10 = Haran region; Acts = the wider land; the pin marks the wider land) | RC-S2 |
| NEW-S3 Galilee “Gilgal” | **Fixed** | the Gilgal term and Joshua 12:23 dropped from galilee-region | RC-S3 |
| NEW-S4 Carmel | **Fixed** | 1 Kings 18:38 (title and citation agree) | RC-S4 |
| NEW-S5 elders ordained | **Fixed** | Acts 14:23 | RC-S5 |
| NEW-S6 Jordan at the Dead Sea | **Fixed** | Jordan line clipped at 31.76 N: En-gedi 38.8 km, Sodom/Gomorrah none within 40 km | RC-S6 |
| NEW-S7 Jordan 2,814 m | **Fixed** | no Wikidata elevation for water; regions (gilead, moriah) say “a single summit or point, not the whole region” | RC-S7 |
| NEW-N1 Seba | **Fixed** | Seba-only verses in their own group with Cosmo's note | RC-N1 |
| NEW-N2 comma splice | **Fixed** | succoth-egypt | RC-N2 |
| NEW-N3 Wikidata religious classes | **Left for Valentin** | still shown, attributed to Wikidata (Cosmo: acceptable) | — |
| NEW-N4 golgotha “hill” | **Fixed** | candidate note: “OpenBible.info classes this as a hill; Scripture says only ‘a place called the place of a skull’ (John 19:17).” | RC-N4 |
| NEW-N5 Ur certainty | **Fixed** | probable | RC-N5 |
| NEW-N6 generic site lines | **Fixed** | see N1 | RC-N6 |
| Valentin: apostolic emphasis | **Done** | NT era: apostles' journeys (all stops in Acts) lead the Journeys menu and are traced faintly on the globe; R1-N13 place notes and R2-N10 stops added (approved 3:56 PM), verbatim KJV | APOSTLES, R1-N13, R2-N10 |
| Valentin: GPL outlines | **Kept for now** | own outlines later (DECISIONS.md D19) | — |

### Found while adding checks (for Cosmo, not changed)
The build now reports stop titles whose quotation is not word-for-word in the cited verse. It is strict only for the new Acts stops. These existing titles are flagged as info:
- jacob, Genesis 33:18, “in peace”: a gloss on *shalem* (R2-N1).
- jonah, Jonah 3:3, “yet forty days”: the words are in **Jonah 3:4**. This is the same kind of mismatch as Carmel, so I suggest citing 3:4.
- jesus, Matthew 3:13, “Bethabara beyond Jordan”: this is from John 1:28 and is named in the title.
- jesus, Matthew 16:13, “Whom do men say…?”: shortened with an ellipsis.
- paul2, Acts 18:22, “Gone up”: the KJV has lowercase “gone up”.

### v0.4.2 (Cosmo's v0.4.1 clearance + parent's hand edit, now in the source)
| Item | Status | Change | Check |
|---|---|---|---|
| Jonah stop 4 (Nineveh) | **Fixed in source** | ref Jonah 3:4 with its KJV text; title kept | V042-JONAH |
| Samaria note | **Fixed** | “Peter and John came down, and “then laid they their hands on them, and they received the Holy Ghost” (8:17).” | V042-SAMARIA |
| 2nd journey Acts 18:22 | **Fixed** | “gone up” lowercase | V042-GONEUP |
| Title-quote check | **Strict, no exceptions** | Shechem title reworded (no quote marks on the gloss), Matthew 3:13 stop also cites John 1:28, Caesarea Philippi quotes the full question | V042-TITLEQ (build + check_data); mutations jon/sam/gup/tq |
