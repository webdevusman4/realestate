"""
Small files for the browser from the arrays of export.py and the pictures of shots.py:  python pack.py GEO.npz FLOOR.npz SHOTSDIR KEY OUTDIR [PLANTS.npz]
  model.bin    triangles: 16-bit places, 8-bit normals; every column stored as differences, low and high bytes apart, then deflate (read by walk3d.js)
  light.webp   light picture (4096 wide), light-s.webp the same in a smaller file (phones)
  pictures.webp wall pictures, rugs and tiles on one sheet
  rooms.webp   one small all-round picture per room, for reflections
  sky.webp     town and sky all around (7168 wide, most of its height near the horizon), sky-s.webp half size
  map.webp     the plan from above for the little map: walls drawn from the layout, furniture from the model
  plants.bin   rooftop only: leaves of every kind of plant once, and where each plant stands (plants.py)
  scene.json   everything else: rooms, draw lists, materials, floor map
"""
import sys, os, json, zlib, math, base64; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import numpy as np
from PIL import Image
from layouts import LAYOUTS, LOW_WALL_ROOMS, OPEN_PAIRS, CEILING
from scipy import ndimage as nd
import path as W
FT = 0.3048
KINDS = dict(plain=0, wood=1, plank=2, tile=3, check=4, brick=5, cloth=6, spots=7, picture=8, glow=9, shade=10, mirror=11, glass=12, speckle=13, pavers=14, sail=15, wire=16)

def planes(a, bits):
    """columns -> differences to the row before, zigzag, low bytes and high bytes apart: long runs of small numbers, which deflate packs well"""
    out = []; a = a.astype(np.int64); full = 1 << bits
    for c in a.reshape(len(a), -1).T:
        d = np.diff(c, prepend=0); d = (d + full // 2) % full - full // 2; z = np.where(d >= 0, 2 * d, -2 * d - 1).astype(np.uint32); out.append((z & 255).astype(np.uint8).tobytes())
        if bits == 16: out.append((z >> 8).astype(np.uint8).tobytes())
    return b"".join(out)

def oct8(n):
    """direction on two bytes (octahedral map), best of the four neighbours"""
    n = n / np.abs(n).sum(1, keepdims=True); p = n[:, :2].copy(); m = n[:, 2] < 0; p[m] = (1 - np.abs(n[m][:, 1::-1])) * np.where(n[m][:, :2] >= 0, 1, -1); best = None; err = None; n = n / np.linalg.norm(n, axis=1, keepdims=True)
    for dx in (0, 1):
        for dy in (0, 1):
            q = np.clip(np.floor(p * 127) + (dx, dy), -127, 127); v = q / 127; r = np.stack([v[:, 0], v[:, 1], 1 - np.abs(v).sum(1)], 1); t = np.clip(-r[:, 2], 0, 1); r[:, :2] -= np.where(r[:, :2] >= 0, 1, -1) * t[:, None]; r /= np.linalg.norm(r, axis=1, keepdims=True); e = -(r * n).sum(1)
            if best is None: best, err = q, e
            else: k = e < err - 1e-9; best[k] = q[k]; err[k] = e[k]
    return best.astype(np.int16)

def sheet(pics, width=2048, pad=8):
    """all pictures on one sheet, each with a border that repeats its own edge"""
    items = sorted(pics.items(), key=lambda t: -t[1].shape[0]); x = y = row = 0; place = {}
    for k, a in items:
        h, w = a.shape[:2]
        if x + w + 2 * pad > width: x = 0; y += row; row = 0
        place[k] = (x + pad, y + pad, w, h); x += w + 2 * pad; row = max(row, h + 2 * pad)
    H = max(64, math.ceil((y + row) / 64) * 64); im = np.zeros((H, width, 3), np.uint8)
    for k, a in items: x, y, w, h = place[k]; im[y - pad:y + h + pad, x - pad:x + w + pad] = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="wrap" if k.startswith("tilewall") else "edge")
    return im, place

