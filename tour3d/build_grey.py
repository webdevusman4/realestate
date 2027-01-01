"""
Plain grey model of one apartment type, rendered top-down and as a dollhouse.
Usage: python build_grey.py a|b|c OUTDIR
"""
import sys, math, os
sys.path.insert(0, os.path.dirname(__file__))
import bpy, bmesh
from mathutils import Vector
from layouts import LAYOUTS, CEILING, OPEN_PAIRS, LOW_WALL_ROOMS

FT = 0.3048
RES = 0.25          # grid cell, feet
WT = 0.45           # wall thickness, feet
PARAPET = 3.5

key, out, mode = sys.argv[1], sys.argv[2], sys.argv[3]  # mode: top | doll
CUT = 4.5 if mode == "doll" else None
L = LAYOUTS[key]
os.makedirs(out, exist_ok=True)

# ---------------------------------------------------------------- grid
cells = {}
for rid, x, y, w, h in L["rects"]:
    for i in range(round(x / RES), round((x + w) / RES)):
        for j in range(round(y / RES), round((y + h) / RES)):
            cells[(i, j)] = rid
xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
minx, maxx, miny, maxy = min(xs) * RES, (max(xs) + 1) * RES, min(ys) * RES, (max(ys) + 1) * RES

def kind(a, b):
    """wall type between ids a and b (None=empty): 'none' | 'full' | 'low'"""
    if a == b:
        return "none"
    if a and b and frozenset((a, b)) in OPEN_PAIRS:
        return "none"
    if (a is None and b in LOW_WALL_ROOMS) or (b is None and a in LOW_WALL_ROOMS):
        return "low"
    if a in LOW_WALL_ROOMS and b in LOW_WALL_ROOMS:
        return "none"
    return "full"

# vertical lines (between (i-1,j) and (i,j)) and horizontal (between (i,j-1),(i,j))
vruns, hruns = {}, {}   # key -> list of (start,end,kind)
def add(d, line, pos, k):
    d.setdefault(line, []).append((pos, k))
for (i, j) in list(cells):
    for di, dj in ((-1, 0), (1, 0)):
        pass
all_i = range(min(xs), max(xs) + 2); all_j = range(min(ys), max(ys) + 2)
for i in all_i:
    for j in range(min(ys), max(ys) + 1):
        k = kind(cells.get((i - 1, j)), cells.get((i, j)))
        if k != "none": add(vruns, i, j, k)
for j in all_j:
    for i in range(min(xs), max(xs) + 1):
        k = kind(cells.get((i, j - 1)), cells.get((i, j)))
        if k != "none": add(hruns, j, i, k)

def merge(lst):
    lst = sorted(lst); res = []
    for pos, k in lst:
        if res and res[-1][1] == pos and res[-1][2] == k:
            res[-1][1] = pos + 1
        else:
            res.append([pos, pos + 1, k])
    return res

doors = [d for d in L["doors"] if d[2] > 0.5]
wins = [w for w in L["windows"] if w[2] > 0.5]

def cuts_for(axis, line_ft, a0, a1):
    """openings on this wall run: list of (lo,hi,type)"""
    res = []
    for items, t in ((doors, "door"), (wins, "win")):
        for (x, y, w, *_) in items:
            if axis == "v":
                on, along = x, y
            else:
                on, along = y, x
            if abs(on - line_ft) <= 0.5 and a0 - 0.01 <= along <= a1 + 0.01:
                res.append((along - w / 2, along + w / 2, t))
    return sorted(res)

# ---------------------------------------------------------------- blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
def mat(name, col, rough=0.8):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    return m
M_WALL = mat("wall", (0.68, 0.68, 0.68)); M_FLOOR = mat("floor", (0.42, 0.42, 0.44))
M_TER = mat("terrace", (0.55, 0.55, 0.52)); M_BATH = mat("bath", (0.50, 0.53, 0.56))
M_SIDE = mat("ground", (0.93, 0.93, 0.93))

def box(x0, x1, y0, y1, z0, z1, m, name="b"):
    """feet; y is plan-down so blender y = -y"""
    cx, cy, cz = (x0 + x1) / 2 * FT, -(y0 + y1) / 2 * FT, (z0 + z1) / 2 * FT
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, cz))
    o = bpy.context.active_object; o.name = name
    o.scale = ((x1 - x0) * FT, (y1 - y0) * FT, (z1 - z0) * FT)
    o.data.materials.append(m)
    return o

_n = 0
def wall_piece(axis, line, a0, a1, z0, z1, h_kind, e0=False, e1=False):
    t = WT / 2
    if CUT is not None: z1 = min(z1, CUT)
    if a1 - a0 < 0.05 or z1 - z0 < 0.05: return
    global _n; _n += 1; z1 -= (_n % 40) * 0.004   # tiny height jitter: avoids coplanar-top shadow acne
    a0 -= t if e0 else 0; a1 += t if e1 else 0
    if axis == "v": box(line - t, line + t, a0, a1, z0, z1, M_WALL, "wall")
    else:           box(a0, a1, line - t, line + t, z0, z1, M_WALL, "wall")

