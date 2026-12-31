#!/bin/bash
# All pictures of one set, one process per processor core. Can be stopped and started again: it goes on where it stopped.   PY=python-with-bpy ./render_all.sh KEY LIT.blend DIR
H=$(cd "$(dirname "$0")" && pwd); D=$(mktemp -d); mkdir -p "$3"; trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$D"' EXIT
for i in $(seq 0 $(($(nproc) - 1))); do SHARE=$D SAMPLES=${SAMPLES:-6} taskset -c $i "$PY" "$H/make_clips.py" render "$1" "$2" "$3" > "$3/log_$i.txt" 2>&1 & done
wait; grep -h "RENDER DONE\|rror" "$3"/log_*.txt
