"""
Plants for the rooftop, all made here from numbers (no bought or downloaded models): trees, palms, shrubs, hedges, flowers, lawn.
A plant is made once and then placed many times (linked copies), so thousands of leaves cost little memory.
Light: leaves are too many for the stored light of bake.py. The sun reaches them with real shadows in every frame; the light of the sky is worked out here for every leaf from
how high and how far outside it sits in the crown (attribute "sky"), times the brightness AMB of the sky.
"""
import math, numpy as np, bpy
from scene_lib import FT, to_world, _frame, _mats
AMB = (0.62, 0.74, 1.0)                                            # light of the sky on a leaf that sees all of it; set by build_roof.py

def leafy(name, dark, light, shine=0.02, through=0.42, warm=(1.05, 1.0, 0.75)):
    """leaf material: colour by leaf (attribute tone), light of the sky by leaf (attribute sky), the sun falls on it and shines through it"""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links; n.clear(); out = n.new("ShaderNodeOutputMaterial")
    def attr(a): x = n.new("ShaderNodeAttribute"); x.attribute_name = a; return x.outputs["Fac"]
    r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = 0.0, (*dark, 1); e[1].position, e[1].color = 1.0, (*light, 1); l.new(attr("tone"), r.inputs["Fac"]); col = r.outputs["Color"]
    mu = n.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0; l.new(col, mu.inputs[6]); mu.inputs[7].default_value = (*AMB, 1); mu.name = "skylight"; em = n.new("ShaderNodeEmission"); l.new(mu.outputs[2], em.inputs["Color"]); l.new(attr("sky"), em.inputs["Strength"])
    d = n.new("ShaderNodeBsdfDiffuse"); l.new(col, d.inputs["Color"]); t = n.new("ShaderNodeBsdfTranslucent"); w = n.new("ShaderNodeMix"); w.data_type = "RGBA"; w.blend_type = "MULTIPLY"; w.inputs[0].default_value = 1.0; l.new(col, w.inputs[6]); w.inputs[7].default_value = (*warm, 1); l.new(w.outputs[2], t.inputs["Color"])
    q = n.new("ShaderNodeMixShader"); q.inputs[0].default_value = through; l.new(d.outputs[0], q.inputs[1]); l.new(t.outputs[0], q.inputs[2]); a = n.new("ShaderNodeAddShader"); l.new(em.outputs[0], a.inputs[0]); l.new(q.outputs[0], a.inputs[1]); last = a.outputs[0]
    if shine: g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = 0.34; f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = (1 + shine ** .5) / (1 - shine ** .5); c = n.new("ShaderNodeMath"); c.operation = "MINIMUM"; c.inputs[1].default_value = 0.16; l.new(f.outputs[0], c.inputs[0]); x = n.new("ShaderNodeMixShader"); l.new(c.outputs[0], x.inputs[0]); l.new(last, x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); last = x.outputs[0]
    l.new(last, out.inputs["Surface"]); m.cycles.emission_sampling = "NONE"; _mats[name] = m; return m

GREENS = dict(tree=((0.030, 0.075, 0.018), (0.110, 0.205, 0.045)), palm=((0.045, 0.095, 0.028), (0.150, 0.225, 0.065)), box=((0.036, 0.092, 0.024), (0.125, 0.235, 0.055)), shrub=((0.040, 0.090, 0.030), (0.140, 0.215, 0.080)), grass=((0.050, 0.110, 0.022), (0.150, 0.250, 0.055)),
              boug=((0.42, 0.018, 0.120), (0.78, 0.075, 0.300)), white=((0.62, 0.60, 0.50), (0.88, 0.87, 0.80)), gold=((0.62, 0.26, 0.02), (0.85, 0.50, 0.05)), coral=((0.60, 0.10, 0.05), (0.85, 0.26, 0.13)))
