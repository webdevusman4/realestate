"""
Bathrooms for the free walk (build_apt.py with OPEN=1). In the films the bathroom doors are shut, so there they stay as they are.
The printed plans show which room is a bath and its size, not how it is fitted out: the places of tub, WC and basin are an ARRANGEMENT made here
(the plan images draw a tub, a WC and a basin in every bath), chosen so that the door and one clear strip in front of every fixture stay free.
Sizes in feet, local frame of every piece: back against y = 0, front = +y.
"""
import math, numpy as np
import furniture as S
from scene_lib import Frame, _new, to_world
import bmesh
FT = 0.3048

# room: tub (x, y, rot, length, end with the shower), wc (x, y, rot), vanity (x, y, rot, width), towel rail (x, y, rot, width), mat (x, y, rot)
# rot 0: back on the north wall, 90: east wall, 180: south wall, 270: west wall. x, y = place on that wall: middle of wc, left end of the others (seen from the wall)
PLACES = {
    "a": {"bath1": dict(tub=(11.79, 0.25, 0, 4.92, 1), wc=(11.75, 4.05, 270), vanity=(11.75, 7.7, 270, 2.2), towel=(16.75, 3.1, 90, 1.9), mat=(14.9, 3.0, 0)),
          "bath2": dict(tub=(31.04, 12.25, 0, 4.92, 0), wc=(36.0, 16.05, 90), vanity=(36.0, 17.5, 90, 2.2), towel=(31.0, 17.0, 270, 1.9), mat=(31.3, 15.0, 0)),
          "bath3": dict(tub=(22.21, 35.75, 180, 4.92, 0), wc=(17.25, 31.95, 270), vanity=(17.25, 30.5, 270, 2.2), towel=(22.25, 30.3, 90, 1.9), mat=(21.9, 33.0, 180)),
          "bath4": dict(tub=(6.79, 29.75, 0, 5.42, 1), wc=(12.25, 33.2, 90), vanity=(12.25, 34.4, 90, 2.1), towel=(6.75, 33.55, 270, 1.1), mat=(7.2, 32.45, 0))},
    "b": {"bath1": dict(tub=(40.75, 0.29, 90, 5.0, 0), wc=(35.7, 0.25, 0), vanity=(38.85, 7.25, 180, 2.4), towel=(33.75, 5.1, 270, 1.9), mat=(38.1, 1.5, 90)),
          "bath2": dict(tub=(35.71, 16.75, 0, 5.0, 1), wc=(40.75, 20.5, 90), vanity=(39.6, 23.75, 180, 2.4), towel=(33.75, 20.3, 270, 1.9), mat=(35.9, 19.45, 0)),
          "bath3": dict(tub=(8.21, 16.75, 0, 5.0, 1), wc=(13.25, 20.5, 90), vanity=(12.1, 23.75, 180, 2.4), towel=(6.25, 20.3, 270, 1.9), mat=(8.4, 19.45, 0))},
    "c": {"bath1": dict(tub=(21.21, 8.25, 180, 5.0, 0), wc=(21.25, 4.2, 90), vanity=(17.6, 0.25, 0, 2.4), towel=(14.25, 6.0, 270, 1.9), mat=(20.0, 5.55, 180)),
          "bath2": dict(tub=(48.96, 7.25, 180, 5.0, 0), wc=(49.0, 3.45, 90), vanity=(45.3, 0.25, 0, 2.4), towel=(42.0, 5.2, 270, 1.9), mat=(47.0, 4.55, 180))},
}
CHINA = lambda: S.principled("whitechina", (0.88, 0.87, 0.85), 0.1)

def loft(rings, mat, name, n=36, top=True, bottom=True):
    """skin over a stack of rounded outlines: (z, x middle, y back, y front, half width, squareness of the back, of the front)"""
    bm = bmesh.new(); R = []
    for z, cx, y0, y1, rx, eb, ef in rings:
        ring = []; ry, cy = (y1 - y0) / 2, (y0 + y1) / 2
        for i in range(n):
            t = 2 * math.pi * i / n; c, s = math.cos(t), math.sin(t); e = ef if s > 0 else eb; f = lambda v: math.copysign(abs(v) ** (2 / e), v); wx, wy = to_world(cx + rx * f(c), cy + ry * f(s)); ring.append(bm.verts.new((wx * FT, -wy * FT, z * FT)))
        R.append(ring)
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if bottom: bm.faces.new(R[0][::-1])
    if top: bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = _new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

