#!/bin/bash
# Overnight 2026-11-30: forced alignment for every song that gets a lyrics version. Log: _derived/check/night/fa.log
cd $VIBECUT_SHOW_ROOT; LOG=_derived/check/night/fa.log
for n in "$@"; do echo "== $n $(date +%H:%M)" >> $LOG; py setup/fa_song.py $n 2>&1 | tail -2 >> $LOG; done
echo "FA DONE $(date +%H:%M)" >> $LOG
