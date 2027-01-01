# Free walk (visitors choose the way themselves)

The furnished apartments and the rooftop as a 3D model in the browser. Visitors walk where they want at eye level (1.6 m), like in a game.
A little map at the top shows one person: the place and the direction of the view, without a line behind. Two joysticks are on the screen (left: walk, right: look up, down and around).
On a laptop the arrow keys, W A S D, dragging the picture, Page Up / Page Down (look up and down) and Shift (faster) work as well. A tap on the map opens it large, a tap on a room jumps there; the round button under it is full screen.
On the website: the button "Walk yourself" on `/alistwintower/apartments/3d-tour`. The finished files are in `public/tour3d/walk/`, the engine is `src/components/tour3d/walk3d.js`, and the window around it (map, joysticks, keys) is `src/components/tour3d/FreeWalk.tsx`. This folder only holds the tools.

| | download on a phone | on a laptop | triangles | floor to walk on |
|---|---|---|---|---|
| Type A | 5.0 MB | 6.1 MB | 370,000 | 35.7 m² |
| Type B | 4.1 MB | 5.1 MB | 299,000 | 24.2 m² |
| Type C | 3.6 MB | 4.5 MB | 217,000 | 18.3 m² |
| Rooftop | 4.5 MB | 5.1 MB | 87,000 and 2,276 plants | 988 m² |

About 0.5 MB of it (wood, tiles, cloth) is shared and loads only once. "Floor to walk on" is what is left between the furniture.

## How it works
- The light is worked out once in Blender for everything that can be seen from any place a visitor can reach (`../bake.py`, the same step as for the film) and stored on the surfaces. The browser only has to draw the model with it, so it looks like the film and still runs on phones.
- On the rooftop only the light of the sky is stored; the sun shines live, with real shadows. Leaves get their light as in the film (`../../garden.py`); a twig right before the eyes shrinks away, or it would only be a dark patch.
- Nothing of it is loaded before "Walk yourself" is pressed, then only the set that is open. The button says how many MB. Phones get a smaller light picture and sky.
- `walk3d.js` draws everything itself with WebGL 2, without any library. If the pictures come too slowly, it lowers the resolution by itself.
- Walls and furniture stop the visitor: `floor.py` measures the distance to everything between 0.1 and 1.8 m height on a grid.
- A phone that takes the picture away while another app is open gets it back at the same place.
- `export.py` also tidies up what would catch the eye from close by: stray bright dots in the light, leaves that come through a wall, faces that end exactly in a visible surface.

## How a set is made
```bash
PY=/path/to/python-with-bpy; W=tour3d/walk; F=$W/free; OUT=public/tour3d/walk    # bpy 5.3.1, numpy, scipy, pillow, pyoidn
$PY $F/patterns.py $OUT/common                                         # once: wood, tiles, cloth and so on as small grey pictures
$PY $F/shots.py look lit.blend $OUT/common/look.bin                    # once: how the film turns light into screen colours

OPEN=1 $PY tour3d/build_apt.py a save a.blend                          # OPEN=1: bathroom doors stand open. Rooftop: OPEN=1 build_roof.py save roof.blend
$PY $F/floor.py a.blend a a                                            # a_floor.npz, a_points.json. Rooftop: GAP=7.5
TEXELS=15 $PY $W/bake.py charts a.blend a_points.json work.blend       # B: 13, C: 12, rooftop: 6
$PY $W/bake.py mask  work.blend work_inside.npy
ROUND1=48 ROUND2=96 $PY $W/bake.py light work.blend light.exr          # 25 to 40 minutes on 4 CPU cores
$PY $W/bake.py film  work.blend light.exr lit.blend
$PY $F/shots.py sky   lit.blend a shots/sky.exr                        # the apartments share one
$PY $F/shots.py rooms lit.blend a a_floor.npz shots/rooms
$PY $F/shots.py map   lit.blend a shots/map.png 20                     # rooftop: 9
$PY $F/export.py lit.blend work_pieces.npz light.exr a geo.npz
$PY $F/plants.py lit.blend plants.npz                                  # rooftop only
$PY $F/pack.py geo.npz a_floor.npz shots a $OUT/type-a                 # rooftop: plants.npz at the end
node $W/manifest.mjs                                                   # tells the website: sizes for the button and the progress bar, and a new version in every address
node $F/check_walls.mjs type-a                                         # nobody can walk through a wall, every room can be reached
node $F/check_sees.mjs type-a                                          # apartments only: rooms that are left out because nobody can see them really cannot be seen
node $F/check_walk.mjs http://localhost:3000 type-a                    # like a visitor on a laptop and on a phone: keys, joysticks, map, jumps, ways out, what is loaded when (the website has to run)
```
Every script says at its top what its files mean.

## Differences from the film
- The bathrooms can be entered. Their fittings are arranged by us (`../../bath.py`); only their sizes are on the plan.
- The padel court has a second gate on the garden side, so that one can walk in and out.
- Reflections are simpler: each room has one small all-round picture, mirrors are real. Floors and lamps therefore shine a little differently.

## Not tested
A real phone, Safari and a real graphics card. The checks run in Chromium without one, which also means that the speed could not be measured.

Everything says "Artist's impression". What is assumed is listed in `../README.md`.