def build_walls(runs, axis):
    """one solid box per straight wall run, openings cut with exact boolean (clean geometry, no coplanar faces)"""
    t = WT / 2
    for line, lst in runs.items():
        lf = line * RES
        for s_, e_, k in merge(lst):
            a0, a1 = s_ * RES - t + 0.03, e_ * RES + t - 0.03  # stay just inside the crossing wall: no coplanar faces
            top = PARAPET if k == "low" else CEILING
            if CUT is not None: top = min(top, CUT)
            global _n; _n += 1; top -= (_n % 50) * 0.004   # distinct top heights: no coplanar corner tops (shadow acne)
            w = box(lf - t, lf + t, a0, a1, 0, top, M_WALL, "wall") if axis == "v" else box(a0, a1, lf - t, lf + t, 0, top, M_WALL, "wall")
            if k == "low": continue
            for lo, hi, ty in cuts_for(axis, lf, s_ * RES, e_ * RES):
                z0, z1 = (-0.5, 7.0) if ty == "door" else (3.0, 7.0)
                c = box(lf - 1, lf + 1, lo, hi, z0, z1, M_WALL, "cut") if axis == "v" else box(lo, hi, lf - 1, lf + 1, z0, z1, M_WALL, "cut")
                md = w.modifiers.new("b", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = c; md.solver = "EXACT"
                bpy.context.view_layer.objects.active = w
                bpy.ops.object.modifier_apply(modifier="b")
                bpy.data.objects.remove(c, do_unlink=True)

build_walls(vruns, "v"); build_walls(hruns, "h")

# floors: per cell-row strips merged by room id (cheap: one box per rect, drawn in order)
seen = set()
for rid, x, y, w, h in L["rects"]:
    m = M_TER if rid in LOW_WALL_ROOMS else (M_BATH if rid.startswith("bath") else M_FLOOR)
    box(x, x + w, y, y + h, -0.4, 0.0, m, "floor")
for o in list(bpy.data.objects):
    if o.type == "MESH":
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
# ground plane
box(minx - 300, maxx + 300, miny - 300, maxy + 300, -0.6, -0.4, M_SIDE, "ground")

# labels (flat text on the floor)
NAMES = {"living": "Kitchen · Dining · Lounge", "drawing": "Drawing", "terrace": "Terrace", "balcony": "Balcony",
         "corridor": "", "lounge": "Lounge"}
def label(text, x, y, size=1.0):
    if not text: return
    c = bpy.data.curves.new("t", "FONT"); c.body = text; c.size = size * FT; c.align_x = "CENTER"; c.align_y = "CENTER"
    o = bpy.data.objects.new("t", c); scn.collection.objects.link(o)
    o.location = (x * FT, -y * FT, 0.01); o.data.materials.append(mat("txt", (0.05, 0.25, 0.55)))
done = set()
for rid, x, y, w, h in L["rects"]:
    if rid in done or rid == "corridor": continue
    done.add(rid)
    t = NAMES.get(rid) or (("Bed " + rid[-1] if rid[-1].isdigit() else "Bedroom") if rid.startswith("bed") else "Bath " + rid[-1] if rid.startswith("bath") else rid)
    label(t, x + w / 2, y + h / 2, 1.1 if rid in ("living", "drawing") or rid.startswith("bed") else 0.8)

# ---------------------------------------------------------------- light + render settings
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 2.2; sun.angle = math.radians(8)
so = bpy.data.objects.new("sun", sun); scn.collection.objects.link(so)
so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))
world = bpy.data.worlds.new("w"); scn.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.95, 0.96, 1.0, 1); bg.inputs[1].default_value = 0.7
scn.render.engine = "CYCLES"; scn.cycles.device = "CPU"; scn.cycles.samples = int(os.environ.get('SAMPLES', 48)); scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 1100
scn.view_settings.view_transform = "Standard"

cx, cy = (minx + maxx) / 2 * FT, -(miny + maxy) / 2 * FT
span = max(maxx - minx, maxy - miny) * FT

def shoot(name, kind_):
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co
    if kind_ == "top":
        cam.type = "ORTHO"; cam.ortho_scale = span * 1.18 * 1.45 if False else max((maxx - minx) * FT * 1.06, (maxy - miny) * FT * 1.06 * 1600 / 1100)
        co.location = (cx, cy, 40); co.rotation_euler = (0, 0, 0)
        # hide nothing: roof is off
    else:
        cam.lens = 32
        elev, az, dist = math.radians(52), math.radians(-90 + 0), span * 1.2
        co.location = (cx + dist * math.cos(elev) * math.cos(az) * 0.0, cy - dist * math.cos(elev), dist * math.sin(elev))
        d = Vector((cx, cy, 0.5)) - co.location
        co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scn.render.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True)

if mode == "top": shoot(f"{key}_top.png", "top")
else: shoot(f"{key}_dollhouse.png", "dollhouse")
print("size ft", maxx - minx, maxy - miny)
