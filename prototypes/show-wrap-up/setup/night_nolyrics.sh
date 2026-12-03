#!/bin/bash
# Overnight 2026-11-30: no-lyrics renders (corrected GoPro1, no sway), one at a time. Log: _derived/check/night/nolyrics.log
cd $VIBECUT_SHOW_ROOT; mkdir -p _derived/check/night; LOG=_derived/check/night/nolyrics.log
for n in "$@"; do
  echo "$(date +%H:%M) start $n" >> $LOG
  py setup/render_song.py --song $n 2>&1 | tail -1 >> $LOG
  echo "$(date +%H:%M) end $n" >> $LOG
done
echo "$(date +%H:%M) BATCH DONE $*" >> $LOG
