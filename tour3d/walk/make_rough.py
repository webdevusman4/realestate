"""Rough review film: loop, in, loop, out, with a small map that shows where the camera is.  python make_rough.py RENDERDIR TOP.png OUTDIR"""
import sys, os, json; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import cv2, numpy as np
from PIL import Image, ImageDraw
import clips as C, path as W, pathmap as M
from layouts import LAYOUTS
src, top, out = sys.argv[1:4]; key, room, VW, VH = "a", "bedroom-3", 1280, 720; os.makedirs(out, exist_ok=True)
hub, rl, pin = W.clip_loop(key, "lounge"), W.clip_loop(key, room), W.clip_in(key, room)
def plan():
    """plan of the path as one picture"""
    im, f = M.base(top); M.draw_path(im, f, pin, 11)
    for i in (0, 62, 88, len(pin) - 1): M.cone(im, f, pin[i], 3.4, 80)
    for x, y, t in ((10.2, 13.3, "Dining"), (3.0, 13.6, "Kitchen"), (-2, 27, "Drawing"), (23.0, 4.6, "Bedroom 1"), (23.9, 19.4, "Bedroom 2"), (27.3, 30.0, "Bedroom 3"), (34.2, 6.4, "Terrace")): M.label(im, f, x, y, t, 20)
    for x, y, t in ((12.7, 15.2, "1"), (17.4, 23.75, "2"), (22.3, 24.0, "3")): M.label(im, f, x, y, t, 24, bg=M.RED)
    for rid, x, y, bw, bh in LAYOUTS[key]["rects"]:
        if rid.startswith("bath"): M.label(im, f, x + bw / 2, y + bh / 2, "Bath", 18, fill=M.INK, bg=(236, 240, 243), pad=6)
    W0, H0 = im.size; page = Image.new("RGB", (W0, H0 + 290), (246, 244, 239)); page.paste(im, (0, 95)); d = ImageDraw.Draw(page)
    d.text((30, 22), "Type A: camera ka raasta, lounge se Bedroom 3 aur wapas", font=M.FONT(34), fill=M.INK)
    for i, t in enumerate(("1   Lounge: camera yahan khara ho kar aahista nazar ghumata hai", "2   Darwaza: camera sirf yahan se andar jata hai", "3   Bedroom 3: camera yahan rukta hai aur aahista nazar ghumata hai")): d.text((30, H0 + 103 + 34 * i), t, font=M.FONT(22), fill=M.INK)
    d.text((30, H0 + 213), "Laal line: chalne ka raasta.   Neela pankha: camera ko kya nazar aata hai.   Halki neeli patti: khirki.   Bhoori patti: band darwaza.", font=M.FONT(19, False), fill=(80, 84, 90))
    d.text((30, H0 + 244), "Artist's impression. Furniture misaal ke liye hai.", font=M.FONT(19, False), fill=(80, 84, 90)); page.save(f"{out}/type-a-camera-path.png", optimize=True)
if os.environ.get("PLAN"): plan(); sys.exit(0)
raw = [cv2.imread(f"{src}/in/{i:04d}.jpg") for i in range(len(pin))]; h, w = raw[0].shape[:2]
A, B = C.loop(f"{src}/lounge.png", hub, w, h), C.loop(f"{src}/{room}.png", rl, w, h)
IN = C.joined(raw, pin, f"{src}/lounge.png", hub, f"{src}/{room}.png", rl); OUT = IN[::-1]
parts = {"lounge-loop": (A, hub), f"{room}-in": (IN, pin), f"{room}-loop": (B, rl), f"{room}-out": (OUT, pin[::-1])}
os.makedirs(f"{src}/clips", exist_ok=True)
for n, (fr, _) in parts.items(): print(f"  {n}.mp4  {len(fr) / 30:.1f} s  {C.encode(fr, f'{src}/clips/{n}.mp4', 20) / 1e6:.2f} MB")
print("  before compression:")
for a, b in ((f"{room}-in", f"{room}-loop"), (f"{room}-out", "lounge-loop"), (f"{room}-out", f"{room}-in")): print(f"  {a:>15s} -> {b:15s} largest difference of any pixel: {np.abs(parts[a][0][-1].astype(int) - parts[b][0][0]).max()}")
print("  after compression, read back from the files:")
C.check_joints(f"{src}/clips", "lounge", [room])