def wc():
    w = CHINA(); st = S.STEEL()
    loft([(0.0, 0, 0.30, 1.62, 0.42, 7, 2.6), (0.06, 0, 0.30, 1.64, 0.43, 7, 2.6), (0.62, 0, 0.30, 1.72, 0.42, 7, 2.5), (1.0, 0, 0.30, 1.98, 0.50, 7, 2.3), (1.22, 0, 0.30, 2.17, 0.575, 7, 2.2), (1.33, 0, 0.30, 2.2, 0.59, 7, 2.2), (1.36, 0, 0.32, 2.18, 0.58, 7, 2.2)], w, "wcbowl")
    loft([(1.37, 0, 0.66, 2.2, 0.59, 5, 2.2), (1.385, 0, 0.64, 2.22, 0.605, 5, 2.2), (1.43, 0, 0.64, 2.22, 0.605, 5, 2.2), (1.442, 0, 0.66, 2.2, 0.59, 5, 2.2)], w, "wcseat")
    loft([(1.452, 0, 0.66, 2.19, 0.585, 5, 2.2), (1.466, 0, 0.64, 2.21, 0.60, 5, 2.2), (1.50, 0, 0.64, 2.21, 0.60, 5, 2.2), (1.528, 0, 0.68, 2.15, 0.555, 5, 2.2), (1.54, 0, 0.78, 2.0, 0.43, 5, 2.2)], w, "wclid")
    S.rbox(-0.70, 0.70, 0.03, 0.62, 1.30, 2.52, w, 0.07, "wctank", 3); S.rbox(-0.73, 0.73, 0.02, 0.66, 2.525, 2.62, w, 0.03, "wctank", 2); S.cyl(0, 0.34, 0.085, 2.62, 2.645, st, 0.0, 20)
    S.rod((0.98, 0.03, 2.25), (0.98, 0.20, 2.25), 0.025, 0.025, st, n=10); S.rod((0.80, 0.22, 2.25), (1.20, 0.22, 2.25), 0.025, 0.025, st, n=10); S.rod((0.84, 0.22, 2.25), (1.16, 0.22, 2.25), 0.17, 0.17, S.principled("papier", (0.86, 0.85, 0.82), 0.9), n=24)

def vanity(w):
    nut, top, br = S.WALNUT(), S.MARBLE(), S.BRASS()
    S.rbox(0.03, w - 0.03, 0.03, 1.42, 0.92, 2.5, nut, 0.01, "vanity")
    for i in range(2):
        z0, z1 = 0.95 + i * 0.78, 1.69 + i * 0.78; S.rbox(0.05, w - 0.05, 1.42, 1.465, z0, z1, nut, 0.008, "vanfront"); S.rbox(w / 2 - 0.35, w / 2 + 0.35, 1.50, 1.53, z1 - 0.17, z1 - 0.13, br, 0.008, "pull")
        for s in (-0.3, 0.3): S.rbox(w / 2 + s - 0.015, w / 2 + s + 0.015, 1.46, 1.51, z1 - 0.165, z1 - 0.135, br, 0.0, "pull")
    S.rbox(0.0, w, 0.02, 1.52, 2.5, 2.60, top, 0.012, "vanitytop"); S.rbox(0.0, w, 0.03, 0.07, 2.60, 2.95, top, 0.01, "vanitytop"); m = w / 2
    loft([(2.605, m, 0.52, 1.12, 0.45, 2.3, 2.3), (2.63, m, 0.46, 1.18, 0.52, 2.3, 2.3), (2.80, m, 0.36, 1.29, 0.645, 2.3, 2.3), (2.985, m, 0.31, 1.34, 0.70, 2.3, 2.3), (3.0, m, 0.32, 1.33, 0.69, 2.3, 2.3), (3.0, m, 0.345, 1.305, 0.665, 2.3, 2.3), (2.975, m, 0.36, 1.29, 0.65, 2.3, 2.3), (2.80, m, 0.43, 1.22, 0.58, 2.3, 2.3), (2.68, m, 0.56, 1.09, 0.42, 2.3, 2.3), (2.66, m, 0.72, 0.93, 0.18, 2.1, 2.1)], CHINA(), "bowl", n=40)
    S.cyl(m, 0.825, 0.07, 2.66, 2.672, br, 0.0, 16)
    S.cyl(m, 0.20, 0.085, 2.60, 2.63, br, 0.0, 20); S.rod((m, 0.20, 2.62), (m, 0.20, 3.50), 0.045, 0.045, br, n=16); S.rod((m, 0.17, 3.48), (m, 0.72, 3.44), 0.04, 0.034, br, n=16); S.rod((m, 0.69, 3.45), (m, 0.69, 3.36), 0.034, 0.034, br, n=12); S.rod((m + 0.04, 0.20, 3.30), (m + 0.26, 0.20, 3.36), 0.022, 0.018, br, n=10)
    S.cyl(w - 0.28, 0.62, 0.10, 2.60, 3.02, S.principled("jar2", (0.20, 0.17, 0.14), 0.35), 0.015, 20); S.cyl(w - 0.28, 0.62, 0.025, 3.02, 3.14, br, 0, 10); S.rod((w - 0.28, 0.62, 3.13), (w - 0.28, 0.78, 3.13), 0.02, 0.016, br, n=8)
    S.cyl(0.27, 0.45, 0.13, 2.60, 2.98, S.principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 24, r2=0.10); S.sprig(0.27, 0.45, 2.96, 0.62, seed=6, n=22)
    with Frame(*to_world(m, 0.04), S._frame["rot"]): S.wall_mirror(min(1.0, w / 2 - 0.12), 4.95)
    S.rbox(m - 0.55, m + 0.55, 0.05, 0.17, 6.36, 6.44, br, 0.01, "lampbar"); S.rbox(m - 0.53, m + 0.53, 0.06, 0.18, 6.27, 6.35, S.principled("dlglow", (1, 0.9, 0.75), 0.4, Emission_Color=(1, 0.85, 0.6, 1), Emission_Strength=6.0), 0.0, "lampbar")

