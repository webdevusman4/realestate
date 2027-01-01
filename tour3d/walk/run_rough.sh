#!/usr/bin/env bash
# Step 1 from nothing to the review film:  PY=/path/to/python-with-bpy ./run_rough.sh WORKDIR OUTDIR
# W = width of the frames, S = samples per walking frame, L = samples of the two wide pictures. About 15 minutes on 4 CPU cores.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1" "$2"; out=$(cd "$2" && pwd); cd "$1"
PY=${PY:-python}; W=${W:-768}; S=${S:-5}; L=${L:-24}; room=bedroom-3
$PY "$here/../build_apt.py" a save a.blend
$PY "$here/render.py" prep a.blend scene.blend
$PY "$here/check_path.py" a.blend a                          # stops here if a path touches anything
$PY "$here/path.py" json a $room .
for n in lounge $room; do SAMPLES=$L $PY "$here/render.py" pano scene.blend $n.png $n.json $W; done
RES_X=$W RES_Y=$((W * 9 / 16)) SAMPLES=$S $PY "$here/render.py" poses scene.blend in in.json
SAMPLES=${T:-10} $PY "$here/topview.py" scene.blend top.png 30
$PY "$here/make_rough.py" . top.png "$out"
