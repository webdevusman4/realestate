"""
Finds the camera paths in the real 3D model:  python plan_path.py BLEND KEY
 1. measures, on a grid over the floor, how far the nearest wall or piece of furniture is from a standing person (0.1 to 1.8 m high)
 2. shortest way between two standing points that keeps its distance; walls and shut doors are solid, so it can only go through open doorways
 3. straightens the way into one smooth curve
Standing points and stops are in path.py (TOURS). Result: paths/KEY.json, read by path.py.
"""
import sys, os, json, heapq; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
from scipy.ndimage import map_coordinates
FT, STEP, NEED, LIKE = 0.3048, 0.125, 0.29, 0.55       # grid step in feet; needed and preferred clearance in metres
WALK = ("floor", "ceil", "rug", "cove", "city", "dlglow", "undercab", "grass", "sail")

def solid(blend):
    import bpy; from mathutils import Vector; from mathutils.bvhtree import BVHTree; bpy.ops.wm.open_mainfile(filepath=blend); dg = bpy.context.evaluated_depsgraph_get(); V, F, N = [], [], []
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.name.split(".")[0] in WALK: continue
        if o.get("keep"):                                            # plants: many linked copies with thousands of leaves, every sixth leaf is enough
            import numpy as np; me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); w = np.array(o.matrix_world); v = v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; f = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", f); f = f.reshape(len(me.polygons), -1)[::6]; k = len(V); u, i = np.unique(f, return_inverse=True); V += [Vector(q) for q in v[u].tolist()]; F += (i.reshape(f.shape) + k).tolist(); N += [o.name.split(".")[0]] * len(f); continue
        e = o.evaluated_get(dg); m = e.to_mesh(); k = len(V); V += [o.matrix_world @ v.co for v in m.vertices]; F += [[k + i for i in p.vertices] for p in m.polygons]; N += [o.name.split(".")[0]] * len(m.polygons); e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), N

def clearance(tree, rects):
    from mathutils import Vector; x0, y0 = min(r[1] for r in rects), min(r[2] for r in rects); x1, y1 = max(r[1] + r[3] for r in rects), max(r[2] + r[4] for r in rects); xs, ys = np.arange(x0, x1 + STEP, STEP), np.arange(y0, y1 + STEP, STEP); C = np.zeros((len(ys), len(xs)))
    inside = lambda x, y: any(r[1] <= x <= r[1] + r[3] and r[2] <= y <= r[2] + r[4] for r in rects)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            if not inside(x, y): continue
            d = 1.2
            for z in (0.12, 0.35, 0.6, 0.85, 1.1, 1.4, 1.7): d = min(d, tree.find_nearest(Vector((x * FT, -y * FT, z)), d)[3] or d)
            C[j, i] = d
    return C, x0, y0

class Floor:
    def __init__(s, C, x0, y0): s.C, s.x0, s.y0 = C, x0, y0
    def at(s, P): P = np.asarray(P, float); return map_coordinates(s.C, [(P[:, 1] - s.y0) / STEP, (P[:, 0] - s.x0) / STEP], order=1, mode="constant")
    def way(s, a, b):
        """cheapest way over the grid; closer than NEED is forbidden, closer than LIKE costs more"""
        ny, nx = s.C.shape; idx = lambda p: (round((p[1] - s.y0) / STEP), round((p[0] - s.x0) / STEP)); A, B = idx(a), idx(b); best = {A: 0.0}; prev = {}; q = [(0.0, A)]
        while q:
            d, u = heapq.heappop(q)
            if u == B: break
            if d > best[u]: continue
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    v = (u[0] + dj, u[1] + di)
                    if v == u or not (0 <= v[0] < ny and 0 <= v[1] < nx) or s.C[v] < NEED: continue
                    e = d + np.hypot(di, dj) * STEP * (1 + 5.0 * max(0, LIKE - s.C[v]) / LIKE)
                    if e < best.get(v, 1e9): best[v] = e; prev[v] = u; heapq.heappush(q, (e, v))
        if B not in best: raise SystemExit(f"no way from {a} to {b}: clearance there {s.at([a, b]).round(2)} m")
        p = [B]
        while p[-1] != A: p.append(prev[p[-1]])
        return np.array([(s.x0 + i * STEP, s.y0 + j * STEP) for j, i in p[::-1]])
    def smooth(s, P, a, b, n=61, rounds=3000):
        """pulls the way tight like a springy wire that is pushed off walls and furniture; the ends stay where they are"""
        even = lambda X: (lambda l: np.stack([np.interp(np.linspace(0, l[-1], n), l, X[:, 0]), np.interp(np.linspace(0, l[-1], n), l, X[:, 1])], 1))(np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))])
        X = even(P); X[0], X[-1] = a, b; D = np.zeros((n, n)); i = np.arange(1, n - 1); D[i, i - 1] = D[i, i + 1] = 1; D[i, i] = -2; A = np.eye(n) + 0.5 * (-D * 0.4) + 0.5 * (D.T @ D) * 6.0; A[0] = A[-1] = 0; A[0, 0] = A[-1, -1] = 1; inv = np.linalg.inv(A); e = 0.1
        for k in range(rounds):
            c = s.at(X); g = np.stack([s.at(X + (e, 0)) - s.at(X - (e, 0)), s.at(X + (0, e)) - s.at(X - (0, e))], 1) / (2 * e); push = np.clip(0.46 - c, 0, 0.2)[:, None] * g * 1.2; push[0] = push[-1] = 0; X = inv @ (X + push)
            if k % 50 == 49: X = even(X)
        return X

if __name__ == "__main__":
    from layouts import LAYOUTS; import path as W
    blend, key = sys.argv[1:3]; T = W.TOURS[key]; STEP = 0.25 if key == "roof" else STEP; tree, _ = solid(blend); f = Floor(*clearance(tree, LAYOUTS[key]["rects"])); out = {}
    for name, a, b in W.legs(key):
        a, b = np.array(a, float), np.array(b, float); X = f.smooth(f.way(a, b), a, b); out[name] = [[round(float(x), 3), round(float(y), 3)] for x, y in X]; L = np.linalg.norm(np.diff(X, axis=0), axis=1).sum() * FT
        print(f"{name:28s} {L:5.2f} m, nearest thing {f.at(X).min() * 100:.0f} cm (standing points {f.at([a])[0] * 100:.0f} / {f.at([b])[0] * 100:.0f} cm)", flush=True)
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "paths"), exist_ok=True); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "paths", key + ".json"), "w"))
