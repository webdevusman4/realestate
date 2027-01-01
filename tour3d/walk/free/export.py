"""
Takes the finished, lit scene out of Blender as plain arrays:  python export.py LIT.blend WORK_pieces.npz LIGHT.exr KEY OUT.npz
  corners   one row per triangle corner: place, normal, place in the light picture, own picture coordinates, brightness step of its flat piece
  materials what the browser needs to paint them: kind of pattern, two colours, scale, shine (from the node trees, so nothing is typed twice)
  light     the light picture, every flat piece divided by its own brightest texel (8 bits are enough then), 2 = square root coded
pack.py turns this into the small files for the web.
"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import numpy as np, bpy, math
import bake as B
from layouts import LAYOUTS
FT = 0.3048
KINDS = dict(plain=0, wood=1, plank=2, tile=3, check=4, brick=5, cloth=6, spots=7, picture=8, glow=9, shade=10, mirror=11, glass=12, speckle=13, pavers=14, sail=15, wire=16)
GRAINY = ("track", "courtturf", "lawn", "soilbed", "renderwhite", "rendersand", "concrete")
get = B.get; name0 = B.name0

def ramp(m):
    r = next(n for n in m.node_tree.nodes if n.type == "VALTORGB"); return [(e.position, tuple(e.color[:3])) for e in r.color_ramp.elements]
def node(m, t, k=0): return [n for n in m.node_tree.nodes if n.type == t][k]
def noise(m):
    """scale and detail of the noise that feeds the colour ramp"""
    n = next(n for n in m.node_tree.nodes if n.type == "TEX_NOISE"); return n.inputs["Scale"].default_value, n.inputs["Detail"].default_value

def material(m, pics):
    """-> dict(kind, c1, c2, p = four numbers for the pattern, f0, rough, metal, glow)"""
    nm = name0(m); b = m.node_tree.nodes.get("Principled BSDF"); d = dict(name=m.name, kind="plain", c1=(0.8,) * 3, c2=(0.8,) * 3, p=(0, 0, 0, 0), f0=0.0, rough=0.5, metal=0, glow=0.0)
    s = next((v for q, v in B.SHINE.items() if nm.startswith(q)), None)
    if s: d.update(f0=s[0], rough=s[1], metal=int(nm in B.METAL))
    if nm == "railglass": return dict(d, kind="glass")
    if nm in ("mesh", "netmesh"): n = [x for x in m.node_tree.nodes if x.type == "MATH"]; pitch = 2 * next(x for x in n if x.operation == "PINGPONG").inputs[1].default_value; thick = next(x for x in n if x.operation == "MAXIMUM" and not x.inputs[1].is_linked and 0.001 < x.inputs[1].default_value < 0.02).inputs[1].default_value; c = tuple(next(x for x in m.node_tree.nodes if x.type == "EMISSION").inputs[0].default_value[:3]); return dict(d, kind="wire", c1=c, c2=c, p=(pitch, thick, 0, 0))
    if nm == "mirror": return dict(d, kind="mirror", c1=tuple(b.inputs["Base Color"].default_value[:3]))
    if nm in ("dlglow", "cove", "undercab"): return dict(d, kind="glow", c1=tuple(b.inputs["Emission Color"].default_value[:3]), glow=6.0 if nm == "dlglow" else 12.0 if nm == "cove" else float(b.inputs["Emission Strength"].default_value))
    if nm == "lampglow": r = ramp(m); return dict(d, kind="shade", c1=r[0][1], c2=r[1][1], glow=5.0)
    c = b.inputs["Base Color"]
    if nm.startswith("sailcloth"): v = tuple(c.default_value[:3]); return dict(d, kind="sail", c1=v, c2=v, p=(0.55, 0, 0, 0))
    if not c.is_linked: v = tuple(c.default_value[:3]); return dict(d, c1=v, c2=v)
    types = [n.type for n in m.node_tree.nodes]
    if nm == "paving": r = node(m, "TEX_BRICK"); return dict(d, kind="pavers", c1=tuple(r.inputs["Color1"].default_value[:3]), c2=tuple(r.inputs["Color2"].default_value[:3]), p=tuple(r.inputs[q].default_value for q in ("Brick Width", "Row Height", "Mortar Size")) + (r.offset,))
    if nm in GRAINY or nm.startswith("rubber"):                     # rubber, turf, plaster: fine grain, and large soft patches on top
        r = [n for n in m.node_tree.nodes if n.type == "VALTORGB"]; fine = next(x for x in r if abs(x.color_ramp.elements[0].position - 0.34) < 1e-3).color_ramp.elements; big = [x.color_ramp.elements for x in r if abs(x.color_ramp.elements[0].position - 0.30) < 1e-3]; sc = max(x.inputs["Scale"].default_value for x in m.node_tree.nodes if x.type == "TEX_NOISE"); return dict(d, kind="speckle", c1=tuple(fine[1].color[:3]), c2=tuple(fine[0].color[:3]), p=(sc, 1 - big[0][0].color[0] if big else 0.0, float(nm == "lawn"), 0))
    img = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and not n.image.name.startswith("light") and n.image.size[0] < 4000 and n.image.name != "lm"]
    if img:
        i = img[0].image; a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); pics[nm] = (np.clip(a.reshape(i.size[1], i.size[0], 4)[::-1, :, :3], 0, 1) * 255 + 0.5).astype(np.uint8); return dict(d, kind="picture", pic=nm)
    if "TEX_CHECKER" in types:
        k = node(m, "TEX_CHECKER"); r = node(m, "TEX_BRICK"); return dict(d, kind="check", c1=tuple(k.inputs["Color1"].default_value[:3]), c2=tuple(k.inputs["Color2"].default_value[:3]), p=(1 / node(m, "MAPPING").inputs["Scale"].default_value[0], r.inputs["Mortar Size"].default_value, 0, 0))
    if "TEX_BRICK" in types:
        r = node(m, "TEX_BRICK"); c1, c2, mo = (tuple(r.inputs[q].default_value[:3]) for q in ("Color1", "Color2", "Mortar")); dark = float(np.mean(np.array(mo) / np.mean([c1, c2], 0)))
        if nm == "facade": return dict(d, kind="brick", c1=c1, c2=c2, p=(r.inputs["Brick Width"].default_value, r.inputs["Row Height"].default_value, dark, 0))
        mp = [n for n in m.node_tree.nodes if n.type == "MAPPING"]
        if "MIX" in types and abs(r.inputs["Brick Width"].default_value - 1.0) > 0.01:
            turn = next((n.inputs["Rotation"].default_value[2] for n in mp if abs(n.inputs["Rotation"].default_value[2]) > 0.01), 0.0); k = 1 / next(n.inputs["Scale"].default_value[0] for n in mp if n.inputs["Scale"].default_value[0] == n.inputs["Scale"].default_value[1] and n.inputs["Scale"].default_value[0] > 1.5)
            return dict(d, kind="plank", c1=c1, c2=c2, p=(k * r.inputs["Brick Width"].default_value, k, float(abs(turn) > 0.1), dark))
        return dict(d, kind="tile", c1=c1, c2=c2, p=(1 / mp[0].inputs["Scale"].default_value[0], dark, 0, 0))
    if "TEX_NOISE" in types:
        e = ramp(m); sc, de = noise(m); mp = [n for n in m.node_tree.nodes if n.type == "MAPPING"]
        if mp: k = list(mp[0].inputs["Scale"].default_value); ax = int(np.argmin(k)); return dict(d, kind="wood", c1=e[1][1], c2=e[0][1], p=(ax, max(k) / 26.0, 0, 0))
        return dict(d, kind="cloth" if nm.startswith("cloth") or nm.startswith("weave") else "spots", c1=e[1][1], c2=e[0][1], p=(sc, e[0][0], e[-1][0], de))
    raise SystemExit(f"no recipe for material {m.name}: {types}")

def corners(o):
    me = o.data; me.calc_loop_triangles(); nT = len(me.loop_triangles); tl = np.empty(nT * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tm = np.empty(nT, np.int32); me.loop_triangles.foreach_get("material_index", tm); w = np.array(o.matrix_world)
    vi = get(me.loops, "vertex_index", np.int32)[tl]; co = get(me.vertices, "co", np.float32, 3) @ w[:3, :3].T.astype(np.float32) + w[:3, 3].astype(np.float32); cn = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)[tl] @ np.linalg.inv(w[:3, :3]).astype(np.float32); cn /= np.maximum(1e-9, np.linalg.norm(cn, axis=1, keepdims=True))
    uv = lambda n: get(me.uv_layers[n].data, "uv", np.float32, 2)[tl] if n in me.uv_layers else np.zeros((len(tl), 2), np.float32)
    tp = np.empty(nT, np.int32); me.loop_triangles.foreach_get("polygon_index", tp); l = uv("lm"); q = l.reshape(-1, 3, 2); body = B.shut(me)[tp].astype(np.int32); hid = (np.ptp(q, axis=1).max(1) < 1e-7) if o.name.startswith("home") else np.zeros(nT, bool); return co[vi], cn, l, uv("UVMap"), tm, np.where(hid, 2, 1 - body)

def tidy(P, limit=0.002, size=0.0028):
    """rounded edges of a millimetre or two cannot be seen by somebody who walks by, but they are thousands of hair-thin triangles: their corners become one point. Nothing else moves"""
    u, k = np.unique(np.round(P, 5), axis=0, return_inverse=True); k = k.ravel(); t = k.reshape(-1, 3); e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1), axis=0); d = np.linalg.norm(u[e[:, 0]] - u[e[:, 1]], axis=1); m = (d < limit) & (d > 0); e = e[m][np.argsort(d[m])]
    up = list(range(len(u))); lo, hi, n = {}, {}, {}
    def top(i):
        while up[i] != i: up[i] = up[up[i]]; i = up[i]
        return i
    for a, b in e.tolist():
        a, b = top(a), top(b)
        if a == b: continue
        la, ha, lb, hb = lo.get(a, u[a]), hi.get(a, u[a]), lo.get(b, u[b]), hi.get(b, u[b]); l, h = np.minimum(la, lb), np.maximum(ha, hb)
        if ((h - l) ** 2).sum() < size ** 2: up[b] = a; lo[a], hi[a], n[a] = l, h, n.get(a, 1) + n.get(b, 1)
    r = np.array([top(i) for i in range(len(u))]); w = np.zeros((len(u), 3)); np.add.at(w, r, u); c = np.bincount(r, minlength=len(u)); q = (w[r] / c[r][:, None])[k].astype(np.float32); t = r[k].reshape(-1, 3); flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 2] == t[:, 0]); return q, ~flat

FLAT = ("paint", "ceiling", "porcelain", "oak", "oakpale", "stone", "bathtile", "facade", "cove", "skirting", "kerb", "paving", "renderwhite", "rendersand")
def stitch(P, N, L, U, M, S, H, mats):
    """a corner of one triangle in the middle of the side of another: there a picture point can fall between the two and the room behind shines through. Such a side gets a corner at the same place"""
    from scipy.spatial import cKDTree
    names = [m["name"].split(".")[0] for m in mats]; T = P.reshape(-1, 3, 3); mt = M[::3]; new, gone = [], []
    for nm in FLAT:
        t = np.nonzero(np.isin(mt, [i for i, q in enumerate(names) if q == nm]))[0]
        if not len(t): continue
        pts = np.unique(np.round(T[t].reshape(-1, 3), 5), axis=0); tree = cKDTree(pts); more = {}
        for e, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
            a, b = T[t, i].astype(np.float64), T[t, j].astype(np.float64); d = b - a; l = np.linalg.norm(d, axis=1)
            for k in np.nonzero(l > 0.02)[0]:
                c = np.array(tree.query_ball_point((a[k] + b[k]) / 2, l[k] / 2 + 1e-4)); q = pts[c]; u = ((q - a[k]) @ d[k]) / l[k] ** 2; off = np.linalg.norm(q - a[k] - u[:, None] * d[k], axis=1); m = (off < 4e-4) & (u * l[k] > 2e-3) & ((1 - u) * l[k] > 2e-3)
                if m.any(): more.setdefault(t[k], {})[e] = sorted(zip(u[m].tolist(), q[m].tolist()))
        for k, e in more.items():
            at = lambda A, i: A[3 * k + i].astype(np.float64); gone.append(k); ring = []
            for i in range(3):
                j = (i + 1) % 3; ring.append((i, at(P, i), at(N, i), at(L, i), at(U, i))); ring += [(3 + i, np.array(q), *(at(A, i) * (1 - u) + at(A, j) * u for A in (N, L, U))) for u, q in e.get(i, [])]
            todo = [ring]                                            # cut from a corner of the side to the corner opposite, until only triangles are left
            while todo:
                r = todo.pop(); n = len(r)
                if n == 3: new.append((k, r)); continue
                best = max(((i, j) for i in range(n) for j in range(i + 2, n) if (i, j) != (0, n - 1)), key=lambda q: min(slim([r[v][1] for v in range(q[0], q[1] + 1)]), slim([r[v % n][1] for v in range(q[1], q[0] + n + 1)])))
                todo += [r[best[0]:best[1] + 1], r[best[1]:] + r[:best[0] + 1]]
    keep = np.ones(len(mt), bool); keep[gone] = False; kk = np.repeat(keep, 3); add = [np.array([c[i] for _, r in new for c in r], np.float32).reshape(-1, w) for i, w in ((1, 3), (2, 3), (3, 2), (4, 2))]; src = np.repeat([k for k, _ in new], 3).astype(int) * 3
    print(f"cracks closed: {len(gone)} flat triangles became {len(new)}"); return (*(np.concatenate([A[kk], B]) for A, B in zip((P, N, L, U), add)), *(np.concatenate([A[kk], A[src]]) for A in (M, S, H)))
def slim(p):
    """smallest height of a flat shape given by its corners: 0 when they all lie on one line"""
    p = np.array(p); c = p - p.mean(0); return float(np.linalg.svd(c, compute_uv=False)[1])

def flecks(a, rect, most=45, ratio=3.0):
    """a ray of sun through a gap leaves one small bright dot on a wall, which looks like a fault: dots smaller than a hand get the light around them. Many dots on one piece are real (sun through leaves) and stay"""
    import cv2; c = np.clip(np.log2(np.maximum(a.mean(2), 1e-5)) * 16 + 160, 0, 255).astype(np.uint8); n = 0
    for x, y, w, h in rect:
        if min(w, h) < 24: continue
        t = np.ascontiguousarray(c[y:y + h, x:x + w]); more = t.astype(int) - (cv2.medianBlur(t, 31) if min(w, h) >= 31 else int(np.median(t))); m = (more > 11).astype(np.uint8)
        if not m.any(): continue
        k, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8); found = []
        for j in range(1, k):
            bx, by, bw, bh, size = st[j]; e = np.s_[max(0, by - 9):by + bh + 9, max(0, bx - 9):bx + bw + 9]; spot = lab[e] == j
            if size <= most and bx > 0 and by > 0 and bx + bw < w and by + bh < h and more[e][spot].max() >= 16 * math.log2(ratio): found.append((e, spot))
        if len(found) > 5: continue
        for e, spot in found: old = a[y:y + h, x:x + w][e]; old[:] = B.fill(old.copy(), cv2.dilate(spot.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0); n += 1
    print("small bright dots taken out of the light:", n)

def behind(P, N, H, skip):
    """faces that go into a body and end exactly in its visible surface, right on a joint (the upright sides of two boxes that stand flush): on that line both are equally near, and the hidden one shines through as a row of dots.
    Their end is moved 1.5 mm into the body, where nobody can see it"""
    from mathutils.bvhtree import BVHTree; T = P.reshape(-1, 3, 3).astype(np.float64); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(n, axis=1); n /= np.maximum(ar, 1e-12)[:, None]; n *= np.where((n * N.reshape(-1, 3, 3).mean(1)).sum(1) < 0, -1.0, 1.0)[:, None]
    at = np.nonzero((ar > 2e-5) & (H != 2) & ~skip)[0]; even = (np.abs(N.reshape(-1, 3, 3)[at] @ n[at][:, :, None])[..., 0] > 0.999).all(1); tree = BVHTree.FromPolygons(T[at].reshape(-1, 3).tolist(), np.arange(3 * len(at)).reshape(-1, 3).tolist(), all_triangles=True); near = 3e-4; far = max(1.5e-3, 3 * float(np.ptp(P, axis=0).max()) / 65535)
    def here(p, like): return any((n[at[i]] * like).sum() > 0.94 for _, _, i, _ in tree.find_nearest_range(p.tolist(), near))
    plane = lambda t: tuple(np.round(n[t] * (1 if n[t][np.abs(n[t]).argmax()] > 0 else -1), 2) + 0.0); spot = lambda p: tuple(np.round(p, 4) + 0.0); pull, keep, sides = {}, set(), 0
    def covered(p, d, into, t):
        seen = []
        for _, _, q, _ in tree.find_nearest_range(p.tolist(), near):
            m = n[at[q]]
            if at[q] == t or abs((m * n[t]).sum()) > 0.94 or (into * m).sum() > -0.3 or any((m * v).sum() > 0.94 for v in seen): continue
            seen.append(m); s = np.cross(m, d) * 2e-3
            if here(p + s, m) and here(p - s, m): return True
        return False
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b, c = T[at, i], T[at, j], T[at, 3 - i - j]; d = b - a; l = np.linalg.norm(d, axis=1); d /= np.maximum(l, 1e-9)[:, None]; into = c - a; into -= (into * d).sum(1)[:, None] * d; h = np.linalg.norm(into, axis=1); into /= np.maximum(h, 1e-9)[:, None]
        for k in np.nonzero(even & (l > 0.01) & (h > 5e-4))[0]:
            t = at[k]; ok = all(covered(a[k] + d[k] * (l[k] * u), d[k], into[k], t) for u in (0.5, 0.06, 0.94, 0.28, 0.72)); w = plane(t)
            if ok: sides += 1; [pull.setdefault((spot(p), w), {}).setdefault(tuple(np.round(into[k], 2) + 0.0), into[k] * min(far, 0.4 * h[k])) for p in (a[k], b[k])]
            elif not any(abs((n[at[q]] * n[t]).sum()) > 0.94 and at[q] != t and (into[k] * (T[at[q]].mean(0) - a[k])).sum() < 0 for _, _, q, _ in tree.find_nearest_range((a[k] + d[k] * (l[k] * 0.5)).tolist(), near)): [keep.add((spot(p), w, tuple(np.round(into[k], 2) + 0.0))) for p in (a[k], b[k])]      # a side that can be seen: its ends stay
    out = T.copy(); moved = 0
    for t in at:
        for i in range(3):
            g = pull.get((spot(T[t, i]), plane(t)))
            if g: v = [q for r, q in g.items() if (spot(T[t, i]), plane(t), r) not in keep]; out[t, i] += sum(v, np.zeros(3)); moved += bool(v)
    print(f"hidden sides that ended in a visible surface: {sides}, corners moved: {moved}"); return out.reshape(-1, 3).astype(np.float32)

def through_walls(P, M, mats, rects):
    """which triangles stay: leaves of a pot plant that come out on the other side of a wall go"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    stay = np.ones(len(M) // 3, bool); t = np.nonzero(np.isin(M[::3], [i for i, m in enumerate(mats) if m["name"].startswith("leaf")]))[0]
    if not len(t): return stay
    p = P.reshape(-1, 3, 3)[t].reshape(-1, 3); k = np.unique(np.round(p * 2000).astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3); n = k.max() + 1; g = connected_components(coo_matrix((np.ones(2 * len(k)), (np.r_[k[:, 0], k[:, 0]], np.r_[k[:, 1], k[:, 2]])), shape=(n, n)), directed=False)[1][k[:, 0]]; g3 = np.repeat(g, 3); x, y = p[:, 0] / FT, -p[:, 1] / FT; names = [r[0] for r in rects] + ["outside"]
    def at(x, y, e):
        q = np.full(len(x), len(rects))
        for i, r in enumerate(rects): q[(x > r[1] + e) & (x < r[1] + r[3] - e) & (y > r[2] + e) & (y < r[2] + r[4] - e)] = i
        return q
    home, there = at(np.bincount(g3, weights=x) / np.bincount(g3), np.bincount(g3, weights=y) / np.bincount(g3), 0.0), at(x, y, 0.25); names = np.array(names); bad = np.unique(g3[(there < len(rects)) & (names[there] != names[home[g3]])]); stay[t[np.isin(g, bad)]] = False; print("leaves that stuck out of a wall:", len(bad)); return stay

