"""
The rooftop set: both towers of Ali's Twin Tower, joined in the middle, with children's play area, padel court, jogging track and roof garden.   python build_roof.py save OUT.blend

There is NO roof plan yet. ASSUMPTIONS, to be replaced as soon as the architect's roof plan is there:
  front 156 ft = measured on the picture of the building (floor height taken as 10'-6"): two outer towers of 46 ft and 64 ft between them; depth 104 ft = free choice that holds a full size court.
Real sizes are used wherever a standard exists: padel court 10 x 20 m with 3 m and 4 m walls and a net of 0.88 / 0.92 m (rules of the International Padel Federation), play equipment and benches in common sizes.
Units like everywhere: plan feet, x right, y DOWN the page (the street front is at the bottom).
"""
import sys, os, math, random; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, bmesh, numpy as np
import scene_lib as S, furniture as Fu, garden as G
from scene_lib import Frame, rbox, cyl, ball, FT, to_world
M = 1 / FT                                                         # one metre in feet
T1, MID, T2 = (0.0, 46.0), (46.0, 110.0), (110.0, 156.0)           # the two towers and the part that joins them, left to right
Y0, Y1, J0, J1 = -8.0, 96.0, 0.0, 88.0                             # towers and joining part, back to front
CROWN = (57.0, 99.0, 86.5, 96.0)                                   # lift lobby with the white crown and the spire of the building
COURT = (43.41 - 10 * M, 45.0 - 10 * M, 43.41, 45.0 + 10 * M)      # inner edges of the padel court, x0 y0 x1 y1
SUN = dict(height=33.0, turn=48.0, power=6.4, colour=(1.0, 0.85, 0.67))    # afternoon sun

