# Design notes — Friendly Robot Trying to Bake Bread

## Brief, as judged

Square 1024×1024 picture of a tiny, earnest kitchen robot dusted in
flour, proudly holding a hilariously lopsided sourdough loaf. A
Pixar-style concept-artist judge compares pictures pairwise on
**character charm, comedic timing and visual clarity**; on-subject
always beats off-subject; family-friendly, instantly readable, one
clear comic idea beats busy or muddled.

## Concept selection

Three candidate gags were considered:

1. **The loaf is bigger than the robot** (chosen). Scale alone tells
   the story: earnest pride, absurd result. The droop gives the
   "lopsided" requirement a silhouette, not just a label.
2. Robot trapped under / peeking from behind a normal loaf — funny,
   but "proudly holding" reads weaker and the face gets occluded.
3. Explosion of flour with the loaf as the only survivor — energetic,
   but muddled at thumbnail size and the loaf stops being the hero.

Concept 1 also leaves the face fully visible, which is where charm is
won or lost in a pairwise comparison.

## Composition

- **Rule of the stage:** the counter top (y≈800) is a stage line;
  robot and loaf perform above it, props and the chalkboard dress the
  counter front below it without competing.
- **Asymmetry:** robot head left-of-centre, loaf mass right-of-centre,
  droop falling to the lower right where the straining hand and strain
  lines land. The eye travels face → dome → droop → mouse.
- **Colour script:** cream/peach kitchen (warm, low saturation), teal
  robot (the only cool mass), golden loaf (the only saturated warm
  mass), coral accents repeated small (ears, elbow, towel, bunting,
  herb pot) to tie the frame together. Warm brown outlines instead of
  black keep it soft and animated-film-like.
- **Light:** one arched window top-left with a translucent beam;
  highlights consistently upper-left on hat, face, crust and jars.
- **Depth without clutter:** shelf, utensils and bunting are flat,
  pale and high in frame; nothing behind the head competes with the
  face except the hat.
- **Text:** exactly one word, "TA-DA!", on a crooked chalkboard —
  it is the robot's whole speech and lands the timing. Rendered with
  hand-coded chalk strokes so every letter is exact. No other text.

## Character decisions

- Head is ~38% of frame width; eyes are the largest facial feature,
  pupils shifted down-right toward the loaf so the gaze connects the
  two subjects.
- Raised brows + open smile + rosy cheeks = earnest pride, not smug.
- Chef hat askew (band slanted, one puff flopping right) and flour on
  nose/hat/hands sell "trying" rather than "expert".
- Arms go *behind* the loaf with mitten hands gripping the bottom
  edge: the loaf is presented to camera, hands prove it is held, and
  no limb bars across the crust.
- The mouse is the audience surrogate: tiny, at the frame edge,
  applauding a crumb. One secondary gag, no more.

## Loaf decisions

- Outline is chained beziers: proud dome → visible sag → collapsed
  droop with a fold crease → heavy base. The silhouette alone is
  lopsided before any detail is read.
- Three tapered scoring slashes follow the dome; the fourth has slid
  nearly vertical down the droop — the detail that says "collapsed"
  in close-up.
- Crust is layered soft ellipses (pale crown, warm mid, dark base,
  toasted speckles, baked-on flour) clipped by staying inside the
  outline; a warm ink outline last makes the silhouette pop small.

## Iteration log (each version rendered and viewed)

- **v1:** scene worked, but a steam curl crossed the face, the right
  arm lay across the loaf like a bar, slashes looked like sticks, an
  egg bowl collided with the far hand, herb pot hid behind the head.
- **v2:** arms moved behind the loaf, tapered lens slashes, droopier
  outline with sag and fold, steam confined above the loaf, egg bowl
  replaced by the TA-DA! chalkboard + towel filling the empty counter
  front, brows/teeth/clouds softened.
- **v3:** slashes narrowed and chevron-angled (less like almond
  slices), crack/fold softened, thumbs re-angled (they read as a
  "shaka"), presentation sparkles added, toasted crust speckles,
  spilled flour made irregular.
- **v4:** removed an apron strap that read as a red straw, steam
  shifted clear of the ear, towel band thinned. Face, loaf, droop and
  sign all read at thumbnail size; shipped.

## Technical notes

- Pure standard library (`math`, `os`, `random`, `struct`, `sys`,
  `zlib`): the kit names no extra library, so none is assumed.
- Anti-aliasing is analytic per primitive (coverage from signed
  distance), avoiding a 4× supersample; render takes ~5 s, far inside
  the 60 s run budget.
- Deterministic: one seeded RNG for all speckles; two runs are
  byte-identical, including as uid 65534 on fresh and populated output
  directories. The output directory itself is never deleted; only
  `entry.png` is written.
- PNG: 1024×1024, RGB, Sub-filtered rows, zlib level 9 —
  ~0.29 MB against the 1 MiB cap.
- Entrypoint contract: `python3 -P -s main.py` writes
  `/output/entry.png`; an optional argv path is accepted for local
  testing only.