def tub(l, end):
    """built-in tub along the wall, hollow, with shower and a glass screen at one end (0: left, 1: right end)"""
    w = 2.45; c = CHINA(); m = l / 2; r = lambda z, d, e, dy=None: (z, m, d if dy is None else dy, w - (d if dy is None else dy), m - d, e, e); st = S.STEEL()
    loft([r(0.0, 0.05, 40), r(1.60, 0.05, 40), r(1.615, 0.0, 30), r(1.70, 0.0, 30), r(1.72, 0.02, 26), r(1.72, 0.22, 8), r(1.70, 0.25, 8), r(1.2, 0.33, 7), r(0.66, 0.46, 5.5), r(0.56, 0.60, 4.5)], c, "tub", n=64)
    a = 0.30 if end == 0 else l - 0.30; s = 1 if end == 0 else -1; x = 0.0 if end == 0 else l
    S.cyl(a + s * 0.45, w / 2, 0.10, 0.56, 0.575, st, 0.0, 18)
    # shower on the end wall: mixer, riser, flat head, spout
    rd = lambda p, q, r0=0.035, r1=None, n=14: S.rod(p, q, r0, r0 if r1 is None else r1, st, n=n); X = lambda d: x + s * d
    rd((X(0.16), w / 2 - 0.42, 3.15), (X(0.16), w / 2 + 0.42, 3.15), 0.06); rd((X(0.02), w / 2 - 0.25, 3.15), (X(0.14), w / 2 - 0.25, 3.15), 0.05); rd((X(0.02), w / 2 + 0.25, 3.15), (X(0.14), w / 2 + 0.25, 3.15), 0.05)
    rd((X(0.16), w / 2, 3.18), (X(0.16), w / 2, 6.92), 0.032); rd((X(0.16), w / 2, 6.9), (X(1.05), w / 2, 6.9), 0.032); rd((X(1.03), w / 2, 6.92), (X(1.03), w / 2, 6.74), 0.03); S.cyl(X(1.03), w / 2, 0.37, 6.70, 6.745, st, 0.006, 32); rd((X(0.02), w / 2, 6.3), (X(0.16), w / 2, 6.3), 0.03)
    rd((X(0.02), w / 2, 2.2), (X(0.58), w / 2, 2.14), 0.06, 0.05)
    g = sorted((x + s * 0.03, x + s * 2.55)); S.rbox(g[0], g[1], w - 0.135, w - 0.105, 1.735, 6.35, S.GLASS(), 0, "pane"); e = sorted((x + s * 0.0, x + s * 0.05)); S.rbox(e[0], e[1], w - 0.15, w - 0.09, 1.73, 6.37, st, 0.0, "post")

