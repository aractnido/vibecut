#!/bin/bash
# Movement signals for every camera (GPU, one camera at a time so the GPU isn't oversubscribed)
P=$WORK/band-analysis/.venv/Scripts/python.exe
S="$VIBECUT_STAGING/scripts/extract_people_circle.py"
cd $VIBECUT_SHOW_ROOT
export VIBECUT_SHOW_ROOT=$VIBECUT_SHOW_ROOT
for pair in "GoPro1:_derived/corrected/GoPro1" "GoPro2:_derived/corrected/GoPro2" "Nikon:_derived/media/Nikon" "Phone1:_derived/media/Phone1" "Phone2:_derived/standard/Phone2"; do
  cam="${pair%%:*}"; dir="${pair#*:}"
  echo "=== $cam $(date +%H:%M)"
  $P -X utf8 "$S" "$dir" "_derived/people/$cam" 2>&1 | grep -v -i warn | tail -2
done
echo "=== ALL CAMERAS DONE $(date +%H:%M)"
