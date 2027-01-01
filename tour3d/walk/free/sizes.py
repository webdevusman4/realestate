"""Size of every file of the free walk, for the progress bar and the MB on the button:  python sizes.py PAGE"""
import sys, os, json; root = sys.argv[1]; r = {}
for d, _, fs in os.walk(root + "/media"):
    for f in sorted(fs):
        if f != "files.json": p = os.path.join(d, f); r[os.path.relpath(p, root)] = os.path.getsize(p)
json.dump(dict(sorted(r.items())), open(root + "/media/files.json", "w"), indent=0); print(len(r), "files", round(sum(r.values()) / 1e6, 1), "MB")
