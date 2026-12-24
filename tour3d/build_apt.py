"""
Furnished apartment: shell + furniture + daylight, rendered as a dollhouse (roof off) or as 360 panoramas / test views.
Usage:  python build_apt.py KEY MODE OUTFILE [arg]
  MODE = doll                    full dollhouse still
         doll_room  ROOM         dollhouse camera zoomed on one room (still)
         pano       ROOM         360 equirectangular from the room's eye point
         persp      ROOM         ordinary perspective test view (for checking quality)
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
def cuts_for(axis, line_ft, a0, a1):
    res = []
    for items, t in ((doors, "door"), (wins, "win")):
        for (x, y, w) in items:
            on, along = (x, y) if axis == "v" else (y, x)
            if abs(on - line_ft) <= 0.55 and a0 - 0.01 <= along <= a1 + 0.01:
                res.append((max(along - w / 2, a0 + 0.1), min(along + w / 2, a1 - 0.1), t))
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
    return S.wood_floor("oak")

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
            for lo, hi, ty in cuts_for(axis, lf, s_ * RES, e_ * RES):
                z0, z1 = (-0.5, 7.0) if ty == "door" else (3.0, 7.0)
                c = rbox(lf - 1, lf + 1, lo, hi, z0, z1, S.PAINT(), 0, "cut") if axis == "v" else rbox(lo, hi, lf - 1, lf + 1, z0, z1, S.PAINT(), 0, "cut")
                md = w.modifiers.new("b", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
                bpy.context.view_layer.objects.active = w; bpy.ops.object.modifier_apply(modifier="b")
                bpy.data.objects.remove(c, do_unlink=True)
                if ty == "win": windows_made.append((axis, lf, lo, hi))
                elif DOLL: pass
                else:
                    tt = 0.07  # architrave
                    for (p0, p1) in ((lo - 0.35, lo), (hi, hi + 0.35)):
                        (rbox(lf - t - tt, lf + t + tt, p0, p1, 0, 7.35, S.OAKLT(), 0.01, "arch") if axis == "v" else rbox(p0, p1, lf - t - tt, lf + t + tt, 0, 7.35, S.OAKLT(), 0.01, "arch"))
                    (rbox(lf - t - tt, lf + t + tt, lo - 0.35, hi + 0.35, 7.0, 7.35, S.OAKLT(), 0.01, "arch") if axis == "v" else rbox(lo - 0.35, hi + 0.35, lf - t - tt, lf + t + tt, 7.0, 7.35, S.OAKLT(), 0.01, "arch"))

build_walls(vr, "v"); build_walls(hr, "h")

for _i, (rid, x, y, w, h) in enumerate(L["rects"]):
    rbox(x - 0.2, x + w + 0.2, y - 0.2, y + h + 0.2, -0.35, 0.004 * (_i % 12), floor_mat(rid), 0, "floor")   # distinct heights: no coplanar seams
# model base
if DOLL:
    rbox(minx - 3, maxx + 3, miny - 3, maxy + 3, -1.1, -0.35, S.principled("base", (0.16, 0.16, 0.17), 0.5), 0.1, "base")

# window frames (+ cill)
fr = S.principled("winframe", (0.92, 0.92, 0.9), 0.35)
for axis, lf, lo, hi in ([] if DOLL else windows_made):
    t = WT / 2 + 0.05
    if axis == "v":
        rbox(lf - t, lf + t, lo - 0.12, hi + 0.12, 2.9, 3.08, fr, 0.01, "cill"); rbox(lf - t, lf + t, lo - 0.12, hi + 0.12, 6.92, 7.1, fr, 0.01, "head")
        rbox(lf - t, lf + t, lo - 0.12, lo, 2.9, 7.1, fr, 0.01, "jamb"); rbox(lf - t, lf + t, hi, hi + 0.12, 2.9, 7.1, fr, 0.01, "jamb")
        rbox(lf - 0.05, lf + 0.05, (lo + hi) / 2 - 0.04, (lo + hi) / 2 + 0.04, 3.0, 7.0, fr, 0, "mull")
    else:
        rbox(lo - 0.12, hi + 0.12, lf - t, lf + t, 2.9, 3.08, fr, 0.01, "cill"); rbox(lo - 0.12, hi + 0.12, lf - t, lf + t, 6.92, 7.1, fr, 0.01, "head")
        rbox(lo - 0.12, lo, lf - t, lf + t, 2.9, 7.1, fr, 0.01, "jamb"); rbox(hi, hi + 0.12, lf - t, lf + t, 2.9, 7.1, fr, 0.01, "jamb")
        rbox((lo + hi) / 2 - 0.04, (lo + hi) / 2 + 0.04, lf - 0.05, lf + 0.05, 3.0, 7.0, fr, 0, "mull")

# false ceiling (only when the roof is on)
def room_cells(rid):
    return {c for c, r in cells.items() if r == rid}
if not DOLL:
    ceil_m, cove_m = S.CEIL(), S.COVE()
    for rid, x, y, w, h in L["rects"]:
        if rid in LOW_WALL_ROOMS: continue
        rbox(x - 0.2, x + w + 0.2, y - 0.2, y + h + 0.2, CEILING, CEILING + 0.25, ceil_m, 0, "ceil")
        if rid.startswith("bath"): continue
        band, bh = 1.3, 0.8
        # perimeter drop only along edges that meet a wall (neighbour cell of another room)
        def nb(i, j): return cells.get((i, j))
        for side in "NSWE":
            if side == "N": probe = (round((x + w / 2) / RES), round(y / RES) - 1); box = (x, x + w, y, y + band); strip = (x + band, x + w - band, y + band, y + band + 0.12)
            if side == "S": probe = (round((x + w / 2) / RES), round((y + h) / RES)); box = (x, x + w, y + h - band, y + h); strip = (x + band, x + w - band, y + h - band - 0.12, y + h - band)
            if side == "W": probe = (round(x / RES) - 1, round((y + h / 2) / RES)); box = (x, x + band, y, y + h); strip = (x + band, x + band + 0.12, y + band, y + h - band)
            if side == "E": probe = (round((x + w) / RES), round((y + h / 2) / RES)); box = (x + w - band, x + w, y, y + h); strip = (x + w - band - 0.12, x + w - band, y + band, y + h - band)
            other = nb(*probe)
            if other == rid or (other and frozenset((other, rid)) in OPEN_PAIRS): continue
            rbox(box[0], box[1], box[2], box[3], CEILING - bh, CEILING + 0.06, ceil_m, 0.02, "drop")
            if strip[1] > strip[0] and strip[3] > strip[2]:
                rbox(strip[0] - (band if side in "NS" else 0) * 0, strip[1], strip[2], strip[3], CEILING - 0.02, CEILING + 0.02, cove_m, 0, "cove")
        # downlights
        nx, ny = max(1, round(w / 6)), max(1, round(h / 6))
        for i in range(nx):
            for j in range(ny):
                px, py = x + (i + 0.5) * w / nx, y + (j + 0.5) * h / ny
                wx, wy = px * FT, -py * FT
                spot = bpy.data.lights.new("dl", "SPOT"); spot.energy = 90; spot.spot_size = math.radians(120); spot.spot_blend = 0.8
                spot.color = (1.0, 0.82, 0.62); spot.shadow_soft_size = 0.05
                o = bpy.data.objects.new("dl", spot); scn.collection.objects.link(o); o.location = (wx, wy, (CEILING - 0.1) * FT)
                cyl(px, py, 0.28, CEILING - 0.03, CEILING, S.principled("dlglow", (1, 0.9, 0.75), 0.4, Emission_Color=(1, 0.85, 0.6, 1), Emission_Strength=6.0), 0.0, 24)
    # window portals + sun
    for axis, lf, lo, hi in windows_made:
        pass

# ------------------------------------------------------------------ furniture
def at(lx, ly, extra=0):
    wx, wy = S.to_world(lx, ly); return Frame(wx, wy, S._frame["rot"] + extra)

def bathroom(x, y, w, h, door):
    Wd, Dd = (w, h) if door in "NS" else (h, w)
    cfg = {"S": (x, y, 0), "N": (x + w, y + h, 180), "W": (x + w, y, 90), "E": (x, y + h, 270)}[door]
    with Frame(*cfg):
        with at(0.3 + 0.0, 0.25): S.tub(min(5.0, Wd - 0.6), 2.4)
        with at(0.35, Dd - 3.2, 270): S.wc()
        with at(Wd - 0.3, Dd - 3.4 + 0.0, 90) if False else at(Wd - 0.3, Dd - 1.2, 90): S.basin()

def bedroom_king(cx, wall_y, rot, side_gap=3.9):
    with Frame(cx, wall_y, rot):
        with at(0, -0.03): S.slat_wall(10.5, 4.4 if DOLL else 8.6)
        S.bed()
        with at(0, 7.4): S.bench(4.6, 1.5) if False else None
        with at(-side_gap, 0): S.side_table()
        with at(side_gap, 0): S.side_table()
        with at(0, 2.7): S.rug(7.0, 6.0)


def living_cluster_A():
    # kitchen run along north wall (y=8) + fridge, dining table, lounge seating
    with Frame(0.5, 8.3, 0): S.kitchen_run(8.5, True, True)
    with Frame(4.3, 13.0, 0): S.dining_table()
    with Frame(5.3, 26.5, 270): S.sofa(6.5, 3.0, (0.50, 0.40, 0.31))
    with Frame(10.6, 23.2, 0): S.coffee_table(1.5)
    with Frame(14.0, 22.0, 0): S.plant()
    with Frame(14.2, 30.2, 0): S.plant()

def furnish():
    if KEY == "a":
        # ---- Bedroom 1 : headboard on the north wall, wardrobe on the east wall, sofa at the foot
        bedroom_king(21.0, 0.25, 0)
        with Frame(29.5, 6.8, 90): S.wardrobe(4.5)
        with Frame(24.0, 11.25, 180): S.sofa(5.5, 2.6, (0.46, 0.40, 0.33))
        with Frame(27.0, 0.25, 0):
            if not DOLL: S.curtains(4.6)
        # ---- Bedroom 2 : headboard north, wardrobe west (south end), sofa south
        bedroom_king(22.5, 11.95, 0)
        with Frame(16.65, 22.8, 270): S.wardrobe(4.0)
        with Frame(26.5, 22.8, 180): S.sofa(5.0, 2.6, (0.46, 0.40, 0.33))
        # ---- Bedroom 3 : headboard north, wardrobe east, window south
        bedroom_king(27.0, 23.45, 0)
        with Frame(34.5, 24.0, 90): S.wardrobe(6.0)
        with Frame(33.3, 33.0, 0): S.plant()
        # ---- Drawing room
        with Frame(-8.55, 21.5, 90): S.sofa(7.0, 3.0, (0.47, 0.37, 0.28))
        with Frame(-1.0, 33.7, 180): S.sofa(7.0, 3.0, (0.47, 0.37, 0.28))
        with Frame(4.6, 22.0, 90): S.tv_unit(7.0)
        with Frame(-3.2, 22.5, 0): S.rug(8.0, 9.0, (0.58, 0.20, 0.17), (0.25, 0.10, 0.08))
        with Frame(-3.2, 27.0, 0): S.coffee_table(1.5)
        with Frame(3.6, 33.0, 0): S.plant()
        with Frame(-7.9, 31.0, 0): S.plant()
        living_cluster_A()
        # ---- baths + terrace
        bathroom(11.4, 0, 5, 8, "S"); bathroom(29.73, 11.5, 5, 8, "W"); bathroom(16.4, 26.5, 5, 8, "N"); bathroom(5, 27, 5.5, 7, "N")
        with Frame(35.6, 3.2, 270): S.armchair((0.45, 0.40, 0.30))
        with Frame(35.6, 8.0, 270): S.armchair((0.45, 0.40, 0.30))
        with Frame(36.6, 5.6, 0): S.coffee_table(1.0, 1.3)
        with Frame(38.0, 10.6, 0): S.plant()
        with Frame(37.0, 21.5, 0): S.plant()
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
    S.daylight(sun_elev=42, sun_rot=215, strength=1.0)
    rbox(-30000, 30000, -30000, 30000, -70, -69, S.principled("outside", (0.42, 0.40, 0.36), 0.9), 0, "base")
    for axis, lf, lo, hi in windows_made:
        c = (lo + hi) / 2
        if axis == "v": S.portal(lf, c, hi - lo, "v")
        else: S.portal(c, lf, hi - lo, "h")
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

scn.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("done", MODE, ARG)
