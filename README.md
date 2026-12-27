# The House in the Trees

A walkable, real-time 3D reconstruction of the sandstone-and-timber house in [`reference/`](reference), built with Three.js.

## Run it

Browsers block module and texture loading from `file://`, so serve the folder:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>. There is no build step and nothing to install; Three.js is vendored in `vendor/`.

## Controls

| | |
|---|---|
| `W` `A` `S` `D` / arrows | walk (`Shift` = faster) |
| Mouse / drag | look (`Esc` frees the pointer) |
| `E` | open or close the front door |
| `1` … `0` | stand where each of the ten photographs was taken |
| `P` (hold) | lay that photograph over the view to compare |
| `T` | afternoon → golden hour → night |
| `L` | lamps on / off |
| `M`, `H`, `U` | sound, help, hide the interface |

Touch devices get a thumb stick; gamepads work too. Picture quality is in the help panel, or `?q=low|medium|high`.

## How it works

Everything is made from code; there are no downloaded models, scans or photos in the scene.

- **`tools/`** (Python, only needed to change the house) models the architecture, furniture, cars and planting, synthesises the textures, and path-traces the light with Blender's Cycles. Light is baked as four separate layers (sky, front sun, garden sun, lamps), into a lightmap for walls and floors and into the vertices of everything else.
- **`src/`** is the runtime. It mixes those layers for each time of day and adds what has to be live: soft sun shadows, box-projected reflections captured in each room, glass, the pool mirror, fire, wind in the leaves, eye adaptation and film-style grading.

- **Sound** is synthesised too (`tools/sounds.py`): rustling leaves, birds, crickets, the hearth, water, and footsteps for each kind of floor. `src/audio.js` works out which doorways a sound comes through on its way to you, so rooms are quiet unless something is open or close by. The `LEVEL` line in that file sets the mix, and the help panel has a volume slider.

### Rebuilding the assets

Needs Python 3.13 with `bpy`, `numpy`, `scipy`, `opencv-python`, `numba`, `pillow` and `scikit-image`, plus Node with `meshoptimizer`.

```bash
cd tools
python textures.py && python prints.py && python foliage_cards.py && python cloth.py pooltowel && python shrink.py
python bake.py prep && python bake.py ao
for c in sky sunA sunB lamps; do python bake.py bake $c 48 pt,vc; python bake.py bake $c 36 lm; done
python export.py denoise geometry
python sounds.py     # needs ffmpeg
```

The full light bake takes around an hour on four cores. After a small change to furniture, keep a copy of the old `cache/scene.pkl` and `cache/vc_*.npy`, run `prep` again, then `python bake.py patch <copy>/scene.pkl ao,sky,sunA,sunB,lamps 48` re-bakes only the objects that changed.

`tools/walktest.mjs` flood-fills the house with the real collision code and fails if any room cannot be reached on foot.
