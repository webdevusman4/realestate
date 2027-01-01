"""
Measures the finished rooftop model.   python check_roof.py ROOF.blend
There is no roof drawing, so nothing can be compared with a plan. Compared with: the sizes a padel court must have (rules of the International Padel Federation), common sizes of benches and railings,
and the way the whole roof is divided (see build_roof.py).
"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import build_roof as B
FT = 0.3048; bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); dep = bpy.context.evaluated_depsgraph_get(); names = lambda o: o.name.split(".")[0]; bad = 0

def pts(*n): return [np.array([o.matrix_world @ v.co for v in o.evaluated_get(dep).to_mesh().vertices]) for o in bpy.data.objects if o.type == "MESH" and names(o) in n]
def tree(*n):
    V, F = [], []
    for o in bpy.data.objects:
        if o.type == "MESH" and names(o) in n: m = o.evaluated_get(dep).to_mesh(); b = len(V); V += [o.matrix_world @ v.co for v in m.vertices]; F += [[b + i for i in p.vertices] for p in m.polygons]
    return BVHTree.FromPolygons(V, F)
def free(t, x, y, z, d):
    """free way through a point (metres) to both sides"""
    return sum((t.ray_cast(Vector((x, y, z)), Vector(d) * s, 60)[3] or 60) for s in (-1, 1))
def say(what, v, want, lo, hi, unit="m"):
    global bad; ok = lo - 1e-3 <= v <= hi + 1e-3; bad += not ok; print(f"  {what:58s} {v:6.2f} {unit}   {want}" + ("" if ok else "   <-- CHECK"))

x0, y0, x1, y1 = B.COURT; cx, cy = (x0 + x1) / 2 * FT, -(y0 + y1) / 2 * FT; g, n = tree("courtglass", "courtmesh"), pts("netband"); allnet = np.concatenate(n); print("padel court (rules: 10 x 20 m between the walls, 0.5 % either way)")
say("width between the walls", free(g, cx, cy + 5, 1.0, (1, 0, 0)), "10 m", 9.95, 10.05); say("length between the walls", free(g, cx + 1.1, cy, 1.0, (0, 1, 0)), "20 m", 19.9, 20.1)
mid = allnet[abs(allnet[:, 0] - cx) < 0.3][:, 2].max(); end = allnet[(allnet[:, 0] < allnet[:, 0].min() + 0.3)][:, 2].max(); f = np.concatenate(pts("courtfloor", "floor")); say("height of the net in the middle", mid - 0.07 * FT, "0.88 m", 0.87, 0.89); say("height of the net at the posts", end - 0.07 * FT, "0.92 m at most", 0.90, 0.925)
G = np.concatenate(pts("courtglass")); H = np.concatenate(pts("courtmesh")); say("height of the glass", G[:, 2].max(), "3 m", 2.98, 3.02); say("height of the end walls with the mesh", H[:, 2].max(), "4 m", 3.98, 4.02)
gate = tree("courtpost", "courtglass", "courtmesh", "courtbar"); say("free width of the gate", free(gate, (x1 + .15) * FT, -(B.GATE[0] + B.GATE[1]) / 2 * FT, 1.0, (0, 1, 0)), "at least 1.05 m", 1.05, 1.4)
print("jogging track"); P, L = B.track_line(0.5); lap = float(np.asarray(L).ravel()[-1]) * FT; say("width", 2 * B.HALF * FT, "two narrow lanes", 1.5, 2.5); say("one lap in the middle of the track", lap, "", 120, 160)
from scipy.spatial import cKDTree
line, side, leaf = cKDTree(B.track_line(0.05)[0]), (99.0, ""), 99.0                      # is the track free? Nothing beside it closer than a hand, no leaf lower than a head
for o in bpy.data.objects:
    if o.type != "MESH" or names(o) in ("floor", "grass") or not len(o.data.vertices): continue
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", v); m = np.array(o.matrix_world); v = (v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]) / FT
    if len(v) < 400: e = np.array([x.vertices for x in o.data.edges]); a, b = v[e[:, 0]], v[e[:, 1]]; n = max(2, int(np.linalg.norm(a - b, axis=1).max() / .4)); v = np.concatenate([a + (b - a) * t for t in np.linspace(0, 1, n)])      # long boxes: look along their edges too
    v = v[(v[:, 2] > .3) & (v[:, 2] < 14)]
    if len(v): d = line.query(v[:, :2] * (1, -1))[0] - B.HALF; low = v[:, 2] < 2.0 / FT; side = min(side, (d[low].min(), names(o))) if low.any() else side; leaf = min(leaf, v[d < 0][:, 2].min()) if (d < 0).any() else leaf
say(f"free space beside the track (nearest: {side[1]})", side[0] * FT, "at least 0.10 m", 0.10, 9); say("lowest leaf over the track", leaf * FT, "at least 2.0 m", 2.0, 99)
print("areas (proposal, there is no roof drawing)")
def box(mat, near):
    """outer size (feet) of the flat area with this material that lies around the point `near` (plan feet)"""
    best = None
    for o in bpy.data.objects:
        if o.type == "MESH" and names(o) == "floor" and o.data.materials and o.data.materials[0].name.startswith(mat): q = np.array([o.matrix_world @ v.co for v in o.data.vertices])[:, :2] / FT; lo, hi = q.min(0), q.max(0); best = (hi - lo) if lo[0] < near[0] < hi[0] and -hi[1] < near[1] < -lo[1] else best
    return best
for what, mat, near in (("children's play area, soft floor", "rubbersand", (130, 32)), ("sitting area of the garden under the pergola", "deckwood", (77, 16)), ("sitting area for parents under the pergola", "deckwood", (131, 70))): w, d = box(mat, near); print(f"  {what:58s} {w:6.1f} x {d:.1f} ft")
print("everywhere"); R = pts("railtop"); top = min(a[:, 2].max() for a in R) if R else 0; say("top of the railing above the floor, lowest place", top, "at least 1.07 m (3'-6\")", 1.07, 1.6)
print(f"  two towers of {B.T1[1] - B.T1[0]:.0f} ft and {B.T2[1] - B.T2[0]:.0f} ft with {B.MID[1] - B.MID[0]:.0f} ft between them, together {B.T2[1]:.0f} ft; depth {B.Y1 - B.Y0:.0f} ft: ESTIMATE, no roof drawing"); print("ROOF SIZES OK" if not bad else f"{bad} TO CHECK"); sys.exit(bad)
