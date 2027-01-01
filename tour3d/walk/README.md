# Filmed walk (footage, not a live 3D scene)

The camera moves through the furnished apartments and over the rooftop at eye level, and the visitor watches. Played by `src/components/tour3d/tour-player.js`, which is the owner's file and is used unchanged.
The finished clips are in `public/tour3d/film/<set>/` and are shown on `/alistwintower/apartments/3d-tour` (page: `src/components/tour3d/Tour3D.tsx`, names and sizes: `src/lib/tour3d.ts`). This folder only holds the tools.
The same model as a place where visitors choose the way themselves: `free/` (see `free/README.md`).

## Sets
| set | places (first one = where the visitor starts) | film |
|---|---|---|
| Type A | lounge, drawing room, bedrooms 1 to 3, terrace | entrance to terrace |
| Type B | lounge, drawing room, bedrooms 1 and 2, terrace | entrance to terrace |
| Type C | lounge, drawing room, bedroom, terrace | entrance to terrace |
| Rooftop | garden, padel court, jogging track, children's play area | stair lobby through all four |

Each set has `<place>-in`, `<place>-loop`, `<place>-out`, the loop of the first place and `tour`, all in 1080p and 720p, plus one WebP still per place and `tour.json` (order of the buttons, film times).
Not filmed: bathrooms and the small balcony of Type A (too small to walk into, doors are shut).

## How a set is made
```bash
PY=/path/to/python-with-bpy; T=tour3d                                  # bpy 5.3.1, numpy, scipy, opencv, pillow, pyoidn; ffmpeg
$PY $T/build_apt.py a save a.blend          # rooftop: $PY $T/build_roof.py save roof.blend
$PY $T/check_sizes.py a a.blend             # measures every room in the 3D model and compares it with the printed plan
$PY $T/check_roof.py roof.blend             # the same for the rooftop: court, net, glass, gate, track, railing
$PY $T/walk/plan_path.py a.blend a          # finds the ways over the floor, keeping clear of walls and furniture
$PY $T/walk/check_path.py a.blend a         # checks every frame: distance to everything, nothing cut through, only real door openings, joints
$PY $T/walk/points.py a points.json
$PY $T/walk/bake.py charts a.blend points.json work.blend
$PY $T/walk/bake.py mask   work.blend work_inside.npy
ROUND1=48 ROUND2=128 $PY $T/walk/bake.py light work.blend light.exr    # about 25 minutes on 4 CPU cores
$PY $T/walk/bake.py film   work.blend light.exr lit.blend
$PY $T/walk/make_clips.py holes  a lit.blend                           # any surface in the picture without light?
PY=$PY $T/walk/render_all.sh a lit.blend frames                        # one process per core, about an hour (rooftop: almost three); can be stopped and started again
$PY $T/walk/shutter.py roof lit.blend frames                           # rooftop only: distances for the film shutter, about a second per picture (env SHARE: several processes)
$PY $T/walk/make_clips.py build  a frames public/tour3d/film/type-a    # cuts, encodes, and compares every joint
node $T/walk/manifest.mjs                                              # tells the website: order, times, and a new version in every address
node $T/walk/check_page.mjs http://localhost:3000 type-a               # uses the page like a visitor would (the website has to run; needs Playwright)
```
The rooftop is larger: `TEXELS=6` for `bake.py charts`. `PANO_SAMPLES=32` for `render_all.sh` is enough in every set.
A new set also needs its names in `src/lib/tour3d.ts`.

