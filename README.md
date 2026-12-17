# One Image: A Friendly Robot Trying to Bake Bread

![make.fun bounty](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)
![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/rsronihasan5/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef-entry/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/rsronihasan5/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef-entry/reward.svg)

Bounty: https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef

A tiny, earnest kitchen robot — dusted in flour, chef hat askew, rosy
cheeks, huge eyes glancing down at its work — proudly presents a
sourdough loaf that is far too big for it. The dome on the left is
proud and golden with three neat scoring slashes; the right end has
collapsed and spills down like a melting cheek, its fourth slash
sliding nearly vertical off the droop. Steam is still rising, sparkles
mark the ta-da beat, a crooked chalkboard on the counter front says
"TA-DA!", and a tiny mouse applauds a single prized crumb.

## The one clear comic idea

Pride versus result. The loaf is bigger than the robot, the robot does
not care, and that gap is the joke. Everything else serves it:

- **Character charm** — oversized head and eyes, raised brows, a small
  open smile, flour on the nose, hat and hands, coral ear-discs and an
  antenna poking out beside the hat.
- **Comedic timing** — the bread has *just* come out (steam, strain
  lines by the far hand, flour puffs still drifting), the presentation
  is at its peak (sparkles, chalkboard), and the mouse is already
  applauding the crumb.
- **Visual clarity** — one warm kitchen, one window light source, the
  counter as a stage, teal robot against golden loaf against cream
  wall. The face, the loaf and its droop read at thumbnail size;
  secondary props (flour sack, rolling pin, jars, utensils, towel,
  bunting) stay at the edges and low in contrast.

## How it is made

`main.py` is a pure Python standard-library program — no Pillow, no
assets, no network. It contains:

- a hand-written RGB framebuffer renderer with anti-aliased primitives:
  rotated / radial-gradient / soft-edged ellipses, capsules (thick
  lines), scanline polygons, rounded rectangles, elliptical arc
  strokes, and deterministic seeded speckles for flour and toast;
- the scene composed from chained cubic beziers (the loaf outline, the
  droop fold, steam curls, the mouse tail), tapered lens-shaped scoring
  slashes with a dark lip and pale opened crumb, and chalk stroke
  lettering for the sign;
- a hand-written PNG encoder (Sub-filtered scanlines, zlib level 9).

Output is deterministic and byte-identical between runs: a square
1024×1024 `entry.png`, well under the 1 MiB cap, rendered in a few
seconds.

## Run

```sh
python3 -P -s main.py            # writes /output/entry.png
python3 -P -s main.py out.png    # or an explicit path (local testing)
```

## Files

- `main.py` — the whole entry: renderer, scene, PNG encoder.
- `NOTES.md` — design rationale, composition decisions, iteration log.
- `LICENSE` — MIT.
