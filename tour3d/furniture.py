"""
Furniture and soft furnishings, all modelled here in code. Sizes in feet, local frame: back against y = 0, front = +y.
Used by build_apt.py together with the materials and basic shapes of scene_lib.py.
"""
import math, random
import numpy as np, bpy, bmesh
from mathutils import Vector
from scene_lib import *
from scene_lib import _frame, _finish, _new, _nodes, _mats, _made

# ------------------------------------------------------------------ shapes
def soft(x0, x1, y0, y1, z0, z1, mat, r=0.14, puff=0.05, tilt=0.0, name="soft", m=4):
    """upholstered block: round edges, faces swell a little. tilt = leans back (degrees) around its lower front edge"""
    h = np.array([(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2]); r = min(r, 0.98 * h.min()); c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); t30, t15 = math.tan(math.radians(30)), math.tan(math.radians(15))
    ax = [np.unique(np.round(np.r_[-H, -(H - r) - r * t30, -(H - r) - r * t15, np.linspace(-(H - r), H - r, m + 1), (H - r) + r * t15, (H - r) + r * t30, H], 6)) for H in h]
    bm = bmesh.new(); vs = {}; ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    def v(p):
        k = tuple(np.round(p, 5))
        if k in vs: return vs[k]
        p = np.array(p, float); q = np.clip(p, -(h - r), h - r); d = p - q; n = np.linalg.norm(d); o = q + d / n * r; u = p / h
        for a in range(3):
            if abs(abs(u[a]) - 1) < 1e-4: b, e = (a + 1) % 3, (a + 2) % 3; o[a] += np.sign(u[a]) * puff * (1 - u[b] ** 2) * (1 - u[e] ** 2)
        o += c; y, z = o[1] - y1, o[2] - z0; o[1], o[2] = y1 + y * ct - z * st, z0 + z * ct + y * st
        wx, wy = to_world(o[0], o[1]); vs[k] = bm.verts.new((wx * FT, -wy * FT, o[2] * FT)); return vs[k]
    for a in range(3):
        b, e = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            for i in range(len(ax[b]) - 1):
                for j in range(len(ax[e]) - 1):
                    f = []
                    for ii, jj in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): p = [0, 0, 0]; p[a] = s * h[a]; p[b] = ax[b][ii]; p[e] = ax[e][jj]; f.append(v(p))
                    if len(set(f)) == 4: bm.faces.new(f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = _new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

def rod(p0, p1, r0, r1, mat, name="rod", n=14):
    """round bar between two local points, may be tapered"""
    a, b = (Vector((*(lambda w: (w[0] * FT, -w[1] * FT))(to_world(p[0], p[1])), p[2] * FT)) for p in (p0, p1)); d = b - a
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r0 * FT, radius2=r1 * FT, depth=d.length); o = _new(name, bm, (a + b) / 2); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d); o.data.materials.append(mat); return o

