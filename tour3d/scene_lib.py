"""
Shared helpers: materials, rounded boxes, furniture built from code, daylight, cameras.
All plan coordinates are FEET, x right, y DOWN (same as the plan images). Blender y = -y.
"""
import math, random, bpy, bmesh
from mathutils import Vector

FT = 0.3048
_frame = dict(cx=0.0, cy=0.0, rot=0.0)
_made = []

# ------------------------------------------------------------------ frames
class Frame:
    def __init__(self, cx, cy, rot=0.0): self.v = (cx, cy, rot)
    def __enter__(self): self.old = dict(_frame); _frame.update(cx=self.v[0], cy=self.v[1], rot=self.v[2])
    def __exit__(self, *a): _frame.update(self.old)

def to_world(lx, ly):
    t = math.radians(_frame["rot"]); c, s = math.cos(t), math.sin(t)
    return _frame["cx"] + lx * c - ly * s, _frame["cy"] + lx * s + ly * c

# ------------------------------------------------------------------ materials
_mats = {}
def principled(name, col, rough=0.5, metal=0.0, **kw):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in kw.items(): b.inputs[k.replace("_", " ")].default_value = v
    _mats[name] = m; return m

def emissive(name, col, strength):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = strength
    _mats[name] = m; return m

def _nodes(m):
    nt = m.node_tree; return nt, nt.nodes, nt.links, nt.nodes["Principled BSDF"]

