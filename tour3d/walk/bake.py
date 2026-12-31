"""
Works the light of a whole apartment out ONCE and stores it on the surfaces, so every frame of the film is clean and quick (3-5 s instead of minutes).
  python bake.py charts IN.blend points.json WORK.blend     every surface gets its own place in one big light picture; what no camera can see is left out
  python bake.py light  WORK.blend LIGHT.exr                Cycles: sun, sky, lamps and all bounces, per texel (env ROUND1, ROUND2 = samples), then denoised
  python bake.py film   WORK.blend LIGHT.exr OUT.blend      final materials: own colour x stored light, plus real reflections on floors, wood, metal, glass
points.json = [[x, y], ...] in plan feet: all places the camera passes. Env TEXELS = size of the light picture in millions of texels.
"""
import sys, os, json, math, time
import numpy as np, bpy
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
FT, EYE, SIZE, PAD = 0.3048, 1.6, 4096, 2
WISH = dict(wallfacade=3.0, ceil=2.2, wall=1.5, floor=1.2, rug=1.2, tub=2, tubin=2)     # these get coarser texels than furniture
ASIS = ("city", "dlglow", "lampglow", "cove", "mirror", "railglass")   # these shine or only mirror: no stored light, kept as they are
METAL = ("steel", "brass")
E = lambda k, d: type(d)(os.environ.get(k, d))
name0 = lambda m: m.name.split(".")[0]

def get(col, what, dtype, n=1):
    a = np.empty(len(col) * n, dtype); col.foreach_get(what, a); return a.reshape(-1, n) if n > 1 else a

def flat_charts(me, R):
    """splits a mesh into flat pieces (faces that look the same way and touch). Returns piece per face and flat coordinates in metres per corner"""
    nP = len(me.polygons); n = get(me.polygons, "normal", np.float32, 3) @ R; ax = np.abs(n).argmax(1); key = ax * 2 + (n[np.arange(nP), ax] > 0)
    tot = get(me.polygons, "loop_total", np.int32); lp = np.repeat(np.arange(nP), tot); vi = get(me.loops, "vertex_index", np.int32); co = get(me.vertices, "co", np.float32, 3)[vi]
    if "puv" in me.uv_layers:                                        # curtains, leaves: the mesh brings its own flat coordinates
        uv = get(me.uv_layers["puv"].data, "uv", np.float32, 2); piece = np.floor(uv[:, 0] / 100.0).astype(int); f = np.empty(nP, int); f[lp] = piece; uv = uv.copy(); uv[:, 0] -= piece * 100.0
        return np.unique(f, return_inverse=True)[1], uv, lp
    ei = get(me.loops, "edge_index", np.int32); o = np.argsort(ei, kind="stable"); e, p = ei[o], lp[o]; s = (e[1:] == e[:-1]) & (key[p[1:]] == key[p[:-1]])
    comp = connected_components(coo_matrix((np.ones(s.sum()), (p[:-1][s], p[1:][s])), shape=(nP, nP)), directed=False)[1]
    c = co @ R; a = ax[lp]; k = np.arange(len(lp)); return comp, np.stack([c[k, (a + 1) % 3], c[k, (a + 2) % 3]], 1), lp

def join(objs, name):
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]): bpy.ops.object.join()
    objs[0].name = name; return objs[0]