def sheet(P, puv, mat, name, face, uv=None):
    """cloth from a grid of local points P[i][j] = (x, y, z) in feet. puv = flat coordinates in feet, for the stored light. face = local direction of the front side, or "out" """
    P, puv = np.asarray(P, float), np.asarray(puv, float) * FT; puv = puv - puv.min((0, 1)); ni, nj = P.shape[:2]; bm = bmesh.new(); l = bm.loops.layers.uv.new("puv"); l2 = bm.loops.layers.uv.new("UVMap") if uv is not None else None
    w = lambda p: Vector((*(lambda q: (q[0] * FT, -q[1] * FT))(to_world(p[0], p[1])), p[2] * FT)); V = [[bm.verts.new(w(p)) for p in row] for row in P]; mid = w(P.reshape(-1, 3).mean(0))
    for i in range(ni - 1):
        for j in range(nj - 1):
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); f = bm.faces.new([V[a][b] for a, b in q])
            for lp, (a, b) in zip(f.loops, q):
                lp[l].uv = puv[a, b]
                if uv is not None: lp[l2].uv = uv[a, b]
    bm.normal_update(); d = None if face == "out" else w(face) - w((0, 0, 0))
    if sum(f.normal.dot(d if d else f.calc_center_median() - mid) * f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = _new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

def noise2(u, v, seed, scale):
    """smooth random waves, -1..1"""
    r = np.random.default_rng(seed); s = np.zeros(np.broadcast(u, v).shape)
    for _ in range(9): a, k = r.uniform(0, 2 * math.pi), r.uniform(0.6, 1.8) / scale * 2 * math.pi; s += np.sin((np.cos(a) * u + np.sin(a) * v) * k + r.uniform(0, 7)) * r.uniform(0.5, 1)
    return s / 4.0

# ------------------------------------------------------------------ materials
INK = lambda: principled("blackmetal", (0.03, 0.03, 0.033), 0.4)
CHINA = lambda: principled("whitechina", (0.88, 0.87, 0.84), 0.15)

def granite():
    """dark polished kitchen counter, as drawn on the plans"""
    if "granite" in _mats: return _mats["granite"]
    m = bpy.data.materials.new("granite"); m.use_nodes = True; nt, n, l, b = _nodes(m); tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 70.0; no.inputs["Detail"].default_value = 3.0; l.new(tc.outputs["Object"], no.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0.45, (0.028, 0.028, 0.034, 1); e[1].position, e[1].color = 0.72, (0.20, 0.18, 0.165, 1); l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.1; _mats["granite"] = m; return m

def picture_mat(name, im, rough=0.9):
    """material from a picture drawn here with numpy (H x W x 3, display colours, first row = bottom)"""
    if name in _mats: return _mats[name]
    H, W = im.shape[:2]; i = bpy.data.images.new(name, W, H); i.pixels.foreach_set(np.dstack([np.clip(im, 0, 1), np.ones((H, W))]).astype(np.float32).ravel()); i.pack(); m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = _nodes(m)
    u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"; t = n.new("ShaderNodeTexImage"); t.image = i; t.extension = "REPEAT"; l.new(u.outputs[0], t.inputs[0]); l.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; _mats[name] = m; return m

def subway():
    """glossy cream wall tiles for the kitchen, 3 x 6 inches, half offset"""
    r = np.random.default_rng(3); W, H = 480, 480; y, x = np.mgrid[0:H, 0:W]; row = y // 60; xx = (x + (row % 2) * 60) % W; g = np.minimum.reduce([xx % 120, 119 - xx % 120, y % 60, 59 - y % 60]); tone = r.uniform(-0.03, 0.03, (8, 4))[row, xx // 120]
    im = np.ones((H, W, 1)) * np.array([0.90, 0.875, 0.83]) + tone[..., None]; k = np.clip((2.5 - g) / 1.5, 0, 1)[..., None]; return picture_mat("tilewall", im * (1 - k) + np.array([0.74, 0.72, 0.68]) * k, 0.15)     # 1 repeat = 2 ft x 2 ft

# ------------------------------------------------------------------ rugs
def persian(w, h, field=(0.50, 0.10, 0.085), dark=(0.13, 0.12, 0.20), gold=(0.80, 0.62, 0.36), cream=(0.88, 0.80, 0.66), seed=1):
    """own drawing of a classic medallion carpet: field, corner pieces, wide border with rosettes, thin stripes"""
    k = 80; W, H = int(w * k), int(h * k); y, x = np.mgrid[0:H, 0:W]; X, Y = (x + 0.5 - W / 2) / k, (y + 0.5 - H / 2) / k; ax, ay = abs(X), abs(Y); e = np.minimum(w / 2 - ax, h / 2 - ay); col = {n: np.array(c) for n, c in dict(f=field, d=dark, g=gold, c=cream).items()}; im = np.ones((H, W, 3)) * col["f"]
    def put(mask, c): im[mask] = col[c]
    def flower(px, py, r, petals, a, b, c):
        d, t = np.hypot(px, py), np.arctan2(py, px); q = r * (0.78 + 0.22 * np.cos(petals * t)); put(d < q, a); put(d < q * 0.68, b); put(d < q * 0.34, c)
    p = 0.62; qx, qy = (ax + p / 2) % p - p / 2, (ay + p / 2) % p - p / 2; odd = ((np.floor(ax / p + 0.5) + np.floor(ay / p + 0.5)) % 2) == 0; d, t = np.hypot(qx, qy), np.arctan2(qy, qx)                                           # small flowers all over
    put((d < 0.17 * (0.7 + 0.3 * np.cos(6 * t))) & odd, "g"); put((d < 0.075) & odd, "d"); put((d < 0.12 * (0.6 + 0.4 * np.cos(4 * t))) & ~odd, "c"); put((abs(np.sin(ax * 5.07) * 0.10 - qy) < 0.012), "g")
    fw, fh = w / 2 - 1.05, h / 2 - 1.05; cx, cy = fw - ax, fh - ay; d, t = np.hypot(cx, cy), np.arctan2(cy, cx); R = 0.40 * min(w, h) / 2 * (1 + 0.07 * np.cos(12 * t))                                                                    # corners
    put(d < R, "d"); put(abs(d - R) < 0.035, "g"); put((d < R * 0.72) & (np.cos(14 * t) > 0.55) & (d > R * 0.42), "g"); put(abs(d - R * 0.40) < 0.03, "c")
    s = (h / w) ** 0.6; d, t = np.hypot(X, Y / s), np.arctan2(Y / s, X); R = 0.46 * min(w, h) / 2                                                                                                                                      # medallion
    for f, c, lob, dep in ((1.0, "g", 16, 0.06), (0.95, "d", 16, 0.06), (0.74, "g", 16, 0.05), (0.70, "f", 16, 0.05), (0.44, "c", 8, 0.10), (0.39, "d", 8, 0.10), (0.20, "g", 8, 0.12), (0.11, "f", 8, 0.0)): put(d < R * f * (1 + dep * np.cos(lob * t)), c)
    put((abs(d - R * 0.84) < R * 0.05) & (np.cos(32 * t) > 0.1), "c"); put((abs(d - R * 0.57) < R * 0.045) & (np.cos(16 * t) > 0.25), "g")
    along = np.where(w / 2 - ax < h / 2 - ay, ay, ax); put(e < 1.05, "g"); put(e < 1.0, "d"); put((e < 0.985) & (e > 0.86), "c"); put((e < 0.985) & (e > 0.86) & (np.sin(along * 26) > 0.35), "f"); put(e < 0.84, "f"); u = (along + 0.31) % 0.62 - 0.31; v = e - 0.55
    flower(u, v, 0.23, 8, "g", "d", "c"); put((abs(abs(u) - 0.31) < 0.035) & (abs(v) < 0.17), "c"); put((e < 0.27) & (e > 0.15), "c"); put((e < 0.27) & (e > 0.15) & (np.sin(along * 26) > 0.35), "d"); put(e < 0.13, "d")
    r = np.random.default_rng(seed); im *= (1 + 0.05 * noise2(X, Y, seed, 1.6) + 0.05 * r.standard_normal((H, W)))[..., None]; return im

def keyrug(w, h, field=(0.62, 0.54, 0.43), dark=(0.36, 0.27, 0.19), light_=(0.78, 0.71, 0.60), seed=2):
    """plain woven rug with a meander border, like the bedroom rugs on the plans"""
    k = 80; W, H = int(w * k), int(h * k); y, x = np.mgrid[0:H, 0:W]; X, Y = (x + 0.5) / k, (y + 0.5) / k; ex, ey = np.minimum(X, w - X), np.minimum(Y, h - Y); e = np.minimum(ex, ey); im = np.ones((H, W, 3)) * np.array(field)
    T = np.array([[int(c) for c in q] for q in ("11111111", "10000001", "10111101", "10100101", "10101101", "10100001", "10111111", "10000000")], bool); al = np.where(ex < ey, Y, X); u = np.floor(al / 0.075).astype(int) % 8; v = np.clip(np.floor((e - 0.38) / 0.075), 0, 7).astype(int); key = T[v, u] & (e > 0.38) & (e < 0.98)
    for m, c in ((e < 1.12, light_), (e < 1.02, dark), ((e < 0.98) & (e > 0.38), light_), (key, dark), (e < 0.34, dark), (e < 0.24, light_), (e < 0.12, dark)): im[m] = c
    r = np.random.default_rng(seed); rib = 0.05 * np.sin(Y * 2 * math.pi * 10); im *= (1 + rib * (e > 1.12) + 0.03 * noise2(X, Y, seed, 1.5) + 0.05 * r.standard_normal((H, W)))[..., None]; return im

def rug(w, l, kind="key"):
    """rug lying centred on x = 0, from y = 0 to l. kind: key (beige with border), persian (red) or brown (persian pattern in brown and cream)"""
    rbox(-w / 2, w / 2, 0, l, 0.0, 0.045, CLOTH((0.30, 0.22, 0.16) if kind == "key" else (0.12, 0.10, 0.14)), 0.01, "rug"); nm = f"rug_{kind}_{w:.1f}x{l:.1f}"
    m = _mats.get(nm) or picture_mat(nm, persian(w, l) if kind == "persian" else persian(w, l, (0.60, 0.47, 0.33), (0.33, 0.20, 0.13), (0.74, 0.60, 0.42), (0.87, 0.79, 0.66), 4) if kind == "brown" else keyrug(w, l)); g = np.array([[(x, y, 0.052) for y in (0.02, l - 0.02)] for x in (-w / 2 + 0.02, w / 2 - 0.02)]); q = np.array([[(0, 0), (0, 1)], [(1, 0), (1, 1)]], float); p = q * (w, l)
    sheet(g, p, m, "rug", (0, 0, 1), q)

# ------------------------------------------------------------------ seats
def sofa(w=7.5, d=3.0, col=(0.52, 0.40, 0.30), back_h=2.75, pillows=((0.72, 0.53, 0.22), (0.34, 0.22, 0.14), (0.25, 0.37, 0.36), (0.74, 0.62, 0.42))):
    f = CLOTH(col); leg = WALNUT(); a = 0.55 if w > 4 else 0.45; n = 3 if w > 6 else (2 if w > 4 else 1); cw = (w - 2 * a) / n
    soft(0.04, w - 0.04, 0.02, d - 0.10, 0.36, 0.98, f, 0.10, 0.02, name="sofabase"); soft(0.05, w - 0.05, 0.0, 0.62, 0.5, back_h - 0.12, f, 0.2, 0.03, name="sofaback")
    for x in (0, w - a): soft(x, x + a, 0.02, d - 0.04, 0.36, 2.02, f, 0.16, 0.035, name="sofaarm")
    for i in range(n):
        x = a + i * cw; soft(x + 0.012, x + cw - 0.012, 0.55, d, 0.95, 1.52, f, 0.13, 0.06, name="seatcushion", m=5); soft(x + 0.02, x + cw - 0.02, 0.50, 1.02, 1.46, back_h, f, 0.17, 0.09, 9, "backcushion", 5)
    for x in (0.3, w - 0.3):
        for y in (0.3, d - 0.4): rod((x, y, 0.4), (x + (0.05 if x > 1 else -0.05), y + (0.05 if y > 1 else -0.05), 0.0), 0.075, 0.045, leg, "sofaleg")
    xs = {0: [], 1: [w / 2], 2: [a + 0.62, w - a - 0.62], 3: [a + 0.62, w - a - 1.72, w - a - 0.62], 4: [a + 0.60, a + 1.72, w - a - 1.72, w - a - 0.60]}[min(4, len(pillows)) if w > 6 else min(3, len(pillows)) if w > 4 else min(1, len(pillows))]
    for i, (x, c) in enumerate(zip(xs, pillows)): s = -1 if x > w / 2 else 1; inner = (i == 1 and len(xs) > 2) or i == 2 and len(xs) > 3; cushion(x, 1.60 if inner else 1.30, 2.16 if inner else 2.24, 1.30 if inner else 1.42, 1.20 if inner else 1.32, 0.46, CLOTH(c, 0.14), 27 if inner else 19 + i, s * (-7 if inner else 14))

def corner_sofa(w=7.5, d=2.4, cw=2.6, cl=4.2, col=(0.62, 0.52, 0.40), back_h=2.7, pillows=((0.72, 0.53, 0.22), (0.34, 0.22, 0.14), (0.25, 0.37, 0.36), (0.74, 0.62, 0.42))):
    """sofa with a long seat (cw wide, cl long) at its far end (x = w): back along y = 0 and along x = w"""
    f = CLOTH(col); a = 0.5; n = 2; k = (w - a - cw) / n; soft(0.04, w - 0.04, 0.02, d - 0.10, 0.36, 0.98, f, 0.10, 0.02, name="sofabase"); soft(w - cw + 0.04, w - 0.04, d - 0.4, cl - 0.06, 0.36, 0.98, f, 0.10, 0.02, name="sofabase"); soft(0.05, w - 0.05, 0.0, 0.60, 0.5, back_h - 0.12, f, 0.2, 0.03, name="sofaback"); soft(0, a, 0.02, d - 0.04, 0.36, 2.02, f, 0.16, 0.035, name="sofaarm")
    soft(w - 0.52, w, 0.02, cl - 1.5, 0.5, back_h - 0.35, f, 0.18, 0.03, name="sofaback"); soft(w - cw + 0.012, w - 0.50, 0.55, cl, 0.95, 1.52, f, 0.13, 0.05, name="seatcushion", m=6); soft(w - cw + 0.02, w - 0.55, 0.50, 1.02, 1.46, back_h, f, 0.17, 0.09, 9, "backcushion", 5)
    for i in range(n): x = a + i * k; soft(x + 0.012, x + k - 0.012, 0.55, d, 0.95, 1.52, f, 0.13, 0.06, name="seatcushion", m=5); soft(x + 0.02, x + k - 0.02, 0.50, 1.02, 1.46, back_h, f, 0.17, 0.09, 9, "backcushion", 5)
    for x, y in ((0.3, 0.3), (0.3, d - 0.4), (w - cw + 0.3, cl - 0.4), (w - 0.3, cl - 0.4), (w - 0.3, 0.3)): rod((x, y, 0.4), (x, y, 0.0), 0.075, 0.045, WALNUT(), "sofaleg")
    for x, c, t, r in zip((a + 0.62, a + 1.72, w - cw - 0.35, w - 1.35), pillows, (19, 27, 21, 20), (14, 7, -8, -14)): cushion(x, 1.32 if t < 25 else 1.6, 2.22, 1.40, 1.30, 0.46, CLOTH(c, 0.14), t, r)

def armchair(col=(0.45, 0.42, 0.36)): sofa(2.9, 2.8, col, 2.7, ((0.72, 0.53, 0.22),))

def dining_chair(col=(0.50, 0.40, 0.29)):
    """back towards +y (away from the table), centred on 0"""
    f, g = CLOTH(col), WALNUT(); soft(-0.76, 0.76, -0.80, 0.72, 1.32, 1.62, f, 0.11, 0.04, name="seat"); rbox(-0.68, 0.68, -0.70, 0.66, 1.18, 1.34, g, 0.02, "chairframe")
    for s in (-1, 1):
        rod((s * 0.62, -0.64, 1.25), (s * 0.66, -0.70, 0), 0.065, 0.04, g, "chairleg"); rod((s * 0.62, 0.60, 1.25), (s * 0.66, 0.86, 0), 0.065, 0.04, g, "chairleg"); rod((s * 0.60, 0.68, 1.2), (s * 0.58, 1.01, 2.74), 0.06, 0.045, g, "chairpost")      # behind the padded back, never through it
    z = np.linspace(0, 1, 7); x = np.linspace(-1, 1, 9); front = [[(q * 0.70, 0.62 + 0.24 * k + 0.10 * (1 - q * q), 1.86 + 1.18 * k) for k in z] for q in x]                                                                      # curved padded back
    back = [[(q * 0.70, 0.62 + 0.24 * k + 0.10 * (1 - q * q) + 0.13, 1.86 + 1.18 * k) for k in z] for q in x]; p = [[((q + 1) * 0.72, k * 1.2) for k in z] for q in x]; P2 = [[(a[0], a[1]) for a in r] for r in p]
    sheet(front, P2, f, "chairback", (0, -1, 0)); sheet(back, P2, f, "chairback", (0, 1, 0))
    e = [(i, 0) for i in range(9)] + [(8, j) for j in range(1, 7)] + [(i, 6) for i in range(7, -1, -1)] + [(0, j) for j in range(5, -1, -1)]; ln = [0.2 * i for i in range(len(e))]; sheet([[front[i][j], back[i][j]] for i, j in e], [[(s, 0), (s, 0.13)] for s in ln], f, "chairback", "out")

def place_setting(z):
    """plate, bowl, glass, folded napkin. Front edge of the table towards -y"""
    c = CHINA(); cyl(0, 0.02, 0.43, z, z + 0.035, c, 0.012, 40, "plate", r2=0.46); cyl(0, 0.02, 0.30, z + 0.035, z + 0.06, c, 0.01, 36, "plate", r2=0.33); cyl(0, 0.02, 0.15, z + 0.06, z + 0.17, c, 0.01, 32, "plate", r2=0.25)
    rbox(-0.72, -0.52, -0.25, 0.30, z, z + 0.02, CLOTH((0.72, 0.53, 0.22), 0.14), 0.005, "napkin"); cyl(0.56, 0.38, 0.09, z, z + 0.36, principled("vase", (0.75, 0.80, 0.78), 0.1), 0.01, 24, "glass", r2=0.11)

def dining_table(l=7.0, w=3.6, n_side=3, ends=True, along="x", top=None):
    top = top or (WTOP() if along == "x" else WTOPY()); g = WALNUT(); z = 2.46; rbox(0, l, 0, w, z - 0.13, z, top, 0.035, "dtop"); rbox(0.45, l - 0.45, 0.35, w - 0.35, z - 0.42, z - 0.13, g, 0.01, "dskirt")
    for x in (0.42, l - 0.42):
        for y in (0.36, w - 0.36): rod((x, y, z - 0.15), (x + (0.08 if x > l / 2 else -0.08), y + (0.06 if y > w / 2 else -0.06), 0), 0.14, 0.075, g, "dleg", 18)
    seats = [((i + 0.5) * l / n_side, s) for i in range(n_side) for s in (0, 1)]
    for x, s in seats:
        with Frame(*to_world(x, w + 0.62 if s else -0.62), _frame["rot"] + (0 if s else 180)): dining_chair()
        with Frame(*to_world(x, w - 0.58 if s else 0.58), _frame["rot"] + (180 if s else 0)): place_setting(z)
    for x, rot in (((-0.62, 90), (l + 0.62, 270)) if ends else ()):
        with Frame(*to_world(x, w / 2), _frame["rot"] + rot): dining_chair()
        with Frame(*to_world(0.58 if x < 0 else l - 0.58, w / 2), _frame["rot"] + (270 if x < 0 else 90)): place_setting(z)
    rbox(0.9, l - 0.9, w / 2 - 0.42, w / 2 + 0.42, z, z + 0.012, CLOTH((0.80, 0.74, 0.62)), 0.0, "runnercloth"); cyl(l / 2 - 0.55, w / 2, 0.16, z + 0.01, z + 0.75, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, r2=0.10); sprig(l / 2 - 0.55, w / 2, z + 0.7, 1.15)
    cyl(l / 2 + 0.45, w / 2, 0.20, z + 0.01, z + 0.26, CHINA(), 0.015, 36, "bowl", r2=0.44); rnd = random.Random(5)
    for i in range(7): t = i * 2.4; ball(l / 2 + 0.45 + 0.2 * math.cos(t) * (i > 0), w / 2 + 0.2 * math.sin(t) * (i > 0), z + 0.30 + 0.10 * (i == 0), 0.125, principled("orangefruit", (0.80, 0.33, 0.05), 0.45) if i % 3 else principled("greenfruit", (0.35, 0.45, 0.08), 0.45))

def sprig(x, y, z, h, seed=4, n=46):
    """a few leafy twigs in a vase"""
    rnd = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new("puv"); k = 0
    for i in range(n):
        b = i % 6; a = b * 1.047 + 0.3; t = 0.25 + 0.75 * rnd.random(); lean = 0.55 * t * t; c = Vector((math.cos(a) * lean, math.sin(a) * lean, h * t)); yaw = rnd.uniform(0, 6.28); L = rnd.uniform(0.16, 0.26); d = Vector((math.cos(yaw), math.sin(yaw), rnd.uniform(-0.1, 0.5))); s = d.cross(Vector((0, 0, 1))).normalized() * L * 0.38; pts = [c, c + d * L * 0.5 + s, c + d * L, c + d * L * 0.5 - s]
        f = bm.faces.new([bm.verts.new((*(lambda w: (w[0] * FT, -w[1] * FT))(to_world(x + p.x, y + p.y)), (z + p.z) * FT)) for p in pts])
        for lp, q in zip(f.loops, ((0, 0.04), (0.04, 0.08), (0.08, 0.04), (0.04, 0))): lp[uv].uv = (q[0] + 100 * k, q[1])
        k += 1
    o = _new("leaves", bm, (0, 0, 0)); o.data.materials.append(leaf_mat())
    for b in range(6):
        a = b * 1.047 + 0.3; p = [(x + math.cos(a) * 0.55 * t * t, y + math.sin(a) * 0.55 * t * t, z + h * t - (0.2 if t == 0 else 0)) for t in (0, 0.35, 0.7, 1.0)]
        for q0, q1 in zip(p, p[1:]): rod(q0, q1, 0.012, 0.010, principled("stem", (0.10, 0.12, 0.04), 0.7), "stems", 5)

# ------------------------------------------------------------------ bed
def cloth(w, y0, y1, top, side, foot, mat, seed, lift=0.0, amp=0.030, name="duvet"):
    """a blanket lying over the bed: flat on top with soft creases, hanging over the sides and over the foot end"""
    s = np.linspace(-(w / 2 + side), w / 2 + side, 64); t = np.linspace(y0, y1 + foot, 72); S, T = np.meshgrid(s, t, indexing="ij"); r = 0.16
    def bend(u, edge):                                               # distance along the cloth -> (outwards, down): round corner of radius r
        a = np.clip((u - (edge - r)) / r, 0, math.pi / 2); out = np.where(u < edge - r, u, edge - r + r * np.sin(a)); dn = np.where(u < edge - r, 0, r * (1 - np.cos(a))) + np.maximum(0, u - (edge - r) - r * math.pi / 2); return out, dn
    ox, dx = bend(np.abs(S), w / 2 + lift); oy, dy = bend(T, y1 + lift); hang = np.maximum(dx, dy); x, y = np.sign(S) * ox, oy; wave = 0.034 * np.clip(hang / 0.5, 0, 1); fold = lambda u, k: 1 + 0.55 * np.sin(u * 4.3 + k) + 0.30 * np.sin(u * 7.9 + 2.3 * k) + 0.15 * np.sin(u * 13.0 + 1.7 * k)
    q = dx ** 2 / (dx ** 2 + dy ** 2 + 1e-9); wave = wave * (q * fold(T, seed + np.sign(S)) + (1 - q) * fold(S, seed * 2)); x = x + np.sign(S) * (dx > 0) * wave * np.sqrt(q); y = y + (dy > 0) * wave * np.sqrt(1 - q)      # soft, uneven folds, rounded at the corner
    z = top + lift - hang + (amp * noise2(S, T * 0.7, seed, 1.7) + amp * 0.45 * noise2(S * 1.0, T, seed + 1, 0.62)) * np.exp(-(hang / 0.12)); z[:, 0] -= 0.03; sheet(np.stack([x, y, z], 2), np.stack([S, T], 2), mat, name, (0, 0, 1))

def bed(w=6.0, l=7.1, fab=None, duvet=(0.87, 0.85, 0.80), head=(0.50, 0.43, 0.35), accent=(0.45, 0.30, 0.18)):
    """real king size: mattress 6'-0" x 6'-6" (from 0.5 to l - 0.1), headboard at y = 0, centred on x = 0"""
    hf, dv, ac = CLOTH(head), CLOTH(duvet, 0.05), CLOTH(accent, 0.16); wh = CLOTH((0.90, 0.89, 0.86), 0.04); n = 6; W = w + 0.5
    rbox(-W / 2, W / 2, 0, 0.18, 0.0, 4.12, hf, 0.05, "headboard")
    for i in range(n): soft(-W / 2 + i * W / n + 0.012, -W / 2 + (i + 1) * W / n - 0.012, 0.12, 0.46, 0.9, 4.15, hf, 0.13, 0.05, name="headboard", m=5)
    rbox(-w / 2 - 0.1, w / 2 + 0.1, 0.4, l, 0.35, 1.02, WALNUT(), 0.04, "bedbase"); soft(-w / 2, w / 2, 0.5, l - 0.1, 0.98, 1.72, wh, 0.17, 0.0, name="mattress")
    cloth(w, 2.62, l - 0.1, 1.80, 0.85, 0.85, dv, 3); soft(-w / 2 - 0.05, w / 2 + 0.05, 2.42, 3.22, 1.76, 1.98, wh, 0.10, 0.02, name="duvetfold", m=8); cloth(w, l - 2.0, l - 0.1, 1.80, 0.77, 0.77, ac, 3, 0.045, 0.030, "throw")      # same seed as the duvet: it follows its creases; it ends just above the bed base
    for px in (-w / 4, w / 4):                                                               # two sleeping pillows and one smaller cushion per side, one in the middle
        cushion(px, 0.98, 2.42, 2.55, 1.55, 0.62, wh, 24); cushion(px * 0.93, 1.50, 2.30, 1.75, 1.25, 0.52, CLOTH((0.46, 0.32, 0.21), 0.14), 30)
    cushion(0, 1.98, 2.16, 1.45, 0.95, 0.45, CLOTH((0.72, 0.53, 0.22), 0.14), 34)

def side_table(lamp=True, w=1.3):
    g = WALNUT(); rbox(-w / 2, w / 2, 0, 1.4, 0.35, 1.75, g, 0.03, "sidetable")
    for z0, z1 in ((0.42, 1.03), (1.07, 1.68)): rbox(-w / 2 + 0.05, w / 2 - 0.05, 1.38, 1.42, z0, z1, WRDOOR(), 0.01, "drawer"); rbox(-0.22, 0.22, 1.42, 1.47, (z0 + z1) / 2 - 0.02, (z0 + z1) / 2 + 0.02, BRASS(), 0.01, "knob")
    for x in (-w / 2 + 0.12, w / 2 - 0.12):
        for y in (0.14, 1.24): rod((x, y, 0.37), (x, y, 0), 0.05, 0.035, g, "tableleg")
    if lamp: ball(0, 0.75, 2.03, 0.29, CHINA(), sz=0.95, name="lampfoot"); cyl(0, 0.75, 0.035, 2.25, 2.7, BRASS()); cyl(0, 0.75, 0.50, 2.62, 3.36, LAMP(), 0.0, 40, r2=0.36)

# ------------------------------------------------------------------ curtains, lights
def curtains(width=5.5, h=8.95, col=(0.62, 0.53, 0.42), sheer=False, z0=0.06, panel=1.5, folds=6):
    """a rod and one gathered curtain on each side of a window of this width, on the wall y = 0"""
    e = width / 2 + 0.25 + panel * 0.62; rod((-e - 0.12, 0.30, h), (e + 0.12, 0.30, h), 0.035, 0.035, INK(), "rod")
    for s in (-1, 1):
        ball(s * (e + 0.16), 0.30, h, 0.075, INK(), name="rod"); a = np.linspace(0, 1, folds * 12 + 1); zz = np.linspace(0, 1, 15); A, Z = np.meshgrid(a, zz, indexing="ij"); wob = 0.25 * np.sin(A * 9 + s) + 0.12 * np.sin(Z * 5 + A * 14)
        x = s * (width / 2 + 0.25 + panel * 0.62) - s * panel * A * (0.86 + 0.14 * Z); y = 0.30 + (0.10 + 0.11 * Z) * np.sin(A * folds * 2 * math.pi + wob * Z); z = h - 0.05 - (h - 0.05 - z0) * Z; P = np.stack([x, y, z], 2); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, 10], axis=0), axis=1))]
        G = np.stack(np.meshgrid(ln, (h - z0) * zz, indexing="ij"), 2); sheet(P, G, CLOTH(col, 0.08), "drape", (0, 1, 0))

