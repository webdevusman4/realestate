"""
Camera path of the filmed walk. Plain numpy, no Blender: used by the renderer, the checks and the map.
Units: plan feet (x right, y DOWN the page), compass degrees (0 up the page, 90 right, 180 down), seconds.
Eye height 1.6 m and the 24 mm lens are set in render.py.

  in    hub -> room. Starts on the first frame of the hub loop, ends on the first frame of the room loop.
  loop  camera stands still and turns slowly one way and back; speed is zero at the seam.
  out   the same way back, camera still facing the room (it backs out). Same poses as "in" in reverse, so both ends match by construction.
"""
import json, math, os, sys
import numpy as np
FT, FPS = 0.3048, 30

TOURS = {
    "a": dict(
        hub=dict(id="lounge", x=12.7, y=16.4, h=181, p=-2.5, loop=(80, 12.0)),
        rooms={   # via: points between the hub and the end; turns: (degrees, from s, to s); loop: (degrees, seconds)
            "bedroom-1": dict(t=5.0, via=[(13.7, 13.8), (14.7, 11.0), (16.5, 9.85)], end=(18.7, 9.3), turns=[(-136, 0.1, 5.0)], p=-1.0, loop=(35, 10.0)),
            "bedroom-2": dict(t=4.6, via=[(14.0, 14.4), (16.5, 13.05)], end=(19.6, 14.2), turns=[(-91, 0.1, 3.4), (42, 2.6, 4.6)], p=-1.0, loop=(-35, 10.0)),
            "bedroom-3": dict(t=5.0, via=[(13.35, 19.2), (14.75, 22.5), (16.5, 24.5), (19.0, 24.85)], end=(22.3, 25.3), turns=[(-85, 0.05, 3.1), (46, 2.8, 5.0)], p=-1.0, loop=(-40, 10.0)),
            "drawing": dict(t=4.8, via=[(9.4, 18.0), (5.6, 17.9), (3.6, 19.0), (3.3, 20.6)], end=(2.4, 22.6), turns=[(66, 0.1, 2.6), (-20, 2.7, 4.7)], p=-1.0, loop=(35, 10.0)),
        }),
}

def ramp(u, r=0.2):
    """0..1 with a soft start and stop: speed rises over the first r, stays constant, falls over the last r"""
    u = np.clip(np.asarray(u, float), 0, 1); k = 1 / (1 - r)
    def rise(x): x = np.clip(x / r, 0, 1); return r * (x ** 3 - 0.5 * x ** 4)          # integral of smoothstep
    return k * np.where(u < r, rise(u), np.where(u > 1 - r, (1 - r) - rise(1 - u), r / 2 + (u - r)))

def spline(P):
    """natural cubic spline through the points, returned as a dense polyline with its length"""
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(P, axis=0), axis=1)))]; n = len(P)
    A = np.eye(n); B = np.zeros((n, 2)); h = np.diff(d)
    for i in range(1, n - 1):
        A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; B[i] = 6 * ((P[i + 1] - P[i]) / h[i] - (P[i] - P[i - 1]) / h[i - 1])
    M = np.linalg.solve(A, B); out = []
    for i in range(n - 1):
        t = np.linspace(0, h[i], 200, endpoint=i == n - 2)[:, None]
        out.append((M[i] * (h[i] - t) ** 3 + M[i + 1] * t ** 3) / (6 * h[i]) + (P[i] / h[i] - M[i] * h[i] / 6) * (h[i] - t) + (P[i + 1] / h[i] - M[i + 1] * h[i] / 6) * t)
    Q = np.concatenate(out); return Q, np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]

def poses(xs, ys, hs, ps): return [dict(x=float(a), y=float(b), h=float(c), p=float(d)) for a, b, c, d in zip(xs, ys, hs, ps)]

def clip_in(key, room):
    T = TOURS[key]; H = T["hub"]; R = T["rooms"][room]; n = round(R["t"] * FPS) + 1; t = np.arange(n) / FPS
    Q, L = spline([(H["x"], H["y"]), *R["via"], R["end"]]); s = ramp(t / R["t"], 0.24) * L[-1]
    h = H["h"] + sum(d * ramp((t - a) / (b - a)) for d, a, b in R["turns"]); p = H["p"] + (R["p"] - H["p"]) * ramp(t / R["t"])
    return poses(np.interp(s, L, Q[:, 0]), np.interp(s, L, Q[:, 1]), h, p)

def clip_loop(key, room):
    T = TOURS[key]
    if room == T["hub"]["id"]: a = dict(T["hub"]); (deg, sec) = a["loop"]
    else: a = clip_in(key, room)[-1]; (deg, sec) = T["rooms"][room]["loop"]
    n = round(sec * FPS); h = a["h"] + deg * (1 - np.cos(2 * np.pi * np.arange(n) / n)) / 2
    return poses([a["x"]] * n, [a["y"]] * n, h, [a["p"]] * n)

def clip_out(key, room): return clip_in(key, room)[::-1]

def clips(key, room):
    return {f"{room}-in": clip_in(key, room), f"{room}-loop": clip_loop(key, room), f"{room}-out": clip_out(key, room)}

def motion(ps):
    """speed (m/s), acceleration (m/s2) and turning speed (deg/s) at every frame"""
    xy = np.array([(p["x"], p["y"]) for p in ps]) * FT; h = np.array([p["h"] for p in ps])
    v = np.linalg.norm(np.diff(xy, axis=0), axis=1) * FPS; w = np.diff(h) * FPS
    return v, np.diff(v) * FPS, w, np.diff(w) * FPS

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "json":             # python path.py json a bedroom-3 DIR -> the poses that render.py needs
        key, room, out = sys.argv[2:5]; hub = TOURS[key]["hub"]["id"]; dump = lambda n, v: json.dump(v, open(os.path.join(out, n + ".json"), "w"))
        dump(hub, clip_loop(key, hub)); dump(room, clip_loop(key, room)); dump("in", [dict(p, name=f"{i:04d}") for i, p in enumerate(clip_in(key, room))]); sys.exit(0)
    for key, T in TOURS.items():
        for name, ps in [(T["hub"]["id"] + "-loop", clip_loop(key, T["hub"]["id"]))] + [(f"{r}-{k}", f(key, r)) for r in T["rooms"] for k, f in (("in", clip_in), ("loop", clip_loop))]:
            v, a, w, _ = motion(ps); m = np.array([(p["x"], p["y"]) for p in ps]); L = np.linalg.norm(np.diff(m, axis=0), axis=1).sum() * FT
            print(f"type {key}  {name:16s} {len(ps) / FPS:5.2f} s  {L:4.2f} m  top speed {v.max():4.2f} m/s  accel {abs(a).max() if len(a) else 0:4.2f}  turning max {abs(w).max():5.1f} deg/s  start h {ps[0]['h']:.0f}  end h {ps[-1]['h']:.0f}")
