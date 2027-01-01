"""
Grey pictures of the patterns, drawn here with numpy after the same recipes as the materials in scene_lib.py and furniture.py, but repeating without a seam:
  python patterns.py OUTDIR [PX]
One picture per pattern; walk3d.js lays them on the surfaces in real size and gives them the two colours of the material.
SIZE below (metres that one picture covers: along, across) has to match walk3d.js.
"""
import sys, os; import numpy as np; from PIL import Image
FT = 0.3048
SIZE = dict(noise=(128, 128), wood=(8 / 3, 1.0), plank=(8 * FT, 12 * 0.55 * FT), tile=(8 * FT, 8 * FT), joint=(1, 1), brick=(2.4, 0.9), granite=(0.6, 0.6), vein=(8 * FT, 8 * FT))

def perlin(x, y, px, py, seed=0, z=0.37):
    """gradient noise (a slice of the 3D kind), repeats after px cells along x and py along y"""
    r = np.random.default_rng(1000 + seed); T = 4096; g = r.normal(size=(T, 3)); g /= np.linalg.norm(g, axis=1, keepdims=True); perm = r.permutation(T); xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); fx, fy = x - xi, y - yi; out = 0.0; s = lambda t: t * t * t * (t * (t * 6 - 15) + 10); sx, sy, sz = s(fx), s(fy), s(z)
    for k in (0, 1):
        for j in (0, 1):
            for i in (0, 1): h = perm[(perm[(perm[(xi + i) % px % T] + (yi + j) % py) % T] + k * 57) % T]; out = out + (g[h, 0] * (fx - i) + g[h, 1] * (fy - j) + g[h, 2] * (z - k)) * (sx if i else 1 - sx) * (sy if j else 1 - sy) * (sz if k else 1 - sz)
    return out * 1.54                                              # same spread as Blender's Perlin noise

def fbm(x, y, px, py, detail, seed=0, distort=0.0, res=1e9):
    """noise of several sizes on top of each other, 0..1, around 0.5. Sizes below two pixels are left out"""
    if distort: x, y = x + distort * perlin(x + 3.3, y + 7.7, px, py, seed + 50), y + distort * perlin(x + 9.1, y + 1.9, px, py, seed + 51)
    s = a = 0.0; amp = 1.0
    for o in range(int(detail) + 1):
        if 2 ** o * max(px, py) * 2 > res: break
        s = s + amp * perlin(x * 2 ** o, y * 2 ** o, px * 2 ** o, py * 2 ** o, seed + o); a += amp; amp *= 0.5
    full = sum(0.5 ** o for o in range(int(detail) + 1)); return 0.5 + 0.5 * s / full

ramp = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1)
def joint(u, n, width):
    """1 in the joint lines, 0 elsewhere; u = 0..1 over the picture, n tiles, width = share of one tile on each side of the line"""
    t = (u * n) % 1.0; e = np.minimum(t, 1 - t); return np.clip(1.5 - e / width, 0, 1)

def grid(n, ss=3): t = (np.arange(n * ss) + 0.5) / (n * ss); return np.meshgrid(t, t)                 # u to the right, v down
def down(a, ss=3): n = a.shape[0] // ss; return a.reshape(n, ss, n, ss).mean((1, 3))

def draw(name, n):
    u, v = grid(n); R = n * 1.0
    if name == "noise": return down(ramp(fbm(u * 128, v * 128, 128, 128, 2, 1, res=R), 0.3, 0.7))
    if name == "wood": return down(ramp(fbm(u * 4, v * 26, 4, 26, 3, 2, 0.6, R), 0.32, 0.68))
    if name == "plank":                                              # along u: 2 planks of 4 ft, across v: 12 planks. Ends are moved by 0.37 in every second row
        row = np.floor(v * 12); w = u * 2 + 0.37 * (row % 2); g = 0.62 + 0.50 * ramp(fbm(u * 6, v * 97, 6, 97, 5, 3, res=R), 0.3, 0.75); j = np.maximum(joint(v, 12, 0.006), joint(w / 2, 2, 0.006 / 7.27)); return down(g / 1.12 * (1 - 0.72 * j))
    if name == "tile": ve = fbm(u * 2, v * 2, 2, 2, 4, 4, 1.4, R); d = 1 - 0.10 * np.clip(1 - abs(ve - 0.5) / 0.06, 0, 1); j = np.maximum(joint(u, 4, 0.0045), joint(v, 4, 0.0045)); return down(d * (1 - 0.36 * j))
    if name == "vein": ve = fbm(u * 2, v * 2, 2, 2, 4, 9, 1.4, R); return down(1 - 0.10 * np.clip(1 - abs(ve - 0.5) / 0.06, 0, 1))
    if name == "joint": c = (np.floor(u * 10) + np.floor(v * 10)) % 2; j = np.maximum(joint(u, 4, 0.036), joint(v, 4, 0.036)); return down((0.90 + 0.10 * c) * (1 - 0.30 * j))      # two units of 2 x 2 tiles, with the small checks of the checker texture
    if name == "brick": row = np.floor(v * 2); w = u + 0.25 * (row % 2); j = np.maximum(joint(v, 2, 0.007 / 0.45), joint(w, 2, 0.007 / 1.2)); return down(1 - 0.48 * j)
    if name == "granite": return down(ramp(fbm(u * 42, v * 42, 42, 42, 3, 6, res=R), 0.45, 0.72))

if __name__ == "__main__":
    out = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; os.makedirs(out, exist_ok=True); tot = 0
    for k in sys.argv[3:] or SIZE:
        m = n if k in ("wood", "plank", "tile", "noise") else n // 2
        a = draw(k, m); im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).convert("RGB"); im = im.resize((n, n), Image.LANCZOS) if m != n else im; f = f"{out}/{k}.webp"; im.save(f, quality=dict(noise=60, wood=70, plank=80, tile=88, joint=92, brick=92, granite=70, vein=86)[k], method=6); b = os.path.getsize(f); tot += b; print(k, a.mean().round(3), a.std().round(3), f"{b / 1000:.0f} kB")
    print(f"together {tot / 1e6:.2f} MB")