def pendant(z=5.9, top=10.0, r=0.62):
    """hanging lamp: black metal dome with a glowing underside"""
    rod((0, 0, z + 0.62), (0, 0, top), 0.012, 0.012, INK(), "cord", 8); cyl(0, 0, r, z, z + 0.52, INK(), 0.0, 48, "dome", r2=0.16); cyl(0, 0, 0.10, z + 0.5, z + 0.66, BRASS(), 0.0, 24); cyl(0, 0, r * 0.90, z - 0.012, z - 0.004, LAMP(), 0.0, 48, "lampdisc")

def ring_light(z=8.2, top=10.0, r=1.5):
    """slim round LED ring on thin wires"""
    bm = bmesh.new(); N, M = 72, 8; V = [[None] * M for _ in range(N)]; wx, wy = to_world(0, 0)
    for i in range(N):
        for j in range(M): a, b = 2 * math.pi * i / N, 2 * math.pi * j / M; q = r + 0.055 * math.cos(b); V[i][j] = bm.verts.new((q * math.cos(a) * FT, q * math.sin(a) * FT, 0.055 * math.sin(b) * FT))
    for i in range(N):
        for j in range(M): bm.faces.new([V[i][j], V[(i + 1) % N][j], V[(i + 1) % N][(j + 1) % M], V[i][(j + 1) % M]])
    o = _new("ring", bm, (wx * FT, -wy * FT, z * FT)); o.data.materials.append(LAMP())
    for a in (0.5, 2.6, 4.7): rod((r * math.cos(a), r * math.sin(a), z), (0.12 * math.cos(a), 0.12 * math.sin(a), top - 0.12), 0.008, 0.008, INK(), "cord", 6)
    cyl(0, 0, 0.3, top - 0.14, top, INK(), 0.01, 32)

