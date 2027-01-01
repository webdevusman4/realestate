"""The page as a folder that can be put online as it is:  python page_folder.py OUT MEDIA SET...      (MEDIA holds common/ and the sets, normally page/media)
.bin files become text (base64), because some hosts only serve well-known kinds of files; walk3d.js reads both"""
import sys, os, shutil, base64, subprocess; out, media, sets = sys.argv[1], sys.argv[2], sys.argv[3:]; here = os.path.dirname(os.path.abspath(__file__))
if os.path.exists(out): raise SystemExit(out + " is there already")
shutil.copytree(here + "/page", out, ignore=shutil.ignore_patterns("media"))
for s in ["common", *sets]: shutil.copytree(f"{media}/{s}", f"{out}/media/{s}", copy_function=shutil.copyfile)
for d, _, fs in os.walk(out + "/media"):
    for f in fs:
        if f.endswith(".bin"): p = os.path.join(d, f); open(p + ".txt", "wb").write(base64.b64encode(open(p, "rb").read())); os.remove(p)
subprocess.run([sys.executable, here + "/sizes.py", out], check=True)