def towel(w):
    st = S.STEEL(); z = 4.35; [S.rod((x, 0.03, z), (x, 0.24, z), 0.03, 0.03, st, n=12) for x in (0.06, w - 0.06)]; S.rod((0.0, 0.25, z), (w, 0.25, z), 0.03, 0.03, st, n=14)
    k = min(1.3, w - 0.35); u0 = (w - k) / 2; n = 22; P = []; puv = []; L0 = 0.0
    prof = [(0.33, z - 1.75), (0.335, z - 1.0), (0.325, z - 0.3), (0.31, z + 0.0), (0.285, z + 0.045), (0.25, z + 0.056), (0.215, z + 0.045), (0.19, z + 0.0), (0.175, z - 0.3), (0.165, z - 1.0), (0.16, z - 1.35)]
    ln = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]
    for i in range(n + 1):
        u = i / n; wave = 0.018 * math.sin(u * 15.0) + 0.012 * math.sin(u * 31 + 1); P.append([(u0 + u * k, y + (wave * (1 if y > 0.25 else -0.4)) * min(1, max(0, (z + 0.02 - zz) / 0.5)), zz) for y, zz in prof]); puv.append([(u * k, q) for q in ln])
    o = S.sheet(P, puv, S.fabric("cloth_towel", (0.60, 0.50, 0.40)), "towel", "out"); md = o.modifiers.new("t", "SOLIDIFY"); md.thickness = 0.02 * FT; md.offset = 0

def marble_tiles():
    """wall tiles of 1 x 2 ft, pale warm marble, thin joints. 1 repeat = 4 ft x 4 ft"""
    from scipy import ndimage as nd; r = np.random.default_rng(12); N = 640; B = 1400; f = np.zeros((B, B))
    for k in range(1, 8): g = nd.zoom(r.normal(0, 1, (2 ** k + 3,) * 2), B / (2 ** k + 3), order=3)[:B, :B]; f += g[:B, :B] * 0.62 ** k
    warp = nd.zoom(r.normal(0, 1, (9, 9)), B / 9, order=3)[:B, :B] * 60; y, x = np.mgrid[0:B, 0:B]; g = nd.map_coordinates(f, [np.clip(y + warp, 0, B - 1), np.clip(x + warp.T * 1.3, 0, B - 1)], order=1); g = (g - g.mean()) / g.std()
    vein = np.exp(-(g / 0.055) ** 2) * np.clip(nd.gaussian_filter(r.normal(0, 1, (B, B)), 90) * 220 + 0.35, 0, 1); thin = np.exp(-((g - 0.9) / 0.03) ** 2) * 0.5; cloud = nd.gaussian_filter(g, 14); im = np.zeros((N, N, 3)); th, tw = N // 4, N // 2
    for i in range(4):
        for j in range(2):
            a, b = r.integers(0, B - th), r.integers(0, B - tw); v, c = (vein + thin)[a:a + th, b:b + tw], cloud[a:a + th, b:b + tw]
            if r.random() < 0.5: v, c = v[:, ::-1], c[:, ::-1]
            t = np.array([0.895, 0.872, 0.838]) + 0.012 * c[..., None] + r.uniform(-0.010, 0.010) - nd.gaussian_filter(v, 0.8)[..., None] * np.array([0.065, 0.072, 0.08]); yy, xx = np.mgrid[0:th, 0:tw]; e = np.minimum.reduce([yy, th - 1 - yy, xx, tw - 1 - xx]); k = np.clip(1.6 - e, 0, 1)[..., None]; im[i * th:(i + 1) * th, j * tw:(j + 1) * tw] = t * (1 - k) + np.array([0.73, 0.71, 0.68]) * k
    return S.picture_mat("tilewall_marble", im, 0.12)

