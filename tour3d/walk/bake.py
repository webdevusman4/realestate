"""
Works the light of a whole apartment out ONCE and stores it on the surfaces, so every frame of the film is clean and quick (3-5 s instead of minutes).
  python bake.py charts IN.blend points.json WORK.blend     every surface gets its own place in one big light picture; what no camera can see is left out
  python bake.py mask   WORK.blend WORK_inside.npy          which texels lie inside another body (they must not lend their light to the corners)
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
ASIS = ("city", "dlglow", "lampglow", "cove", "mirror", "railglass", "mesh", "netmesh")   # these shine, mirror or are seen through: no stored light, kept as they are
# Outdoors (scene has "sun"): only the light of the sky and of the surroundings is stored, coarsely. The sun itself shines in every frame, so its shadows are sharp.
# Plants (objects marked "keep") are linked copies with far too many leaves for a light picture: their light is worked out in garden.py.
METAL = ("steel", "brass")
E = lambda k, d: type(d)(os.environ.get(k, d))
name0 = lambda m: m.name.split(".")[0]

def get(col, what, dtype, n=1):
    a = np.empty(len(col) * n, dtype); col.foreach_get(what, a); return a.reshape(-1, n) if n > 1 else a

def flat_charts(me, R, cell=0.0):
    """splits a mesh into flat pieces (faces that look the same way and touch). Returns piece per face, flat coordinates in metres per corner, and which pieces touch.
    cell = metres: thin pieces that run around a large empty area (kerbs, lines of the jogging track) are cut into lengths, else they would fill the light picture with nothing"""
    nP = len(me.polygons); n = get(me.polygons, "normal", np.float32, 3) @ R; ax = np.abs(n).argmax(1); key = ax * 2 + (n[np.arange(nP), ax] > 0)
    tot = get(me.polygons, "loop_total", np.int32); lp = np.repeat(np.arange(nP), tot); vi = get(me.loops, "vertex_index", np.int32); co = get(me.vertices, "co", np.float32, 3)[vi]
    if "puv" in me.uv_layers:                                        # curtains, leaves: the mesh brings its own flat coordinates
        uv = get(me.uv_layers["puv"].data, "uv", np.float32, 2); piece = np.floor(uv[:, 0] / 100.0).astype(int); f = np.empty(nP, int); f[lp] = piece; uv = uv.copy(); uv[:, 0] -= piece * 100.0
        return np.unique(f, return_inverse=True)[1], uv, lp, np.zeros((0, 2), int)
    ei = get(me.loops, "edge_index", np.int32); o = np.argsort(ei, kind="stable"); e, p = ei[o], lp[o]; s = (e[1:] == e[:-1]) & (key[p[1:]] == key[p[:-1]])
    comp = connected_components(coo_matrix((np.ones(s.sum()), (p[:-1][s], p[1:][s])), shape=(nP, nP)), directed=False)[1]
    c = co @ R; a = ax[lp]; k = np.arange(len(lp))
    if cell:
        uv = np.stack([c[k, (a + 1) % 3], c[k, (a + 2) % 3]], 1); lc = comp[lp]; m = comp.max() + 1; lo = np.full((m, 2), 1e9); hi = -lo; np.minimum.at(lo, lc, uv); np.maximum.at(hi, lc, uv); real = np.bincount(comp, weights=get(me.polygons, "area", np.float32), minlength=m); thin = ((hi - lo).prod(1) > 4 * real) & ((hi - lo).max(1) > 1.5 * cell)
        if thin.any(): mid = np.stack([np.bincount(lp, weights=uv[:, j], minlength=nP) / tot for j in (0, 1)], 1); g = np.where(thin[comp][:, None], np.floor((mid - lo[comp]) / cell), 0).astype(int); comp = np.unique(comp * 1000003 + g[:, 0] * 1009 + g[:, 1], return_inverse=True)[1]
    q = (e[1:] == e[:-1]) & (comp[p[1:]] != comp[p[:-1]]); return comp, np.stack([c[k, (a + 1) % 3], c[k, (a + 2) % 3]], 1), lp, np.stack([comp[p[:-1][q]], comp[p[1:][q]]], 1)

def join(objs, name):
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs, selected_objects=objs, object=objs[0]): bpy.ops.object.join()
    objs[0].name = name; return objs[0]

def seen_from(points, scn, width=1024):
    """renders the piece number and the distance all around every point: tells which pieces a camera can see, and from how near"""
    m = bpy.data.materials.new("id"); nt = m.node_tree; nt.nodes.clear(); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "piece"; cd = nt.nodes.new("ShaderNodeCameraData")
    cb = nt.nodes.new("ShaderNodeCombineColor"); em = nt.nodes.new("ShaderNodeEmission"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(at.outputs["Fac"], cb.inputs[0]); nt.links.new(cd.outputs["View Distance"], cb.inputs[1]); nt.links.new(cb.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    panes = [o for o in scn.objects if o.get("asis") in ("railglass", "mesh", "netmesh")]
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
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; scn.render.engine = "CYCLES"; dg = bpy.context.evaluated_depsgraph_get(); objs, lit, base, info, wish, touch = [], {}, 1, [], [], []
    out = bool(scn.get("sun"))
    for o in [o for o in scn.objects if o.type == "MESH" and not o.get("keep")]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); mw = o.matrix_world.copy(); me.transform(mw)
        if not len(me.polygons): continue
        nm = name0(me.materials[0]); n = bpy.data.objects.new("s", me); scn.collection.objects.link(n)
        if nm in ASIS: lit.setdefault(nm, []).append(n); n["asis"] = nm; continue
        R = np.array(mw.to_3x3().normalized()); comp, uv, lp, tch = flat_charts(me, R, 2.5 if out else 0.0); touch.append(tch + base - 1); k = comp.max() + 1; at = me.attributes.new("piece", "FLOAT", "FACE"); at.data.foreach_set("value", (comp + base).astype(np.float32))
        lc = comp[lp]; lo = np.full((k, 2), 1e9); hi = -lo; np.minimum.at(lo, lc, uv); np.maximum.at(hi, lc, uv); base += k; info.append((lo, hi)); objs.append((n, uv, lc)); wish += [WISH.get(o.name.split(".")[0], 1.0)] * k
    for o in [o for o in scn.objects if o.type == "MESH" and o.name.split(".")[0] != "s" and not o.get("keep")]: bpy.data.objects.remove(o, do_unlink=True)
    lo, hi = np.concatenate([a for a, _ in info]), np.concatenate([b for _, b in info]); sz = hi - lo; print("surfaces", len(objs), "pieces", len(sz), round(time.time() - t0, 1), "s", flush=True)
    near = seen_from(points, scn); d = np.full(len(sz), np.inf)
    for q, v in near.items():
        if q > 0: d[q - 1] = v
    small = sz.max(1) < 0.12; first = 0                                # small bits are cheap: keep them all if their object is seen
    for (n, uv, lc), (a, _) in zip(objs, info):
        s = slice(first, first + len(a)); dm = d[s].min(); m = small[s] & np.isinf(d[s]); d[s] = np.where(m, dm, d[s]); first += len(a)
    touch = np.concatenate(touch); narrow = sz.min(1) < 0.10; n0 = np.isfinite(d).sum()
    for _ in range(2):                                                 # rounded edges: narrow strips beside something seen are seen too, only too flat for the check above
        for a_, b_ in (touch.T, touch[:, ::-1].T): m = np.isinf(d[b_]) & narrow[b_] & np.isfinite(d[a_]); np.minimum.at(d, b_[m], d[a_[m]])
    print("narrow strips added:", np.isfinite(d).sum() - n0)
    vis = np.isfinite(d); t = (np.clip(d * 0.0045, 0.012, 0.09) if out else np.clip(d * 0.003, 0.005, 0.014) * np.array(wish)) * np.where(sz.min(1) < 0.16, 0.55, 1.0); area = sz.prod(1); print("seen", vis.sum(), "of", len(vis), "pieces, from", len(points), "points", round(time.time() - t0, 1), "s", flush=True)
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

def shut(me):
    """1 for faces of bodies that are closed all around (walls, boxes), 0 for sheets that show both sides (curtains, leaves)"""
    nP = len(me.polygons); tot = get(me.polygons, "loop_total", np.int32); lp = np.repeat(np.arange(nP), tot); vi = get(me.loops, "vertex_index", np.int32); ei = get(me.loops, "edge_index", np.int32); nV = len(me.vertices); first = get(me.polygons, "loop_start", np.int32)
    part = connected_components(coo_matrix((np.ones(len(vi)), (vi[first][lp], vi)), shape=(nV, nV)), directed=False)[1][vi[first]]; k = part.max() + 1; use = np.bincount(ei, minlength=len(me.edges)); bad = np.bincount(part[lp], weights=use[ei] != 2, minlength=k)
    c, n, ar = get(me.polygons, "center", np.float32, 3), get(me.polygons, "normal", np.float32, 3), get(me.polygons, "area", np.float32); mid = np.stack([np.bincount(part, weights=c[:, q] * ar, minlength=k) / np.maximum(1e-12, np.bincount(part, weights=ar, minlength=k)) for q in range(3)], 1)
    vol = np.bincount(part, weights=((c - mid[part]) * n).sum(1) * ar, minlength=k); return ((bad == 0) & (vol > 0))[part]

def mask(src, dst):
    """which texels lie INSIDE another closed body (wall in a wall, behind a picture, under a rug): rays from there meet the back of a surface first"""
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; h = bpy.data.objects["home"]; c = scn.cycles; c.device = "CPU"; c.use_adaptive_sampling = False; c.use_denoising = False; rows = scn["lm_rows"]
    h.data.attributes.new("shut", "FLOAT", "FACE").data.foreach_set("value", shut(h.data).astype(np.float32)); [bpy.data.objects.remove(o, do_unlink=True) for o in list(scn.objects) if o.type == "LIGHT"]; scn.world = bpy.data.worlds.new("night"); im = bpy.data.images.new("lm", SIZE, rows, alpha=False, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("inside"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear(); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1); e = n.new("ShaderNodeEmission"); g = n.new("ShaderNodeNewGeometry"); at = n.new("ShaderNodeAttribute"); at.attribute_name = "shut"; mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(g.outputs["Backfacing"], mu.inputs[0]); l.new(at.outputs["Fac"], mu.inputs[1]); l.new(mu.outputs[0], e.inputs["Strength"])
    lp = n.new("ShaderNodeLightPath"); q = n.new("ShaderNodeMixShader"); l.new(lp.outputs["Is Camera Ray"], q.inputs[0]); l.new(e.outputs[0], q.inputs[1]); l.new(d.outputs[0], q.inputs[2]); o = n.new("ShaderNodeOutputMaterial"); l.new(q.outputs[0], o.inputs["Surface"]); m.cycles.emission_sampling = "NONE"; t = n.new("ShaderNodeTexImage"); t.image = im; n.active = t
    for i in range(len(h.data.materials)): h.data.materials[i] = m
    for x in scn.objects: x.hide_render = x != h; x.select_set(x == h)
    bpy.context.view_layer.objects.active = h; h.data.uv_layers.active = h.data.uv_layers["lm"]; c.samples = 8; c.max_bounces = 1; c.diffuse_bounces = 1; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=0, use_clear=True, uv_layer="lm"); a = np.empty(SIZE * rows * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(rows, SIZE, 4)[..., 0]
    np.save(dst, a.astype(np.float16)); print("mask: share of rays that start inside something:", ", ".join(f"over {k}: {(a > k).sum() / 1e6:.2f} M" for k in (0.05, 0.2, 0.35, 0.5, 0.95)), f"{time.time() - t0:.0f} s", flush=True)

def fill(c, ok):
    """hidden texels take the average of the good ones around them (one single grainy neighbour would be drawn out into a streak)"""
    from scipy import ndimage as nd; i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); out = np.where(ok[..., None], c, c[i[0], i[1]]); todo = ~ok
    for sg in (1.6, 4.0, 10.0):
        w = nd.gaussian_filter(ok.astype(np.float32), sg, mode="nearest"); m = todo & (w > 0.04)
        if m.any(): out[m] = np.stack([nd.gaussian_filter(np.where(ok, c[..., q], 0), sg, mode="nearest")[m] / w[m] for q in range(3)], 1); todo &= ~m
        if not todo.any(): break
    return out

def clean(a, rect, pad=16, inside=None):
    """texels that lie inside a wall or under a rug: fill them from their neighbours, else dark lines show in the corners.
    Then every piece is denoised on its own, with a mirrored border, so pieces do not bleed into each other. The drawn-out margin of a piece is left out and made again afterwards: its streaks look like real lines to the denoiser"""
    from scipy import ndimage as nd; S = 6144; cut = lambda n: 3 if n > 12 else 2 if n > 7 else 0; o = np.argsort(-rect[:, 3], kind="stable"); at = np.zeros((len(rect), 2), int); x = y = row = 0
    for i in o:
        w, h = rect[i, 2:] + 2 * pad
        if x + w > S: x = 0; y += row; row = 0
        at[i] = x, y; x += w; row = max(row, h)
    big = np.zeros((y + row, S, 3), np.float32); dead, thin = 0, []
    for (x0, y0, w, h), (x, y) in zip(rect, at):
        u, v = cut(w), cut(h); c = a[y0 + v:y0 + h - v, x0 + u:x0 + w - u]; ok = c.max(2) > 2e-4
        if inside is not None: ok2 = ok & (inside[y0 + v:y0 + h - v, x0 + u:x0 + w - u] < E("INSIDE", 0.2)); ok = ok2 if ok2.any() else ok
        ok2 = nd.binary_erosion(ok, border_value=1) if min(w, h) > 5 else ok; ok = ok2 if ok2.any() else ok
        if min(w, h) > 12 and 0 < ok.mean() < 0.7 and nd.distance_transform_edt(np.pad(ok, 1)).max() < 6: thin.append((x0, y0, w, h))
        if not ok.all() and ok.any(): c = fill(c, ok); dead += (~ok).sum()
        big[y:y + h + 2 * pad, x:x + w + 2 * pad] = np.pad(c, ((pad + v,) * 2, (pad + u,) * 2, (0, 0)), mode="symmetric")
    big = oidn(big); out = np.zeros_like(a)
    for (x0, y0, w, h), (x, y) in zip(rect, at): u, v = cut(w), cut(h); out[y0:y0 + h, x0:x0 + w] = np.pad(big[y + pad + v:y + pad + h - v, x + pad + u:x + pad + w - u], ((v, v), (u, u), (0, 0)), mode="edge")
    for x0, y0, w, h in thin: out[y0:y0 + h, x0:x0 + w] = nd.gaussian_filter(out[y0:y0 + h, x0:x0 + w], (2, 2, 0), mode="nearest")      # rings a few texels wide, like the rim of a bathtub: too narrow for the denoiser
    out[-6:, -6:] = np.median(out[::37, ::37][out[::37, ::37].max(2) > 0], axis=0); print(f"cleaned: {dead / 1e6:.2f} M hidden texels filled, {len(thin)} thin rings smoothed"); return out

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
    suns = [o for o in scn.objects if o.type == "LIGHT" and o.data.type == "SUN"] if scn.get("sun") else []; sky = [m.node_tree.nodes["skylight"] for m in bpy.data.materials if m.node_tree and "skylight" in m.node_tree.nodes]
    def leaves(k):                                                   # own glow of the leaves: off while real light falls on them, on when a ray only reads what is there
        for q in sky: c0 = q.get("full") or list(q.inputs[7].default_value); q["full"] = c0; q.inputs[7].default_value = (c0[0] * k, c0[1] * k, c0[2] * k, 1)
    leaves(0.0); k = 2; a = bake(k, E("ROUND1", 48), 6); r = np.c_[rect[:, :2] // k, np.maximum(1, -(-(rect[:, :2] + rect[:, 2:]) // k) - rect[:, :2] // k)]; r[:, 2] = np.minimum(r[:, 2], SIZE // k - r[:, 0]); r[:, 3] = np.minimum(r[:, 3], rows // k - r[:, 1]); a = clean(a, r); f = dst.replace(".exr", "_round1.exr"); save(a, f)
    im = bpy.data.images.load(f); im.colorspace_settings.name = "Non-Color"
    for m in mats:                                                   # what the light calculation itself meets: plain matt surface; what its rays meet: the stored light of round 1
        nt = m.node_tree; n, l = nt.nodes, nt.links; g = lit_colour(m, im); d = n.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1); s = d.outputs[0]
        if name0(m).startswith("leaf"): tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1); q = n.new("ShaderNodeMixShader"); q.inputs[0].default_value = 0.4; l.new(s, q.inputs[1]); l.new(tr.outputs[0], q.inputs[2]); s = q.outputs[0]
        lp = n.new("ShaderNodeLightPath"); q = n.new("ShaderNodeMixShader"); l.new(lp.outputs["Is Camera Ray"], q.inputs[0]); l.new(g, q.inputs[1]); l.new(s, q.inputs[2]); l.new(q.outputs[0], next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    for o in suns: bpy.data.objects.remove(o, do_unlink=True)        # outdoors round 2 leaves the sun itself out; what it lights is in round 1
    leaves(1.6); a = bake(1, E("ROUND2", 128), 1); save(a, dst.replace(".exr", "_raw.exr")); f = src.replace(".blend", "_inside.npy"); a = clean(a, rect, inside=np.load(f) if os.path.exists(f) else None); save(a, dst); print(f"light done, {time.time() - t0:.0f} s; mean {a[a.max(2) > 0].mean(0).round(3)}", flush=True)

def reclean(src, dst):
    """cleaning alone, from the raw light picture"""
    i = bpy.data.images.load(os.path.abspath(dst.replace(".exr", "_raw.exr"))); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); save(clean(a.reshape(h, w, 4)[..., :3].copy(), np.load(src.replace(".blend", "_pieces.npz"))["rect"], inside=np.load(src.replace(".blend", "_inside.npy"))), os.path.abspath(dst))

# reflections in the film: material name starts with -> (strength at a straight look, roughness). Everything else is matt
SHINE = dict(steel=(0.50, 0.24), brass=(0.45, 0.26), porcelain=(0.045, 0.07), bathtile=(0.04, 0.12), stone=(0.03, 0.3), granite=(0.05, 0.08), tilewall=(0.045, 0.10), whitechina=(0.05, 0.10), white=(0.045, 0.15), marble=(0.05, 0.06), greywood=(0.03, 0.24), oaklight=(0.03, 0.3), oak=(0.035, 0.16),
             walnut=(0.03, 0.24), wrdoor=(0.03, 0.22), doorwood=(0.03, 0.25), blackmetal=(0.05, 0.3), black=(0.05, 0.12), screen=(0.05, 0.05), vase=(0.05, 0.08), jar=(0.045, 0.2), updoor=(0.035, 0.25), winframe=(0.03, 0.25), tubin=(0.045, 0.15), turf=None)
def borrow(me, rows):
    """narrow strips that no camera saw in `charts` have no texels of their own: they take the light of the nearest lit face that looks the same way"""
    from scipy.spatial import cKDTree; nP = len(me.polygons); tot = get(me.polygons, "loop_total", np.int32); lp = np.repeat(np.arange(nP), tot); lay = me.uv_layers["lm"].data; uv = get(lay, "uv", np.float32, 2); last = np.array([(SIZE - 3.0) / SIZE, (rows - 3.0) / rows]); none = np.zeros(nP, bool); none[lp[np.abs(uv - last).max(1) < 1e-5]] = True
    if not none.any() or none.all(): return 0
    k = np.concatenate([get(me.polygons, "center", np.float32, 3), get(me.polygons, "normal", np.float32, 3) * 0.5], 1); mid = np.stack([np.bincount(lp, weights=uv[:, q], minlength=nP) / tot for q in (0, 1)], 1); lit = np.nonzero(~none)[0]; i = lit[cKDTree(k[lit]).query(k[none], workers=-1)[1]]; new = np.full((nP, 2), np.nan); new[none] = mid[i]; w = none[lp]; uv[w] = new[lp[w]]; lay.foreach_set("uv", uv.ravel()); return none.sum()

def glass(m):
    """clear glass without grain: the view goes straight through, and what it mirrors (sky above, town below) is added as a glow that grows towards flat angles"""
    nt = m.node_tree; n, l = nt.nodes, nt.links; n.clear(); t = n.new("ShaderNodeBsdfTransparent"); e = n.new("ShaderNodeEmission"); ad = n.new("ShaderNodeAddShader"); o = n.new("ShaderNodeOutputMaterial"); f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = 1.45
    ge = n.new("ShaderNodeNewGeometry"); fr = n.new("ShaderNodeMath"); fr.operation = "SUBTRACT"; fr.inputs[0].default_value = 1.0; l.new(ge.outputs["Backfacing"], fr.inputs[1]); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(f.outputs[0], mu.inputs[0]); l.new(fr.outputs[0], mu.inputs[1])
    tint = n.new("ShaderNodeMix"); tint.data_type = "RGBA"; l.new(mu.outputs[0], tint.inputs[0]); tint.inputs[6].default_value = (0.86, 0.93, 0.91, 1); tint.inputs[7].default_value = (0, 0, 0, 1); l.new(tint.outputs[2], t.inputs[0])
    tc = n.new("ShaderNodeTexCoord"); sp = n.new("ShaderNodeSeparateXYZ"); l.new(tc.outputs["Reflection"], sp.inputs[0]); r = n.new("ShaderNodeValToRGB"); c = r.color_ramp.elements; mr = n.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -0.12; mr.inputs[2].default_value = 0.30; l.new(sp.outputs[2], mr.inputs[0]); l.new(mr.outputs[0], r.inputs[0])
    c[0].position, c[0].color = 0.0, (0.34, 0.33, 0.31, 1); c[1].position, c[1].color = 1.0, (0.52, 0.66, 0.84, 1); q = c.new(0.36); q.color = (0.78, 0.82, 0.85, 1); l.new(r.outputs[0], e.inputs[0]); st = n.new("ShaderNodeMath"); st.operation = "MULTIPLY"; st.inputs[1].default_value = 2.4; l.new(mu.outputs[0], st.inputs[0]); l.new(st.outputs[0], e.inputs[1])
    l.new(t.outputs[0], ad.inputs[0]); l.new(e.outputs[0], ad.inputs[1]); l.new(ad.outputs[0], o.inputs["Surface"])

GLINT = 4.0                                                        # lamps are never brighter than this in a reflection: no sparkling dots on edges
def film(src, lm, dst):
    bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene; im = bpy.data.images.load(lm); im.colorspace_settings.name = "Non-Color"; h = bpy.data.objects["home"]; print("faces with borrowed light:", borrow(h.data, scn["lm_rows"]))
    if "UVMap" in h.data.uv_layers: h.data.uv_layers["UVMap"].active_render = True          # pictures and rugs use their own coordinates
    out = bool(scn.get("sun"))
    for m in h.data.materials:
        nt = m.node_tree; n, l = nt.nodes, nt.links; last = lit_colour(m, im)
        if out and name0(m) not in METAL:                            # the sun falls on top of the stored light
            d = n.new("ShaderNodeBsdfDiffuse"); c = base_socket(m); ad = n.new("ShaderNodeAddShader"); l.new(last, ad.inputs[0]); l.new(d.outputs[0], ad.inputs[1]); last = ad.outputs[0]
            if isinstance(c, tuple): d.inputs["Color"].default_value = c
            else: l.new(c, d.inputs["Color"])
            if name0(m).startswith("sailcloth"): tr = n.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (*(0.55 * v for v in c[:3]), 1); a2 = n.new("ShaderNodeAddShader"); l.new(last, a2.inputs[0]); l.new(tr.outputs[0], a2.inputs[1]); last = a2.outputs[0]      # the sun shines through a shade sail
        k = next((v for q, v in SHINE.items() if name0(m).startswith(q)), None); c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:]
        if k:
            g = n.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value = k[1]; g.inputs["Color"].default_value = c if name0(m) in METAL else (1, 1, 1, 1); f = n.new("ShaderNodeFresnel"); f.inputs["IOR"].default_value = (1 + k[0] ** 0.5) / (1 - k[0] ** 0.5); q = n.new("ShaderNodeMixShader")
            fac = f.outputs[0]
            if k[1] >= 0.15 and name0(m) not in METAL: mn = n.new("ShaderNodeMath"); mn.operation = "MINIMUM"; mn.inputs[1].default_value = 0.16; l.new(fac, mn.inputs[0]); fac = mn.outputs[0]      # a rough surface never turns into a mirror at a flat angle
            lp = n.new("ShaderNodeLightPath"); mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; l.new(fac, mu.inputs[0]); l.new(lp.outputs["Is Camera Ray"], mu.inputs[1]); fac = mu.outputs[0]       # seen in a mirror there is no second reflection: that would only be grain
            l.new(fac, q.inputs[0]); l.new(last, q.inputs[1]); l.new(g.outputs[0], q.inputs[2]); last = q.outputs[0]
        l.new(last, next(x for x in n if x.type == "OUTPUT_MATERIAL").inputs["Surface"])
    for m in bpy.data.materials:
        if name0(m) == "railglass": glass(m)
    for m in bpy.data.materials:                                     # a mirror only mirrors: no matt share, no blur, so no grain
        if name0(m) == "mirror" and m.node_tree and "Principled BSDF" in m.node_tree.nodes: q = m.node_tree.nodes["Principled BSDF"]; q.inputs["Metallic"].default_value = 1.0; q.inputs["Roughness"].default_value = 0.0
    for m in bpy.data.materials:                                     # lamps: full brightness for the camera, softer in reflections
        if name0(m) in ("dlglow", "lampglow", "cove", "undercab") and m.node_tree and "Principled BSDF" in m.node_tree.nodes:
            nt = m.node_tree; n, l = nt.nodes, nt.links; i = n["Principled BSDF"].inputs["Emission Strength"]
            if not i.is_linked and i.default_value > GLINT: lp = n.new("ShaderNodeLightPath"); mr = n.new("ShaderNodeMapRange"); mr.inputs[3].default_value = i.default_value; mr.inputs[4].default_value = GLINT; l.new(lp.outputs["Is Glossy Ray"], mr.inputs[0]); l.new(mr.outputs[0], i)
    for o in [o for o in scn.objects if o.type == "LIGHT" and not (out and o.data.type == "SUN")]: bpy.data.objects.remove(o, do_unlink=True)
    if out:                                                          # light that has bounced is stored already: rays that leave a matt surface must find nothing
        for o in scn.objects:
            if o.type != "LIGHT": o.visible_diffuse = False; o.visible_transmission = False      # not the sun: a lamp that is hidden from matt surfaces would not light them
        scn.world.cycles_visibility.diffuse = scn.world.cycles_visibility.transmission = False
    for m in bpy.data.materials: m.cycles.emission_sampling = "NONE"
    nt = scn.world.node_tree; mx = next(x for x in nt.nodes if x.type == "MIX_SHADER"); nt.links.new(mx.inputs[2].links[0].from_socket, next(x for x in nt.nodes if x.type == "OUTPUT_WORLD").inputs["Surface"]); scn.world.cycles.sampling_method = "NONE"      # reflections see the same sky as the camera
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False); print("film", dst)

if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "charts": charts(a[0], json.load(open(a[1])), a[2])
    if sys.argv[1] == "mask": mask(*a)
    if sys.argv[1] == "light": light(*a)
    if sys.argv[1] == "clean": reclean(*a)
    if sys.argv[1] == "film": film(*a)