def wood_floor(name="oak", c1=(0.40, 0.24, 0.12), c2=(0.27, 0.15, 0.07), plank=(0.55, 4.0), turn=0):
    """planked wooden floor: brick texture as planks + stretched noise as grain. Planks run along x, or along y with turn=90"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, n, l, b = _nodes(m)
    tc = n.new("ShaderNodeTexCoord"); ro = n.new("ShaderNodeMapping"); ro.inputs["Rotation"].default_value = (0, 0, math.radians(turn))
    l.new(tc.outputs["Object"], ro.inputs["Vector"])
    mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (plank[0] * FT),) * 3
    l.new(ro.outputs["Vector"], mp.inputs["Vector"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.37; br.offset_frequency = 2; br.squash = 1.0
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1); br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar"].default_value = (0.10, 0.055, 0.028, 1); br.inputs["Mortar Size"].default_value = 0.006; br.inputs["Mortar Smooth"].default_value = 0.2
    br.inputs["Bias"].default_value = -0.2; br.inputs["Brick Width"].default_value = plank[1] / plank[0]; br.inputs["Row Height"].default_value = 1.0
    l.new(mp.outputs["Vector"], br.inputs["Vector"])
    gm = n.new("ShaderNodeMapping"); gm.inputs["Scale"].default_value = (1.2, 22, 22)
    l.new(ro.outputs["Vector"], gm.inputs["Vector"])
    gn = n.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 2.2; gn.inputs["Detail"].default_value = 5
    l.new(gm.outputs["Vector"], gn.inputs["Vector"])
    rp = n.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.3; rp.color_ramp.elements[0].color = (0.62, 0.60, 0.58, 1)
    rp.color_ramp.elements[1].position = 0.75; rp.color_ramp.elements[1].color = (1.12, 1.10, 1.08, 1); l.new(gn.outputs["Fac"], rp.inputs["Fac"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    l.new(br.outputs["Color"], mix.inputs[6]); l.new(rp.outputs["Color"], mix.inputs[7])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.34; b.inputs["Coat Weight"].default_value = 0.2; b.inputs["Coat Roughness"].default_value = 0.2
    _mats[name] = m; return m

def tile_mat(name, c1=(0.78, 0.74, 0.66), c2=(0.70, 0.66, 0.58), size=2.0, grout=0.02, rough=0.25):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, n, l, b = _nodes(m)
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / (size * FT), 1 / (size * FT), 1)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    ck = n.new("ShaderNodeTexChecker"); ck.inputs["Color1"].default_value = (*c1, 1); ck.inputs["Color2"].default_value = (*c2, 1)
    l.new(mp.outputs["Vector"], ck.inputs["Vector"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0
    br.inputs["Color1"].default_value = (1, 1, 1, 1); br.inputs["Color2"].default_value = (1, 1, 1, 1)
    br.inputs["Mortar"].default_value = (0.72, 0.70, 0.66, 1); br.inputs["Mortar Size"].default_value = grout
    br.inputs["Brick Width"].default_value = 0.5; br.inputs["Row Height"].default_value = 0.5; br.inputs["Scale"].default_value = 1.0
    l.new(mp.outputs["Vector"], br.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    l.new(ck.outputs["Color"], mix.inputs[6]); l.new(br.outputs["Color"], mix.inputs[7])
    l.new(mix.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough
    _mats[name] = m; return m

def fabric(name, col, rough=0.9, bump=0.25, scale=900):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, n, l, b = _nodes(m)
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = 0.4
    tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 4
    l.new(tc.outputs["Object"], no.inputs["Vector"])
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.002
    l.new(no.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    _mats[name] = m; return m

PALETTES = [((0.93, 0.89, 0.82), (0.85, 0.66, 0.45), (0.72, 0.45, 0.30), (0.42, 0.45, 0.38), (0.20, 0.27, 0.32)),
            ((0.92, 0.90, 0.85), (0.80, 0.74, 0.63), (0.55, 0.60, 0.58), (0.33, 0.42, 0.45), (0.80, 0.55, 0.36)),
            ((0.94, 0.91, 0.86), (0.88, 0.76, 0.62), (0.63, 0.50, 0.40), (0.79, 0.61, 0.48), (0.30, 0.25, 0.23))]
def art_mat(seed, w, h):
    """abstract layered-hills picture, drawn here with numpy (own artwork, nothing copied)"""
    import numpy as np
    name = f"art{seed}"
    if name in _mats: return _mats[name]
    r = np.random.default_rng(seed); W, H = 420, int(420 * h / w); x = np.linspace(0, 1, W)[None, :]; y = np.linspace(0, 1, H)[:, None]; pal = [np.array(c) for c in PALETTES[seed % 3]]
    im = pal[0] * np.ones((H, W, 3)) * (1 - 0.06 * y[..., None]); asp = h / w; cx, cy, rad = r.uniform(0.3, 0.7), r.uniform(0.66, 0.78), r.uniform(0.11, 0.16)
    k = np.clip((rad - np.hypot(x - cx, (y - cy) * asp)) * 90, 0, 1)[..., None]; im = im * (1 - k) + pal[1] * k
    for i in range(6):
        c = 0.62 - 0.105 * i + 0.07 * np.sin(x * r.uniform(2.5, 6) + r.uniform(0, 6)) + 0.03 * np.sin(x * r.uniform(8, 14) + r.uniform(0, 6))
        k = np.clip((c - y) * 140, 0, 1)[..., None]; col = pal[(i + 1) % 5] * (1 - 0.10 * np.clip((c - y) * 3, 0, 1))[..., None]; im = im * (1 - k) + col * k
    im = np.clip(im + r.normal(0, 0.012, (H, W, 1)), 0, 1); img = bpy.data.images.new(name, W, H); img.pixels.foreach_set(np.dstack([im, np.ones((H, W))]).astype(np.float32).ravel()); img.pack()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = _nodes(m); t = n.new("ShaderNodeTexImage"); t.image = img
    l.new(t.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.7; _mats[name] = m; return m

def leaf_mat():
    if "leaf2" in _mats: return _mats["leaf2"]
    m = bpy.data.materials.new("leaf2"); m.use_nodes = True
    nt, n, l, b = _nodes(m)
    tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 9.0
    l.new(tc.outputs["Object"], no.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position, e[0].color = 0.35, (0.030, 0.085, 0.022, 1); e[1].position, e[1].color = 0.70, (0.105, 0.215, 0.050, 1)
    l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    _mats["leaf2"] = m; return m

PAINT = lambda: principled("paint", (0.86, 0.83, 0.77), 0.7)
CEIL = lambda: principled("ceiling", (0.93, 0.92, 0.89), 0.9)
WALNUT = lambda: principled("walnut", (0.20, 0.10, 0.05), 0.35, Coat_Weight=0.2)
OAKLT = lambda: principled("oaklight", (0.55, 0.38, 0.22), 0.4)
WHITE = lambda: principled("white", (0.9, 0.9, 0.9), 0.4)
MARBLE = lambda: principled("marble", (0.92, 0.91, 0.89), 0.12, Coat_Weight=0.4)
STEEL = lambda: principled("steel", (0.65, 0.66, 0.68), 0.25, 1.0)
BRASS = lambda: principled("brass", (0.80, 0.58, 0.26), 0.3, 0.75)
BLACK = lambda: principled("black", (0.02, 0.02, 0.025), 0.2)
GREEN = lambda: principled("leaf", (0.10, 0.28, 0.08), 0.6)
POT = lambda: principled("pot", (0.55, 0.50, 0.44), 0.5)
FRAME = lambda: principled("frame", (0.30, 0.22, 0.15), 0.5)
GLASSF = lambda: principled("glassish", (0.7, 0.8, 0.85), 0.05, Transmission_Weight=0.0)
LAMP = lambda: emissive("lampglow", (1.0, 0.72, 0.42), 6.0)
COVE = lambda: emissive("cove", (1.0, 0.76, 0.5), 14.0)
SCREEN = lambda: principled("screen", (0.01, 0.012, 0.015), 0.08)

# ------------------------------------------------------------------ primitives (local frame, feet)
def _finish(o, mat, bevel, seg=3):
    o.data.materials.append(mat)
    if bevel > 0:
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel * FT; md.segments = seg; md.limit_method = "ANGLE"; md.harden_normals = True
    _made.append(o); return o

def _new(name, bm, loc):
    """object from a bmesh. Much faster than bpy.ops: those refresh the whole scene for every single box"""
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o); o.location = loc; return o

_jn = 0
def _j():
    global _jn; _jn += 1
    return (((_jn * 37) % 13) - 6) * 0.0011

def rbox(x0, x1, y0, y1, z0, z1, mat, bevel=0.03, name="box", seg=3):
    if not name.startswith(("wall", "cut", "floor", "ceil", "base")):
        x0 += _j(); x1 += _j(); y0 += _j(); y1 += _j(); z0 += _j() if z0 > 0.01 else 0; z1 += _j()
    lx, ly = (x0 + x1) / 2, (y0 + y1) / 2
    wx, wy = to_world(lx, ly)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); o = _new(name, bm, (wx * FT, -wy * FT, (z0 + z1) / 2 * FT))
    o.scale = (abs(x1 - x0) * FT, abs(y1 - y0) * FT, abs(z1 - z0) * FT)
    o.rotation_euler = (0, 0, -math.radians(_frame["rot"]))
    return _finish(o, mat, bevel, seg)

def cyl(lx, ly, r, z0, z1, mat, bevel=0.0, verts=32, name="cyl", r2=None):
    wx, wy = to_world(lx, ly)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r * FT, radius2=(r if r2 is None else r2) * FT, depth=(z1 - z0) * FT)
    o = _new(name, bm, (wx * FT, -wy * FT, (z0 + z1) / 2 * FT))
    return _finish(o, mat, bevel)

def ball(lx, ly, lz, r, mat, sx=1, sy=1, sz=1, name="ball"):
    wx, wy = to_world(lx, ly)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r * FT)
    o = _new(name, bm, (wx * FT, -wy * FT, lz * FT)); o.scale = (sx, sy, sz)
    o.rotation_euler = (0, 0, -math.radians(_frame["rot"]))
    return _finish(o, mat, 0)

def cushion(cx, cy, cz, w, h, d, mat, tilt=18, turn=0, name="cushion2"):
    """soft pillow standing on its long edge: w wide, h high, d thick, leaning back by tilt degrees (front = local +y)"""
    n = 14; bm = bmesh.new(); t, u0 = math.radians(tilt), math.radians(turn); grid = {}
    for sd in (-1, 1):
        for i in range(n + 1):
            for j in range(n + 1):
                a, b = 2 * i / n - 1, 2 * j / n - 1; edge = i in (0, n) or j in (0, n)
                if edge and sd == 1: grid[(1, i, j)] = grid[(-1, i, j)]; continue
                puff = ((1 - abs(a) ** 2.6) * (1 - abs(b) ** 2.6)) ** 0.42; pin = 1 - 0.07 * (1 - abs(b) ** 2) * abs(a) ** 6
                x, z, y = a * w / 2 * (1 - 0.06 * (1 - b * b) * abs(a) ** 8), b * h / 2 * (1 - 0.06 * (1 - a * a) * abs(b) ** 8), sd * d / 2 * puff
                y, z = y * math.cos(t) - z * math.sin(t), z * math.cos(t) + y * math.sin(t); x, y = x * math.cos(u0) - y * math.sin(u0), x * math.sin(u0) + y * math.cos(u0)
                wx, wy = to_world(cx + x, cy + y); grid[(sd, i, j)] = bm.verts.new((wx * FT, -wy * FT, (cz + z) * FT))
    for sd in (-1, 1):
        for i in range(n):
            for j in range(n): bm.faces.new([grid[(sd, i, j)], grid[(sd, i + 1, j)], grid[(sd, i + 1, j + 1)], grid[(sd, i, j + 1)]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = _new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

def smooth_all():
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.split(".")[0] not in ("wall", "floor", "ceil", "base", "cope"):
            for p in o.data.polygons: p.use_smooth = True

# ------------------------------------------------------------------ furniture (local: front = +y, back/headboard = y 0)
def bed(w=6.0, l=6.8, fab=(0.82, 0.78, 0.70), duvet=(0.88, 0.86, 0.82), head=(0.55, 0.50, 0.44), accent=(0.42, 0.30, 0.20)):
    """king bed, headboard at y=0, centred on x=0"""
    f = fabric("bed_head", head, 0.95, 0.3); d = fabric("bed_duvet", duvet, 0.95, 0.35, 500); ac = fabric("bed_accent", accent, 0.9, 0.3)
    rbox(-w / 2 - 0.2, w / 2 + 0.2, 0, 0.5, 0.0, 4.2, f, 0.12, "headboard", 5)         # upholstered headboard
    rbox(-w / 2 - 0.1, w / 2 + 0.1, 0.4, l, 0.35, 1.05, WALNUT(), 0.06, "bedbase")      # frame
    rbox(-w / 2, w / 2, 0.55, l - 0.1, 1.0, 1.75, fabric("sheet", (0.93, 0.92, 0.89), 0.9, 0.1), 0.18, "mattress", 5)
    rbox(-w / 2 - 0.05, w / 2 + 0.05, 2.7, l + 0.15, 1.55, 1.95, d, 0.28, "duvet", 8)       # duvet over lower part
    rbox(-w / 2 - 0.07, w / 2 + 0.07, 2.55, 3.35, 1.7, 2.1, d, 0.18, "duvetfold", 8)       # turned-down fold
    rbox(-w / 2 - 0.06, w / 2 + 0.06, l - 1.6, l + 0.18, 1.6, 1.99, ac, 0.15, "runner", 5)  # bed runner
    for px in (-w / 4, w / 4):                                                               # two sleeping pillows and one smaller cushion per side, one in the middle
        cushion(px, 0.98, 2.42, 2.55, 1.55, 0.62, fabric("pillow", (0.93, 0.92, 0.88), 0.9, 0.1), 24)
        cushion(px * 0.93, 1.52, 2.30, 1.75, 1.25, 0.52, fabric("pillow2", (0.52, 0.38, 0.27), 0.9, 0.25), 30)
    cushion(0, 2.02, 2.16, 1.45, 0.95, 0.45, fabric("pillow3", (0.76, 0.68, 0.52), 0.9, 0.25), 34)

def side_table(lamp=True):
    rbox(-0.8, 0.8, 0, 1.5, 0.0, 1.75, WALNUT(), 0.04, "sidetable")
    rbox(-0.7, 0.7, 1.46, 1.52, 0.9, 1.6, principled("drawerline", (0.12, 0.06, 0.03), 0.4), 0.01, "drawer")
    rbox(-0.18, 0.18, 1.52, 1.58, 1.22, 1.28, BRASS(), 0.02, "knob")
    if lamp:
        cyl(0, 0.75, 0.22, 1.75, 2.05, BRASS(), 0.02)
        cyl(0, 0.75, 0.05, 2.05, 2.6, BRASS())
        cyl(0, 0.75, 0.5, 2.6, 3.35, LAMP(), 0.0, 32, r2=0.36)
        if lamp == "decor": decor_table_top(1.75)

def wardrobe(length=6.0, depth=2.0, h=8.0):
    """built-in wardrobe: body against y=0 wall (doors face +y)"""
    rbox(0, length, 0, depth, 0, h, WALNUT(), 0.02, "wr")
    n = max(2, round(length / 1.5))
    for i in range(n):
        x0 = i * length / n
        rbox(x0 + 0.03, x0 + length / n - 0.03, depth - 0.02, depth + 0.05, 0.1, h - 0.1, principled("wrdoor", (0.34, 0.20, 0.10), 0.3, Coat_Weight=0.25), 0.02, "wrdoor")
        hx = x0 + (length / n - 0.18 if i % 2 == 0 else 0.18)
        rbox(hx - 0.03, hx + 0.03, depth + 0.05, depth + 0.12, 3.4, 4.8, BRASS(), 0.01, "wrhandle")

def rug(w, l, col=(0.46, 0.40, 0.33), border=(0.20, 0.14, 0.10)):
    rbox(-w / 2, w / 2, 0, l, 0.0, 0.05, fabric("rug_b", border, 0.95, 0.6, 300), 0.01, "rug")
    rbox(-w / 2 + 0.35, w / 2 - 0.35, 0.35, l - 0.35, 0.05, 0.08, fabric("rug_c", col, 0.95, 0.6, 300), 0.01, "rug")

def sofa(w=7.5, d=3.0, col=(0.52, 0.40, 0.30), back_h=3.0):
    f = fabric("sofa_" + "".join(f"{int(c*99)}" for c in col), col, 0.92, 0.35, 400)
    rbox(0, w, 0, d, 0.25, 1.35, f, 0.2, "sofabase", 5)
    rbox(0, w, 0, 0.9, 0.9, back_h, f, 0.25, "sofaback", 5)
    for side in (0, w - 0.7):
        rbox(side, side + 0.7, 0, d, 0.9, 2.2, f, 0.25, "sofaarm", 5)
    n = 3 if w > 6 else 2
    cw = (w - 1.4) / n
    for i in range(n):
        x0 = 0.7 + i * cw
        rbox(x0 + 0.03, x0 + cw - 0.03, 0.9, d - 0.05, 1.3, 1.95, f, 0.22, "cushion", 5)
    rbox(0.5, w - 0.5, 0.05, 0.35, 1.6, 2.3, fabric("sofa_bk", tuple(c * 0.9 for c in col), 0.92, 0.35, 400), 0.2, "backcushion", 5)
    for x in (0.2, w - 0.45):
        rbox(x, x + 0.25, 0.15, 0.3, 0.0, 0.3, WALNUT(), 0.02, "sofaleg")
    for px, c, tn in ((1.35, (0.70, 0.60, 0.42), 12), (w - 1.35, (0.36, 0.41, 0.42), -12)):
        cushion(px, 1.28, 2.52, 1.45, 1.35, 0.5, fabric("scatter%d" % int(c[0] * 99), c, 0.9, 0.3), 22, tn)

def armchair(col=(0.45, 0.42, 0.36)):
    sofa(3.0, 3.0, col, 3.0)

def coffee_table(r=1.5, h=1.4):
    cyl(0, 0, r, h - 0.12, h, principled("glasstop", (0.8, 0.85, 0.85), 0.08), 0.02, 48)
    cyl(0, 0, r * 0.75, 0.6, 0.72, WALNUT(), 0.02, 48)
    for a in range(3):
        t = a * 2 * math.pi / 3
        cyl(math.cos(t) * r * 0.45, math.sin(t) * r * 0.45, 0.06, 0, h - 0.12, BRASS(), 0.0, 12)

def tv_unit(w=7.0):
    rbox(0, w, 0, 1.6, 0.9, 1.8, WALNUT(), 0.03, "tvunit")
    for i in range(3):
        rbox(i * w / 3 + 0.04, (i + 1) * w / 3 - 0.04, 1.58, 1.64, 0.95, 1.75, principled("tvdoor", (0.30, 0.17, 0.09), 0.35), 0.01, "tvdoor")
    rbox(w / 2 - 2.4, w / 2 + 2.4, 0.5, 0.65, 2.0, 4.8, SCREEN(), 0.02, "tv")
    rbox(w / 2 - 0.5, w / 2 + 0.5, 0.45, 0.8, 1.8, 2.0, BLACK(), 0.02, "tvstand")

def dining_table(l=7.0, w=3.6, n_side=3, ends=True):
    rbox(0, l, 0, w, 2.3, 2.45, principled("dtop", (0.30, 0.18, 0.09), 0.25, Coat_Weight=0.3), 0.03, "dtop")
    rbox(0.5, l - 0.5, 0.3, w - 0.3, 1.9, 2.3, WALNUT(), 0.02, "dskirt")
    for x in (0.35, l - 0.55):
        for y in (0.3, w - 0.5):
            rbox(x, x + 0.2, y, y + 0.2, 0, 2.3, WALNUT(), 0.03, "dleg")
    chairs = []
    for i in range(n_side):
        x = (i + 0.5) * l / n_side
        chairs += [(x, -0.75, 0), (x, w + 0.75, 180)]
    if ends: chairs += [(-0.9, w / 2, 90), (l + 0.9, w / 2, 270)]
    for cx, cy, rot in chairs:
        wx, wy = to_world(cx, cy)
        with Frame(wx, wy, _frame["rot"] + rot):
            dining_chair()
    cyl(l / 2, w / 2, 0.45, 2.45, 2.52, principled("runnerc", (0.85, 0.82, 0.75), 0.8), 0.0, 8)
    cyl(l / 2, w / 2, 0.22, 2.45, 3.0, principled("vase", (0.75, 0.80, 0.78), 0.1), 0.02, 24, r2=0.12)

def dining_chair():
    f = fabric("chair_fab", (0.70, 0.62, 0.50), 0.9, 0.3)
    rbox(-0.8, 0.8, -0.8, 0.8, 1.4, 1.65, f, 0.1, "seat")
    rbox(-0.8, 0.8, 0.65, 0.8, 1.6, 3.2, f, 0.1, "chairback")
    for x in (-0.7, 0.6):
        for y in (-0.7, 0.6):
            rbox(x, x + 0.1, y, y + 0.1, 0, 1.4, WALNUT(), 0.02, "chairleg")

def curtains(width=5.5, h=9.4, col=(0.84, 0.80, 0.72), sheer=True, z0=0.4, folds=7):
    """sheer (optional) + side drapes hung on the wall at y=0, facing +y"""
    rbox(-width / 2 - 0.4, width / 2 + 0.4, 0.08, 0.2, h, h + 0.15, BRASS(), 0.04, "rod")
    if sheer: rbox(-width / 2, width / 2, 0.15, 0.17, 0.5, h, principled("sheer", (0.93, 0.91, 0.86), 0.9), 0.0, "sheercur")
    f = fabric("drape", col, 0.95, 0.3, 200)
    for side in (-1, 1):
        for i in range(folds):
            x = side * (width / 2 + 0.55 - i * 0.26); d = 0.35 + 0.12 * math.sin(i * 1.9)
            rbox(x - 0.13, x + 0.13, 0.2, 0.2 + d, z0, h, f, 0.07, "fold", 4)

def plant(h=4.8, spread=1.0, seed=1, leaves=95):
    """potted plant: thin curved stems with separate bent leaves (one mesh)"""
    cyl(0, 0, 0.42, 0, 1.25, POT(), 0.04, 32, r2=0.58); cyl(0, 0, 0.52, 1.2, 1.22, principled("soil", (0.05, 0.035, 0.025), 0.95), 0, 24)
    rnd = random.Random(seed * 7919 + int(h * 10)); wx, wy = to_world(0, 0)
    me = bpy.data.meshes.new("leaves"); bm = bmesh.new(); me2 = bpy.data.meshes.new("stems"); bs = bmesh.new()
    stems = []
    for i in range(7):
        a = i * 2.4 + rnd.uniform(-0.3, 0.3); lean = (0.15 + 0.75 * (i % 4) / 3) * spread; top = h * (1.0 - 0.1 * (i % 4)) - rnd.uniform(0, 0.25)
        stems.append((a, lean, top)); prev = None
        for k in range(9):
            t = k / 8; r = lean * t * t; p = Vector((math.cos(a) * (0.1 + r), math.sin(a) * (0.1 + r), 1.2 + (top - 1.2) * t)) * FT
            ring = [bs.verts.new(p + Vector((math.cos(q * 2.094), math.sin(q * 2.094), 0)) * 0.028 * FT * (1.2 - 0.6 * t)) for q in range(3)]
            if prev:
                for q in range(3): bs.faces.new([prev[q], prev[(q + 1) % 3], ring[(q + 1) % 3], ring[q]])
            prev = ring
    for i in range(leaves):
        a, lean, top = stems[i % 7]; t = 0.28 + 0.72 * ((i // 7) + rnd.random()) / (leaves / 7); t = min(t, 1.0); r = lean * t * t
        base = Vector((math.cos(a) * (0.1 + r), math.sin(a) * (0.1 + r), 1.2 + (top - 1.2) * t))
        yaw = i * 2.399 + rnd.uniform(-0.35, 0.35); L = rnd.uniform(0.75, 1.15) * (1.12 - 0.35 * t); W = L * 0.24; up = rnd.uniform(0.35, 0.95) * (0.5 + 0.7 * t)
        d = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-d.y, d.x, 0)); rows = []
        for k in range(7):
            u = k / 6; wd = W * math.sin(math.pi * min(1.0, 0.06 + 0.94 * u) ** 0.8); c = base + d * (L * u) + Vector((0, 0, up * L * u - 1.05 * L * u * u * (0.6 + 0.4 * up)))
            rows.append([bm.verts.new((c + sd * (wd * q) + Vector((0, 0, abs(q) * wd * 0.35))) * FT) for q in (-1, 0, 1)])
        for k in range(6):
            for q in (0, 1): bm.faces.new([rows[k][q], rows[k][q + 1], rows[k + 1][q + 1], rows[k + 1][q]])
    for m_, b_, mt, nm in ((me, bm, leaf_mat(), "leaves"), (me2, bs, principled("stem", (0.10, 0.12, 0.04), 0.7), "stems")):
        b_.to_mesh(m_); b_.free(); o = bpy.data.objects.new(nm, m_); bpy.context.scene.collection.objects.link(o)
        o.location = (wx * FT, -wy * FT, 0); m_.materials.append(mt)

def frame_art(w=3.0, h=2.2, z=4.0, seed=1):
    """framed abstract picture: slim frame, white mount, picture. Bottom edge at z"""
    rbox(-w / 2, w / 2, 0, 0.13, z, z + h, FRAME(), 0.02, "frame")
    rbox(-w / 2 + 0.09, w / 2 - 0.09, 0.10, 0.137, z + 0.09, z + h - 0.09, principled("mount", (0.90, 0.89, 0.86), 0.8), 0, "mount")
    b = 0.3; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); vs = []
    for x, zz in ((-w / 2 + b, z + b), (w / 2 - b, z + b), (w / 2 - b, z + h - b), (-w / 2 + b, z + h - b)):
        wx, wy = to_world(x, 0.15); vs.append(bm.verts.new((wx * FT, -wy * FT, zz * FT)))
    f = bm.faces.new(vs)
    for lp, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = t
    _new("art", bm, (0, 0, 0)).data.materials.append(art_mat(seed, w - 2 * b, h - 2 * b))

def door_leaf(w, h=6.97, col=(0.24, 0.125, 0.06)):
    """shut panel door centred on the wall line, x 0..w"""
    m = principled("doorwood", col, 0.38, Coat_Weight=0.15)
    rbox(0.02, w - 0.02, -0.07, 0.07, 0.03, h, m, 0.01, "doorleaf")
    for z0, z1 in ((0.7, 2.9), (3.5, h - 0.6)):
        for sd in (-1, 1):
            rbox(0.45, w - 0.45, *sorted((sd * 0.068, sd * 0.105)), z0, z1, m, 0.03, "doorpanel")
    for sd in (-1, 1):
        rbox(w - 0.38, w - 0.26, *sorted((sd * 0.07, sd * 0.09)), 3.0, 3.6, BRASS(), 0.01, "doorplate")
        rbox(w - 0.75, w - 0.28, *sorted((sd * 0.17, sd * 0.22)), 3.3, 3.37, BRASS(), 0.02, "doorhandle")
        rbox(w - 0.36, w - 0.28, *sorted((sd * 0.08, sd * 0.2)), 3.3, 3.37, BRASS(), 0.01, "doorneck")

def fridge():
    rbox(0, 2.9, 0, 2.4, 0.05, 6.1, STEEL(), 0.05, "fridge")
    rbox(0.02, 2.88, 2.4, 2.44, 3.98, 4.02, BLACK(), 0.0, "fridgegap")
    for z0, z1 in ((2.4, 3.8), (4.2, 5.4)): rbox(2.55, 2.63, 2.47, 2.56, z0, z1, STEEL(), 0.02, "fridgehandle")

def coffee_rect(l=3.6, w=1.7, h=1.35):
    """low wooden coffee table, as on the Type A plan"""
    t = principled("ctop", (0.27, 0.165, 0.09), 0.35, Coat_Weight=0.15)
    rbox(0, l, 0, w, h - 0.16, h, t, 0.02, "ctop"); rbox(0.25, l - 0.25, 0.2, w - 0.2, 0.42, 0.52, t, 0.01, "cshelf")
    for x in (0.12, l - 0.30):
        for y in (0.12, w - 0.30): rbox(x, x + 0.18, y, y + 0.18, 0, h - 0.16, BLACK(), 0.01, "cleg")
    rbox(0.55, 1.35, 0.45, 1.05, h, h + 0.09, principled("book1", (0.25, 0.20, 0.30), 0.6), 0.01, "book"); rbox(0.6, 1.3, 0.5, 1.0, h + 0.09, h + 0.17, principled("book2", (0.70, 0.55, 0.30), 0.6), 0.01, "book")
    cyl(l - 0.95, w / 2, 0.30, h, h + 0.10, principled("tray", (0.62, 0.60, 0.55), 0.4), 0.02, 32); cyl(l - 0.95, w / 2, 0.13, h + 0.1, h + 0.55, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 24, r2=0.08)

def console(l=3.6, d=0.95, h=2.7):
    """slim wall console with a lamp, books and a round mirror above"""
    t = principled("ctop", (0.27, 0.165, 0.09), 0.35, Coat_Weight=0.15)
    rbox(0, l, 0, d, h - 0.14, h, t, 0.015, "constop"); rbox(0.1, l - 0.1, 0.08, d - 0.08, 0.55, 0.63, t, 0.01, "consshelf")
    for x in (0.06, l - 0.16):
        for y in (0.06, d - 0.16): rbox(x, x + 0.1, y, y + 0.1, 0, h - 0.14, BRASS(), 0.01, "consleg")
    cyl(0.55, d / 2, 0.20, h, h + 0.10, BRASS(), 0.01, 32); cyl(0.55, d / 2, 0.035, h + 0.1, h + 0.75, BRASS(), 0, 16); cyl(0.55, d / 2, 0.40, h + 0.75, h + 1.4, LAMP(), 0, 40, r2=0.30)
    rbox(l - 1.5, l - 0.75, 0.2, 0.7, h, h + 0.09, principled("book1", (0.25, 0.20, 0.30), 0.6), 0.01, "book"); rbox(l - 1.45, l - 0.8, 0.22, 0.68, h + 0.09, h + 0.17, principled("book2", (0.70, 0.55, 0.30), 0.6), 0.01, "book")
    cyl(l - 0.42, d / 2, 0.17, h, h + 0.75, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 28, r2=0.09)

def wall_mirror(r=1.15, z=5.1):
    """round mirror on the wall y=0, facing +y"""
    for rad, y0, y1, m in ((r + 0.07, 0.0, 0.09, BRASS()), (r, 0.08, 0.10, principled("mirror", (0.8, 0.85, 0.9), 0.02, 0.9))):
        cyl(0, (y0 + y1) / 2, rad, z - (y1 - y0) / 2, z + (y1 - y0) / 2, m, 0, 64, "mirror"); _made[-1].rotation_euler = (math.radians(90), 0, -math.radians(_frame["rot"]))

def floor_lamp():
    cyl(0, 0, 0.42, 0, 0.09, BRASS(), 0.01, 32); cyl(0, 0, 0.035, 0.09, 4.5, BRASS(), 0, 16); cyl(0, 0, 0.62, 4.4, 5.35, LAMP(), 0, 40, r2=0.46)

# bath fixtures: tub, wc, basin  (local: back wall y=0)
def tub(l=5.0, w=2.5):
    rbox(0, l, 0, w, 0, 1.6, WHITE(), 0.12, "tub", 5)
    rbox(0.2, l - 0.2, 0.2, w - 0.2, 0.5, 1.62, principled("tubin", (0.78, 0.8, 0.82), 0.3), 0.15, "tubin", 5)
    cyl(l - 0.2, w / 2, 0.06, 0, 2.6, STEEL(), 0.0, 12)
def wc():
    rbox(-0.6, 0.6, 0, 0.9, 0.0, 2.6, WHITE(), 0.12, "wctank", 4)
    rbox(-0.6, 0.6, 0.7, 2.3, 0.0, 1.45, WHITE(), 0.25, "wcbowl", 6)
def basin():
    rbox(0, 2.0, 0, 1.6, 2.4, 2.8, MARBLE(), 0.04, "vanity_top")
    rbox(0.05, 1.95, 0.0, 1.5, 0.0, 2.4, WALNUT(), 0.03, "vanity")
    cyl(1.0, 0.9, 0.55, 2.8, 2.95, WHITE(), 0.1, 32)
    cyl(1.0, 0.3, 0.05, 2.8, 3.4, STEEL(), 0.0, 12)
    rbox(0.3, 1.7, -0.05, 0.02, 3.4, 6.2, principled("mirror", (0.8, 0.85, 0.9), 0.02, 0.9), 0.03, "mirror")

# kitchen units along a wall (local: wall y=0, units face +y)
def kitchen_run(length, uppers=True, fridge=False, hob=True, sink=True):
    rbox(0, length, 0, 2.1, 0.3, 2.95, WALNUT(), 0.02, "basecab")
    rbox(0, length, 0, 2.2, 2.95, 3.1, MARBLE(), 0.02, "counter")
    rbox(0, length, 0.1, 0.12, 3.1, 4.0, MARBLE(), 0.01, "splash")
    for i in range(int(length // 1.5)):
        rbox(i * 1.5 + 0.03, (i + 1) * 1.5 - 0.03, 2.08, 2.14, 0.35, 2.9, principled("kdoor", (0.33, 0.19, 0.10), 0.3), 0.01, "kdoor")
        rbox(i * 1.5 + 0.55, i * 1.5 + 0.95, 2.14, 2.2, 2.5, 2.58, BRASS(), 0.01, "khandle")
    rbox(0, length, 0.0, 2.1, 0, 0.3, BLACK(), 0.0, "kick")
    if uppers:
        rbox(0, length, 0, 1.1, 5.0, 7.6, principled("upper", (0.78, 0.75, 0.68), 0.35), 0.02, "upper")
        for i in range(int(length // 1.5)):
            rbox(i * 1.5 + 0.03, (i + 1) * 1.5 - 0.03, 1.08, 1.12, 5.05, 7.55, principled("updoor", (0.88, 0.85, 0.78), 0.3), 0.01, "updoor")
    # hob + sink
    if hob:
        hx = length * 0.6 if sink else (length - 2.0) / 2
        rbox(hx, hx + 2.0, 0.5, 1.7, 3.1, 3.14, BLACK(), 0.01, "hob")
    if sink:
        sx = length * 0.2 if hob else (length - 2.2) / 2
        rbox(sx, sx + 2.2, 0.5, 1.7, 3.08, 3.12, STEEL(), 0.02, "sink"); cyl(sx + 1.1, 0.35, 0.05, 3.1, 4.0, STEEL(), 0.0, 12)
    if fridge:
        rbox(length, length + 3.0, 0, 2.6, 0, 6.2, STEEL(), 0.05, "fridge")
        rbox(length + 1.45, length + 1.55, 2.6, 2.68, 1.5, 4.5, BLACK(), 0.01, "fridgehandle")

# ------------------------------------------------------------------ world, cameras
def daylight(sun_elev=38, sun_rot=215, strength=1.0, sun_size=0.8, view=1.0):
    """physical sky for the light; the camera itself sees a soft hazy sky (view = its brightness), so windows are not pure white"""
    scn = bpy.context.scene
    w = bpy.data.worlds.new("sky"); scn.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; l = nt.links
    for x in list(n): n.remove(x)
    sky = n.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot); sky.sun_size = math.radians(sun_size); sky.sun_intensity = 1.0
    sky.air_density = 1.0; sky.ozone_density = 1.0; sky.aerosol_density = 1.0; sky.altitude = 10
    bg = n.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength; l.new(sky.outputs["Color"], bg.inputs["Color"])
    tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sp.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; l.new(sp.outputs["Z"], r.inputs["Fac"])
    e[0].position, e[0].color = 0.0, (0.86, 0.87, 0.86, 1); e[1].position, e[1].color = 0.55, (0.30, 0.48, 0.74, 1); x = e.new(0.12); x.color = (0.66, 0.77, 0.88, 1)
    bv = n.new("ShaderNodeBackground"); bv.inputs["Strength"].default_value = view * 3.2; l.new(r.outputs["Color"], bv.inputs["Color"])
    lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMixShader"); out = n.new("ShaderNodeOutputWorld")
    l.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); l.new(bg.outputs["Background"], mx.inputs[1]); l.new(bv.outputs["Background"], mx.inputs[2]); l.new(mx.outputs["Shader"], out.inputs["Surface"])

def skyline(centre, ground=-70.0, view=1.0, seed=11):
    """generic hazy city blocks seen from the windows. NOT the real view: an artist's impression, seen by the camera only (no effect on the light)"""
    rnd = random.Random(seed); cx, cy = centre; me = bpy.data.meshes.new("city"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); col = bm.loops.layers.color.new("tone")
    def quad(p, c, uvs):
        f = bm.faces.new([bm.verts.new(Vector(q) * FT) for q in p])
        for lp, t in zip(f.loops, uvs): lp[uv].uv = t; lp[col] = (*c, 1)
    haze = (0.86, 0.87, 0.86)
    def tone(base, shade, dist):
        k = 1 - math.exp(-dist / 1500.0); return tuple((b * shade) * (1 - k) + h * k for b, h in zip(base, haze))
    for ring in range(26):                                               # ground: fades into the haze
        r0, r1 = 45 * 1.27 ** ring, 45 * 1.27 ** (ring + 1); c = tone((0.52, 0.49, 0.43), 1.0, (r0 + r1) / 2)
        for k in range(48):
            a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
            quad([(cx + r * math.cos(a), -cy + r * math.sin(a), ground) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], c, [(0, 0)] * 4)
    for i in range(620):
        d = 150 * (4200 / 150) ** rnd.random(); a = rnd.uniform(0, 2 * math.pi); w, dp = rnd.uniform(35, 85), rnd.uniform(35, 85)
        h = rnd.choice((24, 34, 34, 44, 44, 56)) + (rnd.uniform(20, 70) if rnd.random() < 0.10 and d > 420 else 0); x, y, t = cx + d * math.cos(a), -cy + d * math.sin(a), rnd.choice((0, 0, 0.12, -0.2))
        base = rnd.choice(((0.80, 0.74, 0.64), (0.74, 0.70, 0.64), (0.84, 0.80, 0.73), (0.66, 0.62, 0.57), (0.78, 0.68, 0.58)))
        P = [(x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t)) for u, v in ((-w / 2, -dp / 2), (w / 2, -dp / 2), (w / 2, dp / 2), (-w / 2, dp / 2))]
        for q, sh in zip(range(4), (0.80, 0.62, 0.70, 0.95)):
            p0, p1 = P[q], P[(q + 1) % 4]; ln = w if q % 2 == 0 else dp
            quad([(*p0, ground), (*p1, ground), (*p1, ground + h), (*p0, ground + h)], tone(base, sh, d), [(0, 0), (ln / 9, 0), (ln / 9, h / 10.5), (0, h / 10.5)])
        quad([(*p, ground + h) for p in P], tone(base, 1.02, d), [(0, 0)] * 4)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("city", me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("city"); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links
    for x in list(n): n.remove(x)
    ca = n.new("ShaderNodeVertexColor"); ca.layer_name = "tone"; u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.0; br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.27; br.inputs["Mortar Smooth"].default_value = 0.0; br.inputs["Color1"].default_value = br.inputs["Color2"].default_value = (0.70, 0.74, 0.78, 1); br.inputs["Mortar"].default_value = (1, 1, 1, 1)
    l.new(u.outputs["UV"], br.inputs["Vector"]); mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 0.8
    l.new(ca.outputs["Color"], mix.inputs[6]); l.new(br.outputs["Color"], mix.inputs[7])
    em = n.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = view * 2.6; l.new(mix.outputs[2], em.inputs["Color"]); out = n.new("ShaderNodeOutputMaterial"); l.new(em.outputs["Emission"], out.inputs["Surface"])
    m.cycles.emission_sampling = "NONE"; me.materials.append(m); o.visible_diffuse = o.visible_shadow = o.visible_transmission = o.visible_volume_scatter = False; return o

def portal(x, y, w, axis, z0=3.0, z1=7.0):
    """light portal in a window opening, helps Cycles collect daylight. axis 'v' = wall along y, 'h' = wall along x"""
    l = bpy.data.lights.new("portal", "AREA"); l.shape = "RECTANGLE"; l.cycles.is_portal = True
    o = bpy.data.objects.new("portal", l); bpy.context.scene.collection.objects.link(o)
    o.location = (x * FT, -y * FT, (z0 + z1) / 2 * FT)
    l.size = w * FT; l.size_y = (z1 - z0) * FT
    o.rotation_euler = (0, math.radians(90), 0) if axis == "v" else (math.radians(90), 0, 0)
    return o

def pano_camera(x, y, z=5.0, yaw=0):
    cam = bpy.data.cameras.new("pano"); cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"
    o = bpy.data.objects.new("pano", cam); bpy.context.scene.collection.objects.link(o)
    o.location = (x * FT, -y * FT, z * FT); o.rotation_euler = (math.radians(90), 0, math.radians(yaw))
    bpy.context.scene.camera = o; return o

def persp_camera(loc, target, lens=28):
    cam = bpy.data.cameras.new("cam"); cam.lens = lens
    o = bpy.data.objects.new("cam", cam); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o; return o


def slat_wall(width=10.0, h=8.5, slat=0.2, gap=0.3):
    """vertical walnut slats on a dark backing (feature wall behind the bed / TV)"""
    rbox(-width / 2, width / 2, 0, 0.1, 0, h, principled("slatback", (0.05, 0.03, 0.02), 0.7), 0.0, "slatback")
    n = int(width / (slat + gap))
    for i in range(n):
        x = -width / 2 + gap / 2 + i * (slat + gap)
        rbox(x, x + slat, 0.1, 0.3, 0.0, h, WALNUT(), 0.02, "slat", 2)
    rbox(-width / 2, width / 2, 0.1, 0.3, h - 0.25, h - 0.1, COVE(), 0.0, "slatled")

def bench(w=4.5, d=1.6, col=(0.50, 0.42, 0.34)):
    f = fabric("bench_" + str(int(col[0]*99)), col, 0.92, 0.35, 400)
    rbox(0, w, 0, d, 0.5, 1.5, f, 0.2, "bench", 5)
    for x in (0.25, w - 0.45):
        for y in (0.25, d - 0.45):
            rbox(x, x + 0.2, y, y + 0.2, 0, 0.55, WALNUT(), 0.02, "benchleg")

def decor_table_top(z, kind=0):
    """small objects on a table top, centred at 0,0.7"""
    cyl(-0.3, 0.7, 0.16, z, z + 0.55, principled("vase2", (0.55, 0.62, 0.60), 0.1), 0.02, 20, r2=0.1)
    rbox(0.1, 0.75, 0.45, 0.95, z, z + 0.09, principled("book1", (0.25, 0.20, 0.30), 0.6), 0.01, "book")
    rbox(0.12, 0.72, 0.47, 0.93, z + 0.09, z + 0.17, principled("book2", (0.70, 0.55, 0.30), 0.6), 0.01, "book")