# ------------------------------------------------------------------ kitchen
def fridge():
    st = STEEL(); rbox(0, 2.9, 0, 2.3, 0.08, 6.1, st, 0.04, "fridge")
    for z0, z1 in ((0.14, 3.95), (4.0, 6.06)): rbox(0.02, 2.88, 2.3, 2.46, z0, z1, st, 0.035, "fridge")
    for z0, z1 in ((2.3, 3.75), (4.2, 5.3)): rod((0.28, 2.60, z0), (0.28, 2.60, z1), 0.035, 0.035, INK(), "fridgehandle"); [rod((0.28, 2.44, z), (0.28, 2.60, z), 0.025, 0.025, INK(), "fridgehandle", 8) for z in (z0 + 0.1, z1 - 0.1)]

def kitchen_run(length, uppers=True, hob=True, sink=True, hood=None, props=True, skip=0.0):
    """counter along the wall y = 0: x from 0 to length. skip = part at the start that is hidden in the corner of another run"""
    g, wh, tl = WALNUT(), principled("updoor", (0.86, 0.83, 0.77), 0.3), subway(); rbox(0, length, 0, 1.95, 0.32, 2.95, g, 0.01, "basecab"); rbox(0, length, 0, 1.75, 0, 0.32, BLACK(), 0.0, "kick"); rbox(0, length, 0, 2.12, 2.95, 3.08, granite(), 0.02, "counter")
    n = max(1, round((length - skip) / 1.6)); d = (length - skip) / n
    for i in range(n): x = skip + i * d; rbox(x + 0.015, x + d - 0.015, 1.95, 2.02, 0.36, 2.92, WRDOOR(), 0.008, "kdoor"); rbox(x + d / 2 - 0.28, x + d / 2 + 0.28, 2.06, 2.10, 2.66, 2.70, INK(), 0.008, "khandle"); [rbox(x + d / 2 + q - 0.015, x + d / 2 + q + 0.015, 2.02, 2.07, 2.66, 2.70, INK(), 0, "khandle") for q in (-0.24, 0.24)]
    q = np.array([[(0, 0), (0, 1)], [(1, 0), (1, 1)]], float); k = np.array([length, 1.94]); sheet([[(x, 0.03, z) for z in (3.08, 5.02)] for x in (0, length)], q * k, tl, "splash", (0, 1, 0), q * k / 2)
    hx = (length * 0.5 + skip * 0.5) if hood is None else hood
    if uppers:
        parts = [(0.0, length)] if not (hob and hood) else [(0.0, hx - 1.05), (hx + 1.05, length)]
        for a, b in parts:
            if b - a < 0.7: continue
            rbox(a, b, 0, 1.08, 5.0, 7.7, wh, 0.01, "upper"); m = max(1, round((b - a) / 1.5)); e = (b - a) / m; rbox(a + 0.1, b - 0.1, 0.72, 0.80, 4.965, 4.985, COVE(), 0.0, "undercab")
            for i in range(m): rbox(a + i * e + 0.012, a + (i + 1) * e - 0.012, 1.08, 1.15, 5.0, 7.7, wh, 0.008, "updoor")
    if hob:
        rbox(hx - 1.0, hx + 1.0, 0.36, 1.72, 3.08, 3.10, BLACK(), 0.005, "hob")
        for x in (-0.55, 0.55):
            for y in (0.70, 1.38): cyl(hx + x, y, 0.27, 3.10, 3.13, INK(), 0.0, 28, "burner"); cyl(hx + x, y, 0.12, 3.13, 3.16, STEEL(), 0.0, 20, "burner")
        if hood: rbox(hx - 1.0, hx + 1.0, 0.02, 1.55, 5.35, 5.55, STEEL(), 0.02, "hood"); rbox(hx - 0.48, hx + 0.48, 0.02, 0.92, 5.55, 9.2, STEEL(), 0.01, "hood")
        cyl(hx - 0.55, 0.70, 0.34, 3.16, 3.52, INK(), 0.02, 36, "pan"); cyl(hx - 0.55, 0.70, 0.35, 3.52, 3.56, STEEL(), 0.01, 36, "pan"); ball(hx - 0.55, 0.70, 3.60, 0.05, INK())
    if sink:
        sx = (length + skip) / 2 if not hob else skip + (length - skip) * 0.22; rbox(sx - 1.0, sx + 1.0, 0.42, 1.68, 3.075, 3.095, STEEL(), 0.01, "sink"); rbox(sx - 0.88, sx + 0.88, 0.54, 1.56, 3.09, 3.10, principled("sinkin", (0.22, 0.225, 0.23), 0.4), 0.0, "sink")
        p = [(sx, 0.30, 3.08), (sx, 0.30, 4.10), (sx, 0.42, 4.32), (sx, 0.66, 4.40), (sx, 0.90, 4.28), (sx, 0.95, 4.08)]; [rod(a, b, 0.04, 0.04, STEEL(), "tap", 12) for a, b in zip(p, p[1:])]
    if props:
        x = length - 0.55
        for i, (h, c) in enumerate(((0.62, (0.60, 0.50, 0.38)), (0.48, (0.86, 0.84, 0.79)))): cyl(x - i * 0.46, 0.42, 0.18, 3.08, 3.08 + h, principled(f"jar{i}", c, 0.25), 0.02, 28, "jar"); cyl(x - i * 0.46, 0.42, 0.19, 3.08 + h, 3.14 + h, WALNUT(), 0.01, 28, "jar")
        rbox(x - 1.75, x - 0.85, 0.10, 0.17, 3.08, 4.15, WTOP(), 0.03, "board")