def mirrors(P, N, tri, mirror, room):
    """flat mirror faces, each with its plane; two mirrors on one line in two rooms stay two"""
    ids = np.nonzero(mirror[tri])[0]; res = []
    if not len(ids): return res
    p = P[ids]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; n /= np.maximum(1e-12, 2 * ar[:, None]); d = (p[:, 0] * n).sum(1); key = np.round(np.c_[n * 50, d * 200, room[ids]]).astype(int); u, g = np.unique(key, axis=0, return_inverse=True); g = g.ravel()
    for i in range(len(u)):
        m = g == i
        if ar[m].sum() > 0.1:
            q = p[m].reshape(-1, 3); v = (n[m] * ar[m][:, None]).sum(0); v /= np.linalg.norm(v); res.append(dict(tris=ids[m], n=v, d=float((q @ v).mean()), lo=q.min(0), hi=q.max(0), area=float(ar[m].sum())))
    return res

def exr(f):
    import bpy; i = bpy.data.images.load(os.path.abspath(f)); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3]

def rooms_sheet(key, shots, out):
    """all-round pictures side by side; for every room where it was taken and the box of its walls"""
    R = LAYOUTS[key]["rects"]; at = json.load(open(shots + "/rooms/at.json")); n = len(at); cols = 4; im = np.zeros((math.ceil(n / cols) * 256, cols * 512, 3)); res = []
    for i, r in enumerate(R):
        x, y = i % cols * 512, i // cols * 256; im[y:y + 256, x:x + 512] = np.sqrt(np.clip(exr(f"{shots}/rooms/room_{i:02d}.exr") / 2.5, 0, 1)); g = 25.0 if r[0] in LOW_WALL_ROOMS or key == "roof" else -0.25
        lo, hi = [(r[1] - g) * FT, -(r[2] + r[4] + g) * FT, 0.0], [(r[1] + r[3] + g) * FT, -(r[2] - g) * FT, (CEILING if key != "roof" else 200) * FT]; res.append(dict(at=at[i], lo=[round(v, 3) for v in lo], hi=[round(v, 3) for v in hi], tile=[x / im.shape[1], y / im.shape[0], 512 / im.shape[1], 256 / im.shape[0]]))
    out_ = next((i for i, r in enumerate(R) if r[0] in LOW_WALL_ROOMS), 0); res.append(res[out_]); Image.fromarray((im * 255 + 0.5).astype(np.uint8)).save(out + "/rooms.webp", quality=88, method=6); return res

