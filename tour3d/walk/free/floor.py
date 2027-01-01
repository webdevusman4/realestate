"""
Where a visitor can stand:  python floor.py BLEND KEY OUT
 1. on a grid over the floor: how far the nearest wall or piece of furniture is from a standing person (0.1 to 1.8 m high), the same measure as plan_path.py
 2. the part of the floor that can be reached on foot from the entrance, with a body of 25 cm to each side: shut doors and walls stay shut
 3. OUT_floor.npz (the grid) and OUT_points.json (standing points spread over the whole reachable floor: bake.py charts works out the light for everything that can be seen from there)
Env GAP = distance between those points in feet, STEP = grid step in feet.
"""
import sys, os, json; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE))]
import numpy as np
from scipy import ndimage as nd
import plan_path as P, path as W
from layouts import LAYOUTS
BODY = float(os.environ.get("BODY", 0.20))                             # metres from the middle of the body to the nearest wall

def main(blend, key, out):
    P.STEP = float(os.environ.get("STEP", 0.25 if key == "roof" else 0.125)); tree, _ = P.solid(blend); C, x0, y0 = P.clearance(tree, LAYOUTS[key]["rects"]); T = W.TOURS[key]
    lab, n = nd.label(C >= BODY, structure=np.ones((3, 3))); cell = lambda p: (round((p[1] - y0) / P.STEP), round((p[0] - x0) / P.STEP)); home = lab[cell(T["points"]["entrance"])]; free = lab == home
    for name, at in [(T["hub"]["id"], T["hub"]["at"])] + [(k, r["at"]) for k, r in T["rooms"].items()]: print(f"{name:12s} {'can be reached' if free[cell(at)] else 'CANNOT BE REACHED'}")
    big = [(int((lab == i).sum() * (P.STEP * P.FT) ** 2 * 10) / 10, i) for i in range(1, n + 1) if i != home]; big = sorted([b for b in big if b[0] > 0.4], reverse=True)
    for a, i in big: j, k = np.argwhere(lab == i).mean(0); print(f"  cut off: {a} m2 around x {x0 + k * P.STEP:.1f} y {y0 + j * P.STEP:.1f}", next((r[0] for r in reversed(LAYOUTS[key]["rects"]) if r[1] <= x0 + k * P.STEP <= r[1] + r[3] and r[2] <= y0 + j * P.STEP <= r[2] + r[4]), "?"))
    np.savez_compressed(out + "_floor.npz", C=C.astype(np.float32), free=free, x0=x0, y0=y0, step=P.STEP); gap = float(os.environ.get("GAP", 2.9)) / P.STEP
    keep = [cell(T["hub"]["at"])] + [cell(r["at"]) for r in T["rooms"].values()] + [cell(p) for p in T["points"].values()]; todo = free.copy(); J, I = np.indices(C.shape)
    for j, i in keep: todo &= (J - j) ** 2 + (I - i) ** 2 > gap ** 2
    while todo.any():                                                # always the free place next to the ones that are taken: an even net without holes
        d = nd.distance_transform_edt(np.logical_not(np.isin(J * 100000 + I, [a * 100000 + b for a, b in keep]))); d[~todo] = 1e9; j, i = np.unravel_index(d.argmin(), d.shape); keep.append((int(j), int(i))); todo &= (J - j) ** 2 + (I - i) ** 2 > gap ** 2
    json.dump([[round(x0 + i * P.STEP, 2), round(y0 + j * P.STEP, 2)] for j, i in keep], open(out + "_points.json", "w")); print(f"free floor {free.sum() * (P.STEP * P.FT) ** 2:.1f} m2, {len(keep)} points")

if __name__ == "__main__": main(*sys.argv[1:4])