def bar_stool(col=(0.40, 0.28, 0.18)):
    cyl(0, 0, 0.52, 2.15, 2.36, CLOTH(col), 0.06, 40, "stool"); [rod((0.32 * math.cos(a), 0.32 * math.sin(a), 2.16), (0.52 * math.cos(a), 0.52 * math.sin(a), 0), 0.05, 0.035, INK(), "stoolleg") for a in (0.785, 2.356, 3.927, 5.498)]

# ------------------------------------------------------------------ tables and storage
def coffee_rect(l=3.6, w=1.7, h=1.3):
    """low wooden coffee table, as on the plans"""
    t = WTOP(); rbox(0, l, 0, w, h - 0.13, h, t, 0.03, "ctop"); rbox(0.25, l - 0.25, 0.2, w - 0.2, 0.40, 0.48, t, 0.01, "cshelf")
    for x in (0.22, l - 0.22):
        for y in (0.20, w - 0.20): rod((x, y, h - 0.12), (x + (0.07 if x > 1 else -0.07), y + (0.05 if y > 0.8 else -0.05), 0), 0.07, 0.045, WALNUT(), "cleg")
    rbox(0.55, 1.35, 0.45, 1.05, h, h + 0.09, principled("book1", (0.10, 0.17, 0.20), 0.6), 0.01, "book"); rbox(0.6, 1.3, 0.5, 1.0, h + 0.09, h + 0.17, principled("book2", (0.70, 0.48, 0.20), 0.6), 0.01, "book")
    cyl(l - 1.0, w / 2, 0.40, h, h + 0.05, INK(), 0.01, 40, "tray", r2=0.42); cyl(l - 1.12, w / 2 + 0.05, 0.13, h + 0.05, h + 0.52, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, r2=0.08); sprig(l - 1.12, w / 2 + 0.05, h + 0.48, 0.62, 7, 26); cyl(l - 0.80, w / 2 - 0.10, 0.10, h + 0.05, h + 0.22, CHINA(), 0.01, 24, "cup")

