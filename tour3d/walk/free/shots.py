"""
Pictures that the free walk needs from Blender. LIT.blend = the finished scene of bake.py.
  python shots.py look  LIT.blend OUT.bin                 how the camera turns light into screen colours (AgX, same look as the film), as a 32 x 32 x 32 table
  python shots.py sky   LIT.blend KEY OUT.exr [WIDTH]     town and sky all around, without the building, seen from the terrace
  python shots.py rooms LIT.blend KEY FLOOR.npz OUTDIR    one all-round picture per room, for reflections
  python shots.py map   LIT.blend KEY OUT.png PX_PER_FOOT the furnished model from above, without ceilings
"""
import sys, os, json, math, time, zlib; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import numpy as np, bpy
import path as W
from layouts import LAYOUTS, LOW_WALL_ROOMS
FT, LOOK, LO, HI, N = 0.3048, "AgX - Medium High Contrast", -10.0, 5.0, 32

def open_(f):
    bpy.ops.wm.open_mainfile(filepath=f); scn = bpy.context.scene; c = scn.cycles; scn.render.engine = "CYCLES"; c.device = "CPU"; c.use_denoising = False; c.use_adaptive_sampling = False; c.max_bounces = 2; c.glossy_bounces = 2; c.diffuse_bounces = 0; c.sample_clamp_indirect = 2.5; c.transparent_max_bounces = 24
    scn.render.use_persistent_data = True; scn.render.resolution_percentage = 100
    for i in bpy.data.images:                                        # the light picture lies beside the scene
        if i.source == "FILE" and not i.packed_file and not os.path.exists(bpy.path.abspath(i.filepath)): i.filepath = os.path.join(os.path.dirname(os.path.abspath(f)), os.path.basename(i.filepath)); i.reload()
    for o in [o for o in scn.objects if o.type == "CAMERA"]: bpy.data.objects.remove(o, do_unlink=True)
    cam = bpy.data.cameras.new("c"); cam.clip_start = 0.02; cam.clip_end = 20000; co = bpy.data.objects.new("c", cam); scn.collection.objects.link(co); scn.camera = co; return scn, co

def all_round(scn, co, at, w, h, samples, f):
    c = co.data; c.type = "PANO"; c.panorama_type = "EQUIRECTANGULAR"; c.longitude_min, c.longitude_max, c.latitude_min, c.latitude_max = -math.pi, math.pi, -math.pi / 2, math.pi / 2; co.location = at; co.rotation_euler = (math.pi / 2, 0, 0); r = scn.render; r.resolution_x, r.resolution_y = w, h; scn.cycles.samples = samples; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_depth = "16"; r.filepath = f; t = time.time(); bpy.ops.render.render(write_still=True); print(os.path.basename(f), w, h, f"{time.time() - t:.1f} s", flush=True)