def seen_from(points, scn, width=1024):
    """renders the piece number and the distance all around every point: tells which pieces a camera can see, and from how near"""
    m = bpy.data.materials.new("id"); nt = m.node_tree; nt.nodes.clear(); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "piece"; cd = nt.nodes.new("ShaderNodeCameraData")
    cb = nt.nodes.new("ShaderNodeCombineColor"); em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(at.outputs["Fac"], cb.inputs[0]); nt.links.new(cd.outputs["View Distance"], cb.inputs[1]); nt.links.new(cb.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    panes = [o for o in scn.objects if o.get("asis") == "railglass"]
    for o in panes: o.hide_render = True
    vl = scn.view_layers[0]; vl.material_override = m; w = scn.world; scn.world = None; c = scn.cycles; keep = (c.samples, c.use_denoising); c.samples = 1; c.use_denoising = False; c.pixel_filter_type = "BOX"; c.filter_width = 0.01; c.max_bounces = 0
    cam = bpy.data.cameras.new("all"); cam.type = "PANO"; cam.panorama_type = "EQUIRECTANGULAR"; co = bpy.data.objects.new("all", cam); scn.collection.objects.link(co); scn.camera = co; co.rotation_euler = (math.pi / 2, 0, 0)
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = width, width // 2, 100; im = scn.render.image_settings; im.file_format = "OPEN_EXR"; im.color_depth = "32"; scn.render.use_persistent_data = True; f = bpy.app.tempdir + "id.exr"; scn.render.filepath = f
    near = {}
    for x, y in points:
        co.location = (x * FT, -y * FT, EYE); bpy.ops.render.render(write_still=True); i = bpy.data.images.load(f); a = np.empty(width * width // 2 * 4, np.float32); i.pixels.foreach_get(a); bpy.data.images.remove(i); a = a.reshape(-1, 4)
        k = np.rint(a[:, 0]).astype(int); d = a[:, 1]; ok = d > 0; o = np.argsort(d[ok]); u, first = np.unique(k[ok][o], return_index=True)
        for q, v in zip(u, d[ok][o][first]): near[q] = min(near.get(q, 99.0), float(v))
    for o in panes: o.hide_render = False
    vl.material_override = None; scn.world = w; c.samples, c.use_denoising = keep; bpy.data.objects.remove(co, do_unlink=True); return near

def charts(src, points, dst):
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; scn.render.engine = "CYCLES"; dg = bpy.context.evaluated_depsgraph_get(); objs, lit, base, info, wish = [], {}, 1, [], []
    for o in [o for o in scn.objects if o.type == "MESH"]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); mw = o.matrix_world.copy(); me.transform(mw)
        if not len(me.polygons): continue
        nm = name0(me.materials[0]); n = bpy.data.objects.new("s", me); scn.collection.objects.link(n)
        if nm in ASIS: lit.setdefault(nm, []).append(n); n["asis"] = nm; continue
        R = np.array(mw.to_3x3().normalized()); comp, uv, lp = flat_charts(me, R); k = comp.max() + 1; at = me.attributes.new("piece", "FLOAT", "FACE"); at.data.foreach_set("value", (comp + base).astype(np.float32))
        lc = comp[lp]; lo = np.full((k, 2), 1e9); hi = -lo; np.minimum.at(lo, lc, uv); np.maximum.at(hi, lc, uv); base += k; info.append((lo, hi)); objs.append((n, uv, lc)); wish += [WISH.get(o.name.split(".")[0], 1.0)] * k
    for o in [o for o in scn.objects if o.type == "MESH" and o.name.split(".")[0] != "s"]: bpy.data.objects.remove(o, do_unlink=True)
    lo, hi = np.concatenate([a for a, _ in info]), np.concatenate([b for _, b in info]); sz = hi - lo; print("surfaces", len(objs), "pieces", len(sz), round(time.time() - t0, 1), "s", flush=True)
    near = seen_from(points, scn); d = np.full(len(sz), np.inf)
    for q, v in near.items():
        if q > 0: d[q - 1] = v
    small = sz.max(1) < 0.12; first = 0                                # small bits are cheap: keep them all if their object is seen
    for (n, uv, lc), (a, _) in zip(objs, info):
        s = slice(first, first + len(a)); dm = d[s].min(); m = small[s] & np.isinf(d[s]); d[s] = np.where(m, dm, d[s]); first += len(a)
    vis = np.isfinite(d); t = np.clip(d * 0.003, 0.005, 0.014) * np.array(wish); area = sz.prod(1); print("seen", vis.sum(), "of", len(vis), "pieces, from", len(points), "points", round(time.time() - t0, 1), "s", flush=True)
    goal = E("TEXELS", 9.0) * 1e6; k = 1.0
    def dims(k):
        q = np.maximum(t * k, np.sqrt(area / 1.6e6)); q = np.maximum(q, sz.max(1) / (SIZE - 8)); return q, np.ceil(sz / q[:, None]).astype(int) + 1 + 2 * PAD
    for _ in range(24):
        q, px = dims(k); s = px[vis].prod(1).sum(); k *= (s / goal) ** 0.5 if abs(s / goal - 1) > 0.01 else 1
        if k < 0.7: k = 0.7; break
    q, px = dims(k); turn = px[:, 1] > px[:, 0]; W, H = np.where(turn, px[:, 1], px[:, 0]), np.where(turn, px[:, 0], px[:, 1]); pos = np.zeros((len(sz), 2), int); x = y = 0; row = 0
    for i in sorted(np.nonzero(vis)[0], key=lambda i: (-H[i], -W[i])):
        if x + W[i] > SIZE: x = 0; y += row; row = 0
        pos[i] = x, y; x += W[i]; row = max(row, H[i])
    rows = y + row + 8; print(f"light picture {SIZE} x {rows}, {px[vis].prod(1).sum() / 1e6:.1f} M texels, {k:.2f} x wanted texel size, largest texel {q[vis].max() * 1000:.0f} mm", flush=True); first = 0
    m0 = np.concatenate([[o.data.materials[0].name] * len(a) for (o, _, _), (a, _) in zip(objs, info)]); n_px = px.prod(1) * vis
    print("biggest:", ", ".join(f"{u} {n_px[m0 == u].sum() / 1e6:.2f} M ({np.median(q[(m0 == u) & vis]) * 1000:.0f} mm)" for u in sorted(set(m0), key=lambda u: -n_px[m0 == u].sum())[:9]))
    for (n, uv, lc), (a, _) in zip(objs, info):
        g = lc + first; p = (uv - lo[g]) / q[g][:, None] + PAD + 0.5; p = np.where(turn[g][:, None], p[:, ::-1], p) + pos[g]; p[~vis[g]] = (SIZE - 3.0, rows - 3.0)
        l = n.data.uv_layers.new(name="lm"); l.data.foreach_set("uv", (p / (SIZE, rows)).astype(np.float32).ravel()); n.data.uv_layers.active = l; first += len(a)
    join([n for n, _, _ in objs], "home")
    for nm, l in lit.items(): join(l, nm)
    np.savez(dst.replace(".blend", "_pieces.npz"), rect=np.c_[pos, W, H][vis], rows=rows)
    scn["lm_rows"] = int(rows); bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False); print("charts done", round(time.time() - t0, 1), "s, faces", len(bpy.data.objects["home"].data.polygons))

