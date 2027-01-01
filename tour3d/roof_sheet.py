"""
One picture of the whole roof from above with the sizes measured in the 3D model (by check_roof.py). There is no roof drawing: everything on it is a proposal, and the sheet says so.
  python roof_sheet.py top ROOF.blend TOP.png [px_per_foot]        (Blender's Python)
  python check_roof.py ROOF.blend > SIZES.txt
  python roof_sheet.py sheet TOP.png SIZES.txt OUT.png
"""
import sys, os, re; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/walk"]
X0, Y0, X1, Y1 = -2.0, -10.0, 158.0, 98.0; M = 1 / 0.3048                     # the cut-out in plan feet
if sys.argv[1] == "top":
    os.environ.update(CLEAN="0"); os.environ.setdefault("SAMPLES", "48"); import render as R, bpy
    scn, co = R.setup(sys.argv[2], True); scn.cycles.use_denoising = True
    if not scn.get("lm_rows"): scn.cycles.max_bounces, scn.cycles.diffuse_bounces = 6, 3                 # a model without stored light
    k = float(sys.argv[4]) if len(sys.argv) > 4 else 12; c = co.data; c.type = "ORTHO"; c.shift_y = 0; c.ortho_scale = (X1 - X0) * R.FT; c.clip_start = 0.1; co.location = ((X0 + X1) / 2 * R.FT, -(Y0 + Y1) / 2 * R.FT, 60); co.rotation_euler = (0, 0, 0)
    for o in scn.objects:
        if o.name.split(".")[0] in ("city", "ground") or o.get("asis") == "city" or (o.type == "MESH" and o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith("city")): o.hide_render = True
    scn.render.film_transparent = True; r = scn.render; r.resolution_x, r.resolution_y = round((X1 - X0) * k), round((Y1 - Y0) * k); scn.view_settings.exposure += 0.45; r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA"; r.filepath = os.path.abspath(sys.argv[3]); bpy.ops.render.render(write_still=True); print("top", r.resolution_x, r.resolution_y); sys.exit()

from PIL import Image, ImageDraw, ImageFont
top, sizes, out = sys.argv[2:5]; txt = open(sizes).read(); FONT = HERE + "/walk/test-page/fonts/inter-latin-wght-normal.woff2"; NAVY, GOLD, INK, MUTE = (12, 26, 58), (221, 178, 90), (246, 242, 234), (180, 188, 208)
def font(size, weight=500):
    f = ImageFont.truetype(FONT, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f
def num(what, k=1): return re.search(re.escape(what) + r" +([\d.]+)(?: x ([\d.]+))?", txt)[k]
def ft(v): i = round(float(v) * 12); return f"{i // 12}'-{i % 12}\""
def area(what): return f"{ft(num(what))} × {ft(num(what, 2))}"
plan = Image.open(top).convert("RGBA"); K = plan.width / (X1 - X0); PAD, HEAD, FOOT = 70, 190, 104; im = Image.new("RGB", (plan.width + 2 * PAD, plan.height + HEAD + FOOT), NAVY); im.paste(plan, (PAD, HEAD), plan); d = ImageDraw.Draw(im); at = lambda x, y: (PAD + (x - X0) * K, HEAD + (y - Y0) * K)
d.text((PAD, 30), "Rooftop: proposed layout and sizes", font=font(36, 680), fill=INK); d.text((PAD, 82), "Gold: measured in the 3D model.  There is no drawing of the roof yet, so the outer sizes and the place of everything are our estimate.", font=font(21), fill=MUTE)
t = re.search(r"two towers of (\d+) ft and (\d+) ft with (\d+) ft between them, together (\d+) ft; depth (\d+) ft", txt); a, b, m, w, deep = (int(v) for v in t.groups())
def measure(p, q, text, side):
    (ax, ay), (bx, by) = p, q; d.line((ax, ay, bx, by), fill=GOLD, width=2); f = font(19, 600)
    for x, y in (p, q): d.line((x, y - 7, x, y + 7) if ay == by else (x - 7, y, x + 7, y), fill=GOLD, width=2)
    if ay == by: l = d.textlength(text, font=f); mx = (ax + bx) / 2; d.rectangle((mx - l / 2 - 8, ay - 13, mx + l / 2 + 8, ay + 13), fill=NAVY); d.text((mx, ay), text, font=f, fill=GOLD, anchor="mm")
    else: l = d.textlength(text, font=f); tile = Image.new("RGB", (int(l) + 16, 26), NAVY); ImageDraw.Draw(tile).text((l / 2 + 8, 13), text, font=f, fill=GOLD, anchor="mm"); tile = tile.rotate(90, expand=True); im.paste(tile, (int(ax - 13), int((ay + by) / 2 - tile.height / 2)))
y = HEAD - 26; xs = [0, a, a + m, a + m + b]; names = (f"Tower 1: {a}'", f"Connecting part: {m}'", f"Tower 2: {b}'")
for i in range(3): measure((at(xs[i], 0)[0] + 3, y), (at(xs[i + 1], 0)[0] - 3, y), names[i], 1)
measure((PAD - 28, at(0, -8)[1]), (PAD - 28, at(0, -8 + deep)[1]), f"{deep}'", 1)
big, small = font(19, 660), font(17, 560)
def label(x, y, name, *lines):
    L = [(name, big, INK)] + [(s, small, GOLD) for s in lines]; w = max(d.textlength(s, font=f) for s, f, _ in L) + 24; h = 24 * len(L) + 16; X, Y = at(x, y); d.rounded_rectangle((X - w / 2, Y - h / 2, X + w / 2, Y + h / 2), 9, fill=(8, 18, 41))
    for i, (s, f, c) in enumerate(L): d.text((X, Y - h / 2 + 20 + 24 * i), s, font=f, fill=c, anchor="mm")
m2 = lambda v: f"{float(v):.2f}".rstrip("0").rstrip(".")
label(27, 45, "Padel court", f"{m2(num('width between the walls'))} × {m2(num('length between the walls'))} m  ({ft(float(num('width between the walls')) * M)} × {ft(float(num('length between the walls')) * M)})", f"glass {m2(num('height of the glass'))} m, end walls {m2(num('height of the end walls with the mesh'))} m high", "full size by the padel rules")
label(26.5, 85.6, "Jogging track", f"{float(num('one lap in the middle of the track')):.0f} m a lap, {m2(num('width  '))} m wide"); label(78, 43, "Roof garden", "four lawns, paths, benches", f"on the {m}' connecting part"); label(77, 15, "Pergola", area("sitting area of the garden under the pergola"))
label(130, 33, "Children's play area", area("children's play area, soft floor"), "tower with slide, swings, dome"); label(131, 70, "Seats for parents", area("sitting area for parents under the pergola")); label(78, 91.5, "Lift and stairs", "place assumed")
d.text((PAD, HEAD + plan.height + 24), f"Artist's impression. Railing all around: {m2(num('top of the railing above the floor, lowest place'))} m high ({ft(float(num('top of the railing above the floor, lowest place')) * M)}). The {w}' front was measured on the picture of the building; the {deep}' depth is assumed.", font=font(18), fill=MUTE)
d.text((PAD, HEAD + plan.height + 54), "Please check against the architect's roof plan: outer size, water tanks, lift rooms, parapet, and what the structure can carry.", font=font(18), fill=MUTE); im.save(out); print(out, im.size)