def sky_sheet(shots, out, w=7168, h=1536, x0=-0.08, k=2.2):
    a = exr(shots + "/sky.exr"); H, W_ = a.shape[:2]; hole = np.zeros((H, W_), bool); hole[int(H * 0.80):] = a[int(H * 0.80):].min(2) > 1.5                  # the middle of the town has no ground (it lies under the building): fill it with the ground beside it
    if hole.any(): a = a.copy(); hole = nd.binary_dilation(hole, iterations=6); g = np.median(a[int(H * 0.80):][~hole[int(H * 0.80):]], axis=0); a[hole] = g
    t0, t1 = math.atan((-math.pi / 2 - x0) * k), math.atan((math.pi / 2 - x0) * k); mid, span = (t0 + t1) / 2, t1 - t0; v = (np.arange(h * 3) + 0.5) / (h * 3); e = x0 + np.tan((0.5 - v) * span + mid) / k; row = np.clip((0.5 - e / math.pi) * H - 0.5, 0, H - 1); i = np.floor(row).astype(int); f = (row - i)[:, None, None]
    b = a[i] * (1 - f) + a[np.minimum(i + 1, H - 1)] * f; b = b.reshape(h, 3, W_, 3).mean(1); im = (np.sqrt(np.clip(b / 3.2, 0, 1)) * 255 + 0.5).astype(np.uint8); im = Image.fromarray(im); im = im.resize((w, h), Image.LANCZOS) if W_ != w else im
    im.save(out + "/sky.webp", quality=80, method=6); im.resize((w // 2, h // 2), Image.BOX).save(out + "/sky-s.webp", quality=80, method=6); return [x0, k, mid, span]

def plan(key, shots, out, k=24):
    """the little map: rooms from above, walls as clear light lines, doors open, windows blue"""
    if key == "roof": m = json.load(open(shots + "/map.png.json")); im = Image.open(shots + "/map.png").convert("RGBA"); q = 9 / m["k"]; im = im.resize((round(im.width * q), round(im.height * q)), Image.LANCZOS); im.save(out + "/map.webp", quality=84, method=6); return dict(x0=m["x0"], y0=m["y0"], k=9, w=im.width, h=im.height)
    L = LAYOUTS[key]; R = L["rects"]; m = json.load(open(shots + "/map.png.json")); x0, y0 = min(r[1] for r in R) - 0.6, min(r[2] for r in R) - 0.6; w, h = (round((max(r[q] + r[q + 2] for r in R) + 0.6 - o) * k) for q, o in ((1, x0), (2, y0))); ss = 2; K = k * ss; lab = np.zeros((h * ss, w * ss), int)
    px = lambda x, y: (int(round((x - x0) * K)), int(round((y - y0) * K)))
    for i, r in enumerate(R): (a, b), (c, d) = px(r[1], r[2]), px(r[1] + r[3], r[2] + r[4]); lab[b:d, a:c] = i + 1
    names = [None] + [r[0] for r in R]; same = np.array([[a == b or frozenset((a, b)) in OPEN_PAIRS or (a in LOW_WALL_ROOMS and b in LOW_WALL_ROOMS) for b in names] for a in names]); low = np.array([n in LOW_WALL_ROOMS or n is None for n in names]); wall = np.zeros(lab.shape, bool); rail = wall.copy()
    for ax in (0, 1):
        a, b = (lab[:-1], lab[1:]) if ax == 0 else (lab[:, :-1], lab[:, 1:]); e = ~same[a, b]; l = e & low[a] & low[b]; q = (slice(0, -1), slice(None)) if ax == 0 else (slice(None), slice(0, -1)); wall[q] |= e & ~l; rail[q] |= l
    box = lambda f: nd.maximum_filter(f, size=2 * f_r + 1); f_r = round(0.27 * K); W1 = box(wall); f_r = round(0.13 * K); W2 = box(rail); glass = np.zeros(lab.shape, bool)
    def gap(x, y, wd): X, Y = px(x, y); s = round(0.8 * K); up = lab[min(max(Y, 0), lab.shape[0] - 1), max(X - s, 0)] != lab[min(max(Y, 0), lab.shape[0] - 1), min(X + s, lab.shape[1] - 1)]; a, b = (0.45, wd / 2) if up else (wd / 2, 0.45); return slice(max(0, round(Y - b * K)), round(Y + b * K)), slice(max(0, round(X - a * K)), round(X + a * K))
    shut = [tuple(c) for c in L.get("outer", [])]
    for x, y, wd in L["doors"]: q = gap(x, y, wd - 0.3); W1[q] = False; W2[q] = False
    for win in L["windows"]: q = gap(*win[:3]); glass[q] = W1[q]
    top = Image.open(shots + "/map.png").convert("RGBA"); t = top.transform((w * ss, h * ss), Image.AFFINE, (m["k"] / K, 0, (x0 - m["x0"]) * m["k"], 0, m["k"] / K, (y0 - m["y0"]) * m["k"]), Image.BICUBIC); a = np.asarray(t, float); rgb = a[..., :3] * 0.94; inside = lab > 0
    img = np.zeros((h * ss, w * ss, 4)); img[..., :3] = rgb; img[..., 3] = np.where(inside & (a[..., 3] > 40), 255, 0)
    for mask, c in ((W2, (196, 206, 226)), (W1, (246, 242, 234)), (glass, (126, 176, 226))): img[mask] = (*c, 255)
    p = img.copy(); p[..., :3] *= p[..., 3:] / 255; p = p.reshape(h, ss, w, ss, 4).mean((1, 3)); p[..., :3] /= np.maximum(p[..., 3:] / 255, 1e-6); Image.fromarray(np.clip(p + 0.5, 0, 255).astype(np.uint8)).save(out + "/map.webp", quality=84, method=6); return dict(x0=round(x0, 3), y0=round(y0, 3), k=k, w=w, h=h)

def plants(f, out):
    """plants.bin: for every plant its leaves (foot, then the other three corners as steps from the foot), the corners of its wood, and its copies. Leaves lie in the order of their place, which packs well; the browser shuffles them"""
    z = np.load(f); m = json.loads(str(z["meta"])); data, res = [], []; u16 = lambda a: planes(np.rint(a).astype(np.int64) & 65535, 16)
    for i, name in enumerate(m["plants"]):
        K, T, Y, I = (z[f"{i}_leaf_{q}"] for q in "KTYI"); P, N, t, y, w = (z[f"{i}_wood_{q}"] for q in "PNTYI"); every = np.concatenate([K.reshape(-1, 3), P]); lo = every.min(0) - 1e-4; ext = max(float((every.max(0) - lo).max()) + 2e-4, 2.01 * float(np.abs(K[:, 1:] - K[:, :1]).max())); k = (K - lo) / ext * 65535; cell = np.floor(k[:, 0] / 2048).astype(int); o = np.lexsort((k[:, 0, 2], cell[:, 2], cell[:, 1], cell[:, 0], I)); k, T, Y, I = k[o], T[o], Y[o], I[o]
        foot = np.rint(k[:, 0]); data += [u16(foot)] + [u16(np.rint(k[:, j]) - foot) for j in (1, 2, 3)] + [planes((np.c_[T, Y] * 255 + 0.5).astype(int).clip(0, 255), 8)]
        if len(P): data += [u16((P - lo) / ext * 65535), planes(oct8(N) & 255, 8), planes((np.c_[t, y] * 255 + 0.5).astype(int).clip(0, 255), 8)]
        at = z[f"{i}_at"]; at = at[np.lexsort((at[:, 1], np.floor(at[:, 0])))]; data.append(at.astype("<f4").T.tobytes()); parts = [dict(mat=int(q), n=int((I == q).sum())) for q in np.unique(I)]; wood = [dict(mat=int(w[a]), n=int(b - a)) for a, b in zip(np.r_[0, np.nonzero(np.diff(w))[0] + 1], np.r_[np.nonzero(np.diff(w))[0] + 1, len(w)])] if len(w) else []
        far = float(np.linalg.norm(K[:, 3] - K[:, 0], axis=1).mean()); res.append(dict(name=name.split(".")[0], lo=[round(float(v), 5) for v in lo], ext=ext, hi=[round(float(v), 4) for v in every.max(0)], leaf=parts, wood=wood, n=len(at), size=round(far, 4)))
    raw = b"".join(data); c = zlib.compressobj(9, zlib.DEFLATED, -15, 9); b = c.compress(raw) + c.flush(); open(out + "/plants.bin", "wb").write(b); print(f"plants: {sum(sum(p['n'] for p in r['leaf']) for r in res)} leaves, {sum(r['n'] for r in res)} copies, {len(b) / 1e6:.2f} MB"); return dict(list=res, mats=m["mats"], amb=m["amb"]), m["sun"]

def roof_areas(X, Y):
    """0 not on the roof, 1 garden, 2 padel court, 3 jogging track, 4 play area, 5 place in front of the lifts"""
    import build_roof as BR; from scipy.spatial import cKDTree; L = BR.track_line(0.5)[0]; d = cKDTree(L).query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape); a, b = L, np.roll(L, 1, axis=0); inside = np.zeros(X.shape, bool)
    for (x1, y1), (x2, y2) in zip(a, b):
        if y1 != y2: inside ^= ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
    x0, y0, x1, y1 = BR.COURT; r = np.where(inside, np.where(X < 46.5, 2, np.where(X > 106.0, 4, 1)), np.where((X > 52) & (X < 104) & (Y > 60), 5, 3)); r[d <= BR.HALF + 0.3] = 3; return r.astype(np.uint8), BR
LAWN = [[0.105, 0.185, 0.055, 8.0], [0.098, 0.180, 0.057, 4.0]]        # ground under the grass: colour near by (between the blades) and how slowly it changes; colour far away (blades and ground together) and where the change begins
AREAS = (("garden", (77.0, 42.0), "garden"), ("padel", (26.9, 45.0), "padel"), ("track", (77.0, 4.4), "track"), ("play", (130.0, 34.0), "play"), ("plaza", (78.0, 78.5), None))

def stand(r, T, C, free, x0, y0, st):
    """where a jump from the map leads to: the standing point of the film if the room has one, else the free place that overlooks the room best"""
    for h in [dict(at=T["hub"]["at"], h=T["hub"]["h"], p=T["hub"]["p"])] + list(T["rooms"].values()):
        if r[1] <= h["at"][0] <= r[1] + r[3] and r[2] <= h["at"][1] <= r[2] + r[4]: return [h["at"][0], h["at"][1], h["h"] % 360, h.get("p", -3)]
    J, I = np.nonzero(free & (C > 0.24)); x, y = x0 + I * st, y0 + J * st; m = (x > r[1] + 0.4) & (x < r[1] + r[3] - 0.4) & (y > r[2] + 0.4) & (y < r[2] + r[4] - 0.4)
    if not m.any(): return None
    x, y, c = x[m], y[m], C[J[m], I[m]]; cx, cy = r[1] + r[3] / 2, r[2] + r[4] / 2; k = int(np.argmax(np.hypot(x - cx, y - cy) + 1.2 * np.minimum(c, 0.4) / FT)); return [round(float(x[k]), 2), round(float(y[k]), 2), round(math.degrees(math.atan2(cx - x[k], y[k] - cy)) % 360, 1), -12]

def sees(P, room, solid, lab, free, x0, y0, st, n, open_air, holes):
    """for every room: the rooms of which anything can be seen from somewhere in it. The browser leaves out the rest. Rays go all around and, many more, through every door and window"""
    import bpy, multiprocessing as mp; from mathutils.bvhtree import BVHTree; from mathutils import Vector; t = np.nonzero(solid)[0]; V = P.reshape(-1, 3, 3)[t].reshape(-1, 3); tree = BVHTree.FromPolygons(V.tolist(), np.arange(len(V)).reshape(-1, 3).tolist(), all_triangles=True); k = 1200; i = np.arange(k) + 0.5; z = 1 - 2 * i / k; a = math.pi * (1 + 5 ** 0.5) * i; D = np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]
    J, I = np.nonzero(free); edge = nd.maximum_filter(lab, 5) != nd.minimum_filter(lab, 5); m = ((J % 8 == 0) & (I % 8 == 0)) | (edge[J, I] & (J % 4 == 0) & (I % 4 == 0)); J, I = J[m], I[m]; own = room[t]
    def some(w):
        rng = np.random.default_rng(3 + w); res = [set() for _ in range(n)]
        for j, i in zip(J[w::3], I[w::3]):
            q, _ = np.linalg.qr(rng.normal(size=(3, 3))); o = np.array(((x0 + i * st) * FT, -(y0 + j * st) * FT, 1.6)); u = rng.random((len(holes), 160, 2)); c = np.where(np.arange(160) % 2 == 0, 1, 0)[None]; off = (u[..., 0] - 0.5) * holes[:, 2:3]; to = np.stack([(holes[:, 0:1] + off * c) * FT, -(holes[:, 1:2] + off * (1 - c)) * FT, (holes[:, 3:4] + u[..., 1] * (holes[:, 4:5] - holes[:, 3:4])) * FT], -1).reshape(-1, 3) - o
            at = Vector(o); got = {tree.ray_cast(at, d)[2] for d in map(Vector, np.concatenate([D @ q, to]).tolist())}; got.discard(None); res[lab[j, i] - 1] |= set(own[list(got)].tolist())
        return res
    global SOME; SOME = some
    with mp.get_context("fork").Pool(3) as pool: parts = pool.map(some_, range(3))
    res = [set().union(*(q[r] for q in parts)) for r in range(n)]; [res[b].add(a) for a in range(n) for b in list(res[a]) if b < n]; [res[a].update(range(n + 1)) for a in open_air]
    print(f"seen from {len(J)} places; rooms per room:", [len(q) for q in res]); return [sorted(int(v) for v in q) for q in res]      # what sees can be seen; from the terrace and the balcony also the outside of the house

