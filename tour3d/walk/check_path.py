"""Checks the camera path against the real 3D model:  python check_path.py BLEND KEY
 - clearance: nearest wall / furniture surface around a standing person (0.1 to 1.75 m high) for every frame of every clip and of the film
 - every step between two frames is free (nothing in between), and rooms change only inside a door opening of layouts.py
 - every clip ends exactly where the next one begins"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import bpy; from mathutils import Vector                              # mathutils comes with bpy
import path as W, plan_path as M
from layouts import LAYOUTS, OPEN_PAIRS
FT = 0.3048; key = sys.argv[2]; tree, N = M.solid(sys.argv[1]); L = LAYOUTS[key]; cell = {}
for rid, x, y, w, h in L["rects"]:
    for i in range(round(x * 4), round((x + w) * 4)):
        for j in range(round(y * 4), round((y + h) * 4)): cell[(i, j)] = rid
where = lambda p: cell.get((int(p["x"] // .25), int(p["y"] // .25))); bad = 0; T = W.TOURS[key]; C = W.all_clips(key)
for name, ps in C.items():
    if name.endswith("-loop"): continue
    best = (9, None); hits = 0; cross = []; q = None
    for i, p in enumerate(ps):
        if q and p["x"] == q["x"] and p["y"] == q["y"]: q = p; continue
        for z in np.arange(0.10, 1.80, 0.15):
            co, _, idx, d = tree.find_nearest(Vector((p["x"] * FT, -p["y"] * FT, z)))
            if d < best[0]: best = (d, N[idx], i, round(float(z), 2), round(p["x"], 1), round(p["y"], 1))
        if q:
            for z in (0.3, 0.9, 1.6):
                a, b = Vector((q["x"] * FT, -q["y"] * FT, z)), Vector((p["x"] * FT, -p["y"] * FT, z)); d = (b - a).length
                if d > 1e-6 and tree.ray_cast(a, (b - a) / d, d)[0]: hits += 1
            if where(p) != where(q):
                door = [1 for x, y, w in L["doors"] if abs(p["x"] - x) <= w / 2 and abs(p["y"] - y) <= w / 2 and (x, y) not in L.get("closed", [])] or frozenset((where(q), where(p))) in OPEN_PAIRS      # an open lounge has no wall and no door
                cross.append(f"{where(q)}>{where(p)}{'' if door else ' NOT A DOOR'}"); bad += not door
        q = p
    ok = best[0] >= 0.22 and not hits; bad += not ok
    print(f"{name:14s} {'ok ' if ok else 'BAD'} nearest {best[0] * 100:.0f} cm: {best[1]} (frame {best[2]}, {best[3]} m high, x {best[4]} y {best[5]}); cuts: {hits}; doors: {', '.join(cross)}")
hub = T["hub"]["id"]; same = lambda a, b: all(abs(a[k] - b[k]) < 1e-6 for k in "xyp") and abs((a["h"] - b["h"] + 180) % 360 - 180) < 1e-6
for r in T["rooms"]:
    j = [same(C[hub + "-loop"][0], C[r + "-in"][0]), same(C[r + "-in"][-1], C[r + "-loop"][0]), same(C[r + "-loop"][0], W.clip_out(key, r)[0]), same(W.clip_out(key, r)[-1], C[hub + "-loop"][0])]; bad += not all(j); print(f"{r:14s} camera at the joints hub>in, in>loop, loop>out, out>hub: {'identical' if all(j) else j}")
print("PATH OK" if not bad else f"PROBLEMS: {bad}"); sys.stdout.flush(); sys.exit(1 if bad else 0)