def oidn(a):
    """Intel Open Image Denoise, with its filter for light pictures"""
    import pyoidn, subprocess, tempfile; d = tempfile.mkdtemp(); b = os.path.join(os.path.dirname(pyoidn.__file__), "oidn"); h, w = a.shape[:2]
    with open(d + "/i.pfm", "wb") as f: f.write(f"PF\n{w} {h}\n-1.0\n".encode()); f.write(a.astype("<f4").tobytes())
    os.chmod(b + "/bin/oidnDenoise", 0o755); r = subprocess.run([b + "/bin/oidnDenoise", "-f", "RTLightmap", "--hdr", d + "/i.pfm", "-o", d + "/o.pfm"], env={**os.environ, "LD_LIBRARY_PATH": b + "/lib"}, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    with open(d + "/o.pfm", "rb") as f: [f.readline() for _ in range(3)]; return np.frombuffer(f.read(), "<f4").reshape(h, w, 3).copy()

def clean(a, rect, pad=16):
    """texels that lie inside a wall or under a rug are black: fill them from their neighbours, else dark lines show in the corners.
    Then every piece is denoised on its own, with a mirrored border, so pieces do not bleed into each other"""
    from scipy import ndimage as nd; S = 6144; o = np.argsort(-rect[:, 3], kind="stable"); at = np.zeros((len(rect), 2), int); x = y = row = 0
    for i in o:
        w, h = rect[i, 2:] + 2 * pad
        if x + w > S: x = 0; y += row; row = 0
        at[i] = x, y; x += w; row = max(row, h)
    big = np.zeros((y + row, S, 3), np.float32); dead = 0
    for (x0, y0, w, h), (x, y) in zip(rect, at):
        c = a[y0:y0 + h, x0:x0 + w]; ok = c.max(2) > 2e-4; ok2 = nd.binary_erosion(ok, border_value=1) if min(w, h) > 5 else ok; ok = ok2 if ok2.any() else ok
        if not ok.all() and ok.any(): i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); c = c[i[0], i[1]]; dead += (~ok).sum()
        big[y:y + h + 2 * pad, x:x + w + 2 * pad] = np.pad(c, ((pad, pad), (pad, pad), (0, 0)), mode="symmetric")
    big = oidn(big); out = np.zeros_like(a)
    for (x0, y0, w, h), (x, y) in zip(rect, at): out[y0:y0 + h, x0:x0 + w] = big[y + pad:y + pad + h, x + pad:x + pad + w]
    out[-6:, -6:] = np.median(out[::37, ::37][out[::37, ::37].max(2) > 0], axis=0); print(f"cleaned: {dead / 1e6:.2f} M hidden texels filled"); return out