def unshade(a, rect, P, L, M, mats, rects, reach=0.05):
    """a leaf that goes because it came through a wall (see above) has left its small shadow on the wall, on both sides: that goes too"""
    from mathutils.bvhtree import BVHTree; gone = ~through_walls(P, M, mats, rects)
    if not gone.any(): return
    T = P.reshape(-1, 3, 3).astype(float); uv = L.reshape(-1, 3, 2) * (a.shape[1], a.shape[0]); wall = np.nonzero(np.isin(M[::3], [i for i, m in enumerate(mats) if m["name"].startswith(("paint", "tilewall", "ceiling", "skirting", "facade"))]))[0]; tree = BVHTree.FromPolygons(T[wall].reshape(-1, 3).tolist(), np.arange(3 * len(wall)).reshape(-1, 3).tolist(), all_triangles=True); bad = {}
    for t in T[gone]:
        k = math.ceil(max(np.linalg.norm(t[i] - t[i - 1]) for i in range(3)) / 0.012)
        for w in [(i / k, j / k, 1 - (i + j) / k) for i in range(k + 1) for j in range(k + 1 - i)]:
            for q, _, i, _ in tree.find_nearest_range((np.array(w) @ t).tolist(), 0.02):
                i = wall[i]; e = T[i, 1:] - T[i, 0]; g = np.linalg.lstsq(e.T, np.array(q) - T[i, 0], rcond=None)[0]; x, y = uv[i, 0] + g @ (uv[i, 1:] - uv[i, 0]); px = np.sqrt(abs(np.linalg.det(uv[i, 1:] - uv[i, 0])) / max(np.linalg.norm(np.cross(*e)), 1e-9))
                for j in np.nonzero((rect[:, 0] <= x) & (x < rect[:, 0] + rect[:, 2]) & (rect[:, 1] <= y) & (y < rect[:, 1] + rect[:, 3]))[0]: bad.setdefault(j, set()).add((round(x), round(y), round(px * reach + 1, 1)))
    for j, spots in bad.items():
        x0, y0, w, h = rect[j]; v, u = np.mgrid[y0:y0 + h, x0:x0 + w]; hide = np.zeros((h, w), bool)
        for x, y, r in spots: hide |= (u - x) ** 2 + (v - y) ** 2 < r * r
        if not hide.all(): s = np.s_[y0:y0 + h, x0:x0 + w]; a[s] = np.where(hide[..., None], B.fill(a[s].copy(), ~hide), a[s])
    print("their shadows taken off", len(bad), "surfaces,", sum(len(v) for v in bad.values()), "places, leaves at plan", sorted({tuple(float(v) for v in (t.mean(0)[:2] / FT * (1, -1)).round(1)) for t in T[gone]})[:6])

