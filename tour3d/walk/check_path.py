"""Checks the camera path against the real 3D model:  python check_path.py BLEND KEY [room ...]
 - clearance: nearest wall / furniture surface around a standing person (0.1 to 1.75 m high) for every frame
 - every step between two frames is free (nothing in between), and walls are crossed only inside a door opening of layouts.py"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import path as W
from layouts import LAYOUTS
FT, WALK = 0.3048, ("floor", "ceil", "rug", "cove", "city", "dlglow")
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); key = sys.argv[2]; dg = bpy.context.evaluated_depsgraph_get(); V, F, N = [], [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.name.split(".")[0] in WALK: continue
    e = o.evaluated_get(dg); m = e.to_mesh(); k = len(V); V += [o.matrix_world @ v.co for v in m.vertices]; F += [[k + i for i in p.vertices] for p in m.polygons]; N += [o.name.split(".")[0]] * len(m.polygons); e.to_mesh_clear()
tree = BVHTree.FromPolygons(V, F); L = LAYOUTS[key]; cell = {}
for rid, x, y, w, h in L["rects"]:
    for i in range(round(x * 4), round((x + w) * 4)):
        for j in range(round(y * 4), round((y + h) * 4)): cell[(i, j)] = rid
where = lambda p: cell.get((int(p["x"] // .25), int(p["y"] // .25)))
bad = 0; T = W.TOURS[key]
for room in sys.argv[3:] or T["rooms"]:
    ps = W.clip_in(key, room); best = (9, None); hits = 0; cross = []
    for i, p in enumerate(ps):
        for z in np.arange(0.10, 1.80, 0.15):
            co, _, idx, d = tree.find_nearest(Vector((p["x"] * FT, -p["y"] * FT, z)))
            if d < best[0]: best = (d, N[idx], i, round(z, 2), round(p["x"], 1), round(p["y"], 1))
        if i:
            q = ps[i - 1]
            for z in (0.3, 0.9, 1.6):
                a, b = Vector((q["x"] * FT, -q["y"] * FT, z)), Vector((p["x"] * FT, -p["y"] * FT, z)); d = (b - a).length
                if d > 1e-6 and tree.ray_cast(a, (b - a) / d, d)[0]: hits += 1
            if where(p) != where(q):
                door = [(x, y, w) for x, y, w in L["doors"] if abs(p["x"] - x) <= w / 2 and abs(p["y"] - y) <= w / 2]; cross.append(f"{where(q)} -> {where(p)} at ({p['x']:.1f}, {p['y']:.1f}) {'through door' if door else 'NOT A DOOR'}"); bad += not door
    ok = best[0] >= 0.22 and not hits; bad += not ok
    print(f"{room:10s} {'ok ' if ok else 'BAD'} closest thing {best[0] * 100:.0f} cm: {best[1]} (frame {best[2]}, {best[3]} m high, x {best[4]} y {best[5]}); surfaces cut: {hits}; {'; '.join(cross)}")
print("PATH OK" if not bad else f"PROBLEMS: {bad}"); sys.stdout.flush(); sys.exit(1 if bad else 0)