def coffee_table(r=1.5, h=1.3):
    cyl(0, 0, r, h - 0.10, h, WTOP(), 0.03, 64, "ctop"); cyl(0, 0, 0.16, 0.06, h - 0.1, INK(), 0.0, 28); cyl(0, 0, r * 0.5, 0, 0.07, INK(), 0.01, 48); cyl(-0.35 * r, 0.1, 0.13, h, h + 0.5, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, r2=0.08); sprig(-0.35 * r, 0.1, h + 0.46, 0.6, 8, 26)
    rbox(0.05, 0.75, -0.3, 0.25, h, h + 0.09, principled("book1", (0.10, 0.17, 0.20), 0.6), 0.01, "book"); rbox(0.1, 0.7, -0.26, 0.2, h + 0.09, h + 0.17, principled("book2", (0.70, 0.48, 0.20), 0.6), 0.01, "book")

def wardrobe(length=6.0, depth=2.0, h=8.6):
    """built-in wardrobe up to the false ceiling: doors face +y"""
    rbox(0, length, 0, depth - 0.08, 0, h, WALNUT(), 0.0, "wr"); n = max(2, 2 * round(length / 3.2)); d = length / n; rbox(0, length, depth - 0.1, depth - 0.02, 0, 0.26, BLACK(), 0, "kick")
    for i in range(n):
        for z0, z1 in ((0.30, 6.95), (6.99, h - 0.03)): rbox(i * d + 0.012, (i + 1) * d - 0.012, depth - 0.08, depth, z0, z1, WRDOOR(), 0.01, "wrdoor")
        x = (i + 1) * d - 0.16 if i % 2 == 0 else i * d + 0.16; rod((x, depth + 0.09, 2.9), (x, depth + 0.09, 4.3), 0.024, 0.024, BRASS(), "wrhandle", 12); [rod((x, depth - 0.01, z), (x, depth + 0.09, z), 0.018, 0.018, BRASS(), "wrhandle", 8) for z in (3.0, 4.2)]