def some_(w): return SOME(w)

def main(geo, floor, shots, key, out, green=None):
    os.makedirs(out, exist_ok=True); at, sk, mp = rooms_sheet(key, shots, out), sky_sheet(shots, out), plan(key, shots, out)
    z = np.load(geo); mats = json.loads(str(z["mats"])); P, N, L, U, M, S, H, room = (z[k] for k in ("P", "N", "L", "U", "M", "S", "H", "room")); R = LAYOUTS[key]["rects"]; nT = len(room); tri = np.arange(nT); mt = M[::3]
    kind = np.array([KINDS[m["kind"]] for m in mats]); lo = P.min(0) - 0.001; ext = float((P.max(0) - lo).max()) + 0.001
    ms = mirrors(P.reshape(-1, 3, 3), N, mt, kind == KINDS["mirror"], room); of = z["of"]; nR = int(z["cells"]) * 3; group = room * 3 + H      # per room: closed bodies, sheets seen from both sides, faces nobody sees
    t3 = P.reshape(-1, 3, 3); fn = np.cross(t3[:, 1] - t3[:, 0], t3[:, 2] - t3[:, 0]); fn /= np.maximum(1e-12, np.linalg.norm(fn, axis=1, keepdims=True)); mid = t3.mean(1); ax = np.abs(fn).argmax(1); side = np.where(ax == 0, mid[:, 1], mid[:, 0]); clear = np.nonzero(np.isin(kind[mt], (KINDS["glass"], KINDS["wire"])))[0]
    look = np.c_[kind[mt], H, ax, np.rint(mid[np.arange(nT), ax] * 4), np.floor(side / 2.0)][clear].astype(int); panes, which = np.unique(look, axis=0, return_inverse=True); group[clear] = nR + 1 + len(ms) + which.ravel()      # glass and wire: small sheets, drawn from far to near
    for i, m in enumerate(ms): group[m["tris"]] = nR + 1 + i
    order = np.lexsort((tri, mt, group)); corner = (order[:, None] * 3 + np.arange(3)).ravel(); group = group[order]
    q = np.rint((P - lo) / ext * 65535).astype(np.int64); l = np.rint(np.clip(L, 0, 1) * 65535).astype(np.int64); n = oct8(N); u = np.rint(np.clip(U, 0, 8) / 8 * 65535).astype(np.int64); wire = kind[M] == KINDS["wire"]; u[wire] = np.rint(np.clip(U[wire] / 4, 0, 8) / 8 * 65535); u[~np.isin(kind[M], (KINDS["picture"], KINDS["wire"]))] = 0; l[np.isin(kind[M], [KINDS[q_] for q_ in ("glow", "shade", "mirror", "glass", "wire")])] = 0; S = S.copy(); S[np.isin(kind[M], (KINDS["glass"], KINDS["wire"]))] = 0; S[(kind[M] == KINDS["glass"]) & (np.repeat(H, 3) == 1), 0] = 1
    row = np.c_[q, l, n, M, S, u][corner]; bad = (row[::3, :3] == row[1::3, :3]).all(1) | (row[1::3, :3] == row[2::3, :3]).all(1) | (row[::3, :3] == row[2::3, :3]).all(1); row = row[~np.repeat(bad, 3)]; group = group[~bad]
    v, first, inv = np.unique(np.ascontiguousarray(row.astype(np.int32)).view(np.dtype((np.void, 4 * row.shape[1]))).ravel(), return_index=True, return_inverse=True); rank = np.empty(len(v), np.int64); rank[np.argsort(first)] = np.arange(len(v)); idx = rank[inv.ravel()]; V = row[np.sort(first)]
    top = np.maximum.accumulate(np.r_[-1, idx[:-1]]) + 1; code = top - idx; assert code.min() >= 0
    data = [("pos", planes(V[:, :3], 16)), ("lm", planes(V[:, 3:5], 16)), ("nor", planes(V[:, 5:7] & 255, 8)), ("mat", planes(V[:, 7:8], 8)), ("step", planes(V[:, 8:10], 8)), ("uv", planes(V[:, 10:12], 16)), ("idx", b"".join(((code >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16)))]
    raw = b"".join(b for _, b in data); c = zlib.compressobj(9, zlib.DEFLATED, -15, 9); packed = c.compress(raw) + c.flush(); open(out + "/model.bin", "wb").write(packed)
    print(f"{key}: {len(group)} triangles, {len(V)} corners, {len(packed) / 1e6:.2f} MB;", ", ".join(f"{k} {len(zlib.compress(b, 9)) / 1e6:.2f}" for k, b in data))
    def box(m): a = V[np.unique(idx.reshape(-1, 3)[m])][:, :3] / 65535 * ext + lo; return [round(float(t), 3) for t in (*a.min(0), *a.max(0))]
    draws = []
    for g in range(nR):
        m = np.nonzero(group == g)[0]
        if len(m): draws.append(dict(room=g // 3, at=int(of[g // 3]), sort=g % 3, first=int(m[0] * 3), count=int(len(m) * 3), box=box(m)))
    glass = []
    for i, q in enumerate(panes):
        g = np.nonzero(group == nR + 1 + len(ms) + i)[0]
        if len(g): glass.append(dict(wire=int(q[0] == KINDS["wire"]), both=int(q[1]), first=int(g[0] * 3), count=int(len(g) * 3), box=box(g)))
    ml = []
    for i, m in enumerate(ms): g = np.nonzero(group == nR + 1 + i)[0]; ml.append(dict(at=int(of[np.bincount(room[m["tris"]]).argmax()]), room=int(np.bincount(room[m["tris"]]).argmax()), first=int(g[0] * 3), count=int(len(g) * 3), n=[round(float(t), 5) for t in m["n"]], d=round(m["d"], 4), box=box(g)))
    im, hue = z["light"], z["hue"]; rows2 = im.shape[0]; q = int(os.environ.get("LQ", 97)); [Image.fromarray(a_).save(f"{out}/{n}.webp", quality=v, method=6) for n, a_, v in (("light", im, q), ("light-s", im, q - 9), ("hue", hue, 92))]
    pics = {k[4:]: z[k] for k in z.files if k.startswith("pic_")}; sh, place = sheet(pics); Image.fromarray(sh).save(out + "/pictures.webp", quality=86, method=6)
    f = np.load(floor); C, free = f["C"], f["free"]; st = float(f["step"]); ny, nx = C.shape; lab = np.zeros(C.shape, np.uint8)
    for i, r in enumerate(R): a = [round((v - float(o)) / st) for v, o in ((r[1], f["x0"]), (r[1] + r[3], f["x0"]), (r[2], f["y0"]), (r[2] + r[4], f["y0"]))]; lab[max(0, a[2]):a[3] + 1, max(0, a[0]):a[1] + 1] = i + 1
    T = W.TOURS[key]; outside = np.isin(lab, [i + 1 for i, r in enumerate(R) if r[0] in LOW_WALL_ROOMS]); d = nd.distance_transform_edt(outside) * st; b = T.get("bright", (0, 1, 0)); t = np.clip(d / 4.5, 0, 1) if key != "roof" else np.ones(C.shape); ex = b[2] * t * t * (3 - 2 * t) - 0.6
    x0, y0 = float(f["x0"]), float(f["y0"]); more = {}; rooms = [dict(id="lounge" if key == "a" and i == 2 else r[0], x=r[1], y=r[2], w=r[3], h=r[4], stand=stand(r, T, C, free, x0, y0, st)) for i, r in enumerate(R)]
    if key == "roof":
        lab, BR = roof_areas(*np.meshgrid(x0 + np.arange(nx) * st, y0 + np.arange(ny) * st)); rooms = []
        for n, spot, film in AREAS: q = T["rooms"].get(film) or (T["hub"] if film == T["hub"]["id"] else dict(at=T["points"]["entrance"], h=0, p=-2.5)); rooms.append(dict(id=n, x=spot[0] - 8, y=spot[1] - 8, w=16, h=16, at=spot, stand=[*q["at"], q["h"] % 360, q["p"]]))
        more["plants"], more["sun"] = plants(green, out); more["shinyFloor"] = False; xs, ys = [r[1] for r in R] + [r[1] + r[3] for r in R], [r[2] for r in R] + [r[2] + r[4] for r in R]; more["sun"].update(box=[round(v * FT, 3) for v in (min(xs), -max(ys), max(xs), -min(ys))], lawn=LAWN)
    bath = np.isin(lab, [i + 1 for i, r in enumerate(R) if r[0].startswith("bath")]); ex = ex + 0.65 * np.clip(nd.distance_transform_edt(bath) * st / 2.0, 0, 1) if key != "roof" else ex      # the eye opens a little in the bathrooms, they have no window
    if key != "roof": more["sees"] = sees(P, room, ~np.isin(kind[mt], (KINDS["glass"], KINDS["wire"])), lab, free, x0, y0, st, len(R), [i for i, r in enumerate(R) if r[0] in LOW_WALL_ROOMS], np.array([(*d[:3], 0, 7) for d in LAYOUTS[key]["doors"]] + [(*w[:3], *(w[3:5] or (2.5, 7.5))) for w in LAYOUTS[key]["windows"]], float))
    grid = np.stack([np.clip(np.where(free | (C < 0.20), C, 0) * 200, 0, 255).astype(np.uint8), lab, np.clip((ex + 2) * 64, 0, 255).astype(np.uint8)]); H = T["hub"]
    table = [[kind[i].item(), *[round(float(t), 4) for t in (*m["c1"], *m["c2"], *m["p"], m["f0"], m["rough"], m["metal"], m["glow"])]] + ([place[m["pic"]]] if m["kind"] == "picture" else []) for i, m in enumerate(mats)]
    json.dump(dict(key=key, at=at, sky=[round(v, 6) for v in sk], map=mp, lo=[round(float(t), 4) for t in lo], ext=ext, verts=len(V), index=len(idx), raw=len(raw), draws=draws, glass=glass, mirrors=ml, mats=table, light=[im.shape[1], rows2], sheet=[sh.shape[1], sh.shape[0]], rooms=rooms, **more,
        floor=dict(x0=float(f["x0"]), y0=float(f["y0"]), step=st, nx=nx, ny=ny, data=base64.b64encode(zlib.compress(grid.tobytes(), 9)).decode()), start=dict(x=T["points"]["entrance"][0], y=T["points"]["entrance"][1], h=T["film"][0][2][0][1]), hub=dict(x=H["at"][0], y=H["at"][1], h=H["h"], p=H["p"])), open(out + "/scene.json", "w"), separators=(",", ":"))
    for n in ("model.bin", "light.webp", "light-s.webp", "hue.webp", "pictures.webp", "rooms.webp", "sky.webp", "sky-s.webp", "map.webp", "scene.json", *(["plants.bin"] if green else [])): print(f"  {n:14s} {os.path.getsize(out + '/' + n) / 1e6:.2f} MB")

if __name__ == "__main__": main(*sys.argv[1:7])
