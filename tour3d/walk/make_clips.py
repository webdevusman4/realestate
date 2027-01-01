"""
Final clips of one set (an apartment or the rooftop), made from the scene with stored light (see bake.py).
  python make_clips.py render KEY LIT.blend DIR     all pictures: one wide picture per standing point, then one picture per frame of every walk. Can be stopped and started again
  python make_clips.py build  KEY DIR OUT           OUT/1080 and OUT/720 (H.264, 30 FPS), OUT/still (WebP), OUT/tour.json, and then compares every joint
  python make_clips.py check  KEY OUT               only the comparison: last frame of a clip against the first frame of the next one, read back from the finished files
  python make_clips.py holes  KEY LIT.blend         looks for surfaces that are in the picture but got no stored light (bake.py left them out)
Env: WIDTH (1920) SAMPLES (8) PANO_SAMPLES (64) EXPOSURE LOOK ONLY (names of clips, comma) SHARE (an empty folder: several processes share the work) KEEP (build again without working out the walks again)

Where the pictures come from: when the camera stands still, every frame is an exact cut-out of one wide picture. The first and last picture of a walk are cut out of the same
wide pictures, so a clip ends on the very same picture the next one starts with. "out" is "in" played backwards, the film is put together from the finished walks.
H.264 changes every picture a little, and not in the same way in two files. So the loops are made first, and every other clip starts and ends with the picture that the finished loop really shows.
Sets with "shutter" in path.py (the rooftop) get the softness of a moving film camera, see shutter.py.
"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import json, math, subprocess, time
import numpy as np
import path as W
WIDTH = int(os.environ.get("WIDTH", 1920)); HEIGHT = WIDTH * 9 // 16; SOFT = 8; FADE = 18      # frames over which a walk takes over from the wide picture; length of the soft end of the film

def near(h, ref): return h + 360 * round((ref - h) / 360)

def plan(key):
    """what has to be rendered. wide: point -> poses that its wide picture must hold; walks: name -> (poses, from, to), pictures 0 and last are not rendered; film: list of (kind, ...) per frame"""
    T = W.TOURS[key]; hub = T["hub"]["id"]; wide = {hub: list(W.clip_loop(key, hub))}; walks = {}; ref = {}
    for r in T["rooms"]: wide[r] = list(W.clip_loop(key, r)); walks[r] = (W.clip_in(key, r), hub, r)
    for r, ps in wide.items(): ref[r] = np.mean([p["h"] for p in ps])
    film = []
    if T.get("film"):
        ps, parts = W.film(key); run = None; k = 0
        for i, p in enumerate(ps):
            s = p["src"]; q = {a: p[a] for a in "xyhp"}
            if s[0] == "at":
                if run != s[1]: k = near(q["h"], ref.setdefault(s[1], q["h"])) - q["h"]
                q["h"] += k; wide.setdefault(s[1], []).append(q); film.append(("wide", s[1], q))
            elif s[0] == "clip": r, d = s[1].rsplit("-", 1); n = len(walks[r][0]); film.append(("walk", r, s[2] if d == "in" else n - 1 - s[2]))
            else:
                a, b = s[1].split(">"); name = f"{a}-to-{b}"
                if name not in walks:
                    j = i
                    while ps[j]["src"][0] == "own": j += 1              # picture j is the first one that stands at b
                    walks[name] = ([{a_: ps[f][a_] for a_ in "xyhp"} for f in range(i - 1, j + 1)], a, b); start = i - 1
                film.append(("walk", name, i - start))
            run = s[1] if s[0] == "at" else None
    return wide, walks, film

# ------------------------------------------------------------------ rendering (needs Blender's Python)
def render(key, blend, out):
    import render as R
    wide, walks, _ = plan(key); os.makedirs(out, exist_ok=True); scn, co = R.setup(blend, True); s = scn.cycles.samples; ex = scn.view_settings.exposure; scn.render.resolution_x, scn.render.resolution_y = WIDTH, HEIGHT; only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
    todo = [(n, i, p) for n, (ps, _, _) in walks.items() if not only or n in only for i, p in enumerate(ps) if 0 < i < len(ps) - 1 and not os.path.exists(f"{out}/{n}/{i:04d}.jpg")]
    share = os.environ.get("SHARE")                                  # a folder: several processes share the work, each one takes the next picture that nobody has taken. Quickest: one process per processor core, tied to it (taskset)
    def mine(name):
        if not share: return True
        try: os.close(os.open(f"{share}/{name}", os.O_CREAT | os.O_EXCL)); return True
        except FileExistsError: return False
    for n, ps in wide.items():
        f = f"{out}/{n}.png"
        if os.path.exists(f) or not mine(n): continue
        a0, a1, *_ = R.pano_box(ps, WIDTH, HEIGHT); assert a1 - a0 < 359, f"{n}: the camera turns too far around ({a1 - a0:.0f} degrees with the picture width)"
        scn.view_settings.exposure = ex + W.exposure(key, ps[0]["x"]); scn.cycles.samples = int(os.environ.get("PANO_SAMPLES", 64)); R.pano(scn, co, ps, WIDTH, f); scn.cycles.samples = s
    scn.render.image_settings.file_format = "JPEG"; scn.render.image_settings.quality = 100      # colour in full resolution; quicker and smaller than PNG, the film codec sees no difference
    t0 = time.time(); said = 0; print(f"{len(todo)} pictures to render", flush=True)
    for k, (n, i, p) in enumerate(todo):
        if not mine(f"{n}_{i}"): continue
        os.makedirs(f"{out}/{n}", exist_ok=True); f = f"{out}/{n}/{i:04d}.jpg"; R.place(co, p); scn.view_settings.exposure = ex + W.exposure(key, p["x"]); scn.render.filepath = f + ".part.jpg"; R.bpy.ops.render.render(write_still=True); os.replace(f + ".part.jpg", f)
        if k - said > 48 or k == len(todo) - 1: said = k; t = time.time() - t0; print(f"{k + 1}/{len(todo)}  {n}  {t / (k + 1):.1f} s each, {(len(todo) - k - 1) * t / (k + 1) / 60:.0f} min to go", flush=True)
    print("RENDER DONE", flush=True)

def holes(key, blend):
    """surfaces that bake.py did not see all share one texel in the last corner of the light picture: make it pink and look for pink in small pictures of every place"""
    import render as R, cv2
    scn, co = R.setup(blend, True); im = next(i for i in R.bpy.data.images if i.name.startswith("light")); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); a[-6:, -6:, :3] = (6, 0, 6)      # strong enough to be pink when seen directly, too weak to show in the soft shine of wood
    n = R.bpy.data.images.new("holes", w, h, float_buffer=True); n.colorspace_settings.name = "Non-Color"; n.pixels.foreach_set(a.ravel())
    for m in R.bpy.data.materials:
        for x in (m.node_tree.nodes if m.node_tree else ()):
            if x.type == "TEX_IMAGE" and x.image == im: x.image = n
    scn.view_settings.view_transform = "Standard"; scn.view_settings.look = "None"; scn.cycles.samples = 2; scn.cycles.max_bounces = 0; scn.render.resolution_x, scn.render.resolution_y = 384, 216; wide, walks, _ = plan(key); poses = []; bad = 0; f = R.bpy.app.tempdir + "h.png"; t = time.time(); worst = (0, None)
    for n_, ps in wide.items(): hs = [p["h"] for p in ps]; poses += [(n_, dict(ps[0], h=v)) for v in np.arange(min(hs), max(hs) + 30, 30)]
    for n_, (ps, _, _) in walks.items(): poses += [(n_, p) for p in ps[4::9]]
    for n_, p in poses:
        R.place(co, p); scn.render.filepath = f; R.bpy.ops.render.render(write_still=True); c = cv2.imread(f).astype(int); k = ((c[..., 2] > 200) & (c[..., 0] > 200) & (c[..., 1] < 90)).mean()
        if k > 0.0002: bad += 1; print(f"  {n_}: {k * 100:.2f} % without light at x {p['x']:.1f} y {p['y']:.1f} direction {p['h'] % 360:.0f}")
        if k > worst[0]: worst = (k, p); cv2.imwrite("holes.png", c.astype(np.uint8))
    print(f"{len(poses)} pictures, {time.time() - t:.0f} s:", "LIGHT OK, no holes" if not bad else f"HOLES in {bad} pictures, the worst one is in holes.png")

# ------------------------------------------------------------------ putting the frames together
G = {}
def load(key, src):
    import cv2, render as R
    cv2.setNumThreads(1); wide, walks, film = plan(key); G.update(cv2=cv2, R=R, src=src, wide=wide, walks=walks, film=film, img={}, box={n: R.pano_box(ps, WIDTH, HEIGHT) for n, ps in wide.items()}, rays={}, open=W.TOURS[key].get("shutter", 0.0), loop={n: len(W.clip_loop(key, n)) for n in [W.TOURS[key]["hub"]["id"], *W.TOURS[key]["rooms"]]})
def cut(n, p, turn=0.0):
    """the frame that a camera at this standing point would take, out of the wide picture. turn: how far it turns from one frame to the next (degrees); with a film shutter (shutter.py) that makes the frame a little soft"""
    cv2, R = G["cv2"], G["R"]; far = abs(turn) * G["open"] * WIDTH / 66
    if far > 0.6: k = math.ceil(far / 1.8) | 1; return np.clip(sum(cut(n, dict(p, h=p["h"] + ((j + 0.5) / k - 0.5) * G["open"] * turn)).astype(np.float32) for j in range(k)) / k + 0.5, 0, 255).astype(np.uint8)
    if n not in G["img"]: G["img"][n] = cv2.imread(f"{G['src']}/{n}.png")
    src = G["img"][n]; k = round(p["p"], 4); a0, a1, e0, e1 = G["box"][n]; H, W_ = src.shape[:2]
    if k not in G["rays"]:
        if len(G["rays"]) > 3: G["rays"].clear()
        a, e = R.frame_rays(WIDTH, HEIGHT, 0.0, k); G["rays"][k] = np.degrees(a).astype(np.float32), np.degrees(e).astype(np.float32)
    a, e = G["rays"][k]; h = p["h"] + 360 * round(((a0 + a1) / 2 - p["h"]) / 360); u = (a + h - a0) / (a1 - a0) * W_ - 0.5; v = (e1 - e) / (e1 - e0) * H - 0.5
    return np.clip(cv2.remap(src, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), 0, 255)
def step(name, i):
    """frame i of a walk. Its first and last frames fade out of / into the wide picture, so the grain does not jump"""
    ps, a, b = G["walks"][name]; n = len(ps) - 1
    if i == 0: return cut(a, ps[0], ps[1]["h"] - ps[0]["h"])
    if i == n: return cut(b, ps[n], ps[n]["h"] - ps[n - 1]["h"])
    f = G["cv2"].imread(f"{G['src']}/{name}/{i:04d}.jpg"); assert f is not None, f"{name}/{i:04d}.jpg is missing"
    for pt, k in ((a, i), (b, n - i)):
        if k < SOFT: q = k / SOFT; f = np.clip(cut(pt, ps[i]) * (1 - q) + f * q + 0.5, 0, 255).astype(np.uint8)
    if G["open"]: import shutter; z = G["cv2"].imread(f"{G['src']}/{name}/{i:04d}.z.png", G["cv2"].IMREAD_UNCHANGED); assert z is not None, f"{name}/{i:04d}.z.png is missing (shutter.py)"; f = shutter.expose(f, z, ps[i - 1], ps[i], ps[i + 1], G["open"])
    return f
def frame(job):
    what, name, i = job
    if what == "loop": ps = G["wide"][name][:G["loop"][name]]; return cut(name, ps[i], (ps[(i + 1) % len(ps)]["h"] - ps[i - 1]["h"]) / 2)      # a loop is a closed circle
    if what == "walk": return step(name, i)
    F = G["film"]; k, n, x = F[i]
    if k != "wide": return step(n, x)
    hs = [F[j][2]["h"] for j in (i - 1, i, i + 1) if 0 <= j < len(F) and F[j][:2] == (k, n)]; return cut(n, x, (hs[-1] - hs[0]) / max(1, len(hs) - 1))

small = lambda f: G["cv2"].resize(f, (HEIGHT * 2 // 3 * 16 // 9, HEIGHT * 2 // 3), interpolation=G["cv2"].INTER_AREA)
def room(f, n): return np.memmap(f, np.uint8, "r+" if os.path.exists(f) and os.path.getsize(f) == n * HEIGHT * WIDTH * 3 else "w+", shape=(n, HEIGHT, WIDTH, 3))
def fill(job):
    """one frame, written straight into the file that holds all frames of a clip (12 seconds are 2 GB: too much to keep in memory)"""
    f, n, i, j = job; room(f, n)[i] = frame(j)

def encoder(dst, w, h, crf, n, kind):
    """bt709 colours, as every browser expects of HD video. kind: clip, loop or film. The three pictures at a joint are stored almost without loss, so nothing jumps there. Settings for fine, moving detail (leaves, wire mesh); clips are always played from the start: one key frame"""
    a = 24 if h > 720 else 25; b = 22 if h > 720 else 21 if kind == "clip" else 23; keys = "infinite" if kind != "film" else next(k for k in (250, 240, 230) if (n - 1) % k > 30)      # no new key frame right at the end of the film
    x = f"zones=0,2,{f'q={a}' if kind == 'clip' else 'b=1.5'}/{n - 3},{n - 1},q={b}:aq-mode=3:psy-rd=0.4,0:deblock=0,0:ref={4 if h > 720 else 5}:keyint={keys}:scenecut=0"
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "30", "-i", "-", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int", "-c:v", "libx264", "-preset", "slow" if h > 720 else "veryslow", "-crf", f"{crf:.1f}",
                             "-pix_fmt", "yuv420p", "-profile:v", "high", "-x264-params", x, "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
def first(path):
    """the first picture of a finished clip, as a browser shows it"""
    h = int(path.split("/")[-2]); r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int+full_chroma_inp", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, check=True).stdout; return np.frombuffer(r, np.uint8).reshape(h, h * 16 // 9, 3)
def mixed(f, e, q): return np.clip(f * q + e * (1 - q) + 0.5, 0, 255).astype(np.uint8)
def write(dst, frames, a, b, crf):
    """a = the picture that the clip before it ends with, b = the picture that the next clip starts with (both read back from the finished files). The clip comes out of a and runs into b"""
    h = int(dst.split("/")[-2]); n = len(frames); p = encoder(dst, h * 16 // 9, h, crf, n, "loop" if dst.endswith("-loop.mp4") else "clip")
    for i, f in enumerate(frames):
        if h < HEIGHT: f = small(f)
        for e, k in ((a, i), (b, n - 1 - i)):
            if e is not None and k < 5: f = mixed(f, e, (0.0, 0.0, 0.0, 0.35, 0.7)[k])      # the camera stands still here
        p.stdin.write(np.ascontiguousarray(f))
    p.stdin.close(); assert p.wait() == 0; return os.path.getsize(dst)
def encode(dst, frames, a, b, limit, crf, best):
    """the best quality that stays below the size limit (bytes). best: finer than this is of no use"""
    seen = {}
    while len(seen) < 8:
        crf = round(max(best, crf), 1)
        if crf in seen: crf += 0.1
        s = write(dst, frames, a, b, crf); seen[round(crf, 1)] = s
        if s <= limit and (crf <= best or s > 0.94 * limit): return s, crf
        t = math.log2(0.975 * limit); near = sorted(seen.items(), key=lambda q: abs(math.log2(q[1]) - t))[:2]; k = (math.log2(near[1][1]) - math.log2(near[0][1])) / (near[1][0] - near[0][0]) if len(near) > 1 else -0.2; crf = near[0][0] + (t - math.log2(near[0][1])) / min(k, -0.08)
    crf = min(c for c, s in seen.items() if s <= limit); return write(dst, frames, a, b, crf), crf

def build(key, src, out):
    from multiprocessing import Pool
    from PIL import Image
    load(key, src); T = W.TOURS[key]; hub = T["hub"]["id"]; rooms = list(T["rooms"]); only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None; info = {}; [os.makedirs(f"{out}/{d}", exist_ok=True) for d in ("1080", "720", "still")]; t0 = time.time(); want = lambda c: not only or c in only
    SIZES = {"1080": (T.get("mb", (2.9, 0.98))[0] * 1e6, 20.5), "720": (T.get("mb", (2.9, 0.98))[1] * 1e6, 21.5)}; guess = {d: 26.0 + 6 * (d == "720") if "mb" in T else q for d, (_, q) in SIZES.items()}; raw = lambda n: f"{src}/_{n}.raw"
    def done(name, n, r):
        info[name] = dict(seconds=round(n / 30, 2), kb1080=round(r["1080"][0] / 1000), kb720=round(r["720"][0] / 1000)); print(f"  {name:16s} {n / 30:5.1f} s   1080p {r['1080'][0] / 1e6:4.2f} MB (crf {r['1080'][1]:.1f})   720p {r['720'][0] / 1e6:4.2f} MB ({r['720'][1]:.1f})   {(time.time() - t0) / 60:.0f} min", flush=True)
    with Pool(4, load, (key, src)) as pool:
        for r in [hub] + rooms:                                         # the loops first: every other clip starts and ends with the first picture of one of them
            name = f"{r}-loop"
            if not want(name): continue
            n = len(W.clip_loop(key, r)); big = room(raw(name), n); pool.map(fill, [(raw(name), n, i, ("loop", r, i)) for i in range(n)], 4); res = {}
            for d, (limit, best) in SIZES.items():
                f = f"{out}/{d}/{name}.mp4"; s, crf = encode(f, big, None, None, limit, guess[d], best)
                while True:                                            # again with its own first picture at the end
                    s = write(f, big, None, first(f), crf)
                    if s <= limit: break
                    crf += 0.3
                res[d] = s, crf
            done(name, n, res); im = Image.fromarray(big[0][..., ::-1]).resize((1600, 900), Image.LANCZOS); im.save(f"{out}/still/{r}.webp", quality=80, method=6); info[name]["still"] = round(os.path.getsize(f"{out}/still/{r}.webp") / 1000); del big; os.remove(raw(name))
        film = G["film"] if G["film"] and want("tour") else []; walks = [w for w in G["walks"] if film or any(want(f"{w}-{k}") for k in ("in", "out"))]; big = {}
        for w in walks:
            n = len(G["walks"][w][0]); old = os.environ.get("KEEP") and os.path.exists(raw(w)) and os.path.getsize(raw(w)) == n * HEIGHT * WIDTH * 3; big[w] = room(raw(w), n)      # KEEP: the finished pictures of the walks stay and are used again
            if not old: pool.map(fill, [(raw(w), n, i, ("walk", w, i)) for i in range(n)], 4)
        print(f"  pictures of the walks ready, {(time.time() - t0) / 60:.0f} min", flush=True)
        for r in rooms:
            for name, frames, ends in ((f"{r}-in", lambda: big[r], (hub, r)), (f"{r}-out", lambda: big[r][::-1], (r, hub))):
                if want(name): done(name, len(frames()), {d: encode(f"{out}/{d}/{name}.mp4", frames(), *(first(f"{out}/{d}/{e}-loop.mp4") for e in ends), limit, guess[d], best) for d, (limit, best) in SIZES.items()})
        if film:
            n = len(film); q = T.get("film_crf", (22.5, 24.5)); e = {"1080": encoder(f"{out}/1080/tour.mp4", WIDTH, HEIGHT, q[0], n, "film"), "720": encoder(f"{out}/720/tour.mp4", HEIGHT * 2 // 3 * 16 // 9, HEIGHT * 2 // 3, q[1], n, "film")}; end = {d: first(f"{out}/{d}/{hub}-loop.mp4") for d in e}
            for k in range(0, n, 40):
                part = range(k, min(n, k + 40)); wide = dict(zip([i for i in part if film[i][0] == "wide"], pool.map(frame, [("film", None, i) for i in part if film[i][0] == "wide"], 2)))
                for i in part:
                    f = wide[i] if i in wide else big[film[i][1]][film[i][2]]
                    for d, p in e.items(): g = f if d == "1080" else small(f); left = n - 1 - i; p.stdin.write(np.ascontiguousarray(mixed(g, end[d], max(0, left - 2) / FADE) if left < FADE + 2 else g))      # soft end on the first picture of the hub loop
            for p in e.values(): p.stdin.close(); assert p.wait() == 0
            a, b = (os.path.getsize(f"{out}/{d}/tour.mp4") for d in ("1080", "720")); info["tour"] = dict(seconds=round(n / 30, 2), kb1080=round(a / 1000), kb720=round(b / 1000)); print(f"  {'tour':16s} {n / 30:5.1f} s   1080p {a / 1e6:4.2f} MB   720p {b / 1e6:4.2f} MB   {(time.time() - t0) / 60:.0f} min", flush=True)
    if not os.environ.get("KEEP"): big.clear(); [os.path.exists(raw(w)) and os.remove(raw(w)) for w in walks]
    f = f"{out}/tour.json"; old = json.load(open(f)) if os.path.exists(f) else {}; json.dump(dict(ids=[hub] + rooms, stops=stops(key), clips={**old.get("clips", {}), **info}), open(f, "w"), indent=1); return check(key, out)

def stops(key):
    """seconds in the film at which each room is on screen: stage 0 = hub"""
    T = W.TOURS[key]
    if not T.get("film"): return []
    ids = [T["hub"]["id"]] + list(T["rooms"]); r = []; end = next(f1 for what, n, f0, f1 in W.film(key)[1] if what == "at" and n == ids[0])
    r.append(dict(stage=0, **{"from": 0, "to": round(end / 30, 2)}))
    for what, n, f0, f1 in W.film(key)[1]:
        if what == "at" and n in ids[1:]:
            if r[-1]["stage"] == ids.index(n): r[-1]["to"] = round(f1 / 30, 2)
            else: r.append(dict(stage=ids.index(n), **{"from": round(f0 / 30, 2), "to": round(f1 / 30, 2)}))
    return r

# ------------------------------------------------------------------ comparison of the finished files
def ends(path):
    """first and last picture of a clip, the usual difference from one picture to the next in its middle, and the largest one"""
    import cv2
    c = cv2.VideoCapture(path); first = prev = None; d = []
    while True:
        ok, f = c.read()
        if not ok: break
        if first is None: first = f
        else: d.append(float(np.abs(f[::4, ::4].astype(int) - prev[::4, ::4]).mean()))
        prev = f
    assert abs(c.get(cv2.CAP_PROP_FPS) - 30) < 0.01, path; return first, prev, float(np.median(d)), max(d), len(d) + 1
def check(key, out):
    from multiprocessing import Pool
    T = W.TOURS[key]; hub = T["hub"]["id"]; rooms = list(T["rooms"]); bad = 0
    for size in ("1080", "720"):
        names = [n for n in [f"{hub}-loop"] + [f"{r}-{k}" for r in rooms for k in ("in", "loop", "out")] + ["tour"] if os.path.exists(f"{out}/{size}/{n}.mp4")]
        with Pool(4) as p: F = dict(zip(names, p.map(ends, [f"{out}/{size}/{n}.mp4" for n in names], 1)))
        J = [(f"{r}-in", f"{r}-loop") for r in rooms] + [(f"{r}-out", f"{hub}-loop") for r in rooms] + [(f"{r}-out", f"{q}-in") for r in rooms for q in rooms] + [("tour", f"{hub}-loop")] + [(n, n) for n in names if n.endswith("-loop")]; low = 99; num = 0; print(f"joints of the {size}p files:")
        for a, b in J:
            if a not in F or b not in F: continue
            num += 1; x, y = F[a][1].astype(float), F[b][0].astype(float); m = np.abs(x - y).mean(); p = 10 * np.log10(255 ** 2 / max(1e-9, ((x - y) ** 2).mean())); low = min(low, p); ok = p > 36 or (a == b and m <= F[a][3]); bad += not ok
            if not ok or a == b or b.endswith("-loop"): print(f"  {a:>16s} -> {b:16s} {p:5.1f} dB   difference {m:4.2f} of 255" + (f"   (largest step inside the loop {F[a][3]:.2f})" if a == b else "") + ("" if ok else "   <-- NOT OK"))
        print(f"  {num} joints compared, the weakest one {low:.1f} dB (from about 36 dB on nobody can see a difference)")
    print("JOINTS OK" if not bad else f"JOINT PROBLEMS: {bad}"); return bad

if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "render": render(*a)
    if sys.argv[1] == "holes": holes(*a)
    if sys.argv[1] == "build": sys.exit(build(*a))
    if sys.argv[1] == "check": sys.exit(check(*a))