def green(k): return leafy("leaf_" + k, *GREENS[k], shine=0.0 if k in ("grass", "boug", "white", "gold", "coral") else 0.028, through=0.5 if k in ("boug", "white", "gold", "coral") else 0.4)
def bark(name="leaf_bark", c=((0.16, 0.12, 0.085), (0.30, 0.245, 0.185))): return fibres(leafy(name, *c, shine=0, through=0.0))
def fibres(m):
    """bark: fine lines along the trunk, short cracks across it and some blotches, multiplied into the colour"""
    nt = m.node_tree; n, l = nt.nodes, nt.links
    if "fibres" in n: return m
    r = next(x for x in n if x.type == "VALTORGB"); goal = [k.to_socket for k in r.outputs["Color"].links]; tc = n.new("ShaderNodeTexCoord"); last = r.outputs["Color"]
    for size, detail, lo, hi, dark, bright in (((95, 95, 5), 4.0, .36, .64, .50, 1.22), ((14, 14, 75), 3.0, .30, .52, .58, 1.06), ((7, 7, 4), 2.0, .30, .70, .80, 1.14)):
        mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = size; l.new(tc.outputs["Object"], mp.inputs["Vector"]); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.0; no.inputs["Detail"].default_value = detail; l.new(mp.outputs[0], no.inputs["Vector"])
        mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = lo, hi, dark, bright; l.new(no.outputs[0], mr.inputs[0])
        mu = n.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0; l.new(last, mu.inputs[6]); l.new(mr.outputs[0], mu.inputs[7]); last = mu.outputs[2]
    mu.name = "fibres"
    for g in goal: l.new(last, g)
    return m

def mesh(name, V, F, mats, attrs, idx=None, smooth=True, flat=0):
    """quads or triangles from arrays, quickly. attrs: name -> one number per face; the first `flat` faces keep hard edges"""
    me = bpy.data.meshes.new(name); V, F = np.asarray(V, np.float32), np.asarray(F, np.int32); k = F.shape[1]; me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel()); me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype=np.int32))
    if smooth: me.polygons.foreach_set("use_smooth", np.arange(len(F)) >= flat)
    for m in mats: me.materials.append(m)
    if idx is not None: me.polygons.foreach_set("material_index", np.asarray(idx, np.int32))
    for a, v in attrs.items(): me.attributes.new(a, "FLOAT", "FACE").data.foreach_set("value", np.asarray(v, np.float32))
    me.update(calc_edges=True); return me

def unit(a): return a / np.maximum(1e-9, np.linalg.norm(a, axis=-1, keepdims=True))
def leaves(base, along, up, L, W, bend=0.35, fold=0.22, steps=3, tip=0.05, wide=0.45, blunt=0.04):
    """n leaves as small bent strips. base n x 3, along = direction of the leaf, up = side that shows to the sky, blunt = width of the tip (0.04 a point, 0.6 a round petal); metres. Returns vertices, faces, number of faces per leaf"""
    n = len(base); a = unit(along); s = unit(np.cross(a, up)); u = np.cross(s, a); rows = []
    for k in range(steps + 1):
        t = k / steps; w = (np.sin(np.pi * min(1, (t * (1 - tip) + tip)) ** (0.9 if wide < .5 else .7)) if k < steps else blunt) * W / 2; c = base + a * (L * t)[:, None] - u * (bend * L * t * t)[:, None]
        rows += [c - s * np.reshape(w, (-1, 1)) + u * np.reshape(w * fold, (-1, 1)), c, c + s * np.reshape(w, (-1, 1)) + u * np.reshape(w * fold, (-1, 1))]
    V = np.stack(rows, 1).reshape(-1, 3); q = 3 * (steps + 1); f = []
    for k in range(steps):
        for j in (0, 1): f.append([3 * k + j, 3 * k + j + 1, 3 * k + j + 4, 3 * k + j + 3])
    F = (np.array(f)[None] + (np.arange(n) * q)[:, None, None]).reshape(-1, 4); return V, F, len(f)

def tube(P, R, sides=7):
    """round branch along the points P with radii R"""
    P, R = np.asarray(P, float), np.asarray(R, float); T = unit(np.gradient(P, axis=0)); a = np.where(abs(T[:, 2:3]) > 0.9, (1.0, 0, 0), (0, 0, 1.0)); X = unit(np.cross(T, a)); Y = np.cross(T, X); g = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    V = (P[:, None] + R[:, None, None] * (np.cos(g)[None, :, None] * X[:, None] + np.sin(g)[None, :, None] * Y[:, None])).reshape(-1, 3); F = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j] for i in range(len(P) - 1) for j in range(sides)]; return V, np.array(F)

class Bag:
    """collects pieces of one plant"""
    def __init__(s): s.V, s.F, s.i, s.t, s.k, s.n = [], [], [], [], [], 0
    def add(s, V, F, mat, tone, sky): f = len(F); s.V.append(V); s.F.append(F + s.n); s.n += len(V); s.i.append(np.full(f, mat)); s.t.append(np.broadcast_to(np.asarray(tone, float), f).copy()); s.k.append(np.broadcast_to(np.asarray(sky, float), f).copy())
    def done(s, name, mats, flat=0): return mesh(name, np.concatenate(s.V), np.concatenate(s.F), mats, dict(tone=np.concatenate(s.t), sky=np.concatenate(s.k)), np.concatenate(s.i), flat=flat)