def dresser(w=3.2, d=1.4, h=2.7):
    """chest of drawers in the wood of the wardrobes, on a dark plinth"""
    rbox(0.06, w - 0.06, 0.05, d - 0.1, 0, 0.22, INK(), 0, "kick"); rbox(0, w, 0, d - 0.06, 0.22, h - 0.09, WALNUT(), 0.01, "basecab"); rbox(-0.04, w + 0.04, 0, d + 0.02, h - 0.09, h, WTOP(), 0.012, "ctop"); n = 3; hh = (h - 0.31) / n
    for i in range(n):
        for k in (0, 1):
            x0, x1 = k * w / 2 + 0.02, (k + 1) * w / 2 - 0.02; z = 0.22 + i * hh; rbox(x0, x1, d - 0.06, d, z + 0.02, z + hh - 0.02, WRDOOR(), 0.008, "drawer"); rbox((x0 + x1) / 2 - 0.28, (x0 + x1) / 2 + 0.28, d, d + 0.07, z + hh * 0.62, z + hh * 0.62 + 0.05, BRASS(), 0.008, "handle")
    cyl(0.55, d * 0.5, 0.17, h, h + 0.55, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, "cyl", r2=0.10); rbox(w - 1.1, w - 0.35, d * 0.28, d * 0.78, h, h + 0.1, principled("book2", (0.70, 0.48, 0.20), 0.6), 0.01, "book")

