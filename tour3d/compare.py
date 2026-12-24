"""Side by side: official plan image | grey model top view | grey dollhouse.  python compare.py a GREYDIR OUT.jpg"""
import sys
from PIL import Image, ImageDraw
k, d, out = sys.argv[1:4]
plan = Image.open(f"/home/user/realestate/public/plans/type-{k}.jpg").convert("RGB")
top = Image.open(f"{d}/{k}_top.png").convert("RGB")
doll = Image.open(f"{d}/{k}_dollhouse.png").convert("RGB")
H = 760
def fit(im): return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
ims = [fit(plan), fit(top), fit(doll)]
caps = ["Plan on the website (not to scale)", "Grey model: top view (room sizes from labels)", "Grey model: dollhouse (walls cut at 4'-6\")"]
W = sum(i.width for i in ims) + 20 * 4
canvas = Image.new("RGB", (W, H + 70), "white"); dr = ImageDraw.Draw(canvas)
x = 20
for im, c in zip(ims, caps):
    canvas.paste(im, (x, 50)); dr.text((x, 18), c, fill=(20, 20, 20)); x += im.width + 20
dr.text((20, H + 54), "Artist's impression · Ali's Twin Tower · " + k.upper(), fill=(90, 90, 90))
canvas.save(out, quality=90)
