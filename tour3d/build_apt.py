"""
Furnished apartment: shell + furniture + daylight, rendered as a dollhouse (roof off) or as 360 panoramas / test views.
Usage:  python build_apt.py KEY MODE OUTFILE [arg]
  MODE = doll                    full dollhouse still
         doll_room  ROOM         dollhouse camera zoomed on one room (still)
         pano       ROOM         360 equirectangular from the room's eye point
         persp      ROOM         ordinary perspective test view (for checking quality)
         save                    furnished apartment with the roof on, written to OUTFILE as .blend (input of walk/)
Env: SAMPLES, RES_X, RES_Y
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from layouts import LAYOUTS, CEILING, OPEN_PAIRS, LOW_WALL_ROOMS
import scene_lib as S
from scene_lib import Frame, FT, rbox, cyl

KEY, MODE, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
ARG = sys.argv[4] if len(sys.argv) > 4 else None
DOLL = MODE.startswith("doll") or MODE == "clips"
CUT = 4.5 if DOLL else None
L = LAYOUTS[KEY]
RES, WT, PARAPET = 0.25, 0.45, 3.5

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ------------------------------------------------------------------ grid
cells = {}
for rid, x, y, w, h in L["rects"]:
    for i in range(round(x / RES), round((x + w) / RES)):
        for j in range(round(y / RES), round((y + h) / RES)):
            cells[(i, j)] = rid
xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
minx, maxx, miny, maxy = min(xs) * RES, (max(xs) + 1) * RES, min(ys) * RES, (max(ys) + 1) * RES

def kind(a, b):
    if a == b: return "none"
    if a and b and frozenset((a, b)) in OPEN_PAIRS: return "none"
    if (a is None and b in LOW_WALL_ROOMS) or (b is None and a in LOW_WALL_ROOMS): return "low"
    if a in LOW_WALL_ROOMS and b in LOW_WALL_ROOMS: return "none"
    return "full"

vr, hr = {}, {}
for i in range(min(xs), max(xs) + 2):
    for j in range(min(ys), max(ys) + 1):
        k = kind(cells.get((i - 1, j)), cells.get((i, j)))
        if k != "none": vr.setdefault(i, []).append((j, k))
for j in range(min(ys), max(ys) + 2):
    for i in range(min(xs), max(xs) + 1):
        k = kind(cells.get((i, j - 1)), cells.get((i, j)))
        if k != "none": hr.setdefault(j, []).append((i, k))

def merge(lst):
    res = []
    for pos, k in sorted(lst):
        if res and res[-1][1] == pos and res[-1][2] == k: res[-1][1] = pos + 1
        else: res.append([pos, pos + 1, k])
    return res

doors = [d for d in L["doors"] if d[2] > 0.5]
wins = [w for w in L["windows"] if w[2] > 0.5]
closed = L.get("closed", [])
def cuts_for(axis, line_ft, a0, a1):
    """openings on one straight wall run: (from, to, type, bottom, top)"""
    res = []
    for items, t in ((doors, "door"), (wins, "win")):
        for (x, y, w, *z) in items:
            on, along = (x, y) if axis == "v" else (y, x)
            if abs(on - line_ft) <= 0.55 and a0 - 0.01 <= along <= a1 + 0.01:
                z0, z1 = (-0.5, 7.0) if t == "door" else (z or (3.0, 7.0))
                res.append((max(along - w / 2, a0 + 0.1), min(along + w / 2, a1 - 0.1), "shut" if t == "door" and (x, y) in closed else t, z0, z1))
    return sorted(res)

# ------------------------------------------------------------------ materials per room
FLOOR_KIND = {  # from the plans: bedrooms wooden, kitchen / drawing (Type A, C) tiled
    "a": dict(bed="wood", living="tile", drawing="tile", lounge="tile", corridor="wood"),
    "b": dict(bed="wood", living="wood", drawing="wood", lounge="wood", corridor="wood"),
    "c": dict(bed="wood", living="tile", drawing="wood", lounge="wood", corridor="wood"),
}[KEY]
def floor_mat(rid):
    if rid in LOW_WALL_ROOMS: return S.tile_mat("stone", (0.62, 0.58, 0.52), (0.56, 0.52, 0.47), 1.5, 0.02, 0.6)
    if rid.startswith("bath"): return S.tile_mat("bathtile", (0.66, 0.67, 0.68), (0.60, 0.61, 0.63), 1.0, 0.015, 0.18)
    k = "bed" if rid.startswith("bed") else rid
    if FLOOR_KIND.get(k) == "tile": return S.tile_mat("porcelain", (0.66, 0.60, 0.50), (0.61, 0.55, 0.46), 2.0, 0.012, 0.15)
    return S.wood_floor("oak", turn=90 if KEY == "a" else 0)   # Type A plan: planks run up and down the page

# ------------------------------------------------------------------ shell
windows_made = []
def wall_box(axis, lf, a0, a1, top, mat=None):
    t = WT / 2
    return rbox(lf - t, lf + t, a0, a1, 0, top, mat or S.PAINT(), 0, "wall") if axis == "v" else rbox(a0, a1, lf - t, lf + t, 0, top, mat or S.PAINT(), 0, "wall")

_n = 0
def build_walls(runs, axis):
    global _n
    t = WT / 2
    for line, lst in runs.items():
        lf = line * RES
        for s_, e_, k in merge(lst):
            a0, a1 = s_ * RES - t + 0.03, e_ * RES + t - 0.03
            top = PARAPET if k == "low" else CEILING + 0.25
            if CUT is not None: top = min(top, CUT)
            _n += 1; top -= (_n % 50) * 0.004
            w = wall_box(axis, lf, a0, a1, top)
            if k == "low":
                (rbox(lf - t - 0.06, lf + t + 0.06, a0 - 0.03, a1 + 0.03, top, top + 0.15, S.principled("cope", (0.8, 0.78, 0.72), 0.5), 0, "wallcope") if axis == "v"
                 else rbox(a0 - 0.03, a1 + 0.03, lf - t - 0.06, lf + t + 0.06, top, top + 0.15, S.principled("cope", (0.8, 0.78, 0.72), 0.5), 0, "wallcope")); continue
            for lo, hi, ty, z0, z1 in cuts_for(axis, lf, s_ * RES, e_ * RES):
                c = rbox(lf - 1, lf + 1, lo, hi, z0, z1, S.PAINT(), 0, "cut") if axis == "v" else rbox(lo, hi, lf - 1, lf + 1, z0, z1, S.PAINT(), 0, "cut")
                md = w.modifiers.new("b", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
                bpy.context.view_layer.objects.active = w; bpy.ops.object.modifier_apply(modifier="b")
                bpy.data.objects.remove(c, do_unlink=True)
                if ty == "win": windows_made.append((axis, lf, lo, hi, z0, z1))
                elif DOLL: pass
                else:
                    tt = 0.07  # architrave
                    for (p0, p1) in ((lo - 0.35, lo), (hi, hi + 0.35)):
                        (rbox(lf - t - tt, lf + t + tt, p0, p1, 0, 7.35, S.OAKLT(), 0.01, "arch") if axis == "v" else rbox(p0, p1, lf - t - tt, lf + t + tt, 0, 7.35, S.OAKLT(), 0.01, "arch"))
                    (rbox(lf - t - tt, lf + t + tt, lo - 0.35, hi + 0.35, 7.0, 7.35, S.OAKLT(), 0.01, "arch") if axis == "v" else rbox(lo - 0.35, hi + 0.35, lf - t - tt, lf + t + tt, 7.0, 7.35, S.OAKLT(), 0.01, "arch"))
                    if ty == "shut":
                        with (Frame(lf, lo, 90) if axis == "v" else Frame(lo, lf, 0)): S.door_leaf(hi - lo)

build_walls(vr, "v"); build_walls(hr, "h")

def rects_of(cs):
    """split a set of grid cells into a few non-overlapping rectangles (i0, i1, j0, j1)"""
    left, res = set(cs), []
    while left:
        i, j = min(left, key=lambda c: (c[1], c[0])); i1 = i
        while (i1, j) in left: i1 += 1
        j1 = j + 1
        while all((q, j1) in left for q in range(i, i1)): j1 += 1
        for q in range(i, i1):
            for r in range(j, j1): left.discard((q, r))
        res.append((i, i1, j, j1))
    return res

def slab(cs, z0, z1, mat, name):
    """one flat slab over a set of cells, in real coordinates. Nothing overlaps, so there are no black seams"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); vs = {}
    def v(i, j, z):
        if (i, j, z) not in vs: vs[(i, j, z)] = bm.verts.new((i * RES * FT, -j * RES * FT, z * FT))
        return vs[(i, j, z)]
    for i0, i1, j0, j1 in rects_of(cs):
        bm.faces.new([v(i0, j0, z1), v(i0, j1, z1), v(i1, j1, z1), v(i1, j0, z1)]); bm.faces.new([v(i0, j0, z0), v(i1, j0, z0), v(i1, j1, z0), v(i0, j1, z0)])
    for (di, dj) in ((-1, 0), (1, 0), (0, -1), (0, 1)):              # sides: merged runs of border edges
        edge = {c for c in cs if (c[0] + di, c[1] + dj) not in cs}
        for c in sorted(edge):
            k = (c[0], c[1] - 1) if di else (c[0] - 1, c[1])
            if k in edge: continue
            e = c
            while ((e[0], e[1] + 1) if di else (e[0] + 1, e[1])) in edge: e = (e[0], e[1] + 1) if di else (e[0] + 1, e[1])
            if di: i = c[0] + (di > 0); q = [(i, c[1]), (i, e[1] + 1)]
            else: j = c[1] + (dj > 0); q = [(c[0], j), (e[0] + 1, j)]
            f = [v(*q[0], z0), v(*q[1], z0), v(*q[1], z1), v(*q[0], z1)]
            bm.faces.new(f if (di > 0 or dj < 0) else f[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); me.materials.append(mat); return o

rooms_cells = {}
for c, r in cells.items(): rooms_cells.setdefault(r, set()).add(c)
for rid, cs in rooms_cells.items(): slab(cs, -0.35, 0.0, floor_mat(rid), "floor")

# skirting along every room wall, interrupted at the doors
if not DOLL:
    sk = S.principled("skirting", (0.90, 0.88, 0.84), 0.45); t = WT / 2
    for runs, axis in ((vr, "v"), (hr, "h")):
        for line, lst in runs.items():
            lf = line * RES
            for side in (-1, 1):
                def inside(p):
                    r = cells.get((line - (side < 0), p) if axis == "v" else (p, line - (side < 0)))
                    return r is not None and r not in LOW_WALL_ROOMS and not r.startswith("bath")
                for s_, e_, k in merge([(p, "k") for p, kk in lst if kk == "full" and inside(p)]):
                    pts = [s_ * RES + t]
                    for lo, hi, ty, *_ in cuts_for(axis, lf, s_ * RES, e_ * RES):
                        if ty != "win": pts += [lo - 0.35, hi + 0.35]
                    pts.append(e_ * RES - t)
                    for q0, q1 in zip(pts[::2], pts[1::2]):
                        if q1 - q0 < 0.1: continue
                        a, b = sorted((lf + side * t, lf + side * (t + 0.05)))
                        (rbox(a, b, q0, q1, 0, 0.33, sk, 0.0, "baseskirt") if axis == "v" else rbox(q0, q1, a, b, 0, 0.33, sk, 0.0, "baseskirt"))
# model base
if DOLL:
    rbox(minx - 3, maxx + 3, miny - 3, maxy + 3, -1.1, -0.35, S.principled("base", (0.16, 0.16, 0.17), 0.5), 0.1, "base")

# window frames (+ cill)
fr = S.principled("winframe", (0.92, 0.92, 0.9), 0.35)
for axis, lf, lo, hi, z0, z1 in ([] if DOLL else windows_made):
    t = WT / 2 + 0.05
    def bar(a, b, d, zz0, zz1, bev, nm):
        return rbox(lf - d, lf + d, a, b, zz0, zz1, fr, bev, nm) if axis == "v" else rbox(a, b, lf - d, lf + d, zz0, zz1, fr, bev, nm)
    bar(lo - 0.12, hi + 0.12, t, z0 - 0.1, z0 + 0.08, 0.01, "cill"); bar(lo - 0.12, hi + 0.12, t, z1 - 0.08, z1 + 0.1, 0.01, "head")
    bar(lo - 0.12, lo + 0.02, t, z0 - 0.1, z1 + 0.1, 0.01, "jamb"); bar(hi - 0.02, hi + 0.12, t, z0 - 0.1, z1 + 0.1, 0.01, "jamb")
    m = (lo + hi) / 2
    for a, b in ((lo, lo + 0.16), (hi - 0.16, hi), (m - 0.09, m + 0.09)): bar(a, b, 0.09, z0, z1, 0.01, "sash")   # sliding window: two sashes
    for a, b in ((z0, z0 + 0.18), (z1 - 0.18, z1)): bar(lo, hi, 0.088, a, b, 0.01, "sash")

# false ceiling (only when the roof is on): a dropped border with a hidden light strip, raised middle
def shrink(cs, k):
    return {(i, j) for (i, j) in cs if all((i + a, j + b) in cs for a in (-k, 0, k) for b in (-k, 0, k)) and all((i + a, j + b) in cs for a in range(-k, k + 1) for b in (-k, k)) and all((i + a, j + b) in cs for a in (-k, k) for b in range(-k, k + 1))}
def grow(cs, k):
    return {(i + a, j + b) for (i, j) in cs for a in range(-k, k + 1) for b in range(-k, k + 1)}
if not DOLL:
    ceil_m, cove_m = S.CEIL(), S.COVE()
    regions, seen = [], set()
    for rid in rooms_cells:                                       # rooms that are open to each other share one ceiling
        if rid in seen or rid in LOW_WALL_ROOMS: continue
        grp, todo = set(), [rid]
        while todo:
            q = todo.pop()
            if q in grp: continue
            grp.add(q); todo += [o for o in rooms_cells if frozenset((o, q)) in OPEN_PAIRS]
        seen |= grp; regions.append((rid, set().union(*(rooms_cells[g] for g in grp))))
    DROP, LIP = 0.8, 0.28
    for rid, cs in regions:
        if rid.startswith("bath"): slab(cs, CEILING, CEILING + 0.25, ceil_m, "ceil"); continue
        tray = shrink(cs, 6); tray = grow(shrink(tray, 6), 6) & tray           # border 1'-6"; leftovers narrower than 3' stay flat
        lip = tray - shrink(tray, 2)                                          # thin ledge that hides the light strip
        slab(cs - tray, CEILING - DROP, CEILING + 0.25, ceil_m, "ceil")
        if not tray: continue
        slab(tray, CEILING, CEILING + 0.25, ceil_m, "ceil"); slab(lip, CEILING - DROP, CEILING - DROP + LIP, ceil_m, "ceil")
        strip = tray - shrink(tray, 1); slab(strip, CEILING - DROP + LIP + 0.01, CEILING - DROP + LIP + 0.05, cove_m, "cove")
    # downlights
    for rid, x, y, w, h in L["rects"]:
        if rid in LOW_WALL_ROOMS or rid.startswith("bath"): continue
        nx, ny = max(1, round(w / 6)), max(1, round(h / 6))
        for i in range(nx):
            for j in range(ny):
                px, py = x + (i + 0.5) * w / nx, y + (j + 0.5) * h / ny
                flat = next((True for r, cs in regions if (int(px // RES), int(py // RES)) in cs and (int(px // RES), int(py // RES)) not in grow(shrink(shrink(cs, 6), 6), 6)), False)
                zc = CEILING - (DROP if flat else 0)
                spot = bpy.data.lights.new("dl", "SPOT"); spot.energy = 70; spot.spot_size = math.radians(120); spot.spot_blend = 0.8
                spot.color = (1.0, 0.82, 0.62); spot.shadow_soft_size = 0.05
                o = bpy.data.objects.new("dl", spot); scn.collection.objects.link(o); o.location = (px * FT, -py * FT, (zc - 0.1) * FT)
                cyl(px, py, 0.24, zc - 0.03, zc + 0.02, S.principled("dlglow", (1, 0.9, 0.75), 0.4, Emission_Color=(1, 0.85, 0.6, 1), Emission_Strength=6.0), 0.0, 24); cyl(px, py, 0.31, zc - 0.02, zc + 0.02, fr, 0, 24)

# ------------------------------------------------------------------ furniture
def at(lx, ly, extra=0):
    wx, wy = S.to_world(lx, ly); return Frame(wx, wy, S._frame["rot"] + extra)

def bathroom(x, y, w, h, door):
    Wd, Dd = (w, h) if door in "NS" else (h, w)
    cfg = {"S": (x, y, 0), "N": (x + w, y + h, 180), "W": (x + w, y, 90), "E": (x, y + h, 270)}[door]
    with Frame(*cfg):
        with at(0.3 + 0.0, 0.25): S.tub(min(5.0, Wd - 0.6), 2.4)
        with at(0.35, max(3.4, Dd - 3.2), 270): S.wc()
        with at(Wd - 0.3, min(max(2.75, Dd - 3.4), Dd - 2.3), 90): S.basin()      # stays inside the room (it used to stick through the door wall)

def bedroom_king(cx, wall_y, rot, side_gap=3.9, panel=10.5, length=6.8):
    with Frame(cx, wall_y, rot):
        with at(0, -0.03): S.slat_wall(panel, 4.4 if DOLL else 8.6)
        S.bed(l=length)
        with at(-side_gap, 0): S.side_table()
        with at(side_gap, 0): S.side_table()
        with at(0, 2.7): S.rug(7.0, 6.0)


BEIGE, TAUPE, BROWN = (0.50, 0.43, 0.35), (0.42, 0.38, 0.33), (0.40, 0.31, 0.24)
def art(x, y, rot, w, h, z=4.0, seed=1):
    if DOLL: return
    with Frame(x, y, rot): S.frame_art(w, h, z, seed)
def drapes(x, y, rot, width, h=8.9, z0=0.1, folds=4):
    if DOLL: return
    with Frame(x, y, rot): S.curtains(width, h, sheer=False, z0=z0, folds=folds)

def furnish_a():
    """furniture stands where the printed plan draws it (walls sit on the 3-inch grid, so inside faces are at line +- 0.225)"""
    # ---- kitchen: L-shaped counter in the north-west corner, fridge next to the entrance
    with Frame(0.25, 8.25, 0): S.kitchen_run(4.9, True, False, hob=False)
    with Frame(0.25, 13.4, 270): S.kitchen_run(2.95, False, False, sink=False)
    with Frame(0.25, 16.5, 270): S.fridge()
    # ---- dining: long side north-south
    with Frame(10.5, 9.3, 90): S.dining_table(6.0, 3.4, 3, ends=False)
    # ---- lounge: sofa on the south wall, wooden table in front, glazing beside it
    with Frame(13.9, 26.7, 180): S.sofa(7.2, 2.9, BEIGE)
    with Frame(10.3, 19.9, 0): S.rug(8.0, 5.4, (0.50, 0.45, 0.38), (0.30, 0.24, 0.19))
    with Frame(8.1, 21.0, 0): S.coffee_rect(3.6, 1.7)
    with Frame(5.95, 26.0, 0): S.floor_lamp()
    with Frame(15.0, 26.15, 0): S.plant(5.2, 0.42, 3)
    with Frame(16.25, 16.8, 90): S.console(3.6, 0.95)
    if not DOLL:
        with Frame(16.27, 18.6, 90): S.wall_mirror(1.15, 5.3)
    art(9.6, 26.77, 180, 3.3, 2.3, 4.2, 4); art(5.23, 22.2, 270, 2.0, 2.7, 3.9, 2); art(5.23, 24.8, 270, 2.0, 2.7, 3.9, 5); art(16.27, 21.35, 90, 1.9, 2.6, 4.0, 3)
    # ---- bedroom 1: bed on the north wall, sofa at its foot, wardrobe on the east wall
    bedroom_king(22.0, 0.25, 0, panel=9.6, length=6.2)
    with Frame(29.5, 0.3, 90): S.wardrobe(8.4, 1.9)
    with Frame(26.0, 11.25, 180): S.sofa(5.2, 2.3, TAUPE)
    # ---- bedroom 2: bed on the south wall, sofa on the north wall, wardrobe along the west wall
    bedroom_king(23.9, 22.75, 180, panel=9.6, length=6.2)
    with Frame(16.75, 22.7, 270): S.wardrobe(7.9, 1.8)
    with Frame(21.2, 11.75, 0): S.sofa(5.2, 2.3, TAUPE)
    # ---- bedroom 3: bed on the south wall, sofa on the north wall, wardrobe and window on the east wall
    bedroom_king(27.3, 34.25, 180, length=6.4)
    with Frame(34.5, 23.3, 90): S.wardrobe(6.9)
    with Frame(25.2, 23.25, 0): S.sofa(5.0, 2.3, TAUPE)
    with Frame(33.6, 33.35, 0): S.plant(5.0, 0.6, 5)
    drapes(34.5, 32.4, 90, 2.9, folds=3); art(27.7, 23.24, 0, 3.4, 2.3, 4.2, 7)
    # ---- drawing room: three sofas around the rug, TV on the wall towards the lounge
    with Frame(-5.6, 20.3, 0): S.sofa(6.6, 2.8, BROWN)
    with Frame(-8.75, 30.2, 270): S.sofa(6.6, 2.8, BROWN)
    with Frame(1.0, 33.75, 180): S.sofa(6.8, 2.8, BROWN)
    with Frame(4.75, 23.2, 90): S.tv_unit(7.0)
    with Frame(-2.0, 23.6, 0): S.rug(7.8, 6.2, (0.42, 0.12, 0.10), (0.20, 0.07, 0.06))
    with Frame(-3.8, 25.9, 0): S.coffee_rect(3.6, 1.7)
    with Frame(2.2, 32.9, 0): S.plant(4.6, 0.8, 7)
    with Frame(-7.6, 32.6, 0): S.plant(4.6, 0.8, 9)
    if not DOLL:                                                 # outside faces of the light well next to the lounge glazing: facade colour, not indoor paint
        fc = S.principled("facade", (0.40, 0.36, 0.31), 0.85)
        rbox(10.73, 10.76, 27.3, 34.2, -0.3, 10.2, fc, 0, "wallfacade"); rbox(16.24, 16.27, 27.3, 34.7, -0.3, 10.2, fc, 0, "wallfacade")
    # ---- baths + terrace
    bathroom(11.4, 0, 5, 8, "E"); bathroom(29.73, 11.5, 5, 8, "W"); bathroom(16.4, 26.5, 5, 8, "N"); bathroom(5, 27, 5.5, 7, "W")
    with Frame(35.6, 3.2, 270): S.armchair((0.45, 0.40, 0.30))
    with Frame(35.6, 8.0, 270): S.armchair((0.45, 0.40, 0.30))
    with Frame(36.6, 5.6, 0): S.coffee_table(1.0, 1.3)
    with Frame(38.0, 10.6, 0): S.plant()
    with Frame(37.0, 21.5, 0): S.plant()

def furnish():
    if KEY == "a": furnish_a()
    elif KEY == "b":
        with Frame(0.5, 0.3, 0): S.kitchen_run(9.0, True, True)
        with Frame(4.5, 4.7, 0): S.dining_table()
        with Frame(16.2, 18.2, 180): S.sofa(5.5, 3.0, (0.50, 0.40, 0.31))
        with Frame(13.4, 15.0, 0): S.coffee_table(1.5)
        with Frame(6.0, 12.5, 0): S.plant()
        bedroom_king(25.0, 0.25, 0)
        with Frame(16.65, 6.0, 270): S.wardrobe(5.7)
        with Frame(32.0, 11.2, 180): S.sofa(5.0, 2.6, (0.46, 0.40, 0.33))
        if not DOLL:
            with Frame(25.0, 0.25, 0): S.curtains(4.6)
        bedroom_king(25.0, 29.75, 180)
        with Frame(16.65, 29.5, 270): S.wardrobe(5.5)
        with Frame(27.0, 18.9, 0): S.sofa(5.0, 2.6, (0.46, 0.40, 0.33))
        with Frame(30.0, 18.2, 180): S.sofa(5.0, 2.6, (0.50, 0.40, 0.31)) if False else None
        with Frame(26.0, 11.7, 0): S.sofa(5.0, 2.6, (0.50, 0.42, 0.33))
        with Frame(17.4, 17.5, 0): S.plant()
        with Frame(-7.1, 13.0, 90): S.sofa(7.0, 3.0, (0.47, 0.37, 0.28))
        with Frame(-1.0, 25.1, 180): S.sofa(6.5, 3.0, (0.47, 0.37, 0.28))
        with Frame(4.6, 16.5, 90): S.tv_unit(7.0)
        with Frame(-2.0, 13.5, 0): S.rug(7.0, 8.5, (0.58, 0.20, 0.17), (0.25, 0.10, 0.08))
        with Frame(-2.0, 17.5, 0): S.coffee_table(1.4)
        bathroom(32.4, 0, 5, 7, "W"); bathroom(32.4, 23, 5, 7, "W"); bathroom(5, 18.5, 5, 7, "N")
        with Frame(38.6, 9.0, 270): S.armchair((0.45, 0.40, 0.30))
        with Frame(38.6, 13.4, 270): S.armchair((0.45, 0.40, 0.30))
        with Frame(40.2, 15.8, 0): S.plant()
    else:  # c
        with Frame(12.5, 24.8, 180): S.kitchen_run(7.2, True, False)
        with Frame(5.25, 19.0, 90): S.kitchen_run(3.5, False, False)
        with Frame(11.5, 15.5, 0): S.dining_table()
        with Frame(14.5, 9.0, 0): S.plant() if False else None
        with Frame(15.0, 12.7, 0): S.plant()
        with Frame(0.45, 2.2, 90): S.sofa(7.0, 3.0, (0.47, 0.37, 0.28))
        with Frame(11.9, 1.0, 90): S.tv_unit(6.5)
        with Frame(7.2, 3.0, 0): S.rug(6.0, 7.5, (0.58, 0.20, 0.17), (0.25, 0.10, 0.08))
        with Frame(7.2, 6.8, 0): S.coffee_table(1.4)
        with Frame(5.5, 12.6, 0): S.plant()
        bedroom_king(26.0, 0.25, 0)
        with Frame(17.55, 7.3, 270): S.wardrobe(7.0)
        with Frame(29.5, 11.2, 180): S.sofa(5.0, 2.6, (0.46, 0.40, 0.33))
        if not DOLL:
            with Frame(26.0, 0.25, 0): S.curtains(4.6)
        with Frame(15.0, 10.0, 0): S.armchair((0.45, 0.40, 0.30)) if False else None
        bathroom(12.33, 0, 5, 7, "S"); bathroom(33.33, 0, 7, 7, "W")
        with Frame(36.0, 8.0, 270): S.armchair((0.45, 0.40, 0.30))
        with Frame(37.8, 11.8, 0): S.plant()
    S.smooth_all()

furnish()

# ------------------------------------------------------------------ cameras / lights / render
ROOMS = {  # room -> eye point (feet) for the 360 view; standing on free floor, not on the bed
    "a": {"bed1": (26.6, 4.2), "bed2": (28.3, 16.0), "bed3": (27.0, 32.5), "drawing": (0.5, 27.5), "living": (3.0, 19.2)},
    "b": {"bed1": (30.6, 4.5), "bed2": (30.6, 24.5), "drawing": (1.0, 21.0), "living": (8.0, 12.0)},
    "c": {"bed": (31.8, 6.0), "drawing": (9.8, 10.8), "living": (16.5, 21.5)},
}[KEY]

if not DOLL:
    S.daylight(sun_elev=42, sun_rot=215, strength=1.0); S.skyline(((minx + maxx) / 2, (miny + maxy) / 2))
    for axis, lf, lo, hi, z0, z1 in windows_made:
        c = (lo + hi) / 2
        if axis == "v": S.portal(lf, c, hi - lo, "v", z0, z1)
        else: S.portal(c, lf, hi - lo, "h", z0, z1)
else:
    world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.90, 0.91, 0.93, 1); bg.inputs[1].default_value = 1.0
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.2; sun.angle = math.radians(6)
    so = bpy.data.objects.new("sun", sun); scn.collection.objects.link(so); so.rotation_euler = (math.radians(48), math.radians(8), math.radians(-35))

scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = int(os.environ.get("SAMPLES", 64)); scn.cycles.use_denoising = True
scn.cycles.max_bounces = 8; scn.cycles.diffuse_bounces = 4; scn.cycles.glossy_bounces = 3; scn.cycles.transmission_bounces = 2
scn.cycles.sample_clamp_indirect = 8.0
scn.view_settings.view_transform = "AgX"; scn.view_settings.exposure = float(os.environ.get("EXPOSURE", -0.45 if DOLL else -0.9))
scn.render.resolution_x = int(os.environ.get("RES_X", 1600)); scn.render.resolution_y = int(os.environ.get("RES_Y", 900))
scn.render.image_settings.file_format = "JPEG"; scn.render.image_settings.quality = 92

def room_bounds(room):
    rs = [r for r in L["rects"] if r[0] == room]
    x0 = min(r[1] for r in rs); x1 = max(r[1] + r[3] for r in rs); y0 = min(r[2] for r in rs); y1 = max(r[2] + r[4] for r in rs)
    return x0, x1, y0, y1

cx, cy = (minx + maxx) / 2 * FT, -(miny + maxy) / 2 * FT
span = max(maxx - minx, maxy - miny) * FT
def doll_cam(target_xy, dist, elev=50, az=0, lens=32):
    tx, ty = target_xy
    e, a = math.radians(elev), math.radians(az)
    loc = (tx * FT + dist * math.cos(e) * math.sin(a), -ty * FT - dist * math.cos(e) * math.cos(a), dist * math.sin(e))
    return S.persp_camera(loc, (tx * FT, -ty * FT, 0.8), lens)

if MODE == "doll":
    doll_cam(((minx + maxx) / 2, (miny + maxy) / 2 + 1.0), span * 1.2)
elif MODE == "doll_room":
    x0, x1, y0, y1 = room_bounds(ARG)
    doll_cam(((x0 + x1) / 2, (y0 + y1) / 2 + 0.8), max(x1 - x0, y1 - y0) * FT * 1.5 + 3, 52)
elif MODE == "pano":
    ex, ey = ROOMS[ARG]
    S.pano_camera(ex, ey, 5.0, yaw=0)
    scn.render.resolution_x = int(os.environ.get("RES_X", 2560)); scn.render.resolution_y = int(os.environ.get("RES_Y", 1280))
elif MODE == "persp":
    x0, x1, y0, y1 = room_bounds(ARG)
    # corner view: stand in the SW corner (inside), look at the NE
    S.persp_camera(((x0 + 0.9) * FT, -(y1 - 0.9) * FT, 4.9 * FT), (((x0 + x1) / 2 + 1.5) * FT, -((y0 + y1) / 2 - 1.5) * FT, 3.0 * FT), 17)
def smooth(t): return t * t * (3 - 2 * t)
def set_cam(co, loc, tgt):
    co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

if MODE == "clips":
    # OUT is a directory; ARG ignored. Per room: zoom-in frames (overview -> room) and a subtle loop; overview loop too.
    NZ, NL = int(os.environ.get("NZ", 30)), int(os.environ.get("NL", 20))
    cam = bpy.data.cameras.new("c"); cam.lens = 32
    co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co
    def pose(target_xy, dist, elev, az):
        tx, ty = target_xy; e, a = math.radians(elev), math.radians(az)
        loc = Vector((tx * FT + dist * math.cos(e) * math.sin(a), -ty * FT - dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
        return loc, Vector((tx * FT, -ty * FT, 0.8))
    ov = ((minx + maxx) / 2, (miny + maxy) / 2 + 1.0, span * 1.2, 50)
    def room_pose(r):
        x0, x1, y0, y1 = room_bounds(r)
        return ((x0 + x1) / 2, (y0 + y1) / 2 + 0.8, max(x1 - x0, y1 - y0) * FT * 1.5 + 3, 52)
    only = os.environ.get("ONLY")
    targets = {"overview": ov}
    for r in ROOMS: targets[r] = room_pose(r)
    scn.render.resolution_x, scn.render.resolution_y = int(os.environ.get("RES_X", 1280)), int(os.environ.get("RES_Y", 720))
    os.makedirs(OUT, exist_ok=True)
    def render_to(path, p0, p1, t, az_off=0.0):
        txy = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        d = p0[2] + (p1[2] - p0[2]) * t; el = p0[3] + (p1[3] - p0[3]) * t
        loc, tgt = pose(txy, d, el, az_off); set_cam(co, loc, tgt)
        scn.render.filepath = path; bpy.ops.render.render(write_still=True)
    for name, p in targets.items():
        if only and name not in only.split(","): continue
        d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
        if name != "overview":
            for i in range(NZ):                                   # zoom in: overview -> room
                render_to(f"{d}/in_{i:03d}.jpg", ov, p, smooth(i / (NZ - 1)))
        for i in range(NL):                                       # loop half: eases out and back (ping-pong in ffmpeg)
            k = (1 - math.cos(math.pi * i / (NL - 1))) / 2
            render_to(f"{d}/loop_{i:03d}.jpg", p, p, 0.0, az_off=4.0 * k)
    print("clips done"); sys.exit(0)

if MODE == "save":
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False); print("saved", OUT); sys.exit(0)

scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("done", MODE, ARG)