# ------------------------------------------------------------------ materials (plain names: bake.py finds its rules by them)
def speckle(name, col, k=0.16, scale=90.0, rough=0.9, second=None, soft=0.0):
    """grainy surface: rubber, turf, concrete, plaster"""
    if name in S._mats: return S._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = S._nodes(m); tc = n.new("ShaderNodeTexCoord"); no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale; no.inputs["Detail"].default_value = 3.0; l.new(tc.outputs["Object"], no.inputs["Vector"]); r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].position, e[0].color = 0.34, (*(c * (1 - k) for c in col), 1); e[1].position, e[1].color = 0.66, (*(second or tuple(min(1, c * (1 + k)) for c in col)), 1); l.new(no.outputs["Fac"], r.inputs["Fac"]); last = r.outputs["Color"]
    if soft: big = n.new("ShaderNodeTexNoise"); big.inputs["Scale"].default_value = 0.55; big.inputs["Detail"].default_value = 4.0; l.new(tc.outputs["Object"], big.inputs["Vector"]); q = n.new("ShaderNodeValToRGB"); f = q.color_ramp.elements; f[0].position, f[0].color = 0.3, (1 - soft,) * 3 + (1,); f[1].position, f[1].color = 0.7, (1 + soft * .4,) * 3 + (1,); l.new(big.outputs["Fac"], q.inputs["Fac"]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; l.new(last, mx.inputs[6]); l.new(q.outputs["Color"], mx.inputs[7]); last = mx.outputs[2]
    l.new(last, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rough; S._mats[name] = m; return m
def pavers(name="paving", c=(0.52, 0.45, 0.36), w=0.6, h=0.6, offset=0.5, joint=0.007, vary=0.10):
    if name in S._mats: return S._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt, n, l, b = S._nodes(m); tc = n.new("ShaderNodeTexCoord"); br = n.new("ShaderNodeTexBrick"); br.offset = offset; br.squash = 1.0; l.new(tc.outputs["Object"], br.inputs["Vector"])
    for k, v in (("Color1", (*(q * (1 + vary) for q in c), 1)), ("Color2", (*(q * (1 - vary) for q in c), 1)), ("Mortar", (*(q * .42 for q in c), 1)), ("Scale", 1.0), ("Mortar Size", joint), ("Mortar Smooth", 0.25), ("Bias", 0.0), ("Brick Width", w), ("Row Height", h)): br.inputs[k].default_value = v
    no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 26.0; no.inputs["Detail"].default_value = 5.0; l.new(tc.outputs["Object"], no.inputs["Vector"]); r = n.new("ShaderNodeValToRGB"); e = r.color_ramp.elements; e[0].position, e[0].color = .3, (.90,) * 3 + (1,); e[1].position, e[1].color = .7, (1.07,) * 3 + (1,); l.new(no.outputs["Fac"], r.inputs["Fac"]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0; l.new(br.outputs["Color"], mx.inputs[6]); l.new(r.outputs["Color"], mx.inputs[7]); l.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.75; S._mats[name] = m; return m
RED = lambda: speckle("track", (0.40, 0.105, 0.062), 0.30, 260.0, soft=0.12)
TURF = lambda: speckle("courtturf", (0.032, 0.125, 0.300), 0.26, 420.0, soft=0.10)
LAWN = lambda: speckle("lawn", (0.082, 0.135, 0.034), 0.34, 150.0, soft=0.16)
SOIL = lambda: speckle("soilbed", (0.095, 0.060, 0.038), 0.4, 60.0)
WHITEW = lambda: speckle("renderwhite", (0.80, 0.775, 0.725), 0.03, 40.0, 0.8, soft=0.05)
SANDW = lambda: speckle("rendersand", (0.60, 0.49, 0.35), 0.04, 40.0, 0.8, soft=0.05)
BRICK = lambda: S.principled("rendered", (0.40, 0.085, 0.040), 0.55)       # the red of the louvres and roof frames on the picture
LINE = lambda: S.principled("linewhite", (0.86, 0.86, 0.84), 0.7)
DECK = lambda: S.wood_floor("deckwood", (0.36, 0.225, 0.13), (0.27, 0.16, 0.088), (0.46, 7.0))
SLAT = lambda: S.wood("benchwood", (0.42, 0.265, 0.15), (0.31, 0.185, 0.10), along="x")
POST = lambda: S.principled("blackmetal2", (0.025, 0.027, 0.030), 0.4)
RUBBER = lambda k: speckle("rubber" + k, dict(sand=(0.62, 0.50, 0.33), teal=(0.055, 0.235, 0.235), coral=(0.52, 0.150, 0.078), gold=(0.66, 0.385, 0.060), cream=(0.74, 0.66, 0.52))[k], 0.22, 300.0, soft=0.06)
PLAY = lambda k: S.principled("plastic" + k, dict(red=(0.56, 0.095, 0.045), gold=(0.75, 0.420, 0.035), teal=(0.030, 0.270, 0.270), cream=(0.80, 0.73, 0.60), green=(0.17, 0.33, 0.085))[k], 0.35)
STEELM = lambda: S.principled("steel", (0.65, 0.66, 0.68), 0.25, 1.0)

# ------------------------------------------------------------------ flat shapes
def flat(pts, z, mat, name="floor", thick=0.0):
    """floor surface with a free outline (plan feet)"""
    bm = bmesh.new(); w = [to_world(*p) for p in pts]; vs = [bm.verts.new((x * FT, -y * FT, z * FT)) for x, y in w]; f = bm.faces.new(vs); f.normal_update()
    if f.normal.z < 0: f.normal_flip()
    bmesh.ops.triangulate(bm, faces=[f])
    if thick:
        lo = [bm.verts.new((v.co.x, v.co.y, (z - thick) * FT)) for v in vs]
        for i in range(len(vs)): j = (i + 1) % len(vs); bm.faces.new([vs[i], vs[j], lo[j], lo[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = S._new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def blob(cx, cy, rx, ry, turn=0.0, n=144, wave=0.0, k=3, ph=0.0): t = math.radians(turn); return [(cx + a * math.cos(t) - b * math.sin(t), cy + a * math.sin(t) + b * math.cos(t)) for q in range(n) for w in [2 * math.pi * q / n] for e in [1 + wave * math.sin(k * w + ph)] for a, b in [(rx * e * math.cos(w), ry * e * math.sin(w))]]
def ribbon(P, lo, hi, z, mat, name="floor", closed=True, dash=None, thick=0.0):
    """band along a line, between the side distances lo and hi (feet)"""
    P = np.array(P); T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T = T / np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1); A, B = P + N * lo, P + N * hi; bm = bmesh.new(); mk = lambda q: bm.verts.new((q[0] * FT, -q[1] * FT, z * FT)); a, b = [mk(q) for q in A], [mk(q) for q in B]; n = len(P)
    for i in range(n if closed else n - 1):
        if dash and (i // dash[0]) % 2: continue
        j = (i + 1) % n; f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
    if thick:
        lower = lambda v: bm.verts.new((v.co.x, v.co.y, (z - thick) * FT)); a2, b2 = [lower(v) for v in a], [lower(v) for v in b]
        for i in range(n if closed else n - 1): j = (i + 1) % n; bm.faces.new([a[j], a[i], a2[i], a2[j]]); bm.faces.new([b[i], b[j], b2[j], b2[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = S._new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

# ------------------------------------------------------------------ the jogging track: one loop over both towers
CORNERS = [(4.1, 4.4, 12), (4.1, 85.4, 12), (43.5, 85.4, 20), (70.0, 64.2, 20), (86.0, 64.2, 20), (112.5, 85.4, 20), (151.9, 85.4, 12), (151.9, 4.4, 12)]      # middle of the track: x, y, radius of the bend. Its edge stays 10 cm clear of the parapet
def track_line(step=1.0):
    """straight pieces joined by round bends, one point every `step` feet; and the length of a lap"""
    C = np.array([c[:2] for c in CORNERS], float); X = []
    for i, (x, y, r) in enumerate(CORNERS):
        p = C[i]; a, b = C[i - 1] - p, C[(i + 1) % len(C)] - p; a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); half = math.acos(np.clip(a @ b, -1, 1)) / 2; t = r / math.tan(half); m = p + (a + b) / np.linalg.norm(a + b) * r / math.sin(half); q0, q1 = p + a * t - m, p + b * t - m; w = math.pi - 2 * half
        X += [m + (math.sin((1 - u) * w) * q0 + math.sin(u * w) * q1) / math.sin(w) for u in np.linspace(0, 1, 60)]
    X = np.array(X + X[:1]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; n = round(L[-1] / step); s = np.arange(n) * L[-1] / n; return np.stack([np.interp(s, L, X[:, 0]), np.interp(s, L, X[:, 1])], 1), L[-1]
HALF = 2.55                                                        # half width of the track: two narrow lanes, 1.55 m together
def track():
    P, L = track_line(0.5); ribbon(P, -HALF, HALF, 0.035, RED()); [ribbon(P, a - .085, a + .085, 0.048, LINE()) for a in (-HALF + .12, HALF - .12)]; ribbon(P, -.07, .07, 0.048, LINE(), dash=(7,)); ribbon(P, -HALF - .28, -HALF, 0.05, S.principled("kerb", (0.62, 0.56, 0.47), 0.7)); ribbon(P, HALF, HALF + .28, 0.05, S.principled("kerb", (0.62, 0.56, 0.47), 0.7)); return L

# ------------------------------------------------------------------ edge of the roof, building below
def edge(x0, y0, x1, y1):
    """white parapet with a planter-high wall, glass above it and a steel rail: 1.45 m in all"""
    a = math.degrees(math.atan2(y1 - y0, x1 - x0)); l = math.hypot(x1 - x0, y1 - y0)
    with Frame(x0, y0, a):
        rbox(0, l, -0.33, 0.33, 0, 1.75, WHITEW(), 0.02, "parapet"); rbox(-0.05, l + .05, -0.42, 0.42, 1.75, 1.90, WHITEW(), 0.03, "parapetcap"); n = max(1, round(l / 5.2)); k = l / n
        for i in range(n): rbox(i * k + .08, (i + 1) * k - .08, -0.02, 0.02, 1.95, 4.55, S.GLASS(), 0, "railglass")
        for i in range(n + 1): rbox(i * k - .05, i * k + .05, -.07, .07, 1.9, 4.6, STEELM(), 0.01, "railpost")
        rbox(0, l, -.10, .10, 4.6, 4.74, STEELM(), 0.03, "railtop")
def below():
    """what one sees of the building when looking over the edge: sand coloured walls with white floor slabs"""
    for (x0, x1), (y0, y1), dz in ((T1, (Y0, Y1), 0), (MID, (J0, J1), .02), (T2, (Y0, Y1), 0)):
        rbox(x0, x1, y0, y1, -150, -1.2, S.FACADE(), 0, "wallfacade")
        for k in range(1, 13): rbox(x0 - .5, x1 + .5, y0 - .5, y1 + .5, -10.5 * k - .5 - dz, -10.5 * k + .1 - dz, WHITEW(), 0, "wallslab")
def crown():
    """lift lobby in the shape that stands on the picture: white crown, sand coloured fins, red louvres, spire"""
    x0, x1, y0, y1 = CROWN; c = (x0 + x1) / 2; rbox(x0, x1, y0 + .6, y1, 0, 11.0, WHITEW(), .02, "wall"); rbox(x0 - 1.0, x1 + 1.0, y0 - 1.8, y1 + .8, 11.0, 12.4, WHITEW(), .03, "crowntop")
    for s in (-1, 1): rbox(c + s * 5.6 - 1.5, c + s * 5.6 + 1.5, y0 - .9, y1 + 1.0, 0, 19.5, SANDW(), .03, "crownfin")
    rbox(c - 4.1, c + 4.1, y0 + .2, y0 + .7, 8.6, 17.5, BRICK(), .02, "crownred")
    for i in range(15): x = c - 3.9 + i * 7.8 / 14; rbox(x - .11, x + .11, y0 - .28, y0 + .2, 8.6, 17.5, BRICK(), .01, "louvre")
    for x, h in ((-.9, 31), (0, 37), (.9, 31)): cyl(c + x, y0 + 4, .13, 11, h, S.principled("spire", (.82, .81, .78), .4), 0, 16, "spire")
    for a, b in ((c - 3.9, c - .06), (c + .06, c + 3.9)): rbox(a, b, y0 + .45, y0 + .52, .15, 7.6, S.principled("darkglass", (.035, .045, .05), .05), 0, "lobbyglass"); rbox(a, b, y0 + .3, y0 + .6, 0, .15, POST(), 0, "lobbyframe"); rbox(a, b, y0 + .3, y0 + .6, 7.6, 7.85, POST(), 0, "lobbyframe")
    for x in (c - 3.95, c, c + 3.95): rbox(x - .09, x + .09, y0 + .28, y0 + .62, 0, 7.8, POST(), .01, "lobbyframe")
    for s in (-1, 1): rbox(c + s * .32 - .05, c + s * .32 + .05, y0 + .12, y0 + .24, 2.7, 4.6, S.BRASS(), .02, "lobbyhandle")
    for s in (-1, 1):
        for k in range(2): x = c + s * (10.6 + 6.0 * k); rbox(x - 1.7, x + 1.7, y0 + .5, y0 + .64, 4.6, 8.4, S.principled("darkglass", (.035, .045, .05), .05), 0, "crownwindow"); [rbox(x + a - .07, x + a + .07, y0 + .42, y0 + .66, 4.5, 8.5, BRICK(), .01, "windowlouvre") for a in (-1.7, -.85, 0, .85, 1.7)]
def frame_red(x0, x1, y0, y1, h=10.2, slats=0.0):
    """red roof frame, as on both outer towers of the picture; with slats it is a pergola"""
    for x in (x0, x1):
        for y in (y0, y1): rbox(x - .32, x + .32, y - .32, y + .32, 0, h, BRICK(), .03, "redpost")
    for y in (y0, y1): rbox(x0 - .9, x1 + .9, y - .26, y + .26, h, h + .95, BRICK(), .03, "redbeam")
    for x in (x0, x1): rbox(x - .26, x + .26, y0 - .9, y1 + .9, h, h + .95, BRICK(), .03, "redbeam")
    if slats:
        for i in range(int((x1 - x0) / slats)): x = x0 + (i + .5) * (x1 - x0) / int((x1 - x0) / slats); rbox(x - .09, x + .09, y0 - .7, y1 + .7, h + .95, h + 1.45, SLAT(), .01, "slatroof", 2)

# ------------------------------------------------------------------ padel court, 10 x 20 m inside
def wire(name="mesh", pitch=0.05, thick=0.0042):
    """welded mesh as a see-through pattern on a flat sheet. Far away a wire is thinner than a dot of the picture: there it is drawn wider and fainter, and at last as an even veil, so the film does not flicker.
    In shadows it is always a veil: the sun is wide enough to blur such thin wires"""
    if name in S._mats: return S._mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; n, l = nt.nodes, nt.links; n.clear(); u = n.new("ShaderNodeUVMap"); u.uv_map = "UVMap"; sp = n.new("ShaderNodeSeparateXYZ"); l.new(u.outputs[0], sp.inputs[0])
    def op(kind, a, b=None, c=None, clamp=False):
        q = n.new("ShaderNodeMath"); q.operation = kind; q.use_clamp = clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: l.new(v, q.inputs[i])
        return q.outputs[0]
    ge = n.new("ShaderNodeNewGeometry"); dt = n.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; l.new(ge.outputs["Normal"], dt.inputs[0]); l.new(ge.outputs["Incoming"], dt.inputs[1]); cd = n.new("ShaderNodeCameraData"); lp = n.new("ShaderNodeLightPath")
    dot = op("MULTIPLY", cd.outputs["View Distance"], 1 / 1280); side = op("DIVIDE", dot, op("MAXIMUM", op("ABSOLUTE", dt.outputs["Value"]), 0.12)); free = 1.0; even = thick / pitch      # width of one dot of the picture on the sheet, in metres: upright, and sideways when seen at an angle
    for k, f in ((0, side), (1, dot)):
        a = op("PINGPONG", sp.outputs[k], pitch / 2); half = op("MULTIPLY", op("MAXIMUM", op("MULTIPLY", f, 1.5), thick), 0.5); line = op("MULTIPLY", op("ADD", op("DIVIDE", op("SUBTRACT", half, a), f), 0.5, clamp=True), op("DIVIDE", thick / 2, half))
        t = op("MAXIMUM", op("DIVIDE", op("SUBTRACT", f, pitch * 0.12), pitch * 0.20, clamp=True), lp.outputs["Is Shadow Ray"]); c = op("ADD", op("MULTIPLY", line, op("SUBTRACT", 1.0, t)), op("MULTIPLY", t, even)); free = op("MULTIPLY", free, op("SUBTRACT", 1.0, c))
    tr = n.new("ShaderNodeBsdfTransparent"); d = n.new("ShaderNodeEmission"); d.inputs[0].default_value = (.030, .033, .038, 1); q = n.new("ShaderNodeMixShader"); o = n.new("ShaderNodeOutputMaterial"); l.new(free, q.inputs[0]); l.new(d.outputs[0], q.inputs[1]); l.new(tr.outputs[0], q.inputs[2]); l.new(q.outputs[0], o.inputs["Surface"]); m.cycles.emission_sampling = "NONE"; S._mats[name] = m; return m
def sheet(x0, y0, x1, y1, z0, z1, mat, name):
    """upright flat sheet between two points, with coordinates in metres"""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); L = math.hypot(x1 - x0, y1 - y0) * FT; w = [to_world(x0, y0), to_world(x1, y1)]; v = [bm.verts.new((x * FT, -y * FT, z * FT)) for (x, y), z in ((w[0], z0), (w[1], z0), (w[1], z1), (w[0], z1))]; f = bm.faces.new(v)
    for lp, t in zip(f.loops, ((0, z0 * FT), (L, z0 * FT), (L, z1 * FT), (0, z1 * FT))): lp[uv].uv = t
    o = S._new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o
GATE = (45.35, 45.35 + 1.22 * M)                                   # way into the court beside the net post, y from / to: 1.22 m wide, 2.2 m high
OPEN = bool(os.environ.get("OPEN"))                                # free walk: a second way in on the other side of the net, so that both halves of the court can be reached on foot
def padel():
    x0, y0, x1, y1 = COURT; c = 45.0; h3, h4, h2 = 3 * M, 4 * M, 2 * M; flat(rect(x0 - .35, y0 - .35, x1 + .35, y1 + .35), .05, S.principled("kerb", (0.62, 0.56, 0.47), 0.7)); flat(rect(x0, y0, x1, y1), .07, TURF()); w = .05 * M / 2 + .02; z = .082
    for s in (-1, 1): y = c + s * 6.95 * M; flat(rect(x0, y - w, x1, y + w), z, LINE())
    xm = (x0 + x1) / 2; flat(rect(xm - w, c - 7.15 * M, xm + w, c - .1), z, LINE()); flat(rect(xm - w, c + .1, xm + w, c + 7.15 * M), z, LINE())
    # net: 10 m long, 0.88 m high in the middle, 0.92 m at the posts
    for x in (x0 + .12, x1 - .12): rbox(x - .10, x + .10, c - .10, c + .10, .05, 1.0 * M, POST(), .02, "netpost")
    n = 24
    for i in range(n): a, b = i / n, (i + 1) / n; ha, hb = ((.88 + .04 * abs(2 * t - 1) ** 1.6) * M + .07 for t in (a, b)); xa, xb = x0 + .2 + (x1 - x0 - .4) * a, x0 + .2 + (x1 - x0 - .4) * b; sheet(xa, c, xb, c, .10, min(ha, hb) - .10, wire("netmesh", .045, .0034), "net")
    t = np.linspace(0, 1, n + 1); top = (.88 + .04 * abs(2 * t - 1) ** 1.6) * M + .07; bm = bmesh.new(); V = [[bm.verts.new((*(np.array(to_world(x0 + .2 + (x1 - x0 - .4) * a, c + dy)) * (FT, -FT)), h * FT)) for dy, h in ((-.03, z - .19), (.03, z - .19), (.03, z), (-.03, z))] for a, z in zip(t, top)]
    for a, b in zip(V, V[1:]): [bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k])) for k in range(4)]
    bm.faces.new(V[0]); bm.faces.new(V[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); S._new("netband", bm, (0, 0, 0)).data.materials.append(S.principled("netband", (.86, .86, .84), .8))
    rbox(xm - .08, xm + .08, c - .035, c + .035, .08, .87 * M + .07, S.principled("netband", (.86, .86, .84), .8), 0, "netband")
    post = lambda x, y, h: rbox(x - .13, x + .13, y - .13, y + .13, 0, h, POST(), .012, "courtpost"); bar = lambda xa, ya, xb, yb, z: rbox(min(xa, xb) - .08, max(xa, xb) + .08, min(ya, yb) - .08, max(ya, yb) + .08, z - .08, z + .08, POST(), .01, "courtbar"); pane = lambda xa, ya, xb, yb, h: sheet(xa, ya, xb, yb, .12, h, S.GLASS(), "courtglass"); net = lambda xa, ya, xb, yb, za, zb: sheet(xa, ya, xb, yb, za, zb, wire(), "courtmesh")
    for y, s in ((y0, -1), (y1, 1)):                                # end walls: five glass panes of 2 x 3 m, mesh up to 4 m
        for i in range(6): post(x0 + i * 2 * M, y + s * .15, h4)
        for i in range(5): xa, xb = x0 + i * 2 * M + .14, x0 + (i + 1) * 2 * M - .14; pane(xa, y, xb, y, h3)
        net(x0, y, x1, y, h3, h4); bar(x0, y + s * .15, x1, y + s * .15, h4); bar(x0, y + s * .15, x1, y + s * .15, h3 + .05)
    for x, s in ((x0, -1), (x1, 1)):                                # sides: glass 2 m long and 3 m high, then 2 m high, mesh between them up to 3 m
        for e in (-1, 1):
            ye = c + e * 10 * M; a, b, d = ye, ye - e * 2 * M, ye - e * 4 * M; pane(x, min(a, b) + .14, x, max(a, b) - .14, h3); net(x, min(a, b), x, max(a, b), h3, h4); pane(x, min(b, d) + .14, x, max(b, d) - .14, h2); net(x, min(b, d), x, max(b, d), h2, h3); post(x + s * .15, b, h4); post(x + s * .15, d, h3); bar(x + s * .15, a, x + s * .15, b, h4); bar(x + s * .15, b, x + s * .15, d, h2 + .04)
            q = [d, d - e * 2 * M, d - e * 4 * M, c]; [post(x + s * .15, y, h3) for y in q[1:]]
            open_ = s > 0 and (e > 0 or OPEN)
            if open_: g = c + e * (GATE[1] - c); net(x, min(g, d), x, max(g, d), .12, h3); net(x, min(c, g), x, max(c, g), 7.3, h3); post(x + s * .15, g, h3); bar(x + s * .15, min(c, g), x + s * .15, max(c, g), 7.3)
            else: net(x, min(d, c), x, max(d, c), .12, h3)
        bar(x + s * .15, c - 8 * M, x + s * .15, c + 8 * M, h3); bar(x + s * .15, c - 6 * M, x + s * .15, 2 * c - GATE[1] if OPEN and s > 0 else c, .2)
    for x, s in ((x0, -1), (x1, 1)):                                # four lamp masts, 6 m
        for e in (-1, 1):
            y = c + e * 6 * M; rbox(x + s * .45 - .14, x + s * .45 + .14, y - .14, y + .14, 0, 6 * M, POST(), .02, "mast"); rbox(x + s * .45 - (1.1 if s > 0 else -.2), x + s * .45 + (.2 if s > 0 else 1.1) * 1, y - 1.3, y + 1.3, 6 * M, 6 * M + .16, POST(), .02, "lamp")
            for a in (-.75, .75): rbox(x + s * .45 - (1.05 if s > 0 else -.15), x + s * .45 + (-.15 if s > 0 else 1.05), y + a - .45, y + a + .45, 6 * M - .05, 6 * M, S.principled("lampglass", (.86, .86, .80), .2), 0, "lampface")

# ------------------------------------------------------------------ furniture outside
def bench(l=5.6):
    for x in (.7, l - .7): rbox(x - .22, x + .22, .15, 1.55, 0, 1.28, S.principled("concrete", (.56, .52, .46), .8), .03, "benchleg")
    for i in range(6): rbox(0, l, .08 + i * .27, .29 + i * .27, 1.30, 1.44, SLAT(), .02, "benchslat")
def bench_back(l=5.6):
    bench(l)
    for i in range(4): rbox(0, l, -.10 - i * .055, .02 - i * .055, 1.75 + i * .30, 1.98 + i * .30, SLAT(), .02, "benchback")
    for x in (.7, l - .7): rbox(x - .09, x + .09, -.28, .02, 1.28, 2.95, POST(), .01, "benchpost")
def planter(l, w, h=1.5, mat=None):
    m = mat or WHITEW(); t = .22; rbox(0, l, 0, t, 0, h, m, .02, "planter"); rbox(0, l, w - t, w, 0, h, m, .02, "planter"); rbox(0, t, t, w - t, 0, h, m, .02, "planter"); rbox(l - t, l, t, w - t, 0, h, m, .02, "planter"); rbox(t, l - t, t, w - t, h - .32, h - .22, SOIL(), 0, "soilbed")
def bollard(h=2.0): cyl(0, 0, .16, 0, h, POST(), .01, 20, "bollard"); cyl(0, 0, .17, h - .42, h - .12, S.principled("lampglass", (.86, .86, .80), .2), 0, 20, "bollardlight"); cyl(0, 0, .19, h - .02, h + .06, POST(), .01, 20, "bollardcap")
def long_seat(l=9.0, mirror=1):
    """long outdoor sofa along x, open to +y, with a low table in front"""
    c = S.CLOTH((.66, .59, .48)); rbox(0, l, 0, 2.7, .35, .62, SLAT(), .03, "seatbase"); [rbox(a, a + .25, b, b + .25, 0, .36, POST(), .01, "seatleg") for a in (.2, l / 2 - .12, l - .45) for b in (.2, 2.2)]; k = l / 3
    for i in range(3): Fu.soft(i * k + .05, (i + 1) * k - .05, .35, 2.65, .62, 1.28, c, .12, .04, name="seatcushion"); Fu.soft(i * k + .05, (i + 1) * k - .05, -.02, .55, 1.1, 2.45, c, .16, .05, name="backcushion")
    for a, q, t in ((.95, (0.72, 0.42, 0.16), 10), (l - 1.0, (0.10, 0.27, 0.27), -10), (l / 2 + .4, (0.62, 0.20, 0.12), 8)): S.cushion(a, .85, 1.85, 1.4, 1.25, .42, S.CLOTH(q, .12), 24, t * mirror)
    a, b = l / 2 - 2.0, l / 2 + 2.0; rbox(a, b, 3.9, 5.5, 1.18, 1.32, SLAT(), .03, "lowtable"); [rbox(u, u + .2, v, v + .2, 0, 1.18, POST(), .01, "tableleg") for u in (a + .2, b - .4) for v in (4.1, 5.1)]; cyl(l / 2 - .5, 4.7, .34, 1.32, 1.62, S.principled("pot", (.55, .50, .44), .5), .02, 24, "bowl")

# ------------------------------------------------------------------ play equipment
def tilted(p, q, w, t, mat, name):
    """board from p to q (x, y, z in feet of the frame), w wide, t thick"""
    a, b = (np.array((*to_world(v[0], v[1]), v[2]), float) for v in (p, q)); a[1] *= -1; b[1] *= -1; d = b - a; L = np.linalg.norm(d); d /= L; s = np.cross(d, (0, 0, 1.0)); s /= np.linalg.norm(s); u = np.cross(s, d); bm = bmesh.new(); vs = [bm.verts.new((o + s * i * w / 2 + u * k * t / 2) * FT) for o in (a, b) for i in (-1, 1) for k in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return S._finish(S._new(name, bm, (0, 0, 0)), mat, .02)
def bar3(p, q, r, mat, name="bar", sides=12):
    a, b = (np.array((*to_world(v[0], v[1]), v[2]), float) * (1, -1, 1) * FT for v in (p, q)); V, F = G.tube([a, b], [r * FT] * 2, sides); bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; [bm.faces.new([vs[i] for i in f]) for f in F]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = S._new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o
def slide(z=4.6, l=8.6, w=1.75):
    """chute that leaves the platform at height z along +y"""
    n = 20; P = [(l * t, z * (1 - t) ** 1.0 * (1 - .10 * math.sin(math.pi * t)) if t < .84 else None) for t in np.linspace(0, 1, n)]; H = [z - (z - .75) * (3 * (min(1, t / .82)) ** 2 - 2 * (min(1, t / .82)) ** 3) for t in np.linspace(0, 1, n)]; Y = np.linspace(0, l, n); prof = [(-w / 2 - .10, .62), (-w / 2, .62), (-w / 2 + .08, .10), (-w / 4, 0), (w / 4, 0), (w / 2 - .08, .10), (w / 2, .62), (w / 2 + .10, .62), (w / 2 + .03, -.10), (-w / 2 - .03, -.10)]; bm = bmesh.new(); rows = []
    for y, h in zip(Y, H): rows.append([bm.verts.new((wx * FT, -wy * FT, (h + dz) * FT)) for x, dz in prof for wx, wy in [to_world(x, y)]])
    k = len(prof)
    for a, b in zip(rows, rows[1:]): [bm.faces.new([a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]]) for i in range(k)]
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); o = S._new("slide", bm, (0, 0, 0)); o.data.materials.append(PLAY("gold")); [bar3((s * .6, l * .55, 0), (s * .6, l * .55, H[11] - .1), .07, POST()) for s in (-1, 1)]
def play_tower():
    """two platforms with roofs, a bridge, a slide and a climbing wall"""
    for k, (cx, z, roof) in enumerate(((0, 4.6, "red"), (9.6, 3.6, "teal"))):
        for a in (-2, 2):
            for b in (-2, 2): rbox(cx + a - .16, cx + a + .16, b - .16, b + .16, 0, z + 6.2, SLAT() if 0 else S.wood("posttimber", (.44, .28, .16), (.33, .20, .11)), .03, "playpost")
        rbox(cx - 2.1, cx + 2.1, -2.1, 2.1, z - .25, z, DECK(), .02, "platform"); top = z + 6.2; ap = top + 2.1; bm = bmesh.new(); B = [(cx - 2.8, -2.8), (cx + 2.8, -2.8), (cx + 2.8, 2.8), (cx - 2.8, 2.8)]; vs = [bm.verts.new((x * FT, -y * FT, (top - .1) * FT)) for p in B for x, y in [to_world(*p)]]; w = to_world(cx, 0); t = bm.verts.new((w[0] * FT, -w[1] * FT, ap * FT)); [bm.faces.new([vs[i], vs[(i + 1) % 4], t]) for i in range(4)]; bm.faces.new(vs); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); S._finish(S._new("playroof", bm, (0, 0, 0)), PLAY(roof), .03)
        sides = {0: ((-2, "x-"), (-2, "y-")), 1: ((2, "x+"), (-2, "y-"), (2, "y+"))}[k]
        for _, sd in sides:                                         # railings with coloured boards
            for i in range(7):
                q = -1.7 + i * .57; col = PLAY(("cream", "gold", "teal", "red")[i % 4])
                if sd[0] == "x": x = cx + (2 if sd[1] == "+" else -2); rbox(x - .05, x + .05, q - .2, q + .2, z + .25, z + 2.6, col, .03, "playboard")
                else: y = 2 if sd[1] == "+" else -2; rbox(cx + q - .2, cx + q + .2, y - .05, y + .05, z + .25, z + 2.6, col, .03, "playboard")
            (rbox(cx + (2 if sd[1] == "+" else -2) - .08, cx + (2 if sd[1] == "+" else -2) + .08, -2, 2, z + 2.6, z + 2.75, SLAT(), .02, "playrail") if sd[0] == "x" else rbox(cx - 2, cx + 2, (2 if sd[1] == "+" else -2) - .08, (2 if sd[1] == "+" else -2) + .08, z + 2.6, z + 2.75, SLAT(), .02, "playrail"))
    for i in range(12): t = (i + .5) / 12; rbox(2.15 + 5.3 * t - .19, 2.15 + 5.3 * t + .19, -1.4, 1.4, 4.45 - 1.0 * t - .45 * math.sin(math.pi * t), 4.58 - 1.0 * t - .45 * math.sin(math.pi * t), SLAT(), .02, "bridgeboard")
    for s in (-1.45, 1.45): [bar3((2, s, 7.1 - q), (7.6, s, 6.1 - q), .035, S.principled("rope", (.62, .52, .36), .9), "rope") for q in (0, 1.1)]
    with Frame(*to_world(0, 2.1), S._frame["rot"]): slide()
    tilted((9.6, 2.1, 3.55), (9.6, 5.9, .05), 3.4, .22, PLAY("cream"), "climbwall"); rnd = random.Random(4)
    for i in range(13): t = (i + .7) / 13.6; x = 9.6 + (-1.15 if i % 3 == 0 else 1.1 if i % 3 == 1 else 0) + rnd.uniform(-.2, .2); ball(x, 2.1 + 3.8 * t, 3.55 - 3.5 * t + .16, .19, PLAY(("red", "teal", "gold", "green")[i % 4]), name="hold")
def swings(l=12.0, h=8.0):
    for x in (0, l): [bar3((x, s * 2.6, 0), (x, 0, h), .13, PLAY("teal"), "swingleg", 14) for s in (-1, 1)]
    bar3((-.3, 0, h), (l + .3, 0, h), .15, PLAY("teal"), "swingbar", 14)
    for x, a in ((l * .30, .10), (l * .70, -.05)): r = h - 1.75; y, z = r * math.sin(a), h - r * math.cos(a); [bar3((x + s * .8, 0, h), (x + s * .8, y, z), .022, STEELM(), "chain", 6) for s in (-1, 1)]; rbox(x - .85, x + .85, y - .3, y + .3, z - .1, z, PLAY("red"), .03, "swingseat")
def seesaw():
    rbox(-.35, .35, -.35, .35, 0, 1.5, PLAY("teal"), .05, "seesawfoot"); tilted((-4.4, 0, 2.35), (4.4, 0, 1.0), .75, .2, PLAY("gold"), "seesawboard"); [bar3((x, -.55, z + .75), (x, .55, z + .75), .06, PLAY("red"), "handle") for x, z in ((-3.3, 2.18), (3.3, 1.17))]; [bar3((x, 0, z), (x, 0, z + .75), .06, PLAY("red"), "handle") for x, z in ((-3.3, 2.18), (3.3, 1.17))]; [rbox(x - .5, x + .5, -.5, .5, z + .1, z + .22, PLAY("red"), .06, "seesawseat") for x, z in ((-4.0, 2.29), (4.0, 1.06))]
def dome(r=4.4):
    """climbing dome of steel tubes"""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r); E = {tuple(sorted((tuple(np.round(e.verts[0].co, 3)), tuple(np.round(e.verts[1].co, 3))))) for e in bm.edges if min(v.co.z for v in e.verts) > -.05 * r}; bm.free(); cs = [PLAY("red"), PLAY("gold"), PLAY("teal")]; [bar3((a[0], a[1], max(0, a[2])), (b[0], b[1], max(0, b[2])), .065, cs[i % 3], "dome", 8) for i, (a, b) in enumerate(sorted(E))]
def rider(col="red"):
    for i in range(16): a = i * 1.25; b = (i + 1) * 1.25; bar3((.22 * math.cos(a), .22 * math.sin(a), .10 + i * .075), (.22 * math.cos(b), .22 * math.sin(b), .10 + (i + 1) * .075), .035, POST(), "spring", 6)
    rbox(-1.35, 1.35, -.14, .14, 1.35, 2.25, PLAY(col), .10, "rider", 4); rbox(.75, 1.75, -.13, .13, 2.0, 3.05, PLAY(col), .16, "rider", 4); rbox(-.75, .35, -.42, .42, 2.22, 2.36, PLAY("cream"), .05, "riderseat"); bar3((.85, -.65, 2.55), (.85, .65, 2.55), .055, POST(), "riderbar")
def sail(pts, mat, name="sail"):
    """shade sail between three or four masts, hanging a little"""
    P = np.array([(*to_world(x, y), z) for x, y, z in pts], float); P[:, 1] *= -1; n = 18; bm = bmesh.new(); g = {}
    for i in range(n + 1):
        for j in range(n + 1 if len(P) == 4 else n + 1 - i):
            if len(P) == 4: u, v = i / n, j / n; p = (1 - u) * (1 - v) * P[0] + u * (1 - v) * P[1] + u * v * P[2] + (1 - u) * v * P[3]; edge_ = 4 * u * (1 - u) + 4 * v * (1 - v); c = P.mean(0); p = p + (c - p) * .16 * (4 * u * (1 - u) * (1 - 4 * v * (1 - v)) + 4 * v * (1 - v) * (1 - 4 * u * (1 - u)))
            else: a, b = i / n, j / n; k = 1 - a - b; p = a * P[0] + b * P[1] + k * P[2]; c = P.mean(0); p = p + (c - p) * .30 * (4 * a * b * (1 - 3 * k) * (k < 1 / 3) + 4 * b * k * (1 - 3 * a) * (a < 1 / 3) + 4 * a * k * (1 - 3 * b) * (b < 1 / 3))
            g[i, j] = bm.verts.new(p * FT)
    for i in range(n):
        for j in range(n if len(P) == 4 else n - i):
            q = [g.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if None in q: q = [x for x in q if x]
            if len(q) > 2: bm.faces.new(q)
    o = S._new(name, bm, (0, 0, 0)); o.data.materials.append(mat); return o

# ------------------------------------------------------------------ everything in its place
PLANTS = {}
def P(kind, *a, **k):
    key = (kind.__name__, a, tuple(sorted(k.items())))
    if key not in PLANTS: PLANTS[key] = kind(*a, **k)
    return PLANTS[key]
def hedge_line(x0, y0, x1, y1, w=0.45, h=0.6):
    L = math.hypot(x1 - x0, y1 - y0) * FT; n = max(1, round(L)); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    for i in range(n): t = (i + .5) / n; G.put(P(G.hedge, l=1.0, w=w, h=h, seed=1 + i % 3), x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0.05, -a + (180 if i % 2 else 0), (L / n * 1.01, 1, 1), "hedge")
def inside(p, poly):
    x, y = p; c = False; j = len(poly) - 1
    for i in range(len(poly)):
        if (poly[i][1] > y) != (poly[j][1] > y) and x < (poly[j][0] - poly[i][0]) * (y - poly[i][1]) / (poly[j][1] - poly[i][1]) + poly[i][0]: c = not c
        j = i
    return c
def lawn(poly, rnd, blades=True):
    """raised a hand, with a stone edge; single blades of grass on top"""
    flat(poly, .16, LAWN(), "lawn"); ribbon(poly, -.16, .16, .21, S.principled("kerb", (0.62, 0.56, 0.47), 0.7), "lawnkerb", thick=.21); xs, ys = [p[0] for p in poly], [p[1] for p in poly]; s = .5 * M
    if blades:
        for i in range(int((max(xs) - min(xs)) / s) + 1):
            for j in range(int((max(ys) - min(ys)) / s) + 1):
                x, y = min(xs) + (i + .5) * s, min(ys) + (j + .5) * s; k = sum(inside((x + a, y + b), poly) for a in (-.75, .75) for b in (-.75, .75))
                if k == 4: G.put(P(G.turf, seed=1 + rnd.randrange(3)), x, y, .16, rnd.choice((0, 90, 180, 270)), 1.0, "grass")
                elif k: q = [(u, v) for a in range(5) for b in range(5) for u, v in [(x + (a - 2) * s / 5, y + (b - 2) * s / 5)] if all(inside((u + c, v + d), poly) for c, d in ((-.2, 0), (.2, 0), (0, -.2), (0, .2)))]; [G.put(P(G.turf, seed=9 + rnd.randrange(2), size=.11, n=125), u, v, .16, rnd.uniform(0, 360), 1.0, "grass") for u, v in q]      # along the edge: small tufts, no steps
def bushes(pts, rnd, kinds, size=(.8, 1.15), z=0.0):
    for x, y in pts: k = rnd.choice(kinds); G.put(P(G.shrub, **dict(k)), x, y, z, rnd.uniform(0, 360), rnd.uniform(*size), "bush")
GREENB, BOUG, WHITEB, GOLDB, CORALB = dict(seed=1), dict(seed=2, flower="boug", share=.5, r0=.5, h=.85), dict(seed=4, flower="white", share=.14, r0=.32, h=.42), dict(seed=3, flower="gold", share=.16, r0=.28, h=.34, leaf=.045), dict(seed=5, flower="coral", share=.16, r0=.30, h=.38, leaf=.045)
HUB = (77.0, 43.0)
def lawns(): return dict(nw=blob(57.1, 24.5, 8.6, 13.2, 4, wave=.04, k=3, ph=1), ne=blob(96.9, 24.5, 8.6, 13.2, -4, wave=.04, k=3, ph=.4), sw=blob(57.9, 59.0, 8.7, 6.5, -26, wave=.05, k=3, ph=2), se=blob(96.1, 59.0, 8.7, 6.5, 26, wave=.05, k=3, ph=.2))

def build(blades=True):
    rnd = random.Random(7); below(); pv = pavers()
    for (x0, x1), (y0, y1) in ((T1, (Y0, Y1)), (MID, (J0, J1)), (T2, (Y0, Y1))): flat(rect(x0, y0, x1, y1), 0, pv, thick=1.2)
    x0, x1 = T1; edge(0.35, Y1, 0.35, Y0); edge(0, Y0 + .35, x1, Y0 + .35); edge(x1, Y1 - .35, 0, Y1 - .35); edge(x1 - .35, Y0, x1 - .35, J0 + .35); edge(x1 - .35, J1 - .35, x1 - .35, Y1); edge(x1 - .35, J0 + .35, T2[0] + .35, J0 + .35); edge(CROWN[0], J1 - .35, x1 - .35, J1 - .35); edge(T2[0] + .35, J1 - .35, CROWN[1], J1 - .35)
    x0, x1 = T2; edge(x1 - .35, Y0, x1 - .35, Y1); edge(x0, Y0 + .35, x1, Y0 + .35); edge(x1, Y1 - .35, x0, Y1 - .35); edge(x0 + .35, J0 + .35, x0 + .35, Y0); edge(x0 + .35, Y1, x0 + .35, J1 - .35)
    loop = track(); crown(); padel()
    # ---- roof garden: four lawns, the ways between them lead to the court, the play area, the pergola and the lift
    L = lawns()
    for q in L.values(): lawn(q, rnd, blades)
    flat(rect(66.0, 9.0, 88.0, 24.5), .22, DECK(), "floor", .22); frame_red(66.6, 87.4, 11.0, 22.4, 9.6, .95)
    with Frame(67.5, 21.6, 270): long_seat(9.4)
    with Frame(86.5, 12.2, 90): long_seat(9.4, -1)
    for x, y in ((65.2, 10.4), (88.8, 10.4)): G.put(P(G.shrub, seed=2, flower="boug", share=.5, r0=.5, h=.85), x, y, .1, rnd.uniform(0, 360), (1.0, 1.0, 2.2), "bush"); G.put(P(G.shrub, seed=2, flower="boug", share=.5, r0=.5, h=.85), x + (1.4 if x < 77 else -1.4), y + .4, 9.4, rnd.uniform(0, 360), (1.5, 1.2, .75), "bush")
    G.put(P(G.tree, 1, n=17000), 57.0, 21.5, .1, 20, 1.0, "tree"); G.put(P(G.tree, 2, h=3.5, crown=1.35, flower="white", n=12000), 98.5, 20.5, .1, 0, 1.0, "tree"); G.put(P(G.tree, 2, h=3.5, crown=1.35, flower="white", n=12000), 57.2, 60.2, .1, 130, .98, "tree"); G.put(P(G.tree, 1, n=17000), 97.4, 59.6, .1, 200, .88, "tree")
    for x, y, k, t, s in ((51.5, 12.5, 1, 30, 1.05), (103.0, 12.0, 1, 80, 1.0), (50.6, 37.0, 3, 0, 1.0), (103.5, 35.0, 1, 200, .92), (52.6, 70.2, 1, 120, .96), (102.0, 70.2, 1, 250, 1.02)): G.put(P(G.palm, **{1: dict(seed=1, h=3.6), 2: dict(seed=2, h=2.7, fronds=20, length=1.9), 3: dict(seed=3, h=1.5, fronds=18, length=1.7, trunk=.10)}[k]), x, y, .05, t, s, "palm")
    flat(blob(51.6, 13.0, 4.2, 3.6, wave=.08), .10, SOIL(), "soilbed"); flat(blob(103.0, 12.4, 4.0, 3.4, wave=.08), .10, SOIL(), "soilbed"); flat(blob(50.6, 37.2, 2.6, 5.4, wave=.05), .10, SOIL(), "soilbed"); flat(blob(103.4, 35.2, 2.4, 4.6, wave=.05), .10, SOIL(), "soilbed"); flat(blob(52.2, 70.5, 3.5, 2.5, -38, wave=.05), .10, SOIL(), "soilbed"); flat(blob(103.0, 70.5, 3.5, 2.5, 38, wave=.05), .10, SOIL(), "soilbed")
    ring = lambda cx, cy, a, b, n, s=0.0: [(cx + a * math.cos(2 * math.pi * (i + s) / n), cy + b * math.sin(2 * math.pi * (i + s) / n)) for i in range(n)]; low = [tuple(k.items()) for k in (WHITEB, GOLDB, CORALB)]; high = [tuple(k.items()) for k in (GREENB, GREENB, BOUG)]
    for cx, cy, a, b, n in ((51.6, 13.0, 3.0, 2.5, 7), (103.0, 12.4, 2.8, 2.3, 7), (50.6, 37.2, 1.5, 4.1, 8), (103.4, 35.2, 1.4, 3.4, 7), (52.2, 70.5, 2.1, 1.5, 6), (103.0, 70.5, 2.1, 1.5, 6)): bushes(ring(cx, cy, a, b, n, .3), rnd, low + high[:1], (.8, 1.1), .08)
    for c, sgn in ((L["nw"], 1), (L["ne"], -1)):                    # flower band on the inner side of the two big lawns
        for x, y in c[::2]:
            if (x - sum(p[0] for p in c) / len(c)) * sgn > 3.2 and y > 15: bushes([(x - sgn * 1.0 + rnd.uniform(-.3, .3), y + rnd.uniform(-.3, .3))], rnd, low, (.75, 1.0), .15)
    hedge_line(47.6, 9.3, 63.6, 9.3); hedge_line(90.4, 9.3, 108.0, 9.3); hedge_line(47.4, 16.5, 47.4, 41.5); hedge_line(47.4, 54.0, 47.4, 66.5); hedge_line(9.0, 13.0, 9.0, 77.0, .40, .55)
    for x, y, r in ((69.8, 33.0, 118), (84.2, 33.0, 62), (69.0, 53.6, 62), (85.0, 53.6, 118)):        # benches around the middle, looking inwards
        with Frame(x, y, r - 90 + (180 if y > 43 else 0)):
            with Frame(*to_world(-2.8, -1.4), S._frame["rot"]): bench_back()
    for x, y in ((72.6, 27.0), (81.4, 27.0), (72.8, 58.6), (81.2, 58.6), (56.0, 45.5), (98.0, 45.5), (56.0, 41.2), (98.0, 41.2)):
        with Frame(x, y, 0): bollard()
    with Frame(45.9, 43.6, 0): frame = [rbox(-.3, .3, a - .3, a + .3, 0, 9.6, BRICK(), .03, "redpost") for a in (0, 8.6)] + [rbox(-.3, .3, -.9, 9.5, 9.6, 10.5, BRICK(), .03, "redbeam")]
    # ---- plaza in front of the lift
    for x in (60.0, 88.0):
        with Frame(x, 82.6, 0): planter(8.0, 2.6, 1.5); bushes([(1.2 + 1.45 * i, 1.3) for i in range(5)], rnd, high + low[:1], (.8, 1.0), 1.15)
    # ---- strips beyond the track: planters and benches with a view
    for x0, l, y in ((4.0, 16.0, -7.0), (26.0, 16.0, -7.0), (114.0, 16.0, -7.0), (136.0, 16.0, -7.0), (4.0, 16.0, 91.8), (26.0, 16.0, 91.8), (114.0, 16.0, 91.8), (136.0, 16.0, 91.8)):
        with Frame(x0, y, 0): planter(l, 2.9, 1.5); bushes([(1.5 + 2.15 * i, 1.45 + .3 * (-1) ** i) for i in range(int(l / 2.15))], rnd, high + low, (.85, 1.2), 1.15)
    for x, y, r in ((20.4, -4.0, 0), (130.4, -4.0, 0), (25.6, 94.0, 180), (135.6, 94.0, 180)):
        with Frame(x, y, r): bench_back(5.2)
    # ---- children's play area
    flat(blob(129.8, 32.6, 18.1, 23.6, wave=.035, k=4, ph=.6), .03, RUBBER("sand"), "floor")
    for k, (cx, cy, rx, ry, t, c, w) in enumerate(((139.0, 40.5, 8.2, 10.0, -15, "coral", .05), (134.5, 21.0, 6.4, 7.6, 10, "coral", .05), (121.5, 24.0, 8.4, 11.0, 20, "teal", .06), (120.0, 44.6, 6.2, 5.8, 0, "gold", .04), (132.0, 50.6, 5.6, 3.9, 15, "teal", .05), (141.6, 16.5, 3.2, 3.2, 0, "gold", 0))): flat(blob(cx, cy, rx, ry, t, wave=w, k=3, ph=cx), .040 + .012 * k, RUBBER(c), "floor")
    with Frame(122.6, 17.0, 0): play_tower()
    with Frame(143.4, 32.0, 90): swings()
    with Frame(120.0, 44.8, 0): dome(4.3)
    with Frame(132.2, 50.6, 22): seesaw()
    with Frame(114.4, 32.6, 28): rider("red")
    with Frame(141.6, 16.5, 215): rider("teal")
    for pts, col in (([(113.2, 54.4, 12.6), (130.4, 55.2, 10.4), (129.6, 36.4, 13.0)], (.80, .70, .54)), ([(133.0, 9.8, 12.8), (146.2, 23.0, 10.2), (133.6, 30.6, 12.4)], (.56, .17, .09))):      # two shade sails
        for x, y, h in pts: bar3((x, y, 0), (x, y, h + .3), .13, STEELM(), "mast", 16)
        sail(pts, S.principled("sailcloth" + str(int(col[0] * 100)), col, .9))
    frame_red(116.8, 145.2, 63.2, 76.6, 9.8, 1.0); flat(rect(114.8, 61.2, 146.8, 78.0), .12, DECK(), "floor", .12)
    for x, y, r in ((119.0, 66.0, 0), (128.2, 66.0, 0), (137.4, 66.0, 0), (124.4, 75.4, 180), (133.6, 75.4, 180), (142.8, 75.4, 180)):
        with Frame(x, y, r): bench_back(5.4)
    for x in (112.0, 146.0):
        with Frame(x, 59.6, 0): planter(2.6, 2.6, 1.7); G.put(P(G.palm, seed=3, h=1.5, fronds=18, length=1.7, trunk=.10), 1.3, 1.3, 1.2, rnd.uniform(0, 360), .8, "palm") if x < 130 else bushes([(1.1, 1.3)], rnd, high[2:], (.85, .9), 1.25)
    hedge_line(115.6, 59.6, 145.6, 59.6, .45, .55); hedge_line(147.0, 16.0, 147.0, 54.0, .40, .5)
    for x, y in ((112.6, 10.6), (146.0, 57.0), (111.6, 57.2)): bushes([(x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1)) for _ in range(3)], rnd, high + low, (.8, 1.1), .04)
    S.smooth_all(); return loop

def smooth_flat():
    for o in bpy.data.objects:
        if o.type == "MESH" and (o.name.split(".")[0] in ("floor", "lawn", "lawnkerb", "soilbed", "playroof", "parapet", "parapetcap", "wallslab") or o.name.startswith(("court", "net"))):
            for p in o.data.polygons: p.use_smooth = False

HORIZON = (0.86, 0.86, 0.84)
def light_and_view():
    scn = bpy.context.scene; S.daylight(SUN["height"], 180 + SUN["turn"], 0.125, view=0.36); nt = scn.world.node_tree; [setattr(x, "sun_disc", False) for x in nt.nodes if x.type == "TEX_SKY"]
    r = next(x for x in nt.nodes if x.type == "VALTORGB" and len(x.color_ramp.elements) == 3).color_ramp.elements; r[0].color = (*HORIZON, 1); r[1].position, r[1].color = 0.10, (0.33, 0.56, 0.86, 1); r[2].position, r[2].color = 0.45, (0.040, 0.155, 0.47, 1)      # warm haze low, deeper blue high up
    l = bpy.data.lights.new("sun", "SUN"); l.energy, l.color, l.angle = SUN["power"], SUN["colour"], math.radians(0.5); o = bpy.data.objects.new("sun", l); scn.collection.objects.link(o); o.rotation_euler = (math.radians(90 - SUN["height"]), 0, -math.radians(SUN["turn"])); scn["sun"] = 1      # bake.py: the sun is not stored, it shines in every frame
    S.skyline((78, 44), ground=-150.0, view=0.36, seed=11, horizon=HORIZON, blocks=1500, soil=(0.46, 0.43, 0.38)); scn.view_settings.view_transform = "AgX"

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); L = build("noblades" not in sys.argv); smooth_flat(); light_and_view(); n = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"); print(f"rooftop: jogging track {L * FT:.0f} m a lap, objects {len(bpy.data.objects)}, faces {n / 1e6:.1f} M")
    if sys.argv[1] == "save": bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2], compress=False); print("saved", sys.argv[2])
