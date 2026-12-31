"""Top view of the furnished model, cut just under the door heads:  python topview.py BLEND OUT.png [px_per_foot] [KEY]"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import math, render as R, bpy
from layouts import LAYOUTS
os.environ.setdefault("SAMPLES", "10"); scn, co = R.setup(sys.argv[1]); L = LAYOUTS[sys.argv[4] if len(sys.argv) > 4 else "a"]["rects"]; k = float(sys.argv[3]) if len(sys.argv) > 3 else 30
x0, x1 = min(r[1] for r in L) - 1, max(r[1] + r[3] for r in L) + 1; y0, y1 = min(r[2] for r in L) - 1, max(r[2] + r[4] for r in L) + 1; c = co.data
c.type = "ORTHO"; c.shift_y = 0; c.ortho_scale = (x1 - x0) * R.FT; c.clip_start = 5 - 6.6 * R.FT; co.location = ((x0 + x1) / 2 * R.FT, -(y0 + y1) / 2 * R.FT, 5); co.rotation_euler = (0, 0, 0)
scn.render.resolution_x, scn.render.resolution_y = round((x1 - x0) * k), round((y1 - y0) * k); scn.view_settings.exposure = -0.3; scn.render.image_settings.file_format = "PNG"; scn.render.filepath = sys.argv[2]
for o in scn.objects:
    if o.name.startswith("m_dlglow"): o.visible_camera = False
bpy.ops.render.render(write_still=True); print("top", x0, y0, k)