def tree(seed=1, h=4.2, crown=1.7, n=15000, leaf=0.080, kind="tree", flower=None, trunk=1.5, lean=0.10):
    """small garden tree: trunk, three generations of branches, leaves in clumps at their ends"""
    r = np.random.default_rng(seed); b = Bag(); C = np.array((r.normal(0, lean), r.normal(0, lean), h - crown * 0.92)); top = np.array((C[0] * .6, C[1] * .6, trunk)); P = np.linspace((0, 0, 0), top, 6) + np.r_[np.zeros((1, 3)), r.normal(0, 0.022, (5, 3)) * (1, 1, 0)]; V, F = tube(P, np.linspace(0.085, 0.058, 6) * h / 4.2, 9); b.add(V, F, 0, r.uniform(.3, .7, len(F)), 0.45); ends = []
    for i in range(6):
        a = i * 2.4 + r.uniform(-.3, .3); e = C + crown * np.array((math.cos(a) * .62, math.sin(a) * .62, r.uniform(-.15, .55))); Q = top + (e - top) * np.linspace(0, 1, 6)[:, None] + np.array((0, 0, 1.0)) * (np.sin(np.linspace(0, np.pi, 6)) * .12)[:, None] + r.normal(0, .03, (6, 3)) * np.linspace(0, 1, 6)[:, None]; V, F = tube(Q, np.linspace(.045, .018, 6) * h / 4.2, 6); b.add(V, F, 0, r.uniform(.2, .6, len(F)), 0.35)
        for j in range(5):
            k = r.integers(2, 6); d = unit(r.normal(0, 1, 3) + (e - C) * .9 / crown + (0, 0, .35)); g = Q[k] + d * crown * r.uniform(.35, .6); S = Q[k] + (g - Q[k]) * np.linspace(0, 1, 4)[:, None] + r.normal(0, .02, (4, 3)) * np.linspace(0, 1, 4)[:, None]; V, F = tube(S, np.linspace(.016, .006, 4), 5); b.add(V, F, 0, r.uniform(.2, .6, len(F)), 0.35); ends += [g, S[2]]
    ends = np.array(ends); more = C + unit(r.normal(0, 1, (26, 3)) * (1, 1, .7) + (0, 0, .25)) * crown * r.uniform(.45, .86, (26, 1)) * (1, 1, .82); ends = np.concatenate([ends, more]); m = n; own = r.integers(0, len(ends), m); ball = unit(r.normal(0, 1, (m, 3))); q = r.random(m) ** .40; c = ends[own] + ball * (crown * .30 * q)[:, None] * (1, 1, .72); o = c - C; rad = np.linalg.norm(o / (1, 1, .85), axis=1) / crown; d = unit(unit(o) * .9 + r.normal(0, .65, (m, 3)) + (0, 0, -.12)); up = unit(r.normal(0, .35, (m, 3)) + (0, 0, 1.0) + unit(o) * .5)
    V, F, k = leaves(c, d, up, leaf * r.uniform(.8, 1.35, m), leaf * .46 * r.uniform(.8, 1.2, m), steps=2); sky = np.clip(rad, .25, 1.05) ** 1.3 * (.62 + .38 * np.clip(o[:, 2] / crown, -1, 1)) * (.48 + .52 * q ** 2 * np.clip(.65 + .5 * ball[:, 2], 0, 1.1)); b.add(V, F, 1, np.repeat(np.clip(.25 + .45 * r.random(m) + .22 * (rad - .7) + .18 * ball[:, 2], 0, 1), k), np.repeat(sky, k)); mats = [bark(), green(kind)]
    if flower:
        q = r.permutation(m)[: m // 14]; q = q[rad[q] > .72]; f = np.repeat(c[q] + unit(o[q]) * .05, 5, 0); a = np.tile(np.arange(5) * 1.2566, len(q)); ax = unit(np.repeat(o[q], 5, 0) + (0, 0, .3)); s = unit(np.cross(ax, (0.3, 0.2, 1.0))); t = np.cross(ax, s); d = s * np.cos(a)[:, None] + t * np.sin(a)[:, None] + ax * .35; V, F, k = leaves(f, d, ax, np.full(len(f), .040), np.full(len(f), .030), steps=2, bend=.1, blunt=.6); b.add(V, F, 2, r.random(len(F)), .95); mats.append(green(flower))
    return b.done(f"tree{seed}", mats)

def palm(seed=1, h=3.6, fronds=22, length=2.1, trunk=0.13, pairs=34):
    """feather palm like the ones in front of the building"""
    r = np.random.default_rng(seed); b = Bag(); z = np.linspace(0, h, 26); x = .10 * np.sin(z / h * 2.2 + seed); P = np.stack([x, .06 * np.sin(z / h * 1.7), z], 1); V, F = tube(P, trunk * (1 + .045 * np.cos(np.arange(26) * np.pi)) * np.linspace(1.12, .86, 26), 12); b.add(V, F, 0, np.repeat(r.uniform(.15, .85, 25), 12), np.repeat(np.linspace(.55, .35, 25), 12)); C = P[-1]
    for i in range(fronds):
        a = i * 2.39996; e = 1.25 - 1.55 * (i / fronds) ** .9 + r.normal(0, .06); L = length * r.uniform(.88, 1.08) * (.72 + .28 * min(1, i / 8)); t = np.linspace(0, 1, 15); el = e - 1.35 * t ** 1.35 * (0.75 + .3 * i / fronds); st = np.diff(t, prepend=0) * L; Q = C + np.stack([np.cumsum(st * np.cos(el)) * math.cos(a), np.cumsum(st * np.cos(el)) * math.sin(a), np.cumsum(st * np.sin(el))], 1); V, F = tube(Q, np.linspace(.017, .004, 15), 5); b.add(V, F, 1, .55, .7)
        s = np.linspace(.14, .99, pairs); B = np.stack([np.interp(s, t, Q[:, k]) for k in range(3)], 1); T = unit(np.stack([np.interp(s, t, np.gradient(Q[:, k])) for k in range(3)], 1)); S = unit(np.cross(T, (0, 0, 1.0))); U = np.cross(S, T); l = length * .27 * np.sin(np.pi * np.clip(s * .86 + .14, 0, 1)) ** .7 + .05
        for sd in (-1, 1):
            d = T * .62 + S * sd * .95 + U * (.30 + r.normal(0, .07, (pairs, 1))); V, F, k = leaves(B, d, U, l * r.uniform(.92, 1.05, pairs), np.full(pairs, .036), steps=3, bend=.34, fold=.12); sky = .52 + .42 * np.clip((math.sin(e) + 1) / 1.7, 0, 1) - .18 * (i / fronds); b.add(V, F, 1, np.repeat(np.clip(.38 + .3 * r.random(pairs) + .15 * math.sin(i), 0, 1), k), sky)
    return b.done(f"palm{seed}", [bark("leaf_palmbark", ((0.17, 0.125, 0.085), (0.32, 0.25, 0.175))), green("palm")])

def shrub(seed=1, r0=0.42, h=0.75, n=1500, leaf=0.06, kind="shrub", flower=None, share=0.10, slim=0.42):
    """round bush: leaves around a dark inside"""
    r = np.random.default_rng(seed + 100); b = Bag(); o = unit(r.normal(0, 1, (n, 3))); o[:, 2] = abs(o[:, 2]) * 1.0 - .12; q = r.random(n) ** .30; lump = 1 + .13 * np.sin(5 * o[:, 0] + seed) * np.sin(4 * o[:, 1] + 2 * seed) + .08 * np.sin(9 * o[:, 2] + 3 * o[:, 0]); c = o * (r0, r0, h) * (q * lump)[:, None]; c[:, 2] = np.maximum(c[:, 2], .015)
    d = unit(o * 1.0 + r.normal(0, .55, (n, 3)) + (0, 0, .35)); up = unit(o + (0, 0, .9) + r.normal(0, .3, (n, 3))); V, F, k = leaves(c, d, up, leaf * r.uniform(.8, 1.3, n), leaf * slim * r.uniform(.85, 1.2, n), steps=2); sky = q ** 2.2 * (.42 + .58 * np.clip(o[:, 2] + .12, 0, 1) ** .7); b.add(V, F, 0, np.repeat(np.clip(.25 + .55 * r.random(n) + .2 * o[:, 2], 0, 1), k), np.repeat(sky, k)); mats = [green(kind)]
    if flower:
        m = int(n * share); o = unit(r.normal(0, 1, (m, 3))); o[:, 2] = abs(o[:, 2]) + .1; c = unit(o) * (r0, r0, h) * 1.02; f = np.repeat(c, 5, 0); a = np.tile(np.arange(5) * 1.2566, m) + np.repeat(r.uniform(0, 6, m), 5); ax = unit(np.repeat(o, 5, 0) + (0, 0, .5)); s = unit(np.cross(ax, (.3, .2, 1.0))); t = np.cross(ax, s); d = s * np.cos(a)[:, None] + t * np.sin(a)[:, None] + ax * .45; V, F, k = leaves(f, d, ax, np.full(len(f), .029), np.full(len(f), .023), steps=2, bend=.1, blunt=.6); b.add(V, F, 1, np.repeat(np.repeat(r.random(m), 5), k), .55 + .45 * np.repeat(np.repeat(np.clip(o[:, 2], 0, 1), 5), k)); mats.append(green(flower))
    return b.done(f"shrub{seed}{kind}{flower}", mats)

def hedge(l=1.0, w=0.45, h=0.6, seed=1, per=5200, leaf=0.036):
    """one piece of a clipped hedge, l metres long: dark core, small leaves on all sides (the ends too)"""
    r = np.random.default_rng(seed + 300); b = Bag(); e = .075; X = np.array([(x, y, z) for x in (-l / 2 + e, l / 2 - e) for y in (-w / 2 + e, w / 2 - e) for z in (0, h - e)]); b.add(X, np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3]]), 1, 0.0, .10); S = [((0, 0, h), (l, w), (0, 0, 1)), ((0, -w / 2, h / 2), (l, h), (0, -1, 0)), ((0, w / 2, h / 2), (l, h), (0, 1, 0)), ((-l / 2, 0, h / 2), (w, h), (-1, 0, 0)), ((l / 2, 0, h / 2), (w, h), (1, 0, 0))]
    for c, (a, q), nn in S:
        n = int(per * a * q); u, v = r.uniform(-.5, .5, n) * a, r.uniform(-.5, .5, n) * q; nn = np.array(nn, float); z = abs(nn[2]) > .5; p = np.array(c) + (np.stack([u, v, 0 * u], 1) if z else np.stack([u if nn[1] else 0 * u, 0 * u if nn[1] else u, v], 1)) + nn * (.012 + .012 * np.sin(9 * u + seed) * np.sin(7 * v) - .085 * r.random(n) ** 1.6)[:, None]; d = unit(nn * .75 + r.normal(0, .7, (n, 3)) + (0, 0, .15)); up = unit(nn + (0, 0, .7) + r.normal(0, .3, (n, 3))); V, F, k = leaves(p, d, up, leaf * r.uniform(.8, 1.25, n), leaf * .55 * r.uniform(.85, 1.15, n), steps=2, bend=.15)
        dep = np.clip(1 + ((p - np.array(c)) @ nn) / .09, .12, 1); sky = dep * (1.0 if z else .34 + .34 * np.clip(p[:, 2] / h, 0, 1)); b.add(V, F, 0, np.repeat(np.clip(.2 + .6 * r.random(n) + (.15 if z else 0), 0, 1), k), np.repeat(sky, k))
    return b.done(f"hedge{seed}", [green("box"), leafy("leaf_core", (0.018, 0.046, 0.013), (0.018, 0.046, 0.013), shine=0, through=0)], flat=5)

