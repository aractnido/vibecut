#!/bin/bash
# render the given songs one at a time (each waits for the GPU), then make each contact sheet
for n in "$@"; do
  $VIBECUT_SHOW_ROOT/_derived/check/director/phone1_1623/render.sh $n
  py $VIBECUT_SHOW_ROOT/_derived/check/director/phone1_1623/sheet.py $n
done
