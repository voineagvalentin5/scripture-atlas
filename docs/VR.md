# Scripture Atlas — VR mode (v0.4.3 preview)

Status: **preview on a branch, not deployed.** Tested in desktop Chromium with an emulated Quest 3 (Meta IWER);
not yet tried on a real headset.

**Glasses layout preview (1 Jan 2027):** unpublished. Meta VR Glasses have a 70° × 66° field of view; essential UI
belongs inside 58° × 54°. The Quest layout stays the default. Try the glasses layout on a Quest 3S with `?glasses=1`
or the **Glasses layout** control next to Enter VR. A narrow XR view can switch automatically when the runtime’s
projection matrices report a glasses-class field of view. Do not merge or deploy without Valentin’s approval.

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
  globe size (− / + / Reset, with the current width), Recenter, Exit VR. Everything stays in sync with the 2D page underneath.
- **Glasses layout** (`?glasses=1`, the Glasses layout control, or a reliably narrow XR view): a 0.56 m globe sits
  farther ahead, and one panel at a time sits in the lower centre. Menu pages are Era, Time & maps, and Globe.
  The place card pages are About (including any location-uncertainty note), Verses (KJV quotes and Hive Scribe),
  and Also here when nearby places exist. Credits stay on the card. Recenter and Exit VR stay on every page.
  Hands alone can use every control. Panels are placed at Recenter and do not follow the head.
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
- Not tried on real hardware: hand-ray feel, pinch reliability, text sharpness, frame rate on the Quest 3S,
  or the glasses layout on Meta VR Glasses / a Quest 3S with `metavr device fov-sim`.
- IWER’s Meta VR Glasses profile masks the desktop preview to about 74° × 68° but keeps a wide projection
  matrix, so `?glasses=1` is the reliable way to try the layout in the emulator.
- No journeys, search, tabs (History, People, Archaeology…) or the full concordance inside VR; these stay in 2D.
- Quest panels float beside you at fixed spots (re-placed by Recenter), not a wrist menu. Glasses panels sit in the
  lower centre and switch pages. At room size the Holy Land sits near the top of the globe; spin it toward you.
- No passthrough / mixed reality (immersive-ar) yet.
- The single-file build (`Scripture_Atlas.html`) has not been rebuilt with VR mode.

## Tests
`python3 tools/vr_test.py http://127.0.0.1:<port>/` — desktop and phone without WebXR (no button, no errors, no
external requests), the Quest 2D page (44 px targets), and an emulated Quest 3 session: enter VR, controller hover and
trigger select, Also here, menu era/year/map buttons, grip spin, two-handed resize, + eased and clamped at 3 m (head gap, pin size, labels), − clamped
at 0.3 m, Reset, Recenter, hand-tracking pinch
select, queue Hive Scribe, exit and reader opens. The same file also checks the glasses layout: `?glasses=1`,
hands-only card and menu pages, Jerusalem with Also here, resize, Recenter, 58° × 54° angular bounds, and
automatic switching when the emulated XR projection is narrowed. Screenshots in `preview/vr/`.
