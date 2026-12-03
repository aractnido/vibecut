#!/bin/bash
# Pilot songs (07 09 12 22) on every camera first, then the rest of every camera (finished clips are skipped)
P=$WORK/band-analysis/.venv/Scripts/python.exe
S="$VIBECUT_STAGING/scripts/extract_people_circle.py"
cd $VIBECUT_SHOW_ROOT
export VIBECUT_SHOW_ROOT=$VIBECUT_SHOW_ROOT
for c in GoPro2 Nikon Phone1 Phone2; do
  echo "=== pilot $c $(date +%H:%M)"; $P -X utf8 "$S" "_derived/scratch/pilot_src/$c" "_derived/people/$c" 2>&1 | grep -v -i warn | tail -1
done
echo "=== PILOT DONE $(date +%H:%M)"
for pair in "GoPro2:_derived/corrected/GoPro2" "Nikon:_derived/media/Nikon" "Phone1:_derived/media/Phone1" "Phone2:_derived/standard/Phone2"; do
  cam="${pair%%:*}"; dir="${pair#*:}"
  echo "=== $cam $(date +%H:%M)"; $P -X utf8 "$S" "$dir" "_derived/people/$cam" 2>&1 | grep -v -i warn | tail -1
done
echo "=== ALL CAMERAS DONE $(date +%H:%M)"