## Files
- `path.py`: the camera. Standing points, directions, times, the order of the film. Eye height 1.6 m, 24 mm lens, 30 frames a second, soft start and stop, turning speed limited. `bright` changes the exposure by place (darker on the way out to a sunny terrace, like a camera does; the whole rooftop is half a stop brighter); `wait` lets the camera turn before it starts to walk; `over` says which way round it turns.
- `paths/`: the ways found by `plan_path.py`.
- `bake.py`: works the light of a set out once and stores it on the surfaces. A frame then takes seconds and has no grain or flicker. On the rooftop only the sky light is stored; the sun shines in every frame, so its shadows are sharp, and the leaves of the plants keep their own light (`../garden.py`).
- `../check_roof.py`: measures the rooftop in the 3D model.
- `../size_sheet.py`: one picture per apartment for the owner: the furnished model from above with the printed and the measured size in every room. `../roof_sheet.py`: the same for the rooftop, marked as a proposal because there is no drawing.
- `render.py`: lens, frames, wide pictures, cleaning of the reflections. `make_clips.py`: plan of all pictures, encoding, comparison of the joints.
- `shutter.py`: the rooftop only. Sharp pictures of thousands of leaves and a wire mesh flicker and need several times the bytes, so what moves gets soft along its way, as in a film camera whose shutter is open for half of the time between two pictures. Worked out from the known camera movement and the distance of every point; at a standstill nothing changes.
- `manifest.mjs`: writes `src/lib/tour3d-media.json`, the website's list of the finished files. `check_page.mjs`: test of the page.
- History of step 1 (rough film of 31 December 2026): `clips.py`, `make_rough.py`, `pathmap.py`, `run_rough.sh`, `step1/`. They belong to the earlier version of `path.py`.

## Why the joints match
When the camera stands still, every frame is an exact cut-out of one wide picture taken from that point, so a look around is seamless. The first and last picture of a walk are cut out of the same wide pictures.
`-out` is `-in` played backwards: the camera backs out while still facing the room; turning round twice within five seconds would be a fast turn.
H.264 changes every picture a little, and differently in every file. So the loops are encoded first, and every other clip starts and ends with the picture that the finished loop really shows, stored almost without loss. (Type A, B and C were made before this; their rooms are smooth enough without it.)
The film is put together from the same walks, so only a few of its frames are its own. `make_clips.py check` reads the finished files back and compares the last picture of each clip with the first of the next.

## Results
| set | clips | film | film 1080p / 720p | largest 720p clip | weakest joint 1080p / 720p |
|---|---|---|---|---|---|
| Type A | 16 | 77 s | 22.4 / 8.3 MB | 0.97 MB | 39.5 / 37.6 dB |
| Type B | 13 | 65 s | 18.4 / 6.7 MB | 0.97 MB | 39.6 / 38.0 dB |
| Type C | 10 | 44 s | 12.8 / 4.8 MB | 0.98 MB | 41.0 / 39.1 dB |
| Rooftop | 10 | 83 s | 29.7 / 10.2 MB | 0.98 MB | 37.1 / 36.8 dB |

Joints: the last picture of a clip against the first picture of the next, read back from the finished files (from about 36 dB on nobody can see a difference). `check_page.mjs` passes for every set at desktop and phone size in Chromium; a real iPhone or Safari was not tested.
All sets together are 302 MB.

## Sizes
Rooms are built to the sizes printed on the plans (`check_sizes.py`: every room within 1.5 inches). Where the plan contradicts itself:
- Type A: the length of the lounge is printed twice; 20'-5" fits the drawing, 28'-5" does not.
- Type A Bath 1 and Bath 2, Type B Bath 1: no door on the plan. The model has a shut door from the bedroom.
- Type B: drawing room 12'-6" does not fit into the outer 12'-4"; its other side is printed "144" (built as 14'); terrace 9'-7" and 8'-7". No bedroom windows are drawn.
- Type C: kitchen side 15'-0" against 17'-3" outside, left side 24'-3" against 21'-9", upper terrace 5'-0" but drawn about 8'.

## Walking times
Rooms take 3 to 5 seconds. Terraces and the places on the roof are about 9 m away; 5 seconds would be running, so these walks take 7.6 to 9.4 seconds (top speed 1.4 to 1.6 m/s).

## Assumptions (all output says "Artist's impression")
- Ceiling height 10', most windows, all furniture, colours, tiles, lamps and plants. The view from the windows is an invented, hazy city.
- Type A: 6 dining chairs instead of 8, the small second cupboard of bedrooms 1 and 3 left out; fridge, console, lamps, pictures and plants added.
- **Rooftop: there is no drawing.** The 156 ft front was measured on the picture of the building, the depth of 104 ft, the joining part between the two towers and the place of everything on it are suggestions. Padel court 10 x 20 m (standard size), track 1.55 m wide. See `../build_roof.py`.
- The dollhouse and 360 views on the website were made earlier and still show the older furniture positions of Type A.

## Models
Everything is made by the scripts in this repository, plants included. No bought or downloaded models.
