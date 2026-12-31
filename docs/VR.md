# Scripture Atlas — VR mode (v0.4.3)

Status: VR mode is on `main` after PR #10. Journeys in VR are an **unpublished preview on a branch**: do not merge
or deploy without Valentin's approval. Tested in desktop Chromium with an emulated Quest 3 (Meta IWER);
not yet tried on a real headset.

## What it does
- **Enter VR** (under the zoom buttons) appears only when `navigator.xr.isSessionSupported('immersive-vr')` is true,
  so desktop and phone browsers without a headset never see it. The session asks for `local-floor`, and optionally
  `bounded-floor` and `hand-tracking`. Target frame rate 72 Hz where the browser allows choosing it.
- **Tabletop globe.** While in VR the atlas scene is placed in one group (`vr-world`) scaled so the globe starts 1.1 m
  wide, its centre about 1 m in front of you and 0.33 m below eye level, with the Holy Land facing you and north up. The
  camera, hands, controllers and panels stay in real metres (`vr-rig`). Nothing in the scene data changes.
- **Input.** Hands first: pinch on a light selects it; pinch and drag spins the globe. Controllers: trigger selects
  or drags, grip grabs and spins, thumbstick left/right spins and up/down resizes. Two hands (or grips) grabbing at
  once resize the globe from 0.3 m up to room size (3 m); the menu has − / + / Reset too. Size changes are eased,
  centred on the globe and clamped; if a big globe's near side would come within 35 cm of your head, the globe's
  centre steps back instead. Pins and labels are sized in real centimetres, so they stay readable at every size. Hands are drawn as small joint spheres and controllers as simple
  shapes, so nothing is downloaded.
- **Place card** (right of you): name, eras, uncertainty note, description, the KJV references that fit, with
  their short quotes, and the OpenBible.info credit. Pins packed closer than a hand can aim (Jerusalem, Gibeah,
  Bethlehem, Bethel…) go to the better-known place, and the others are listed under **Also here** as buttons.
  **Read … in Hive Scribe (after VR)** queues the chapter; it opens in the Hive Scribe reader as soon as you exit.
- **Menu** (left of you): era buttons, timeline in 100-year steps, kingdom/empire maps (◀ ▶ and show/hide),
  **Journeys**, globe size (− / + / Reset, with the current width), Recenter, Exit VR. Everything stays in sync with the 2D page underneath.
- **Journeys.** Pinch or trigger **Journeys**, then any of the 13 existing routes (Old Testament, then New Testament
  with the apostles’ journeys first). The tabletop globe shows the same route as 2D: land (solid), sea (long dashes),
  uncertain or illustrative (dots), and no line between separate trips. Numbered stops sit on the globe, including
  places the current era would otherwise hide, and a sea stop with no place pin. The right-hand card shows the stop
  title, dating or reconstruction note, certainty, and the existing KJV text and references. Prev / Next, or pinch a
  numbered stop, steps through the journey. The globe turns to face the current stop; your head and camera do not move.
  Hands alone are enough. If you enter VR while a 2D journey is open, that journey continues at the current stop
  (or the first stop if none is chosen yet). **Close** returns to the normal VR tabletop view. Exit VR keeps the
  existing restoration: the 2D view comes back as it was, including an open journey and step.
- **Exit VR** (menu, or the headset's own button) restores the 2D view exactly as it was, including the flat regional
  map if that is where you entered from. In VR the atlas is always the tabletop globe.

## Comfort and performance choices
- The app never moves the viewer: `flyTo` does nothing in VR, there is no auto-spin, and turning the globe turns only
  the globe. The starfield is kept still around the user (20–40 m) so a spinning globe does not drag the whole sky.
- Headsets (user agent with OculusBrowser / Quest / Pico / Wolvic) always load the 4K Earth and relief images, not
  8K, to fit headset memory. Close-zoom satellite tiles are switched off in VR.
- 42 main places are shown; minor places appear once an era is chosen. About 14 labels are drawn (main places, the
  pointed-at place and the selected one), and a label that would crowd a more important one is left out.
- Hover is shown by a label and a lighter ray, not by growing the pin (a growing pin would move under the ray).

## 2D page on a headset
With a headset browser (or `?quest=1` anywhere) the page gets the `xr-device` class: chips, buttons, tabs, the timeline
thumb, panel links and reader buttons are at least 44 px; body text in the place panel is 17 px; small print 13 px.
Nothing needs hover: every hover effect also has a tap or click.

## Not covered yet / known limits
- Not tried on real hardware: hand-ray feel, pinch reliability, text sharpness, frame rate on the Quest 3S.
- No search, tabs (History, People, Archaeology…) or the full concordance inside VR; these stay in 2D.
- Journey terrain profiles stay in the 2D panel. VR shows the route, numbered stops, notes and Scripture text.
- Panels float beside you at fixed spots (re-placed by Recenter), not a wrist menu. At room size the Holy Land sits
  near the top of the globe; spin it toward you.
- No passthrough / mixed reality (immersive-ar) yet.
- The single-file build (`Scripture_Atlas.html`) has not been rebuilt with VR mode.

## Tests
`python3 tools/vr_test.py http://127.0.0.1:<port>/` — desktop and phone without WebXR (no button, no errors, no
external requests), the Quest 2D page (44 px targets), and an emulated Quest 3 session: enter VR, controller hover and
trigger select, Also here, menu era/year/map buttons, grip spin, two-handed resize, + eased and clamped at 3 m (head gap, pin size, labels), − clamped
at 0.3 m, Reset, Recenter, hand-tracking pinch
select, queue Hive Scribe, exit and reader opens. Journey checks: all 13 journeys listed, controller and hands-only
choose / step / close, numbered stops, era-hidden stops, continue a 2D journey and step, camera unmoved, exit restores
the 2D journey. Screenshots in `preview/vr/`.
