"""
Camera path of the filmed walk: which frame is taken from where, and in which direction. No Blender in here: used by the renderer, the checks and the maps.
Units: plan feet (x right, y DOWN the page), compass degrees (0 up the page, 90 right, 180 down), seconds. Eye height 1.6 m and the 24 mm lens are set in render.py.

  in    hub -> room. Starts on the first frame of the hub loop, ends on the first frame of the room loop.
  loop  the camera stands still and turns slowly one way and back; its speed is zero at the seam.
  out   the same way back, still facing the room (the camera backs out). Same frames as "in" in reverse, so both ends match by construction.
  film  one take from the entrance through every room to the terrace. It is put together from the same walks, so it never faces a blank wall and needs few frames of its own;
        at the end a soft change to the first frame of the hub loop.

The ways over the floor come from paths/KEY.json, written by plan_path.py, which finds them in the 3D model.
"""
import json, math, os, sys
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
FT, FPS = 0.3048, 30
HERE = os.path.dirname(os.path.abspath(__file__))

# at = standing point, h = direction of the first picture, p = tilt, loop = (degrees, seconds), t = seconds from the hub to the room
# over = a direction that the turn passes (left or right around)
# bright = (from x, to x, stops): the picture gets darker on the way to the sunny terrace
# wait = part of the time in which the camera only turns, for a room that lies behind it
TOURS = {
    "a": dict(bright=(31.0, 35.5, -0.35),
        hub=dict(id="lounge", at=(13.0, 17.3), h=190, p=-2.5, loop=(75, 12.0)),
        rooms={
            "drawing": dict(t=5.0, at=(3.45, 25.6), h=222, p=-3.0, loop=(42, 11.0)),
            "bedroom-1": dict(t=5.0, at=(18.8, 9.0), h=40, p=-1.5, loop=(52, 10.0)),
            "bedroom-2": dict(t=4.8, at=(20.2, 15.3), h=142, p=-1.5, loop=(-45, 10.0)),
            "bedroom-3": dict(t=5.0, at=(22.9, 25.75), h=140, p=-1.5, loop=(-45, 10.0)),
            "terrace": dict(t=8.8, at=(36.6, 9.9), h=0, p=-5.0, loop=(72, 12.0), over=60),      # further away than the rooms: 5 seconds would be running
        },
        # the film: ("look", seconds, [(second, direction), ...]) standing still; ("walk", from, to, seconds) own frames; ("clip", name) = a finished clip; ("loop", room, degrees, seconds) = a short look around and back
        points=dict(entrance=(1.9, 20.5)),
        film=[("look", 1.2, [(0, 48), (1.0, 50)]), ("walk", "entrance", "lounge", 6.2), ("look", 3.2, [(2.9, 190)]), ("clip", "drawing-in"), ("loop", "drawing", 42, 6.4), ("clip", "drawing-out"), ("clip", "bedroom-3-in"), ("loop", "bedroom-3", -36, 5.6), ("clip", "bedroom-3-out"),
              ("clip", "bedroom-2-in"), ("loop", "bedroom-2", -36, 5.6), ("clip", "bedroom-2-out"), ("clip", "bedroom-1-in"), ("look", 2.6, [(2.4, 74)]), ("walk", "bedroom-1", "terrace", 5.6), ("look", 6.0, [(1.0, 62), (5.6, -6)])]),
    "b": dict(bright=(30.5, 34.5, -0.35),
        hub=dict(id="lounge", at=(5.2, 10.75), h=95, p=-2.5, loop=(-80, 12.0)),
        rooms={
            "drawing": dict(t=5.0, at=(3.7, 14.1), h=224, p=-3.0, loop=(38, 11.0), wait=0.16),
            "bedroom-1": dict(t=5.0, at=(20.0, 9.3), h=74, p=-1.5, loop=(-38, 10.0)),
            "bedroom-2": dict(t=5.2, at=(20.7, 15.45), h=128, p=-1.5, loop=(-48, 10.0)),
            "terrace": dict(t=8.8, at=(34.9, 14.1), h=90, p=-6.0, loop=(-24, 11.0)),
        },
        points=dict(entrance=(1.9, 9.9)),
        film=[("look", 1.2, [(0, 86), (1.0, 88)]), ("walk", "entrance", "lounge", 2.8), ("look", 1.2, [(0.9, 95)]), ("loop", "lounge", -78, 8.4), ("clip", "drawing-in"), ("loop", "drawing", 38, 6.4), ("clip", "drawing-out"), ("clip", "bedroom-1-in"), ("loop", "bedroom-1", -36, 6.0), ("clip", "bedroom-1-out"),
              ("clip", "bedroom-2-in"), ("look", 3.0, [(2.8, 96)]), ("walk", "bedroom-2", "terrace", 5.4), ("look", 5.6, [(1.0, 90), (5.2, 68)])]),
    "c": dict(bright=(38.5, 42.5, -0.45),
        hub=dict(id="lounge", at=(15.2, 17.0), h=38, p=-2.5, loop=(84, 12.0)),
        rooms={
            "drawing": dict(t=4.2, at=(11.75, 10.3), h=312, p=-3.0, loop=(-46, 11.0)),
            "bedroom": dict(t=5.0, at=(28.4, 9.4), h=52, p=-1.5, loop=(40, 10.0)),
            "terrace": dict(t=9.4, at=(42.8, 10.7), h=82, p=-6.0, loop=(32, 11.0)),
        },
        points=dict(entrance=(11.2, 14.7)),
        film=[("look", 1.6, [(0, 70), (1.4, 74)]), ("walk", "entrance", "lounge", 3.0), ("look", 5.0, [(2.0, 112), (4.7, 38)]), ("clip", "drawing-in"), ("loop", "drawing", -44, 6.4), ("clip", "drawing-out"), ("clip", "bedroom-in"), ("look", 3.0, [(2.8, 92)]), ("walk", "bedroom", "terrace", 5.4), ("look", 6.0, [(1.0, 82), (5.6, 114)])]),
    # The rooftop is large: from the garden in the middle it is about 12 m to each place, so the walks are longer than indoors (same calm walking speed)
    "roof": dict(gap=4.0, bright=(-2, -1, 0.5),                      # the whole roof half a stop brighter: a sunny day
        shutter=0.5, mb=(4.6, 0.98), film_crf=(26.3, 28.0),           # leaves and wire mesh: soft along the movement like in a film camera (shutter.py), and larger 1080p files
        hub=dict(id="garden", at=(77.0, 42.0), h=322, p=-2.5, loop=(76, 12.0)),
        rooms={
            "padel": dict(t=9.4, at=(40.0, 51.5), h=318, p=-2.5, loop=(-52, 11.0), over=300, follow=0.75, ease=(0.20, 0.18)),
            "track": dict(t=8.8, at=(77.0, 5.4), h=82, p=-4.0, loop=(-58, 12.0), follow=0.75, ease=(0.20, 0.18)),
            "play": dict(t=7.6, at=(107.5, 44.5), h=50, p=-2.5, loop=(44, 11.0), follow=0.7, ease=(0.20, 0.18)),
        },
        points=dict(entrance=(78.0, 81.5), west=(54.0, 5.0)),
        film=[("look", 1.4, [(0, 0), (1.2, 0)]), ("walk", "entrance", "garden", 9.6), ("look", 2.4, [(2.1, 322)]), ("clip", "padel-in"), ("loop", "padel", -46, 6.4), ("clip", "padel-out"), ("clip", "play-in"), ("loop", "play", 40, 6.4), ("clip", "play-out"),
              ("clip", "track-in"), ("look", 6.0, [(2.4, 20), (5.8, -72)]), ("walk", "track", "west", 6.2), ("look", 2.0, [(1.6, -88)])]),
}

