"""
One picture per apartment that shows the measured sizes: the furnished 3D model from above, and in every room the size printed on the plan next to the size measured in the model.
  python walk/topview.py MODEL.blend TOP.png 32 KEY        (Blender's Python)
  python check_sizes.py KEY MODEL.blend > SIZES.txt
  python size_sheet.py KEY TOP.png SIZES.txt OUT.png
"""
import sys, os, re; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from PIL import Image, ImageDraw, ImageFont
from layouts import LAYOUTS
key, top, sizes, out = sys.argv[1:5]; K = float(os.environ.get("PX", 32)); HERE = os.path.dirname(os.path.abspath(__file__)); FONT = HERE + "/walk/test-page/fonts/inter-latin-wght-normal.woff2"
NAMES = dict(living="Kitchen and dining", lounge="Lounge", drawing="Drawing room", bed="Bedroom", bed1="Bedroom 1", bed2="Bedroom 2", bed3="Bedroom 3", terrace="Terrace", balcony="Balcony", bath1="Bath 1", bath2="Bath 2", bath3="Bath 3", bath4="Bath 4")
def font(size, weight=500):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f
NAVY, GOLD, INK, MUTE = (12, 26, 58), (221, 178, 90), (246, 242, 234), (180, 188, 208)
rects = LAYOUTS[key]["rects"]; x0 = min(r[1] for r in rects) - 1; y0 = min(r[2] for r in rects) - 1; plan = Image.open(top).convert("RGB"); PAD, HEAD = 40, 132
im = Image.new("RGB", (plan.width + 2 * PAD, plan.height + HEAD + PAD + 56), NAVY); im.paste(plan, (PAD, HEAD)); d = ImageDraw.Draw(im)
d.text((PAD, 34), f"Type {key.upper()}: sizes measured in the 3D model", font=font(34, 680), fill=INK); d.text((PAD, 82), "Gold: measured in the model.  White: printed on the floor plan.", font=font(20), fill=MUTE)
rows = {}
for l in open(sizes):
    m = re.match(r"  (\w+)(?: \((\d)\))? +(printed.*)", l)
    if m: rows.setdefault(m[1], []).append((int(m[2] or 1), re.findall(r"printed +(\S+\"),? +(?:model +(\S+\")|open side)", m[3])))
big, small = font(17, 650), font(16, 560); place = {k: tuple(float(v) for v in q.split(",")) for k, q in (p.split("=") for p in os.environ.get("PLACE", "").split() if p)}      # PLACE="lounge=11,14": centre of a label in plan feet
feet = lambda t: (lambda m: int(m[1]) + int(m[2]) / 12)(re.match(r"(\d+)'-(\d+)", t)); star = False
if key == "a": rows["lounge"] = [q for q in rows["living"] if q[0] == 2]; rows["living"] = rows["living"][:1]; rects = rects + [("lounge", *[r for r in rects if r[0] == "living"][1][1:])]      # Type A prints the lounge as part of the big room
for name, parts in rows.items():
    r = max((q for q in rects if q[0] == name), key=lambda q: q[3] * q[4]); cx, cy = place.get(name, (r[1] + r[3] / 2, r[2] + r[4] / 2)); parts = [q[1] for q in parts if q[1]]
    if not parts: continue
    off = any(m and abs(feet(m) - feet(p)) > 0.3 for s in parts for p, m in s); star |= off; a, b = (" + ".join(" × ".join((q[k] or "open") for q in s) for s in parts) for k in (0, 1))
    lines = [(NAMES.get(name, name) + ("*" if off else ""), big, INK), (a, small, INK), (b, small, GOLD)]; w = max(d.textlength(t, font=f) for t, f, _ in lines) + 20; X, Y = PAD + (cx - x0) * K, HEAD + (cy - y0) * K; X = min(max(X, PAD + w / 2 + 6), im.width - PAD - w / 2 - 6)
    d.rounded_rectangle((X - w / 2, Y - 38, X + w / 2, Y + 38), 9, fill=(8, 18, 41)); [d.text((X, Y - 24 + 23 * i), t, font=f, fill=c, anchor="mm") for i, (t, f, c) in enumerate(lines)]
if star: d.text((im.width - PAD, 88), "* The label on the plan does not fit the plan's own outside dimensions: to be confirmed.", font=font(17), fill=INK, anchor="ra")
d.text((PAD, HEAD + plan.height + 22), "Artist's impression. Clear size from wall to wall, measured by script. Furniture, colours and windows are suggestions.", font=font(17), fill=MUTE); im.save(out); print(out, im.size)