# small map, top right
im, f = M.base(top); M.draw_path(im, f, pin, 13); x0, y0, x1, y1 = 4.4, 7.3, 35.4, 35.2; k = 9.6
crop = im.crop([int(v) for v in (*f(x0, y0), *f(x1, y1))]).resize((round((x1 - x0) * k), round((y1 - y0) * k)), Image.LANCZOS); g = lambda x, y: ((x - x0) * k, (y - y0) * k)
def inset(p):
    m = crop.copy(); M.cone(m, g, p, 5.2, 120, 0.62); M.label(m, g, 10.2, 21.7, "Lounge", 14, pad=4); M.label(m, g, 27.3, 28.6, "Bedroom 3", 14, pad=4); return m
NAMES = {"lounge-loop": ("1", "lounge-loop", "Lounge mein aahista nazar"), f"{room}-in": ("2", f"{room}-in", "Lounge se darwaze ke raaste Bedroom 3"), f"{room}-loop": ("3", f"{room}-loop", "Bedroom 3 mein aahista nazar"), f"{room}-out": ("4", f"{room}-out", "Wapas lounge")}
def dress(fr, p, name, t, T):
    v = Image.fromarray(cv2.cvtColor(cv2.resize(fr, (VW, VH), interpolation=cv2.INTER_LANCZOS4), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(v, "RGBA"); m = inset(p); x, y = VW - m.width - 18, 18
    d.rectangle([x - 4, y - 4, x + m.width + 3, y + m.height + 3], fill=(255, 255, 255, 235)); v.paste(m, (x, y))
    n, a, b = NAMES[name]; d.rounded_rectangle([18, VH - 92, 560, VH - 18], 12, fill=(20, 24, 30, 205)); d.text((38, VH - 82), f"{n}/4  {a}", font=M.FONT(22), fill=(255, 255, 255)); d.text((38, VH - 52), b, font=M.FONT(18, False), fill=(226, 230, 236))
    d.rounded_rectangle([18, VH - 14, 18 + 542 * t / T, VH - 9], 2, fill=(214, 48, 40, 255))
    d.rounded_rectangle([18, 18, 268, 54], 10, fill=(20, 24, 30, 205)); d.text((32, 26), "ROUGH  ·  Type A", font=M.FONT(19), fill=(255, 255, 255))
    d.rounded_rectangle([VW - 252, VH - 54, VW - 18, VH - 18], 10, fill=(20, 24, 30, 205)); d.text((VW - 238, VH - 46), "Artist's impression", font=M.FONT(18), fill=(255, 255, 255)); return cv2.cvtColor(np.array(v), cv2.COLOR_RGB2BGR)
if os.environ.get("LOOK"):                                      # only look at the design: one dressed frame per clip
    for name, (fr, ps) in parts.items(): i = len(fr) // 3; cv2.imwrite(f"{out}/look-{name}.jpg", dress(fr[i], ps[i], name, i + 1, len(fr)))
    sys.exit(0)
film = []
for name, (fr, ps) in parts.items(): film += [dress(a, p, name, i + 1, len(fr)) for i, (a, p) in enumerate(zip(fr, ps))]
film += [dress(a, p, "lounge-loop", i + 1, len(A)) for i, (a, p) in enumerate(zip(A[:60], hub[:60]))]
size = C.encode(film, f"{out}/type-a-rough-walk.mp4", 23); print(f"  film {len(film) / 30:.1f} s  {size / 1e6:.1f} MB")
plan()