def exposure(key, x):
    """how much the camera closes its iris on the way out to the bright terrace (stops). Depends on the place alone, so clips and wide pictures fit together"""
    if "bright" not in TOURS[key]: return 0.0
    a, b, e = TOURS[key]["bright"]; u = min(1.0, max(0.0, (x - a) / (b - a))); return e * u * u * (3 - 2 * u)

def point(key, name):
    T = TOURS[key]; H = T["hub"]; return H["at"] if name == H["id"] else T["rooms"][name]["at"] if name in T["rooms"] else T["points"][name]

def legs(key):
    """all ways that plan_path.py has to find: (name, from, to)"""
    T = TOURS[key]; hub = T["hub"]["id"]; r = [(f"{hub}>{n}", point(key, hub), point(key, n)) for n in T["rooms"]]
    return r + [(f"{s[1]}>{s[2]}", point(key, s[1]), point(key, s[2])) for s in T.get("film", []) if s[0] == "walk"]

_ways = {}
def way(key, a, b):
    if key not in _ways: _ways[key] = json.load(open(f"{HERE}/paths/{key}.json"))
    P = np.array(_ways[key][f"{a}>{b}"], float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return P, L

def ease(u, a=0.24, b=0.24):
    """0..1 with a soft start and stop: speed rises during the first part a, stays constant, falls during the last part b"""
    u = np.clip(np.asarray(u, float), 0, 1); k = 1 / (1 - (a + b) / 2); rise = lambda x, r: r * ((x / r) ** 3 - 0.5 * (x / r) ** 4); up = rise(np.minimum(u, a), a); dn = rise(np.minimum(1 - u, b), b)
    return k * np.where(u < a, up, np.where(u > 1 - b, (1 - (a + b) / 2) - dn, a / 2 + u - a))

def along(P, L, s): return np.interp(s, L, P[:, 0]), np.interp(s, L, P[:, 1])

def heading_to(P, L, s, ahead):
    """direction from the camera to the point a few steps further along the way"""
    x, y = along(P, L, s); q = np.minimum(s + ahead, L[-1]); x1, y1 = along(P, L, q); d = np.hypot(x1 - x, y1 - y); k = max(2, len(P) // 12); end = P[-1] - P[-k]; dx, dy = np.where(d > 0.4, x1 - x, end[0]), np.where(d > 0.4, y1 - y, end[1])
    return np.degrees(np.arctan2(dx, -dy))

def turn(n, soft, hard, top, jolt):
    """the calmest turning that follows the wishes, with a top speed (deg/s) and no jolts (deg/s2). soft: [(frame, direction, weight)], hard: [(frame, direction)] are met exactly"""
    d = lambda k, c: sparse.diags(list(c), list(range(k + 1)), shape=(n - k, n)) * float(FPS) ** k; D3, V, A = d(3, (-1.0, 3.0, -3.0, 1.0)), d(1, (-1.0, 1.0)), d(2, (1.0, -2.0, 1.0)); w = np.zeros(n); r = np.zeros(n); mv, ma = np.full(n - 1, 1e-6), np.full(n - 2, 1e-6)
    for i, h, k in soft: w[i] += k; r[i] += k * h
    fix = np.zeros(n, bool)
    for i, h in hard: w[i] += 1e7; r[i] += 1e7 * h; fix[i] = True
    fv, fa = fix[1:] & fix[:-1], fix[2:] & fix[1:-1] & fix[:-2]                       # frames that are given anyway are left alone
    for _ in range(120):
        h = spsolve((1e-5 * (D3.T @ D3) + sparse.diags(w) + V.T @ sparse.diags(mv) @ V + A.T @ sparse.diags(ma) @ A).tocsc(), r); v, a = np.where(fv, 0, abs(V @ h)) / top, np.where(fa, 0, abs(A @ h)) / jolt
        if v.max() < 1.03 and a.max() < 1.05: break
        mv *= np.where(v > 0.96, np.clip(v, 0.98, 1.6) ** 2, 1.0); ma *= np.where(a > 0.96, np.clip(a, 0.98, 1.6) ** 2, 1.0)
    for i, q in hard: h[i] = q
    return h

def near(h, ref): return h + 360 * np.round((ref - h) / 360)
def poses(xs, ys, hs, ps): return [dict(x=float(a), y=float(b), h=float(c), p=float(d)) for a, b, c, d in zip(xs, ys, hs, ps)]

def clip_in(key, room):
    T = TOURS[key]; H = T["hub"]; R = T["rooms"][room]; n = round(R["t"] * FPS) + 1; u = np.arange(n) / (n - 1); P, L = way(key, H["id"], room); a, b = R.get("ease", (0.30, 0.26)); w0 = R.get("wait", 0.0); s = ease((u - w0) / (1 - w0), a, b) * L[-1]; x, y = along(P, L, s); h1 = near(R["h"], R.get("over", H["h"]))
    d = heading_to(P, L, s, 4.5); m = near(d, H["h"] + (h1 - H["h"]) * u); w = R.get("follow", 0.6) * np.clip((u - 0.18) / 0.2, 0, 1) * np.clip((0.80 - u) / 0.2, 0, 1)
    h = turn(n, [(i, m[i], w[i]) for i in range(n)], [(i, H["h"]) for i in range(2)] + [(n - 1 - i, h1) for i in range(2)], R.get("top", 36.0), R.get("jolt", 60.0)); return poses(x, y, h, H["p"] + (R["p"] - H["p"]) * ease(u))

def clip_loop(key, room):
    T = TOURS[key]; R = T["hub"] if room == T["hub"]["id"] else T["rooms"][room]; (deg, sec) = R["loop"]; x, y = R["at"]; h0 = R["h"] if room == T["hub"]["id"] else clip_in(key, room)[-1]["h"]
    n = round(sec * FPS); return poses([x] * n, [y] * n, h0 + deg * (1 - np.cos(2 * np.pi * np.arange(n) / n)) / 2, [R["p"]] * n)

def clip_out(key, room): return clip_in(key, room)[::-1]

def swing(h0, deg, n): return h0 + deg * (1 - np.cos(2 * np.pi * np.arange(n) / n)) / 2

def film(key):
    """poses of the whole film; every pose also says where its picture comes from: ("at", point) = cut out of the all-round picture there, ("clip", name, i) = frame of a finished clip, ("own", way) = its own frame.
    Also returns the parts: (what, name, first frame, last frame + 1)"""
    T = TOURS[key]; hub = T["hub"]["id"]; tilt = lambda n: T["hub"]["p"] if n == hub else T["rooms"][n]["p"] if n in T["rooms"] else -2.5; X, Y, Q, src, soft, hard, parts = [], [], [], [], [], [], []; here = next(s[1] for s in T["film"] if s[0] == "walk"); ref = None
    for step in T["film"]:
        f0 = len(X)
        if step[0] in ("look", "loop"):
            n = round((step[1] if step[0] == "look" else step[3]) * FPS); x, y = point(key, here); X += [x] * n; Y += [y] * n; Q += [tilt(here)] * n; src += [("at", here)] * n; parts.append(("at", here, f0, f0 + n))
            if step[0] == "loop": hard += [(f0 + i, h) for i, h in enumerate(swing(ref, step[2], n))]
            else:
                for t, h in step[2]: h = h if ref is None else near(h, ref); soft += [(f0 + round(t * FPS) + k, h, 0.25) for k in range(-2, 3) if 0 <= f0 + round(t * FPS) + k]; ref = h
        if step[0] == "walk":
            a, b, sec = step[1:4]; P, L = way(key, a, b); n = round(sec * FPS); u = np.arange(1, n + 1) / n; s = ease(u, 0.22, 0.24) * L[-1]; x, y = along(P, L, s); X += list(x); Y += list(y); Q += list(tilt(a) + (tilt(b) - tilt(a)) * ease(u)); src += [("own", f"{a}>{b}")] * (n - 1) + [("at", b)]; here = b; parts.append(("walk", b, f0, f0 + n))
            d = heading_to(P, L, s, 5.0); q = ref
            for i in range(n): q = near(d[i], q); w = 0.35 * min(1, u[i] / 0.15) * min(1, max(0, (0.88 - u[i]) / 0.2)); soft.append((f0 + i, q, w))
            ref = q
        if step[0] == "clip":
            room, way_ = step[1].rsplit("-", 1); c = clip_in(key, room) if way_ == "in" else clip_out(key, room); k = near(c[0]["h"], ref) - c[0]["h"]; X += [p["x"] for p in c]; Y += [p["y"] for p in c]; Q += [p["p"] for p in c]; src += [("clip", step[1], i) for i in range(len(c))]; hard += [(f0 + i, p["h"] + k) for i, p in enumerate(c)]
            here = room if way_ == "in" else hub; ref = c[-1]["h"] + k; parts.append(("walk", here, f0, f0 + len(c)))
    n = len(X); h0 = T["film"][0][2][0][1]; hard += [(0, h0), (1, h0)]; h = turn(n, soft, hard, T.get("top", 28.0), T.get("jolt", 40.0)); ps = poses(X, Y, h, Q)
    for p, s in zip(ps, src): p["src"] = s
    return ps, parts

def motion(ps):
    """speed (m/s), acceleration (m/s2) and turning speed (deg/s) at every frame"""
    xy = np.array([(p["x"], p["y"]) for p in ps]) * FT; h = np.array([p["h"] for p in ps]); v = np.linalg.norm(np.diff(xy, axis=0), axis=1) * FPS; w = np.diff(h) * FPS; return v, np.diff(v) * FPS, w, np.diff(w) * FPS

def all_clips(key):
    T = TOURS[key]; hub = T["hub"]["id"]; r = {f"{hub}-loop": clip_loop(key, hub)}
    for n in T["rooms"]: r[f"{n}-in"] = clip_in(key, n); r[f"{n}-loop"] = clip_loop(key, n)
    if T.get("film"): r["tour"] = film(key)[0]
    return r

if __name__ == "__main__":
    for key in sys.argv[1:] or TOURS:
        for name, ps in all_clips(key).items():
            v, a, w, dw = motion(ps); print(f"type {key}  {name:16s} {len(ps) / FPS:5.2f} s  {v.sum() / FPS:5.2f} m  top speed {v.max():4.2f} m/s  accel {abs(a).max():4.2f}  turning max {abs(w).max():5.1f} deg/s (change {abs(dw).max():5.1f})  from {ps[0]['h']:.0f} to {ps[-1]['h']:.0f}")
