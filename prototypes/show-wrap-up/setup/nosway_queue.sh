#!/bin/bash
# No-lyrics re-render without the held-camera sway (band leader, 2026-11-30). One song at a time. Log: nosway_status.txt
cd $VIBECUT_SHOW_ROOT
LOG=_derived/overnight/nosway_status.txt
busy() { powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics' }).Count" | tr -d '\r'; }
while [ "$(busy)" != "" ] && [ "$(busy)" != "0" ]; do sleep 30; done
for n in 10 11 13 14 16 17 18 19 20 21 22 23 12; do
  echo "$(date +%H:%M) start $n" >> $LOG
  py setup/render_song.py --song $n 2>&1 | tail -1 >> $LOG
  echo "$(date +%H:%M) end $n (exit ${PIPESTATUS[0]})" >> $LOG
done
echo "$(date +%H:%M) QUEUE DONE" >> $LOG
