"""Plan of the camera path, drawn over the top view.  base() -> (picture, feet-to-pixel function)"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import path as W
from layouts import LAYOUTS, OPEN_PAIRS, LOW_WALL_ROOMS
FONT = lambda s, b=True: ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf", s)
INK, RED, BLUE = (38, 42, 48), (214, 48, 40), (24, 96, 190)

def base(top, key="a", k=30):
    """walls drawn from layouts.py over the rendered top view: solid = wall, gap = open doorway, thin line = shut door, blue = window"""
    L = LAYOUTS[key]; R = L["rects"]; x0, y0 = min(r[1] for r in R) - 1, min(r[2] for r in R) - 1; im = Image.open(top).convert("RGB"); d = ImageDraw.Draw(im)
    f = lambda x, y: ((x - x0) * k, (y - y0) * k); cell = {}
    for rid, x, y, w, h in R:
        for i in range(round(x * 4), round((x + w) * 4)):
            for j in range(round(y * 4), round((y + h) * 4)): cell[(i, j)] = rid
    def out(a): return a is None
    im2 = Image.new("RGB", im.size, (246, 244, 239)); m = Image.new("L", im.size, 0); dm = ImageDraw.Draw(m)
    for (i, j) in cell: dm.rectangle([*f(i / 4, j / 4), *f((i + 1) / 4, (j + 1) / 4)], fill=255)
    im = Image.composite(im, im2, m); a = np.array(im); a[a.max(axis=2) < 26] = (98, 66, 44); im = Image.fromarray(a)      # cupboards cut open look black: paint them brown
    d = ImageDraw.Draw(im); t = 0.23
    for rid, x, y, w, h in R:
        if rid.startswith("bath"): d.rectangle([*f(x, y), *f(x + w, y + h)], fill=(205, 214, 220))
    def gap(axis, line, a):
        for kind, items in (("door", L["doors"]), ("win", L["windows"])):
            for it in items:
                on, al = (it[0], it[1]) if axis == "v" else (it[1], it[0])
                if abs(on - line) < 0.55 and abs(al - a) <= it[2] / 2: return "shut" if (it[0], it[1]) in L.get("closed", []) else kind
    keys = {(i + a, j + b) for (i, j) in cell for a in (0, 1) for b in (0, 1)}
    for (i, j) in keys:
        for axis, p, q in (("v", cell.get((i - 1, j)), cell.get((i, j))), ("h", cell.get((i, j - 1)), cell.get((i, j)))):
            if p == q or frozenset((p, q)) in OPEN_PAIRS: continue
            low = (p in LOW_WALL_ROOMS and out(q)) or (q in LOW_WALL_ROOMS and out(p)); n = 2
            for s in range(n):
                line, a = (i / 4, (j + (s + .5) / n) / 4) if axis == "v" else (j / 4, (i + (s + .5) / n) / 4); g = None if low else gap(axis, line, a); w = t * (0.6 if low else 1); e = 0.25 / n / 2 + (0.0 if g else 0.0)
                box = (line - w, a - e, line + w, a + e) if axis == "v" else (a - e, line - w, a + e, line + w); col = {None: INK if not low else (120, 124, 130), "win": (150, 196, 228), "shut": (150, 96, 52)}.get(g)
                if g == "door": continue
                if g == "shut": box = (line - .08, a - e, line + .08, a + e) if axis == "v" else (a - e, line - .08, a + e, line + .08)
                d.rectangle([*f(box[0], box[1]), *f(box[2], box[3])], fill=col)
    return im, f

def draw_path(im, f, ps, width=9, arrows=0, ends=True):
    d = ImageDraw.Draw(im, "RGBA"); pts = [f(p["x"], p["y"]) for p in ps]; d.line(pts, fill=(255, 255, 255, 235), width=width + 6, joint="curve"); d.line(pts, fill=(*RED, 255), width=width, joint="curve")
    for q in range(arrows):
        cone(im, f, ps[round((len(ps) - 1) * q / (arrows - 1))], 2.6, 70)
    return im

def cone(im, f, p, r=4.0, alpha=95, dot=0.42, col=BLUE):
    """where the camera looks: 24 mm lens = 74 degrees wide"""
    o = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(o); x, y = f(p["x"], p["y"]); k = f(1, 0)[0] - f(0, 0)[0]
    d.pieslice([x - r * k, y - r * k, x + r * k, y + r * k], p["h"] - 90 - 36.9, p["h"] - 90 + 36.9, fill=(*col, alpha)); d.ellipse([x - dot * k, y - dot * k, x + dot * k, y + dot * k], fill=(*col, 255), outline=(255, 255, 255, 255), width=max(2, int(k / 9)))
    im.paste(Image.alpha_composite(im.convert("RGBA"), o).convert("RGB"))

def label(im, f, x, y, text, size=24, fill=(255, 255, 255), bg=INK, pad=8):
    d = ImageDraw.Draw(im, "RGBA"); cx, cy = f(x, y); b = d.textbbox((0, 0), text, font=FONT(size)); w, h = b[2] - b[0], b[3] - b[1]
    d.rounded_rectangle([cx - w / 2 - pad, cy - h / 2 - pad, cx + w / 2 + pad, cy + h / 2 + pad], 8, fill=(*bg, 225)); d.text((cx - w / 2 - b[0], cy - h / 2 - b[1]), text, font=FONT(size), fill=fill)