def turf(seed=1, size=0.5, n=2600, h=0.045):
    """a square piece of short lawn, single blades"""
    r = np.random.default_rng(seed + 500); c = np.c_[r.uniform(-size / 2, size / 2, (n, 2)), np.zeros(n)]; a = r.uniform(0, 2 * np.pi, n); d = np.stack([np.cos(a) * .55, np.sin(a) * .55, np.ones(n)], 1); L = h * r.uniform(.65, 1.25, n); w = r.uniform(.0022, .0038, n); s = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); u = unit(d); m = c + u * (L * .55)[:, None]; e = c + u * (L * .9)[:, None] + np.stack([np.cos(a), np.sin(a), 0 * a], 1) * (L * .28)[:, None]
    V = np.stack([c - s * w[:, None], c + s * w[:, None], m + s * w[:, None] * .8, m - s * w[:, None] * .8, e + s * w[:, None] * .15, e - s * w[:, None] * .15], 1).reshape(-1, 3); F = (np.array([[0, 1, 2, 3], [3, 2, 4, 5]])[None] + (np.arange(n) * 6)[:, None, None]).reshape(-1, 4); t = np.clip(.15 + .7 * r.random(n), 0, 1); return mesh(f"turf{seed}", V, F, [green("grass")], dict(tone=np.repeat(t, 2), sky=np.tile((.40, .88), n)))

def put(me, x, y, z=0.0, turn=0.0, scale=1.0, name="green"):
    """places a linked copy; x, y, z in feet of the current frame"""
    wx, wy = to_world(x, y); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = (wx * FT, -wy * FT, z * FT); o.rotation_euler = (0, 0, math.radians(turn) - math.radians(_frame["rot"])); o.scale = (scale,) * 3 if np.isscalar(scale) else scale; o["keep"] = 1; return o
