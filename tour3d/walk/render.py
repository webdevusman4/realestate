"""
Renders frames of the walk from the saved apartment.
  python render.py prep  IN.blend OUT.blend                 bevels applied, objects joined per material (fast to load and to render)
  python render.py poses BLEND OUTDIR poses.json [i0 i1 step]   one picture per pose; poses.json = [{"name", "x", "y", "h", "p"}], feet / compass degrees
  python render.py pano  BLEND OUT.png loop.json WIDTH           one wide picture for a "look around" loop (camera stands still, so every
                                                                frame of the loop is an exact cut-out of it: see loop_frames below)
Env: RES_X RES_Y SAMPLES EXPOSURE BOUNCES FORMAT(JPEG|PNG)
"""
import sys, os, json, math, time
import bpy
FT, EYE = 0.3048, 1.6            # eye height in metres
LENS, SHIFT = 24.0, -0.045       # lens on a 36 mm sensor; small downward lens shift: walls stay upright, more floor in the picture
E = lambda k, d: type(d)(os.environ.get(k, d))

def prep(src, dst):
    bpy.ops.wm.open_mainfile(filepath=src); scn = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get(); groups = {}
    for o in [o for o in scn.objects if o.type == "MESH"]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world)
        keep = o.name.split(".")[0] in ("city",)
        groups.setdefault((o.name if keep else "", me.materials[0].name if me.materials else ""), []).append((o, me))
    import numpy as np
    for (own, mat), lst in groups.items():
        if own: continue
        new = []
        for o, me in lst:
            n = bpy.data.objects.new("m_" + mat, me); scn.collection.objects.link(n); new.append(n)
        # wood and tile use real-world "Object" coordinates; pictures and leaves too: joining at the origin keeps them
        with bpy.context.temp_override(active_object=new[0], selected_editable_objects=new, selected_objects=new, object=new[0]):
            if len(new) > 1: bpy.ops.object.join()
        for o, _ in lst: bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=False)
    print("prep: objects", len(scn.objects), "faces", sum(len(o.data.polygons) for o in scn.objects if o.type == "MESH"))

def setup(blend, final=False):
    """final = the scene made by bake.py: the light is stored on the surfaces, so there is nothing to denoise and no light to follow around"""
    bpy.ops.wm.open_mainfile(filepath=blend); scn = bpy.context.scene; c = scn.cycles; b = E("BOUNCES", 4)
    scn.render.engine = "CYCLES"; c.device = "CPU"; c.samples = E("SAMPLES", 8 if final else 16); c.use_denoising = not final; c.caustics_reflective = c.caustics_refractive = False; c.glossy_bounces = 2
    scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage = E("RES_X", 1920 if final else 640), E("RES_Y", 1080 if final else 360), 100
    if final and E("CLEAN", 1): clean_shine(scn)
    if final: c.transparent_max_bounces = c.min_transparent_bounces = 24                # rays that go through glass are never dropped by chance: that was grain behind two panes
    if final and scn.get("sun"): c.diffuse_bounces = 0
    if final: c.use_adaptive_sampling = False; c.max_bounces = 2; c.sample_clamp_indirect = 2.5; scn.view_settings.look = os.environ.get("LOOK", "AgX - Medium High Contrast")
    else: c.max_bounces = b + 2; c.diffuse_bounces = b; c.sample_clamp_indirect = 6.0
    scn.view_settings.exposure = E("EXPOSURE", -0.6 if final else -0.9); scn.render.use_persistent_data = True
    scn.render.image_settings.file_format = E("FORMAT", "PNG" if final else "JPEG"); scn.render.image_settings.quality = 95; scn.render.image_settings.compression = 15
    for c in [o for o in scn.objects if o.type == "CAMERA"]: bpy.data.objects.remove(c, do_unlink=True)
    cam = bpy.data.cameras.new("walk"); cam.lens, cam.sensor_width, cam.shift_y, cam.clip_start, cam.clip_end = LENS, 36.0, SHIFT, 0.02, 20000
    co = bpy.data.objects.new("walk", cam); scn.collection.objects.link(co); scn.camera = co
    return scn, co

def clean_shine(scn):
    """only the reflections carry grain (everything else is stored light), outdoors also the soft edges of the sun's shadows: take that light out of the picture, denoise it alone and add it again"""
    vl = scn.view_layers[0]; vl.use_pass_glossy_direct = vl.use_pass_glossy_indirect = vl.use_pass_glossy_color = vl.use_pass_normal = True; sun = bool(scn.get("sun")) and E("CLEAN_SUN", 1)
    if sun: vl.use_pass_diffuse_direct = vl.use_pass_diffuse_indirect = vl.use_pass_diffuse_color = True
    t = bpy.data.node_groups.new("shine", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); n, l = t.nodes, t.links; r = n.new("CompositorNodeRLayers"); r.scene = scn; o = n.new("NodeGroupOutput"); P = {s.name: s for s in r.outputs}; out = P["Image"]
    def mix(kind, a, b): m = n.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = kind; m.clamp_result = m.clamp_factor = False; m.inputs[0].default_value = 1.0; l.new(a, m.inputs[6]); l.new(b, m.inputs[7]); return m.outputs[2]
    for kind in ("gloss", "diff")[:2 if sun else 1]:
        find = lambda w: next(P[k] for k in P if kind in k.lower() and w in k.lower() and not (w == "dir" and "ind" in k.lower())); col = find("col"); g = mix("MULTIPLY", mix("ADD", find("dir"), find("ind")), col)
        d = n.new("CompositorNodeDenoise"); d.inputs["Prefilter"].default_value = "None"; d.inputs["Quality"].default_value = "Fast"; l.new(g, d.inputs["Image"]); l.new(P["Normal"], d.inputs["Normal"]); l.new(col, d.inputs["Albedo"]); out = mix("ADD", mix("SUBTRACT", out, g), d.outputs[0])
    l.new(out, o.inputs[0]); scn.compositing_node_group = t; scn.render.use_compositing = True; scn.render.compositor_device = "CPU"