def main(lit, pieces, exr, key, out):
    bpy.ops.wm.open_mainfile(filepath=lit); scn = bpy.context.scene; mats, pics, P, N, L, U, M, S, H = [], {}, [], [], [], [], [], [], []
    z = np.load(pieces); rect, rows = z["rect"], int(z["rows"]); W = B.SIZE
    im = bpy.data.images.load(os.path.abspath(exr)); im.colorspace_settings.name = "Non-Color"; a = np.empty(W * rows * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(rows, W, 4)[..., :3].copy(); bpy.data.images.remove(im)
    parts = []; R = LAYOUTS[key]["rects"]
    for o in scn.objects:
        if o.type != "MESH" or name0(o) == "city" or o.get("keep") or not len(o.data.polygons): continue          # plants of the roof: plants.py
        base = len(mats); mats += [material(m, pics) for m in o.data.materials]; parts.append((o, base, corners(o)))
    if not scn.get("sun"): flecks(a, rect)
    if key != "roof": unshade(a, rect, *(np.concatenate(v) for v in zip(*((c[0], c[2], np.repeat(c[4] + b, 3)) for _, b, c in parts))), mats, R)
    tall = (rows + 15) // 16 * 16; a = np.pad(a, ((0, tall - rows), (0, 0), (0, 0)), mode="edge"); who = np.zeros((tall, W), np.int32); step = np.full((len(rect) + 1, 2), 128.0); code = np.zeros((tall, W), np.float32); mean = a.mean(2)
    for i, (x, y, w, h) in enumerate(rect):
        t = mean[y:y + h, x:x + w]; who[y:y + h, x:x + w] = i + 1; top = min(float(t.max()), 24.0); k = math.ceil(12 * math.log2(max(top, 1e-3))); low = max(float(t.min()), top / 1024, 1e-4); n = min(255, max(6, math.ceil(k - 12 * math.log2(low)))); step[i + 1] = k + 128, n; code[y:y + h, x:x + w] = np.clip((12 * np.log2(np.maximum(t, 1e-6)) - (k - n)) / n, 0, 1)
    c = a.reshape(tall // 2, 2, W // 2, 2, 3).sum((1, 3)); c = np.where(c.sum(2, keepdims=True) > 1e-6, c, 1.0); c /= c.sum(2, keepdims=True); hue = np.clip((np.concatenate([c[..., 0], c[..., 2]]) - 0.1) * 2, 0, 1)      # share of red, below it share of blue, half the size
    step[0] = 128, 12; med = float(np.median(mean[mean > 0])); print(f"light picture {W} x {tall}, {len(rect)} pieces, middle {med:.3f}, brightest {a.max():.1f}, range of the pieces {np.median(step[1:, 1]) / 12:.1f} stops, largest {step[:, 1].max() / 12:.1f}")
    for o, base, (p, n, l, u, tm, hd) in parts:
        H.append(np.repeat(hd, 3)); P.append(p); N.append(n); L.append(l); U.append(u); M.append(np.repeat(tm + base, 3)); l[:, 1] *= rows / tall; q = (np.clip(l[:, 1] * tall, 0, tall - 1).astype(int), np.clip(l[:, 0] * W, 0, W - 1).astype(int))
        k = who[q]; tri = k.reshape(-1, 3); S.append(step[np.repeat(np.median(tri, axis=1).astype(int), 3)] if o.name.startswith("home") else np.tile([[128.0, 12.0]], (len(l), 1)))
    P, N, L, U, M, S, H = stitch(*(np.concatenate(v) for v in (P, N, L, U, M, S, H)), mats); n0 = len(P) // 3; P, good = tidy(P); good = np.repeat(good, 3); P, N, L, U, M, S, H = (v[good] for v in (P, N, L, U, M, S, H)); print(f"hair-thin triangles taken out: {n0 - len(P) // 3} of {n0}")
    if key != "roof": good = np.repeat(through_walls(P, M, mats, R), 3); P, N, L, U, M, S, H = (v[good] for v in (P, N, L, U, M, S, H))
    c = (P.reshape(-1, 3, 3).mean(1) + N.reshape(-1, 3, 3).mean(1) * 0.06) / FT; room = np.full(len(c), len(R))
    P = behind(P, N, H[::3], np.isin(M[::3], [i for i, m in enumerate(mats) if m["kind"] in ("glass", "wire", "mirror")]))
    cells = len(R) + 1; of = list(range(len(R))) + [0]                 # which all-round picture belongs to a room
    if key == "roof": x0, y0, e = -4.0, -12.0, 16.0; nx, ny = 11, 8; u, v = np.clip(((c[:, 0] - x0) / e).astype(int), 0, nx - 1), np.clip(((-c[:, 1] - y0) / e).astype(int), 0, ny - 1); room = v * nx + u; cells = nx * ny; of = [max([0] + [i for i, r in enumerate(R) if r[1] <= x0 + (q % nx + .5) * e <= r[1] + r[3] and r[2] <= y0 + (q // nx + .5) * e <= r[2] + r[4]]) for q in range(cells)]      # no rooms on the roof: squares of 16 ft, so that only what is in the picture is drawn
    else:
        for i, r in enumerate(R): room[(c[:, 0] >= r[1]) & (c[:, 0] <= r[1] + r[3]) & (-c[:, 1] >= r[2]) & (-c[:, 1] <= r[2] + r[4])] = i
    print("closed bodies, sheets, never seen:", np.bincount(H[::3].astype(int), minlength=3)); print("triangles", len(c), "materials", len(mats), {k: sum(m["kind"] == k for m in mats) for k in {m["kind"] for m in mats}}); key == "roof" or print("triangles per room", {(R + [("outside",)])[i][0]: int((room == i).sum()) for i in range(len(R) + 1)})
    np.savez(out, P=P, N=N, L=L, U=U, M=M.astype(np.int32), S=S.astype(np.int32), H=H[::3].astype(np.int32), room=room, cells=cells, of=of, light=(code * 255 + 0.5).astype(np.uint8), hue=(hue * 255 + 0.5).astype(np.uint8), mats=json.dumps(mats), **{"pic_" + k: v for k, v in pics.items()})

if __name__ == "__main__": main(*sys.argv[1:6])
