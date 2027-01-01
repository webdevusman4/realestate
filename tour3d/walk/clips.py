"""
Turns rendered material into clips.  Used by make_rough.py (and later by the final build).
Loops are cut out of one wide picture. The first and last frames of "in" are taken from the same wide pictures, so the joints are the very same picture.
"""
import sys, os; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import json, subprocess
import cv2, numpy as np
import render as R

def loop(pano, poses, w, h): return [np.clip(f, 0, 255).astype(np.uint8) for f in R.loop_frames(cv2.imread(pano), poses, w, h)]

def joined(frames, poses, pano_a, loop_a, pano_b, loop_b, n=8):
    """soft hand-over of the grain: over n frames the moving clip fades from / into the wide picture that the neighbouring loop uses"""
    h, w = frames[0].shape[:2]; out = [f.astype(np.float32) for f in frames]
    for pano, lp, idx in ((pano_a, loop_a, range(n)), (pano_b, loop_b, range(len(frames) - 1, len(frames) - 1 - n, -1))):
        a0, a1, e0, e1 = R.pano_box(lp, w, h); src = cv2.imread(pano); H, W = src.shape[:2]
        for k, i in enumerate(idx):
            a, e = R.frame_rays(w, h, poses[i]["h"], poses[i]["p"]); u = (np.degrees(a) - a0) / (a1 - a0) * W - 0.5; v = (e1 - np.degrees(e)) / (e1 - e0) * H - 0.5
            c = np.clip(cv2.remap(src, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), 0, 255); q = k / n; out[i] = c * (1 - q) + out[i] * q
    return [np.clip(f + 0.5, 0, 255).astype(np.uint8) for f in out]

def encode(frames, dst, crf=23, extra=(), fps=30):
    h, w = frames[0].shape[:2]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", *extra, dst], stdin=subprocess.PIPE)
    for f in frames: p.stdin.write(f.tobytes())
    p.stdin.close(); assert p.wait() == 0; return os.path.getsize(dst)

def read(path):
    c = cv2.VideoCapture(path); r = []
    while True:
        ok, f = c.read()
        if not ok: return r
        r.append(f)

def diff(a, b):
    """how different two frames look: PSNR in dB (above ~36 dB nobody can see it), mean difference in grey levels of 255"""
    d = np.abs(a.astype(float) - b.astype(float)); m = (d ** 2).mean(); return (99.0 if m == 0 else 10 * np.log10(255 ** 2 / m)), d.mean()

def check_joints(folder, hub, rooms):
    """every joint the player makes without a fade: last frame of one clip against the first frame of the next one, read back from the finished files"""
    F = {n: read(f"{folder}/{n}.mp4") for n in [f"{hub}-loop"] + [f"{r}-{k}" for r in rooms for k in ("in", "loop", "out")]}; bad = 0
    J = [(f"{r}-in", f"{r}-loop") for r in rooms] + [(f"{r}-out", f"{hub}-loop") for r in rooms] + [(f"{r}-out", f"{q}-in") for r in rooms for q in rooms]
    for a, b in J:
        p, m = diff(F[a][-1], F[b][0]); step = np.mean([diff(F[a][i], F[a][i + 1])[1] for i in range(len(F[a]) // 2 - 5, len(F[a]) // 2 + 5)]); bad += p < 36
        print(f"  {a:>15s} -> {b:15s} {p:5.1f} dB   mean difference {m:4.2f} of 255   (one normal step inside the clip: {step:4.1f})")
    for n in F:
        if n.endswith("-loop"):
            p, m = diff(F[n][-1], F[n][0]); q = max(diff(F[n][i], F[n][i + 1])[1] for i in range(len(F[n]) - 1)); bad += m > q
            print(f"  {n:>15s} closes on itself {p:5.1f} dB   mean difference {m:4.2f}   (largest step inside the loop: {q:4.1f})")
    print("JOINTS OK" if not bad else f"JOINT PROBLEMS: {bad}"); return bad
