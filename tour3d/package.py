"""
Turn rendered frames into web media.  python package.py FRAMES_ROOT PANO_ROOT OUT_MEDIA
 FRAMES_ROOT/<type>/<room|overview>/{in_NNN.jpg, loop_NNN.jpg}
 PANO_ROOT/<type>_<room>.jpg
 OUT/<type>/{poster.jpg, overview-loop.mp4, <room>-in.mp4, <room>-out.mp4, <room>-loop.mp4, <room>-360.jpg}  (+ -480 variants)
"""
import sys, os, subprocess, shutil, glob
fr, pr, out = sys.argv[1:4]

def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)

def enc(args_in, dst, vf="", crf=27):
    base = ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]
    ff(*args_in, *( ["-vf", vf] if vf else []), *base, dst)

for t in sorted(os.listdir(fr)):
    o = os.path.join(out, t); os.makedirs(o, exist_ok=True)
    for name in sorted(os.listdir(os.path.join(fr, t))):
        d = os.path.join(fr, t, name)
        for h, suffix in ((720, ""), (480, "-480")):
            sc = f"scale=-2:{h}:flags=lanczos" if h != 720 else ""
            if name == "overview":
                enc_loop = lambda dst: ff("-framerate", "15", "-i", f"{d}/loop_%03d.jpg", "-filter_complex",
                                          f"[0:v]split[a][b];[b]reverse,trim=start_frame=1:end_frame={len(glob.glob(d+'/loop_*.jpg'))-1},setpts=PTS-STARTPTS[r];[a][r]concat=n=2:v=1[v]" + (f";[v]{sc}[w]" if sc else ""),
                                          "-map", "[w]" if sc else "[v]", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", dst)
                enc_loop(f"{o}/overview-loop{suffix}.mp4")
                if not suffix: shutil.copy(f"{d}/loop_000.jpg", f"{o}/poster.jpg")
                continue
            if not suffix:  # still of the room view (used when reduced motion is on)
                last = sorted(glob.glob(f"{d}/in_*.jpg"))[-1]; shutil.copy(last, f"{o}/{name}.jpg")
            enc(["-framerate", "30", "-i", f"{d}/in_%03d.jpg"], f"{o}/{name}-in{suffix}.mp4", sc)
            enc(["-framerate", "30", "-i", f"{d}/in_%03d.jpg"], f"{o}/{name}-out{suffix}.mp4", ("reverse," + sc).rstrip(","))
            n = len(glob.glob(d + "/loop_*.jpg"))
            ff("-framerate", "15", "-i", f"{d}/loop_%03d.jpg", "-filter_complex",
               f"[0:v]split[a][b];[b]reverse,trim=start_frame=1:end_frame={n-1},setpts=PTS-STARTPTS[r];[a][r]concat=n=2:v=1[v]" + (f";[v]{sc}[w]" if sc else ""),
               "-map", "[w]" if sc else "[v]", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", f"{o}/{name}-loop{suffix}.mp4")
    for p in glob.glob(f"{pr}/{t}_*.jpg"):
        room = os.path.basename(p)[len(t) + 1:-4]
        ff("-i", p, "-q:v", "3", f"{o}/{room}-360.jpg")
print("packaged")