def save(a, path):
    h, w = a.shape[:2]; i = bpy.data.images.new("out", w, h, float_buffer=True); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(np.dstack([a, np.ones((h, w), np.float32)]).astype(np.float32).ravel())
    i.file_format = "OPEN_EXR"; i.filepath_raw = path; i.save(); bpy.data.images.remove(i)

def base_socket(m):
    """the own colour of a material: a node output, or a plain colour"""
    b = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"]; return b.links[0].from_socket if b.is_linked else tuple(b.default_value)

def lit_colour(m, im):
    """own colour x stored light, as a glow"""
    nt = m.node_tree; n, l = nt.nodes, nt.links; uv = n.new("ShaderNodeUVMap"); uv.uv_map = "lm"; t = n.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"; l.new(uv.outputs[0], t.inputs[0])
    mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.clamp_result = False; mx.inputs[0].default_value = 1.0; c = base_socket(m)
    if isinstance(c, tuple): mx.inputs[6].default_value = c
    else: l.new(c, mx.inputs[6])
    l.new(t.outputs[0], mx.inputs[7]); em = n.new("ShaderNodeEmission"); l.new(mx.outputs[2], em.inputs[0]); m.cycles.emission_sampling = "NONE"; return em.outputs[0]

def light(src, dst):
    """two rounds. 1: all bounces of the light, coarse. 2: fine, every ray stops at the first surface and reads the light of round 1 there: quick and nearly free of noise"""
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; h = bpy.data.objects["home"]; c = scn.cycles; c.device = "CPU"; c.use_adaptive_sampling = False; c.use_denoising = False; rows = scn["lm_rows"]; rect = np.load(src.replace(".blend", "_pieces.npz"))["rect"]
    c.sample_clamp_indirect = 8.0; c.caustics_reflective = c.caustics_refractive = False
    for o in scn.objects: o.select_set(o == h)
    bpy.context.view_layer.objects.active = h; h.data.uv_layers.active = h.data.uv_layers["lm"]; mats = list(h.data.materials)
    for m in mats:                                                   # stored light is light on a matt surface, metal too
        if name0(m) in METAL: m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.0
    def bake(k, samples, bounces):
        im = bpy.data.images.new("lm", SIZE // k, rows // k, alpha=False, float_buffer=True); im.colorspace_settings.name = "Non-Color"; c.samples = samples; c.max_bounces = bounces + 2; c.diffuse_bounces = bounces; c.glossy_bounces = 2; c.transmission_bounces = 2
        for m in mats: n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; m.node_tree.nodes.active = n
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=PAD + 1, margin_type="EXTEND", use_clear=True, uv_layer="lm"); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
        print(f"round {'2' if k == 1 else '1'}: {samples} samples, {time.time() - t0:.0f} s", flush=True); return a.reshape(im.size[1], im.size[0], 4)[..., :3].copy()
    k = 2; a = bake(k, E("ROUND1", 48), 6); r = np.c_[rect[:, :2] // k, np.maximum(1, -(-(rect[:, :2] + rect[:, 2:]) // k) - rect[:, :2] // k)]; r[:, 2] = np.minimum(r[:, 2], SIZE // k - r[:, 0]); r[:, 3] = np.minimum(r[:, 3], rows // k - r[:, 1]); a = clean(a, r); f = dst.replace(".exr", "_round1.exr"); save(a, f)
    im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"
    for m in mats:                                                   # what the light calculation itself meets: plain matt surface; what its rays meet: the stored light of round 1
        nt = m.node_tree; n, l = nt.nodes, nt.links; g = lit_colour(m, im); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1); s = d.outputs[0]
        if name0(m).startswith("leaf"): tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1); q = n.new("ShaderNodeMixShader"); q.inputs[0].default_value = 0.4; l.new(s, q.inputs[1]); l.new(tr.outputs[0], q.inputs[2]); s = q.outputs[0]
        lp = n.new("ShaderNodeLightPath"); q = n.new("ShaderNodeMixShader"); l.new(lp.outputs["Is Camera Ray"], q.inputs[0]); l.new(g, q.inputs[1]); l.new(s, q.inputs[2]); l.new(q.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    a = bake(1, E("ROUND2", 128), 1); save(a, dst.replace(".exr", "_raw.exr")); a = clean(a, rect); save(a, dst); print(f"light done, {time.time() - t0:.0f} s; mean {a[a.max(2) > 0].mean(0).round(3)}", flush=True)

# reflections in the film: material name starts with -> (strength at a straight look, roughness). Everything else is matt
SHINE = dict(steel=(0.50, 0.24), brass=(0.45, 0.26), porcelain=(0.045, 0.07), bathtile=(0.04, 0.12), stone=(0.03, 0.3), granite=(0.05, 0.08), tilewall=(0.045, 0.10), whitechina=(0.05, 0.10), white=(0.045, 0.15), marble=(0.05, 0.06), greywood=(0.03, 0.24), oaklight=(0.03, 0.3), oak=(0.035, 0.16),
             walnut=(0.03, 0.24), wrdoor=(0.03, 0.22), doorwood=(0.03, 0.25), blackmetal=(0.05, 0.3), black=(0.05, 0.12), screen=(0.05, 0.05), vase=(0.05, 0.08), jar=(0.045, 0.2), updoor=(0.035, 0.25), winframe=(0.03, 0.25), tubin=(0.045, 0.15), turf=None)
def film(src, lm, dst):
    bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; im = bpy.data.images.load(lm); im.colorspace_settings.name = "Non-Color"; h = bpy.data.objects["home"]
    if "UVMap" in h.data.uv_layers: h.data.uv_layers["UVMap"].active_render = True          # pictures and rugs use their own coordinates
    for m in h.data.materials:
        nt = m.node_tree; n, l = nt.nodes, nt.links; last = lit_colour(m, im); k = next((v for q, v in SHINE.items() if name0(m).startswith(q)), None); c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:]
        if k:
            g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = k[1]; g.inputs["Color"].default_value = c if name0(m) in METAL else (1, 1, 1, 1); f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = (1 + k[0] ** 0.5) / (1 - k[0] ** 0.5); q = n.new("ShaderNodeMixShader")
            l.new(f.outputs[0], q.inputs[0]); l.new(last, q.inputs[1]); l.new(g.outputs[0], q.inputs[2]); last = q.outputs[0]
        l.new(last, next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    for o in [o for o in scn.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o, do_unlink=True)
    for m in bpy.data.materials: m.cycles.emission_sampling = "NONE"
    nt = scn.world.node_tree; mx = next(x for x in nt.nodes if x.type == "MIX_SHADER"); nt.links.new(mx.inputs[2].links[0].from_socket, next(x for x in nt.nodes if x.type == "OUTPUT_WORLD").inputs["Surface"]); scn.world.cycles.sampling_method = "NONE"      # reflections see the same sky as the camera
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False); print("film", dst)

if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "charts": charts(a[0], json.load(open(a[1])), a[2])
    if sys.argv[1] == "light": light(*a)
    if sys.argv[1] == "film": film(*a)
