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

def porcelain(name="porcelain", c=(0.70, 0.655, 0.575), size=2.0):
    """large polished floor tiles: thin joints, faint veins, a slightly different tone per tile"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = _nodes(m); tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / (size * FT),) * 3; l.new(tc.outputs["Object"], mp.inputs["Vector"])
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0; l.new(mp.outputs[0], br.inputs["Vector"])
    for k, v in (("Color1", tuple(q * 1.03 for q in c) + (1,)), ("Color2", tuple(q * 0.95 for q in c) + (1,)), ("Mortar", (0.46, 0.42, 0.36, 1)), ("Scale", 1.0), ("Mortar Size", 0.0045), ("Mortar Smooth", 0.3), ("Bias", 0.0), ("Brick Width", 1.0), ("Row Height", 1.0)): br.inputs[k].default_value = v
    no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 0.9; no.inputs["Detail"].default_value = 4.0; no.inputs["Distortion"].default_value = 1.4; l.new(tc.outputs["Object"], no.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0.44, (1, 1, 1, 1); e[1].position, e[1].color = 0.56, (1, 1, 1, 1); x = e.new(0.5); x.color = (0.90, 0.885, 0.86, 1); l.new(no.outputs["Fac"], r.inputs["Fac"])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; l.new(br.outputs["Color"], mx.inputs[6]); l.new(r.outputs["Color"], mx.inputs[7]); l.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.12; _mats[name] = m; return m

def wood(name, c1, c2, rough=0.35, along="z", scale=1.0):
    """wood with grain along one direction (real size: the grain does not stretch with the object)"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = _nodes(m); tc = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping"); k = [26 * scale] * 3; k["xyz".index(along)] = 1.5 * scale; mp.inputs["Scale"].default_value = k
    l.new(tc.outputs["Object"], mp.inputs["Vector"]); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.0; no.inputs["Detail"].default_value = 3.0; no.inputs["Distortion"].default_value = 0.6; l.new(mp.outputs[0], no.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0.32, (*c2, 1); e[1].position, e[1].color = 0.68, (*c1, 1); l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; _mats[name] = m; return m

def weave(name, col, k=0.10):
    """cloth: the own colour with a fine woven mottling"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = _nodes(m); tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 230.0; no.inputs["Detail"].default_value = 2.0; l.new(tc.outputs["Object"], no.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0.3, (*(c * (1 - k) for c in col), 1); e[1].position, e[1].color = 0.7, (*(min(1, c * (1 + k)) for c in col), 1); l.new(no.outputs["Fac"], r.inputs["Fac"]); l.new(r.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.92; _mats[name] = m; return m
CLOTH = lambda col, k=0.10: weave("cloth_" + "_".join(f"{int(c * 99):02d}" for c in col), col, k)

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
WALNUT = lambda: wood("walnut", (0.235, 0.125, 0.064), (0.135, 0.066, 0.033))
WRDOOR = lambda: wood("wrdoor", (0.36, 0.215, 0.115), (0.255, 0.142, 0.072))
WTOP = lambda: wood("walnuttop", (0.30, 0.17, 0.09), (0.19, 0.10, 0.05), along="x")
WTOPY = lambda: wood("walnuttopy", (0.30, 0.17, 0.09), (0.19, 0.10, 0.05), along="y")
OAKLT = lambda: wood("oaklight", (0.56, 0.39, 0.23), (0.45, 0.30, 0.17), 0.4)
WHITE = lambda: principled("white", (0.9, 0.9, 0.9), 0.4)
MARBLE = lambda: principled("marble", (0.92, 0.91, 0.89), 0.12, Coat_Weight=0.4)
STEEL = lambda: principled("steel", (0.65, 0.66, 0.68), 0.25, 1.0)
BRASS = lambda: principled("brass", (0.80, 0.58, 0.26), 0.3, 0.75)
BLACK = lambda: principled("black", (0.02, 0.02, 0.025), 0.2)
GREEN = lambda: principled("leaf", (0.10, 0.28, 0.08), 0.6)
POT = lambda: principled("pot", (0.55, 0.50, 0.44), 0.5)
FRAME = lambda: principled("frame", (0.30, 0.22, 0.15), 0.5)
GLASSF = lambda: principled("glassish", (0.7, 0.8, 0.85), 0.05, Transmission_Weight=0.0)
def LAMP():
    """lit lamp shade: bright in the middle, warmer and darker towards the rim, like cloth with a bulb inside"""
    if "lampglow" in _mats: return _mats["lampglow"]
    m = emissive("lampglow", (1.0, 0.80, 0.57), 5.0); nt = m.node_tree; n, l = nt.nodes, nt.links; e = n["Principled BSDF"]; w = n.new("ShaderNodeLayerWeight"); w.inputs["Blend"].default_value = 0.35; r = n.new("ShaderNodeValToRGB"); q = r.color_ramp.elements
    q[0].position, q[0].color = 0.0, (1.0, 0.82, 0.60, 1); q[1].position, q[1].color = 0.85, (0.52, 0.31, 0.15, 1); l.new(w.outputs["Facing"], r.inputs["Fac"]); l.new(r.outputs["Color"], e.inputs["Emission Color"]); return m
def FACADE():
    """sand coloured outer wall with cladding joints, as on the picture of the building"""
    if "facade" in _mats: return _mats["facade"]
    m = principled("facade", (0.48, 0.385, 0.28), 0.85); nt, n, l, b = m.node_tree, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]; tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Object"], sp.inputs[0]); ad = n.new("ShaderNodeMath"); ad.operation = "ADD"; l.new(sp.outputs[0], ad.inputs[0]); l.new(sp.outputs[1], ad.inputs[1])
    cb = n.new("ShaderNodeCombineXYZ"); l.new(ad.outputs[0], cb.inputs[0]); l.new(sp.outputs[2], cb.inputs[1]); br = n.new("ShaderNodeTexBrick"); br.offset = 0.5; br.squash = 1.0; l.new(cb.outputs[0], br.inputs["Vector"])
    for k, v in (("Color1", (0.50, 0.40, 0.29, 1)), ("Color2", (0.455, 0.365, 0.265, 1)), ("Mortar", (0.25, 0.20, 0.15, 1)), ("Scale", 1.0), ("Mortar Size", 0.007), ("Mortar Smooth", 0.2), ("Bias", 0.0), ("Brick Width", 1.2), ("Row Height", 0.45)): br.inputs[k].default_value = v
    l.new(br.outputs["Color"], b.inputs["Base Color"]); return m
COVE = lambda: emissive("cove", (1.0, 0.83, 0.62), 12.0)
def GLASS():
    """clear railing glass: lets light and view through, mirrors a little at flat angles. Cheap: no refraction"""
    if "railglass" in _mats: return _mats["railglass"]
    m = bpy.data.materials.new("railglass"); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links; n.clear(); t = n.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value = (0.86, 0.93, 0.91, 1); g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = 0.02
    f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = 1.45; q = n.new("ShaderNodeMixShader"); o = n.new("ShaderNodeOutputMaterial"); ge = n.new("ShaderNodeNewGeometry"); fr = n.new("ShaderNodeMath"); fr.operation = "SUBTRACT"; fr.inputs[0].default_value = 1.0; l.new(ge.outputs["Backfacing"], fr.inputs[1]); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(f.outputs[0], mu.inputs[0]); l.new(fr.outputs[0], mu.inputs[1])      # only the outer side mirrors: inside the pane the ray would bounce for ever and turn black
    l.new(mu.outputs[0], q.inputs[0]); l.new(t.outputs[0], q.inputs[1]); l.new(g.outputs[0], q.inputs[2]); l.new(q.outputs[0], o.inputs["Surface"]); _mats["railglass"] = m; return m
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)          # Blender sometimes guesses the wrong side for such a thin shape: the pillow would be lit from inside and come out black
    o = _new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

def smooth_all():
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.split(".")[0] in ("wall", "floor", "ceil", "base", "cope", "wallfacade") or (len(o.data.vertices) == 8 and not o.modifiers): continue
        for p in o.data.polygons: p.use_smooth = len(p.vertices) < 5          # round sides smooth, flat ends flat

# ------------------------------------------------------------------ plants, doors, bathroom (local: front = +y). All other furniture is in furniture.py
def plant(h=4.8, spread=1.0, seed=1, leaves=95):
    """potted plant: thin curved stems with separate bent leaves (one mesh)"""
    cyl(0, 0, 0.42, 0, 1.25, POT(), 0.04, 32, r2=0.58); cyl(0, 0, 0.52, 1.2, 1.22, principled("soil", (0.05, 0.035, 0.025), 0.95), 0, 24)
    rnd = random.Random(seed * 7919 + int(h * 10)); wx, wy = to_world(0, 0)
    me = bpy.data.meshes.new("leaves"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("puv"); me2 = bpy.data.meshes.new("stems"); bs = bmesh.new()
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
            for q in (0, 1):
                fc = bm.faces.new([rows[k][q], rows[k][q + 1], rows[k + 1][q + 1], rows[k + 1][q]])
                for lp, (a_, b_) in zip(fc.loops, ((k, q), (k, q + 1), (k + 1, q + 1), (k + 1, q))): lp[uv].uv = (100 * i + b_ * W * FT, a_ / 6 * L * FT)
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
    m = wood("doorwood", (0.29, 0.155, 0.078), (0.19, 0.095, 0.045), 0.38)
    rbox(0.02, w - 0.02, -0.07, 0.07, 0.03, h, m, 0.01, "doorleaf")
    for z0, z1 in ((0.7, 2.9), (3.5, h - 0.6)):
        for sd in (-1, 1):
            rbox(0.45, w - 0.45, *sorted((sd * 0.068, sd * 0.105)), z0, z1, m, 0.03, "doorpanel")
    for sd in (-1, 1):
        rbox(w - 0.38, w - 0.26, *sorted((sd * 0.07, sd * 0.09)), 3.0, 3.6, BRASS(), 0.01, "doorplate")
        rbox(w - 0.75, w - 0.28, *sorted((sd * 0.17, sd * 0.22)), 3.3, 3.37, BRASS(), 0.02, "doorhandle")
        rbox(w - 0.36, w - 0.28, *sorted((sd * 0.08, sd * 0.2)), 3.3, 3.37, BRASS(), 0.01, "doorneck")

def console(l=3.6, d=0.95, h=2.7):
    """slim wall console with a lamp, books and a round mirror above"""
    t = WTOP()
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

# ------------------------------------------------------------------ world, cameras
def daylight(sun_elev=38, sun_rot=215, strength=1.0, sun_size=0.8, view=1.0, sun=1.0):
    """physical sky for the light; the camera itself sees a soft hazy sky (view = its brightness), so windows are not pure white"""
    scn = bpy.context.scene
    w = bpy.data.worlds.new("sky"); scn.world = w; w.use_nodes = True
    nt = w.node_tree; n = nt.nodes; l = nt.links
    for x in list(n): n.remove(x)
    sky = n.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"; sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot); sky.sun_size = math.radians(sun_size); sky.sun_intensity = sun
    sky.air_density = 1.0; sky.ozone_density = 1.0; sky.aerosol_density = 1.0; sky.altitude = 10
    bg = n.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength; hs = n.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.5; l.new(sky.outputs["Color"], hs.inputs["Color"]); l.new(hs.outputs["Color"], bg.inputs["Color"])      # softer blue: a camera set for daylight
    tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Generated"], sp.inputs["Vector"])
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; l.new(sp.outputs["Z"], r.inputs["Fac"])
    e[0].position, e[0].color = 0.0, (0.80, 0.85, 0.89, 1); e[1].position, e[1].color = 0.6, (0.16, 0.34, 0.68, 1); x = e.new(0.14); x.color = (0.52, 0.70, 0.88, 1)
    ad = n.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = 0.16; l.new(sp.outputs["Z"], ad.inputs[0]); dv = n.new("ShaderNodeVectorMath"); dv.operation = "DIVIDE"; cb = n.new("ShaderNodeCombineXYZ"); l.new(tc.outputs["Generated"], dv.inputs[0]); [l.new(ad.outputs[0], cb.inputs[k]) for k in range(3)]; l.new(cb.outputs[0], dv.inputs[1])
    cn = n.new("ShaderNodeTexNoise"); cn.noise_dimensions = "2D"; cn.inputs["Scale"].default_value = 0.9; cn.inputs["Detail"].default_value = 6.0; cn.inputs["Roughness"].default_value = 0.55; cn.inputs["Distortion"].default_value = 0.4; l.new(dv.outputs[0], cn.inputs["Vector"]); cr = n.new("ShaderNodeValToRGB"); q = cr.color_ramp.elements; q[0].position, q[0].color = 0.50, (0, 0, 0, 1); q[1].position, q[1].color = 0.78, (0.75, 0.75, 0.75, 1); l.new(cn.outputs["Fac"], cr.inputs["Fac"])
    cl = n.new("ShaderNodeMix"); cl.data_type = "RGBA"; l.new(cr.outputs["Color"], cl.inputs[0]); l.new(r.outputs["Color"], cl.inputs[6]); cl.inputs[7].default_value = (0.94, 0.95, 0.96, 1)
    bv = n.new("ShaderNodeBackground"); bv.inputs["Strength"].default_value = view * 3.2; l.new(cl.outputs[2], bv.inputs["Color"])
    lp = n.new("ShaderNodeLightPath"); mx = n.new("ShaderNodeMixShader"); out = n.new("ShaderNodeOutputWorld")
    l.new(lp.outputs["Is Camera Ray"], mx.inputs["Fac"]); l.new(bg.outputs["Background"], mx.inputs[1]); l.new(bv.outputs["Background"], mx.inputs[2]); l.new(mx.outputs["Shader"], out.inputs["Surface"])

def skyline(centre, ground=-70.0, view=1.0, seed=11, horizon=(0.80, 0.85, 0.89), blocks=620, soil=(0.44, 0.41, 0.34)):
    """generic hazy city blocks seen from the windows. NOT the real view: an artist's impression, seen by the camera only (no effect on the light)"""
    rnd = random.Random(seed); cx, cy = centre; me = bpy.data.meshes.new("city"); bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); col = bm.loops.layers.color.new("tone")
    def quad(p, c, uvs):
        f = bm.faces.new([bm.verts.new(Vector(q) * FT) for q in p])
        for lp, t in zip(f.loops, uvs): lp[uv].uv = t; lp[col] = (*c, 1)
    haze = tuple(c * 3.2 / 2.6 for c in horizon)                           # 3.2 / 2.6 = brightness of the sky / of the city: both have the same colour at the horizon, no line
    def tone(base, shade, dist):
        k = 1 - math.exp(-dist / 2600.0); return tuple((b * shade) * (1 - k) + h * k for b, h in zip(base, haze))
    for ring in range(-6, 26):                                           # ground: fades into the haze
        r0, r1 = 45 * 1.27 ** ring, 45 * 1.27 ** (ring + 1); c = tone(soil, 1.0, (r0 + r1) / 2)
        for k in range(48):
            a0, a1 = 2 * math.pi * k / 48, 2 * math.pi * (k + 1) / 48
            quad([(cx + r * math.cos(a), -cy + r * math.sin(a), ground) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))], c, [(0, 0)] * 4)
    for i in range(blocks):
        d = 150 * (4200 / 150) ** rnd.random(); a = rnd.uniform(0, 2 * math.pi); w, dp = rnd.uniform(35, 85), rnd.uniform(35, 85)
        h = rnd.choice((24, 34, 34, 44, 44, 56)) + (rnd.uniform(20, 70) if rnd.random() < 0.10 and d > 420 else 0); x, y, t = cx + d * math.cos(a), -cy + d * math.sin(a), rnd.choice((0, 0, 0.12, -0.2))
        base = rnd.choice(((0.80, 0.74, 0.64), (0.74, 0.70, 0.64), (0.84, 0.80, 0.73), (0.66, 0.62, 0.57), (0.78, 0.68, 0.58)))
        P = [(x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t)) for u, v in ((-w / 2, -dp / 2), (w / 2, -dp / 2), (w / 2, dp / 2), (-w / 2, dp / 2))]
        for q, sh in zip(range(4), (0.86, 0.46, 0.52, 1.0)):
            p0, p1 = P[q], P[(q + 1) % 4]; ln = w if q % 2 == 0 else dp
            quad([(*p0, ground), (*p1, ground), (*p1, ground + h), (*p0, ground + h)], tone(base, sh, d), [(0, 0), (ln / 9, 0), (ln / 9, h / 10.5), (0, h / 10.5)])
        quad([(*p, ground + h) for p in P], tone(base, 1.04, d), [(0, 0)] * 4); I = [(x + (q[0] - x) * (1 - 2.4 / w), y + (q[1] - y) * (1 - 2.4 / dp)) for q in P]; quad([(*p, ground + h + 0.15) for p in I], tone(base, 0.74, d), [(0, 0)] * 4)      # light parapet, darker roof
        if d < 1500:                                                     # stair head / water tank on the roof
            k = rnd.uniform(0.07, 0.14); ox, oy = x + rnd.uniform(-0.2, 0.2) * w, y + rnd.uniform(-0.2, 0.2) * dp; B = [(ox + u * w * k, oy + v * dp * k) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hh = h + rnd.uniform(6, 11)
            for q, sh in zip(range(4), (0.86, 0.46, 0.52, 1.0)): quad([(*B[q], ground + h), (*B[(q + 1) % 4], ground + h), (*B[(q + 1) % 4], ground + hh), (*B[q], ground + hh)], tone(base, sh, d), [(0, 0)] * 4)
            quad([(*p, ground + hh) for p in B], tone(base, 1.0, d), [(0, 0)] * 4)
    for i in range(420):                                                 # trees along the streets: crowns of many small leaves, darker inside and below
        d = 95 * (1500 / 95) ** rnd.random(); a = rnd.uniform(0, 2 * math.pi); r_ = rnd.uniform(6, 12); x, y = cx + d * math.cos(a), -cy + d * math.sin(a); g = rnd.uniform(0.8, 1.2); zc = ground + r_ * 1.35; B = [(rnd.uniform(-.55, .55), rnd.uniform(-.55, .55), rnd.uniform(-.30, .50), rnd.uniform(.38, .60)) for _ in range(7)]
        quad([(x - .5, y, ground), (x + .5, y, ground), (x + .4, y, zc), (x - .4, y, zc)], tone((0.24, 0.19, 0.14), 0.8, d), [(0, 0)] * 4)
        for _ in range(420 if d < 380 else 170 if d < 800 else 70):
            b = rnd.choice(B); v = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized(); q = Vector(b[:3]) + v * b[3] * rnd.uniform(.72, 1.05); n_ = (v + Vector([rnd.gauss(0, .55) for _ in range(3)])).normalized(); u_ = n_.orthogonal().normalized(); w_ = n_.cross(u_); k = r_ * (.055 if d < 380 else .085 if d < 800 else .13) * rnd.uniform(.7, 1.4); c = Vector((x, y, zc)) + q * r_
            sh = (0.42 + 0.62 * max(0.0, q.normalized().dot(Vector((-.45, -.45, .77)))) + .16 * v.z) * rnd.uniform(.72, 1.22); quad([tuple(c + u_ * k * m0 + w_ * k * m1) for m0, m1 in ((-1, -.55), (1, -.55), (1, .55), (-1, .55))], tone((0.20 * g, 0.27 * g, 0.105), max(.16, sh), d), [(0, 0)] * 4)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("city", me); bpy.context.scene.collection.objects.link(o)
    m = bpy.data.materials.new("city"); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links
    for x in list(n): n.remove(x)
    ca = n.new("ShaderNodeVertexColor"); ca.layer_name = "tone"; u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"
    br = n.new("ShaderNodeTexBrick"); br.offset = 0.0; br.inputs["Scale"].default_value = 1.0; br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.27; br.inputs["Mortar Smooth"].default_value = 0.0; br.inputs["Color1"].default_value = br.inputs["Color2"].default_value = (0.40, 0.46, 0.53, 1); br.inputs["Mortar"].default_value = (1, 1, 1, 1)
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
    """vertical walnut slats on a dark backing (feature wall behind the bed / TV). The light strip sits hidden behind the top board and washes down the slats"""
    rbox(-width / 2, width / 2, 0, 0.1, 0, h, principled("slatback", (0.05, 0.03, 0.02), 0.7), 0.0, "slatback"); n = int(width / (slat + gap)); x0 = -(n * (slat + gap) - gap) / 2
    for i in range(n): x = x0 + i * (slat + gap); rbox(x, x + slat, 0.1, 0.3, 0.0, h - 0.34, WALNUT(), 0.015, "slat", 2)
    rbox(-width / 2, width / 2, 0.36, 0.44, h - 0.36, h, WALNUT(), 0.01, "slattop"); rbox(-width / 2, width / 2, 0.0, 0.44, h, h + 0.06, WALNUT(), 0.01, "slattop"); rbox(-width / 2 + 0.05, width / 2 - 0.05, 0.14, 0.30, h - 0.05, h - 0.02, COVE(), 0.0, "slatled")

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
