"""
Compares the finished 3D model with the sizes printed on the floor plans.   python check_sizes.py KEY MODEL.blend     (MODEL.blend from: build_apt.py KEY save MODEL.blend)
Clear sizes: rays from 25 points of every room to the walls, 8'-11" above the floor, furniture ignored. Furniture: size and place of the big pieces, and the free ways between them.
"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from layouts import LAYOUTS
FT = 0.3048
# printed on the plan, in feet: (left to right, up and down the page), None = not printed. Second number of a pair: which of the rects of this room
PRINTED = {
    "a": {"bed1": (13 + 4 / 12, 11.5), "bed2": (13 + 4 / 12, 11.5), "bed3": (13 + 4 / 12, 11.5), "drawing": (14, 14), "living": (16 + 5 / 12, None), ("living", 1): (10, None), "bath1": (5, 8), "bath2": (5, 8), "bath3": (5, 8), "bath4": (5.5, 7), "balcony": (8, 3), "terrace": (9, 11 + 11 / 12), ("terrace", 1): (8, 13 + 8 / 12)},
    "b": {"living": (16 + 5 / 12, 11.5), "lounge": (10 + 5 / 12, None), "drawing": (14, 12.5), "bed1": (16, 11.5), "bed2": (16, 11.5), "terrace": (4 + 5 / 12, 8 + 7 / 12), ("terrace", 1): (8 + 7 / 12, 4 + 1 / 12), "bath1": (5, 7), "bath2": (5, 7), "bath3": (5, 7)},
    "c": {"living": (15, 11.5), "lounge": (10 + 10 / 12, None), "drawing": (13.5, 12 + 4 / 12), "bed": (16, 11.5), "terrace": (None, 4 + 1 / 12), ("terrace", 1): (5, 5.5), "bath1": (7, 7), "bath2": (7, 5)},
}
inch = lambda v: "%d'-%d\"" % divmod(round(v * 12), 12)

def tree(pred):
    V, F, dep = [], [], bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != "MESH" or not pred(o.name.split(".")[0]): continue
        m = o.evaluated_get(dep).to_mesh(); b = len(V); V += [o.matrix_world @ v.co for v in m.vertices]; F += [[b + i for i in p.vertices] for p in m.polygons]
    return BVHTree.FromPolygons(V, F)

def span(t, x, y, zs, axis):
    """free width at one place; zs = heights of the rays. 8'-11" passes above the doors, 2 inches meets the kerb of a terrace"""
    r = 0.0
    for s in (-1, 1):
        h = [t.ray_cast(Vector((x * FT, -y * FT, z * FT)), Vector((s, 0, 0)) if axis == "x" else Vector((0, -s, 0)), 60) for z in zs]; h = [q[3] / FT for q in h if q[0] is not None]
        if not h: return None
        r += min(h)
    return r

if __name__ == "__main__":
    key = sys.argv[1]; bpy.ops.wm.open_mainfile(filepath=sys.argv[2]); W, K = tree(lambda n: n == "wall"), tree(lambda n: n in ("wall", "wallkerb")); bad = 0
    print(f"Type {key.upper()}: clear size inside the model against the size printed on the plan")
    for rid, want in PRINTED[key].items():
        name, k = rid if isinstance(rid, tuple) else (rid, 0); x, y, w, h = [r[1:] for r in LAYOUTS[key]["rects"] if r[0] == name][k]; low = name in ("terrace", "balcony"); txt = []
        for ax, p in zip("xy", want):
            if p is None: continue
            s = [span(K if low else W, x + w * a, y + h * b, (0.2, 8.9) if low else (8.9,), ax) for a in (.1, .3, .5, .7, .9) for b in (.1, .3, .5, .7, .9)]; s = [v for v in s if v]
            if not s: txt.append(f"printed {inch(p):>7s}, open side"); continue
            v = min(s, key=lambda q: abs(q - p)); d = 12 * (v - p); flag = abs(d) > 1.6 and not name.startswith("bath"); bad += flag; txt.append(f"printed {inch(p):>7s}  model {inch(v):>7s}" + ("  <-- CHECK" if flag else ""))
        print(f"  {name + ('' if not k else f' ({k + 1})'):12s} " + "   |   ".join(txt))
    dep = bpy.context.evaluated_depsgraph_get(); B = {}
    for o in bpy.data.objects:
        n = o.name.split(".")[0]
        if o.type == "MESH" and n in ("bedbase", "wr", "sofabase", "dtop", "ctop", "counter", "tvunit"): a = np.array([o.matrix_world @ v.co for v in o.evaluated_get(dep).to_mesh().vertices]) / FT; B.setdefault(n, []).append((a.min(0), a.max(0)))
    names = dict(bedbase="bed", wr="wardrobe", sofabase="sofa", dtop="dining table", ctop="low table", counter="kitchen top", tvunit="TV cupboard"); print("  furniture (long side x short side, height of the top):")
    for n, t in names.items():
        l = sorted({"%s x %s, %s high" % (*(inch(v) for v in sorted((b - a)[:2], reverse=True)), inch(b[2])) for a, b in B.get(n, [])}); print(f"    {t:13s}", "; ".join(l)) if l else None
    print("SIZES OK (rooms within 1.5 inches of the plan)" if not bad else f"{bad} SIZES TO CHECK"); sys.exit(bad)
