#!/bin/bash
# Full render queue: dollhouse clips + 360 panoramas for Type A, B, C, then web packaging.
V=${V:-/tmp/claude-0/s/122797619732/scratchpad}
PY=$V/venv/bin/python
cd "$(dirname "$0")"
mkdir -p $V/frames $V/panos $V/media
declare -A R=( [a]="bed1 bed2 bed3 drawing living" [b]="bed1 bed2 drawing living" [c]="bed drawing living" )
for k in a b c; do
  SAMPLES=8 NZ=24 NL=14 $PY build_apt.py $k clips $V/frames/$k 2>&1 | grep -E "Error|Trace|clips done"
  for r in ${R[$k]}; do
    SAMPLES=32 RES_X=2400 RES_Y=1200 $PY build_apt.py $k pano $V/panos/${k}_$r.jpg $r 2>&1 | grep -E "Error|Trace|done"
  done
  echo "TYPE $k DONE $(date)"
done
$PY -I package.py $V/frames $V/panos $V/media && echo PACKAGED
echo ALLDONE