def look(src, out):
    scn, _ = open_(src); v = 2.0 ** (np.arange(N) / (N - 1) * (HI - LO) + LO); b, g, r = np.meshgrid(v, v, v, indexing="ij"); a = np.stack([r, g, b, np.ones_like(r)], 3).reshape(N, N * N, 4).astype(np.float32); im = bpy.data.images.new("t", N * N, N, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(a.ravel())
    vs = scn.view_settings; vs.view_transform = "AgX"; vs.look = LOOK; vs.exposure = 0; vs.gamma = 1; s = scn.render.image_settings; s.file_format = "PNG"; s.color_depth = "16"; s.color_mode = "RGB"; f = bpy.app.tempdir + "t.png"; im.save_render(f, scene=scn); i = bpy.data.images.load(f); i.colorspace_settings.name = "Non-Color"; q = np.empty(N * N * N * 4, np.float32); i.pixels.foreach_get(q); q = q.reshape(-1, 4)
    t = np.clip(q * 255 + 0.5, 0, 255).astype(np.uint8); t[:, 3] = 255; c = zlib.compressobj(9, zlib.DEFLATED, -15); d = c.compress(t[:, :3].T.tobytes()) + c.flush(); open(out, "wb").write(d); m = t.reshape(N, N, N, 4); k = np.arange(N); print("look table", len(d), "bytes; grey steps", m[k, k, k, 0].tolist())

def sky(src, key, out, w=7168):
    scn, co = open_(src); R = LAYOUTS[key]["rects"]; t = [r for r in R if r[0] == "terrace"][:1] or [R[1]]; r = t[0]
    for o in scn.objects:
        if o.type == "MESH" and not o.name.startswith("city"): o.hide_render = True
    all_round(scn, co, ((r[1] + r[3] / 2) * FT, -(r[2] + r[4] / 2) * FT, 1.6), int(w), int(w) // 2, 6, os.path.abspath(out))

def rooms(src, key, floor, out):
    scn, co = open_(src); os.makedirs(out, exist_ok=True); f = np.load(floor); J, I = np.nonzero(f["free"]); x, y = float(f["x0"]) + I * float(f["step"]), float(f["y0"]) + J * float(f["step"]); C = f["C"][J, I]; at = []
    for i, r in enumerate(LAYOUTS[key]["rects"]):
        cx, cy = r[1] + r[3] / 2, r[2] + r[4] / 2; m = (x > r[1] + 0.3) & (x < r[1] + r[3] - 0.3) & (y > r[2] + 0.3) & (y < r[2] + r[4] - 0.3)
        if m.any(): k = np.nonzero(m)[0]; q = k[np.argmin(np.hypot(x[k] - cx, y[k] - cy) - 1.5 * np.minimum(C[k], 0.6) / FT)]; p = (float(x[q]), float(y[q]), 1.35)
        else: p = (cx, cy, 2.0)
        at.append([round(v, 3) for v in (p[0] * FT, -p[1] * FT, p[2])]); all_round(scn, co, at[-1], 512, 256, 24, os.path.abspath(f"{out}/room_{i:02d}.exr"))
    json.dump(at, open(out + "/at.json", "w"))

def map_(src, key, out, k):
    k = float(k); scn, co = open_(src); L = LAYOUTS[key]["rects"]; x0, x1 = min(r[1] for r in L) - 1, max(r[1] + r[3] for r in L) + 1; y0, y1 = min(r[2] for r in L) - 1, max(r[2] + r[4] for r in L) + 1; c = co.data; c.type = "ORTHO"; c.ortho_scale = max(x1 - x0, y1 - y0) * FT; c.clip_start = 5 - 6.6 * FT; co.location = ((x0 + x1) / 2 * FT, -(y0 + y1) / 2 * FT, 5)
    scn.render.resolution_x, scn.render.resolution_y = round((x1 - x0) * k), round((y1 - y0) * k); scn.cycles.samples = 24; scn.view_settings.exposure = -0.3; scn.view_settings.view_transform = "AgX"; scn.view_settings.look = "AgX - Base Contrast"; scn.render.film_transparent = True; s = scn.render.image_settings; s.file_format = "PNG"; s.color_mode = "RGBA"; s.color_depth = "8"; scn.render.filepath = os.path.abspath(out)
    if key == "roof": c.clip_start = 0.1; co.location = ((x0 + x1) / 2 * FT, -(y0 + y1) / 2 * FT, 80); scn.view_settings.exposure = 0.0; scn.cycles.samples = 32
    for o in scn.objects:
        if o.name.startswith(("city", "dlglow")): o.hide_render = o.name.startswith("city"); o.visible_camera = False
    bpy.ops.render.render(write_still=True); json.dump(dict(x0=x0, y0=y0, k=k, w=scn.render.resolution_x, h=scn.render.resolution_y), open(out + ".json", "w")); print("map", x0, y0, k)

if __name__ == "__main__": dict(look=look, sky=sky, rooms=rooms, map=map_)[sys.argv[1]](*sys.argv[2:])