def tiles(x0, y0, x1, y1, doors, wins, top=7.35):
    """tiled walls up to the top of the door frame, with a thin metal strip on top. doors, wins: (wall N S E W, from, to[, cill, head])"""
    m = marble_tiles(); d = 0.03; st = S.STEEL()
    for side, a, b in (("N", x0, x1), ("S", x0, x1), ("W", y0, y1), ("E", y0, y1)):
        cut = [(lo, hi, 0.0, top) for s, lo, hi, *q in doors if s == side] + [(lo, hi, *q) for s, lo, hi, *q in wins if s == side]; u = sorted({a, b, *[c for lo, hi, *_ in cut for c in (lo, hi)]})
        for u0, u1 in zip(u, u[1:]):
            if u1 - u0 < 0.02: continue
            hole = next((c for c in cut if c[0] <= u0 + 1e-6 and c[1] >= u1 - 1e-6), None); parts = [(0.0, top)] if hole is None else [(z0, z1) for z0, z1 in ((0.0, hole[2]), (min(hole[3], top), top)) if z1 - z0 > 0.02]
            for z0, z1 in parts:
                at = {"N": lambda p: (p, y0 + d), "S": lambda p: (p, y1 - d), "W": lambda p: (x0 + d, p), "E": lambda p: (x1 - d, p)}[side]; P = [[(*at(p), z) for z in (z0, z1)] for p in (u0, u1)]; uv = np.array([[(p / 4 % 1 + (p - u0) / 4 * 0 + 0, 0)] * 2 for p in (u0, u1)], float)
                for i, p in enumerate((u0, u1)):
                    for j, z in enumerate((z0, z1)): uv[i, j] = ((p - math.floor(u0 / 4) * 4) / 4, z / 4)
                n = {"N": (0, 1, 0), "S": (0, -1, 0), "W": (1, 0, 0), "E": (-1, 0, 0)}[side]; S.sheet(P, [[(p, z) for z in (z0, z1)] for p in (u0, u1)], m, "walltiles", n, uv)
                if z1 == top: q = {"N": (u0, u1, y0, y0 + 0.05), "S": (u0, u1, y1 - 0.05, y1), "W": (x0, x0 + 0.05, u0, u1), "E": (x1 - 0.05, x1, u0, u1)}[side]; S.rbox(*q, top, top + 0.045, st, 0.0, "tiletrim")

def build(key, L, downlight, ceiling):
    for rid, x, y, w, h in L["rects"]:
        if not rid.startswith("bath"): continue
        x0, y0, x1, y1 = x + 0.25, y + 0.25, x + w - 0.25, y + h - 0.25; p = PLACES[key][rid]; near = lambda a, b: abs(a - b) < 0.02; side = lambda q: "W" if near(q[0], x) and y < q[1] < y + h else "E" if near(q[0], x + w) and y < q[1] < y + h else "N" if near(q[1], y) and x < q[0] < x + w else "S" if near(q[1], y + h) and x < q[0] < x + w else None
        cut = lambda q, o: (side(q), (q[1] if side(q) in "WE" else q[0]) - q[2] / 2 - o, (q[1] if side(q) in "WE" else q[0]) + q[2] / 2 + o)
        doors = [cut(q, 0.34) for q in L["doors"] if side(q)]; wins = [(*cut(q, 0.11), (q[3] if len(q) > 3 else 3.0) - 0.09, (q[4] if len(q) > 4 else 7.0) + 0.09) for q in L["windows"] if side(q)]; tiles(x0, y0, x1, y1, doors, wins)
        with Frame(*p["tub"][:3]): tub(*p["tub"][3:])
        with Frame(*p["wc"]): wc()
        with Frame(*p["vanity"][:3]): vanity(p["vanity"][3])
        with Frame(*p["towel"][:3]): towel(p["towel"][3])
        with Frame(*p["mat"]): S.soft(0, 2.5 if p["towel"][3] > 1.5 else 2.2, 0, 1.45 if p["towel"][3] > 1.5 else 1.1, 0.0, 0.06, S.fabric("cloth_mat", (0.47, 0.42, 0.36)), r=0.028, puff=0.0, name="rug", m=3)
        t = p["tub"]; u, v = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[t[2]]; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; n = abs(u) * (x1 - x0) + abs(v) * (y1 - y0); tx, ty = (cx if not u else t[0]) + u * 1.25, (cy if not v else t[1]) + v * 1.25
        downlight(tx, ty, ceiling, 42); downlight(cx + u * (1.35 if n > 6 else 1.0), cy + v * (1.35 if n > 6 else 1.0), ceiling, 58)