def tv_unit(w=7.0, wall=True):
    """long low cupboard, TV above it on a slatted panel with hidden light"""
    if wall:
        with Frame(*to_world(w / 2, 0), _frame["rot"]): slat_wall(w + 1.0, 8.6)
    rbox(0, w, 0.3, 1.6, 0.75, 1.75, WALNUT(), 0.02, "tvunit")
    for i in range(4): rbox(i * w / 4 + 0.012, (i + 1) * w / 4 - 0.012, 1.58, 1.65, 0.78, 1.72, WRDOOR(), 0.01, "tvdoor")
    k = min(2.35, w / 2 - 0.15); rbox(w / 2 - k, w / 2 + k, 0.32, 0.46, 3.87 - k * 0.564, 3.87 + k * 0.564, SCREEN(), 0.015, "tv"); cyl(0.8, 0.95, 0.16, 1.75, 2.45, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, r2=0.10); sprig(0.8, 0.95, 2.4, 0.9, 6, 34)
    rbox(w - 1.5, w - 0.6, 0.6, 1.2, 1.75, 1.84, principled("book1", (0.10, 0.17, 0.20), 0.6), 0.01, "book"); rbox(w - 1.45, w - 0.65, 0.63, 1.17, 1.84, 1.92, principled("book2", (0.70, 0.48, 0.20), 0.6), 0.01, "book")
