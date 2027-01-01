"""
Film shutter: while a film camera moves, its shutter stays open for half of the time between two pictures, so everything that moves gets a little soft along its way.
Needed outdoors: thousands of leaves and a wire mesh, sharp to the pixel in every frame, flicker, and H.264 needs several times the bytes for them.
  python shutter.py KEY LIT.blend DIR      how far away everything is, for every picture of the walks (DIR/<walk>/0001.z.png, 16 bit, 1 / metres). About one second each; env SHARE as in make_clips.py
The pictures are not rendered again. Each one is moved to the places where the camera was while the shutter was open (near things cover far things), and these are added up. At a standstill nothing changes.
"""
import sys, os, math; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
import path as W
FT, EYE, LENS, SHIFT, UNIT = 0.3048, 1.6, 24.0, -0.045, 13107.0      # as in render.py; UNIT: 1 / 0.2 m = 65535

def distances(key, blend, out):
    import bpy, cv2, tempfile, render as R, make_clips as M
    bpy.ops.wm.open_mainfile(filepath=blend); scn = bpy.context.scene; r = scn.render; c = scn.cycles
    for m in bpy.data.materials:                                       # every material shows its distance; one looks through glass
        if not m.node_tree: continue
        t = m.node_tree; t.nodes.clear(); o = t.nodes.new("ShaderNodeOutputMaterial")
        if "glass" in m.name.lower() and "dark" not in m.name.lower(): s = t.nodes.new("ShaderNodeBsdfTransparent")
        else: s = t.nodes.new("ShaderNodeEmission"); t.links.new(t.nodes.new("ShaderNodeCameraData").outputs["View Z Depth"], s.inputs["Strength"])
        t.links.new(s.outputs[0], o.inputs[0])
    for o in scn.objects: o.hide_render = o.hide_render or o.type == "LIGHT"
    scn.world = bpy.data.worlds.new("none"); scn.world.node_tree and [setattr(n.inputs[1], "default_value", 0) for n in scn.world.node_tree.nodes if n.type == "BACKGROUND"]; scn.world.color = (0, 0, 0)
    r.engine = "CYCLES"; c.device = "CPU"; c.samples = 1; c.use_denoising = c.use_adaptive_sampling = False; c.max_bounces = 0; c.transparent_max_bounces = 24; c.pixel_filter_type = "BOX"; c.filter_width = 0.01; r.use_persistent_data = True; r.use_compositing = False
    r.resolution_x, r.resolution_y, r.resolution_percentage = M.WIDTH, M.HEIGHT, 100; s = r.image_settings; s.file_format = "OPEN_EXR"; s.color_mode = "RGB"; s.color_depth = "32"; s.exr_codec = "NONE"
    for o in [o for o in scn.objects if o.type == "CAMERA"]: bpy.data.objects.remove(o, do_unlink=True)
    cam = bpy.data.cameras.new("walk"); cam.lens, cam.sensor_width, cam.shift_y, cam.clip_start, cam.clip_end = LENS, 36.0, SHIFT, 0.02, 20000; co = bpy.data.objects.new("walk", cam); scn.collection.objects.link(co); scn.camera = co
    share = os.environ.get("SHARE"); tmp = tempfile.mkdtemp() + "/z.exr"; num = 0
    for n, (ps, _, _) in M.plan(key)[1].items():
        os.makedirs(f"{out}/{n}", exist_ok=True)
        for i, p in enumerate(ps):
            f = f"{out}/{n}/{i:04d}.z.png"
            if os.path.exists(f): continue
            if share:
                try: os.close(os.open(f"{share}/{n}_{i}", os.O_CREAT | os.O_EXCL))
                except FileExistsError: continue
            R.place(co, p); r.filepath = tmp; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp); im.colorspace_settings.name = "Non-Color"; a = np.empty(M.WIDTH * M.HEIGHT * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im)
            z = a.reshape(M.HEIGHT, M.WIDTH, 4)[::-1, :, 0]; cv2.imwrite(f + ".part.png", np.where(z > 0, np.minimum(UNIT / np.maximum(z, 1e-3), 65535), 0).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.replace(f + ".part.png", f); num += 1
    print("DISTANCES DONE", num, flush=True)

# ------------------------------------------------------------------ one picture as the film camera takes it
def turned(p):
    """camera axes of a pose (see place() in render.py) and where the camera stands"""
    a, b = math.radians(90 + p["p"]), math.radians(-p["h"]); ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    return np.array([[cb, -sb * ca, sb * sa], [sb, cb * ca, -cb * sa], [0, sa, ca]]), np.array([p["x"] * FT, -p["y"] * FT, EYE])

def between(a, b, t): return {k: a[k] + (b[k] - a[k]) * t for k in "xyhp"}

def moved(p, q):
    """camera at p -> camera at q"""
    (A, a), (B, b) = turned(p), turned(q); return B.T @ A, B.T @ (a - b)

def kernels():
    import numba as nb
    @nb.njit(cache=True, fastmath=True)
    def where(inv, M, t, U, V, N):
        """new place of every point, and how near it is"""
        H, W_ = inv.shape; k = 36.0 / W_; far = 0.0
        for v in range(H):
            y = ((0.5 * H - v - 0.5) * k + SHIFT * 36.0) / LENS
            for u in range(W_):
                x = ((u + 0.5) - 0.5 * W_) * k / LENS; i = inv[v, u]; X = M[0, 0] * x + M[0, 1] * y - M[0, 2] + t[0] * i; Y = M[1, 0] * x + M[1, 1] * y - M[1, 2] + t[1] * i; Z = -(M[2, 0] * x + M[2, 1] * y - M[2, 2] + t[2] * i)
                if Z < 0.02: U[v, u] = -9.0; V[v, u] = -9.0; N[v, u] = 0.0; continue
                a = X / Z * LENS / k + 0.5 * W_ - 0.5; b = 0.5 * H - 0.5 - (Y / Z * LENS - SHIFT * 36.0) / k; U[v, u] = a; V[v, u] = b; N[v, u] = i / Z
    @nb.njit(cache=True, fastmath=True)
    def add(img, U, V, N, near, acc, wt):
        """the picture as seen from there, added to acc. Of several points that fall on one place only the nearest count"""
        H, W_ = U.shape; near[:] = -1.0
        for v in range(H):
            for u in range(W_):
                a, b = U[v, u], V[v, u]; x = int(math.floor(a)); y = int(math.floor(b)); fx = a - x; fy = b - y
                for dy in range(2):
                    for dx in range(2):
                        q = (fx if dx else 1 - fx) * (fy if dy else 1 - fy); X = x + dx; Y = y + dy
                        if q > 0.1 and 0 <= X < W_ and 0 <= Y < H and N[v, u] > near[Y, X]: near[Y, X] = N[v, u]
        for v in range(H):
            for u in range(W_):
                a, b = U[v, u], V[v, u]; x = int(math.floor(a)); y = int(math.floor(b)); fx = a - x; fy = b - y; n = N[v, u] * 1.04 + 0.002
                for dy in range(2):
                    for dx in range(2):
                        q = (fx if dx else 1 - fx) * (fy if dy else 1 - fy); X = x + dx; Y = y + dy
                        if q > 0.0 and 0 <= X < W_ and 0 <= Y < H and n >= near[Y, X]:
                            wt[Y, X] += q
                            for c in range(3): acc[Y, X, c] += q * img[v, u, c]
    return where, add
K = {}
def expose(img, z, before, p, after, part=0.5):
    """img: sharp picture at pose p, z: its 16 bit distances; before, after: poses of the neighbour pictures; part: how much of the time between two pictures the shutter is open"""
    if not K: K["f"] = kernels()
    where, add = K["f"]; H, W_ = z.shape; inv = (z / np.float32(UNIT)).astype(np.float32); U, V, N = (np.empty((H, W_), np.float32) for _ in range(3)); gx, gy = np.meshgrid(np.arange(W_, dtype=np.float32), np.arange(H, dtype=np.float32)); far = 0.0
    at = lambda t: moved(p, between(p, after, t) if t >= 0 else between(p, before, -t))
    for t in (-part / 2, part / 2): where(inv, *at(t), U, V, N); far += float(np.percentile(np.hypot(U - gx, V - gy)[::4, ::4], 99))
    if far < 0.6: return img
    n = min(17, max(3, math.ceil(far / 1.8) | 1)); acc, wt, near = np.zeros((H, W_, 3), np.float32), np.zeros((H, W_), np.float32), np.empty((H, W_), np.float32)
    for j in range(n): where(inv, *at(((j + 0.5) / n - 0.5) * part), U, V, N); add(img, U, V, N, near, acc, wt)
    r = acc / np.maximum(wt, 1e-6)[..., None]; r[wt < 0.25 * n] = img[wt < 0.25 * n]; return np.clip(r + 0.5, 0, 255).astype(np.uint8)

if __name__ == "__main__": distances(*sys.argv[1:4])
