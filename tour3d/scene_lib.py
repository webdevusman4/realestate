"""
Shared helpers: materials, rounded boxes, furniture built from code, daylight, cameras.
All plan coordinates are FEET, x right, y DOWN (same as the plan images). Blender y = -y.
"""
import math, bpy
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

def wood_floor(name="oak", c1=(0.40, 0.24, 0.12), c2=(0.27, 0.15, 0.07), plank=(0.55, 4.0)):
    """planked wooden floor: brick texture as planks + stretched noise as grain"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, n, l, b = _nodes(m)
    tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / (plank[1] * FT) * 1.0, 1 / (plank[0] * FT), 1)
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.5; br.offset_frequency = 2; br.squash = 1.0
    br.inputs["Color1"].default_value = (*c1, 1); br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (0.02, 0.012, 0.006, 1); br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Bias"].default_value = 0.0; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    l.new(mp.outputs["Vector"], br.inputs["Vector"])
    gm = n.new("ShaderNodeMapping"); gm.inputs["Scale"].default_value = (1.2, 60, 60)
    l.new(tc.outputs["Object"], gm.inputs["Vector"])
    gn = n.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 3.0; gn.inputs["Detail"].default_value = 6
    l.new(gm.outputs["Vector"], gn.inputs["Vector"])
    mix = n.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 0.55
    l.new(br.outputs["Color"], mix.inputs[6]); l.new(gn.outputs["Color"], mix.inputs[7])
    l.new(mix.outputs[2], b.inputs["Base Color"])
    bump = n.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.01
    l.new(br.outputs["Fac"], bump.inputs["Height"]); l.new(bump.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.32; b.inputs["Coat Weight"].default_value = 0.25; b.inputs["Coat Roughness"].default_value = 0.15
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
        md = o.modifiers.new("bv", "BEVEL"); md.width = bevel * FT; md.segments = seg; md.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth() if False else None
    _made.append(o); return o

_jn = 0
def _j():
    global _jn; _jn += 1
    return (((_jn * 37) % 13) - 6) * 0.0011

def rbox(x0, x1, y0, y1, z0, z1, mat, bevel=0.03, name="box", seg=3):
    if not name.startswith(("wall", "cut", "floor", "ceil", "base")):
        x0 += _j(); x1 += _j(); y0 += _j(); y1 += _j(); z0 += _j() if z0 > 0.01 else 0; z1 += _j()
    lx, ly = (x0 + x1) / 2, (y0 + y1) / 2
    wx, wy = to_world(lx, ly)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(wx * FT, -wy * FT, (z0 + z1) / 2 * FT))
    o = bpy.context.active_object; o.name = name
    o.scale = (abs(x1 - x0) * FT, abs(y1 - y0) * FT, abs(z1 - z0) * FT)
    o.rotation_euler = (0, 0, -math.radians(_frame["rot"]))
    return _finish(o, mat, bevel, seg)

def cyl(lx, ly, r, z0, z1, mat, bevel=0.0, verts=32, name="cyl", r2=None):
    wx, wy = to_world(lx, ly)
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r * FT, depth=(z1 - z0) * FT, location=(wx * FT, -wy * FT, (z0 + z1) / 2 * FT))
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r * FT, radius2=r2 * FT, depth=(z1 - z0) * FT, location=(wx * FT, -wy * FT, (z0 + z1) / 2 * FT))
    o = bpy.context.active_object; o.name = name
    return _finish(o, mat, bevel)

def ball(lx, ly, lz, r, mat, sx=1, sy=1, sz=1, name="ball"):
    wx, wy = to_world(lx, ly)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r * FT, location=(wx * FT, -wy * FT, lz * FT))
    o = bpy.context.active_object; o.name = name; o.scale = (sx, sy, sz)
    o.rotation_euler = (0, 0, -math.radians(_frame["rot"]))
    bpy.ops.object.shade_smooth()
    return _finish(o, mat, 0)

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
    for px in (-w / 4, w / 4):                                                               # pillows (plump, tilted back)
        ball(px, 1.25, 2.2, 1.0, fabric("pillow", (0.93, 0.92, 0.88), 0.9, 0.1), 1.25, 0.62, 0.55, "pillow")
        ball(px + (0.25 if px > 0 else -0.25), 1.75, 2.15, 0.75, fabric("pillow2", (0.55, 0.40, 0.28), 0.9, 0.25), 1.15, 0.5, 0.55, "pillow2")
    ball(0, 1.3, 2.45, 0.7, fabric("pillow3", (0.78, 0.70, 0.52), 0.9, 0.25), 1.0, 0.45, 0.8, "pillow3")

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
    for px, c in ((1.2, (0.78, 0.68, 0.45)), (w - 1.2, (0.40, 0.45, 0.46))):
        rbox(px - 0.7, px + 0.7, 0.9, 1.45, 1.9, 2.6, fabric("scatter%d" % int(px), c, 0.9, 0.3), 0.25, "scatter", 5)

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

def dining_table(l=7.0, w=3.6, n_side=3):
    rbox(0, l, 0, w, 2.3, 2.45, principled("dtop", (0.30, 0.18, 0.09), 0.25, Coat_Weight=0.3), 0.03, "dtop")
    rbox(0.5, l - 0.5, 0.3, w - 0.3, 1.9, 2.3, WALNUT(), 0.02, "dskirt")
    for x in (0.35, l - 0.55):
        for y in (0.3, w - 0.5):
            rbox(x, x + 0.2, y, y + 0.2, 0, 2.3, WALNUT(), 0.03, "dleg")
    chairs = []
    for i in range(n_side):
        x = (i + 0.5) * l / n_side
        chairs += [(x, -0.75, 0), (x, w + 0.75, 180)]
    chairs += [(-0.9, w / 2, 90), (l + 0.9, w / 2, 270)]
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

def curtains(width=5.5, h=9.4, col=(0.84, 0.80, 0.72)):
    """sheer + side drapes hung on the wall at y=0, facing +y"""
    rbox(-width / 2 - 0.4, width / 2 + 0.4, 0.08, 0.2, h, h + 0.15, BRASS(), 0.04, "rod")
    sheer = principled("sheer", (0.93, 0.91, 0.86), 0.9)
    rbox(-width / 2, width / 2, 0.15, 0.17, 0.5, h, sheer, 0.0, "sheercur")
    f = fabric("drape", col, 0.95, 0.3, 200)
    for side in (-1, 1):
        for i in range(7):
            x = side * (width / 2 + 0.1 - i * 0.28 * (1 if side > 0 else 1)) + (0 if side > 0 else 0)
            x = side * (width / 2 - 0.35 + 0.28 * i - 0.9 + 0.9) if False else side * (width / 2 + 0.55 - i * 0.26)
            d = 0.35 + 0.12 * math.sin(i * 1.9)
            rbox(x - 0.13, x + 0.13, 0.2, 0.2 + d, 0.4, h, f, 0.07, "fold", 4)

def plant(h=4.5):
    cyl(0, 0, 0.7, 0, 1.4, POT(), 0.04, 24, r2=0.55)
    for i, (dx, dy, dz, r) in enumerate([(0, 0, 2.7, 1.1), (0.45, 0.2, 3.5, 0.8), (-0.4, -0.25, 3.3, 0.85), (0.15, -0.4, 4.1, 0.6), (-0.1, 0.35, 4.3, 0.55)]):
        ball(dx, dy, dz, r, GREEN(), 1, 1, 1.15)

def frame_art(w=3.0, h=2.2, col=(0.75, 0.62, 0.42)):
    rbox(-w / 2, w / 2, 0, 0.12, 0, h, FRAME(), 0.03, "frame")
    rbox(-w / 2 + 0.12, w / 2 - 0.12, 0.12, 0.14, 0.12, h - 0.12, fabric("art%d" % int(col[0] * 99), col, 0.8, 0.1), 0, "art")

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
def kitchen_run(length, uppers=True, fridge=False):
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
    rbox(length * 0.6, length * 0.6 + 2.0, 0.5, 1.7, 3.1, 3.14, BLACK(), 0.01, "hob")
    rbox(length * 0.2, length * 0.2 + 2.2, 0.5, 1.7, 3.08, 3.12, STEEL(), 0.02, "sink")
    cyl(length * 0.2 + 1.1, 0.35, 0.05, 3.1, 4.0, STEEL(), 0.0, 12)
    if fridge:
        rbox(length, length + 3.0, 0, 2.6, 0, 6.2, STEEL(), 0.05, "fridge")
        rbox(length + 1.45, length + 1.55, 2.6, 2.68, 1.5, 4.5, BLACK(), 0.01, "fridgehandle")

# ------------------------------------------------------------------ world, cameras
def daylight(sun_elev=38, sun_rot=215, strength=1.0, sun_size=0.8):
    scn = bpy.context.scene
    w = bpy.data.worlds.new("sky"); scn.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes
    for x in list(n): n.remove(x)
    sky = n.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot); sky.sun_size = math.radians(sun_size); sky.sun_intensity = 1.0
    sky.air_density = 1.0; sky.ozone_density = 1.0; sky.aerosol_density = 1.0; sky.altitude = 10
    bg = n.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = n.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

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
