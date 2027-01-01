"""all places the camera passes in an apartment: python points.py KEY OUT.json (used by bake.py charts)"""
import sys, os, json; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import path as W
key = sys.argv[1]; T = W.TOURS[key]; keep = [tuple(T["hub"]["at"])] + [tuple(r["at"]) for r in T["rooms"].values()] + [tuple(p) for p in T.get("points", {}).values()]      # first the places where the camera stands and looks around
for p in [(p["x"], p["y"]) for c in W.all_clips(key).values() for p in c]:
    if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > T.get("gap", 0.95) ** 2 for q in keep): keep.append(p)
json.dump([[round(a, 2), round(b, 2)] for a, b in keep], open(sys.argv[2], "w")); print(len(keep), "points")