def place(co, p):
    """x, y in plan feet; h = compass heading on the plan (0 up the page, 90 right, 180 down); p = pitch in degrees"""
    co.location = (p["x"] * FT, -p["y"] * FT, EYE); co.rotation_euler = (math.radians(90 + p.get("p", 0)), 0, math.radians(-p["h"]))

def frame_rays(w, h, hd, p):
    """compass azimuth and elevation (radians) of every pixel of a normal frame"""
    import numpy as np
    x = ((np.arange(w) + 0.5) / w - 0.5) * 36.0; y = (0.5 - (np.arange(h) + 0.5) / h) * 36.0 * h / w + SHIFT * 36.0
    X, Y = np.meshgrid(x, y); q = math.radians(p); up, fw = Y * math.cos(q) + LENS * math.sin(q), LENS * math.cos(q) - Y * math.sin(q)
    return math.radians(hd) + np.arctan2(X, fw), np.arctan2(up, np.hypot(X, fw))

def pano_box(poses, w, h):
    """azimuth and elevation range (degrees) that the loop needs, with one degree to spare"""
    import numpy as np
    r = [frame_rays(w // 8, h // 8, hd, poses[0]["p"]) for hd in (min(p["h"] for p in poses), max(p["h"] for p in poses))]; d = np.degrees
    return d(min(a.min() for a, _ in r)) - 1, d(max(a.max() for a, _ in r)) + 1, d(min(e.min() for _, e in r)) - 1, d(max(e.max() for _, e in r)) + 1

def pano(scn, co, poses, w, dst):
    """one wide picture that holds every frame of a look around from one place. w = width of the finished frames"""
    h = round(w * 9 / 16); a0, a1, e0, e1 = pano_box(poses, w, h); c = co.data; r = scn.render; keep = (r.resolution_x, r.resolution_y, r.image_settings.file_format)
    c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; c.shift_y = 0; mid = (a0 + a1) / 2; place(co, dict(poses[0], h=mid, p=0))
    c.longitude_min, c.longitude_max, c.latitude_min, c.latitude_max = (math.radians(v) for v in (a0 - mid, a1 - mid, e0, e1))
    k = E("SHARP", 1.25) * w * LENS / 36.0 * math.pi / 180        # pixels per degree: a little finer than the frames, so nothing gets soft
    r.resolution_x, r.resolution_y = round((a1 - a0) * k), round((e1 - e0) * k); r.image_settings.file_format = "PNG"
    t = time.time(); r.filepath = dst; bpy.ops.render.render(write_still=True); print("pano", os.path.basename(dst), r.resolution_x, r.resolution_y, round(time.time() - t, 1), "s", flush=True)
    c.type = "PERSP"; c.shift_y = SHIFT; r.resolution_x, r.resolution_y, r.image_settings.file_format = keep

def loop_frames(pano, poses, w, h):
    """cuts the frames of a loop out of its wide picture (array H x W x 3)"""
    import numpy as np, cv2
    a0, a1, e0, e1 = pano_box(poses, w, h); H, W = pano.shape[:2]
    for p in poses:
        a, e = frame_rays(w, h, p["h"], p["p"]); u = (np.degrees(a) - a0) / (a1 - a0) * W - 0.5; v = (e1 - np.degrees(e)) / (e1 - e0) * H - 0.5
        yield cv2.remap(pano, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)

if __name__ == "__main__":
    if sys.argv[1] == "prep": prep(*sys.argv[2:4])
    if sys.argv[1] == "pano":                                    # poses = the frames of the loop; WIDTH = width of the finished frames
        scn, co = setup(sys.argv[2]); pano(scn, co, json.load(open(sys.argv[4])), int(sys.argv[5]), sys.argv[3])
    if sys.argv[1] == "poses":
        scn, co = setup(sys.argv[2]); out = sys.argv[3]; os.makedirs(out, exist_ok=True); poses = json.load(open(sys.argv[4]))
        i0, i1, st = (int(v) for v in (sys.argv[5:8] if len(sys.argv) > 7 else (0, len(poses), 1)))
        ext = "png" if scn.render.image_settings.file_format == "PNG" else "jpg"
        for i in range(i0, i1, st):
            f = f"{out}/{poses[i].get('name', '%04d' % i)}.{ext}"
            if os.path.exists(f): continue
            place(co, poses[i]); t = time.time(); scn.render.filepath = f; bpy.ops.render.render(write_still=True); print(i, os.path.basename(f), round(time.time() - t, 2), "s", flush=True)
