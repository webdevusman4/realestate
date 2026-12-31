# Filmed walk (footage, not a live 3D scene)

The camera moves through the furnished apartment at eye level and the visitor watches. Played by `tour-player.js`, which is the owner's file and is used unchanged.
Nothing in this folder is used by the live website.

## Status
1. **Rough path, Type A, lounge to Bedroom 3 and back: `step1/`** (waiting for approval).
2. Full quality of the same clips + test page: not started.
3. Other rooms, the tour film, Types B and C, outdoor areas: not started.

## How it works
- `path.py`: the camera path. One standing point ("hub") in the lounge serves all rooms. Eye height 1.6 m, 24 mm lens, 30 fps. Soft start and stop, turning speed limited to about 35 degrees per second.
- `check_path.py`: tests every frame of every path against the 3D model: distance to the nearest surface, nothing cut through, walls crossed only inside a door opening.
- `render.py`: `prep` makes a fast copy of the scene, `poses` renders the walking frames, `pano` renders one wide picture per standing point. A "look around" loop is cut out of that wide picture, so it is seamless and free of flicker.
- `clips.py`: loops, joints, encoding, and the script that compares the last frame of each clip with the first frame of the next.
- `make_rough.py`, `topview.py`, `pathmap.py`: the review film with its small map, and the path drawing.

`<room>-out` uses the same camera positions as `<room>-in`, backwards: the camera backs out while still facing the room. Turning around twice inside five seconds would be a fast turn.

## Rebuild step 1
```bash
python build_apt.py a save a.blend && python walk/render.py prep a.blend a_fast.blend && python walk/check_path.py a.blend a
```
Then `render.py pano` for the two loops, `render.py poses` for the walk, `topview.py`, and `make_rough.py`.

## Changes to the Type A model made for the walk
Checked opening by opening against the printed plan (`public/plans/type-a.jpg`):
- Moved to where the plan draws them: Bedroom 2 opening, terrace opening, Bath 4 door (it is off the drawing room, not the lounge), drawing room opening, entrance.
- The lounge now ends at the glazing between Bath 4 and Bath 3; the extra piece behind it was a mistake.
- Beds, wardrobes, sofas, kitchen counter and coffee tables stand where the plan draws them. Differences:
  - the dining table has 6 chairs (8 on the plan) and stands about 2 ft further left, so there is room to walk to the bedrooms;
  - the small second cupboard drawn in each bedroom is left out;
  - fridge, lounge console, lamps, pictures and some plants are additions.
- Bath 1 and Bath 2 have **no door on the printed plan**. The model has a shut door from Bedroom 1 and Bedroom 2: an assumption, ask the architect.
- Fixed: black lines in the ceiling, black gaps in the wood floor, a basin that stuck through a wall, plants made of green balls, the dark band on the horizon.
- The view outside the windows is an invented hazy skyline, not the real view.

The dollhouse and 360 media on the website were rendered **before** these changes, so they still show the older furniture positions.
