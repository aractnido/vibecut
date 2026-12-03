#!/bin/sh
cd $VIBECUT_SHOW_ROOT
while :; do
  n=$(powershell -NoProfile -Command "@(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle|realesrgan' }).Count" | tr -d '\r ')
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -d '\r ')
  [ "$n" = "0" ] && [ "$m" -lt 12000 ] && break
  sleep 15
done
echo "GPU free $(date +%T)"
py setup/overlay_lyrics.py --song 14 > _derived/check/own/14/work/overlay.log 2>&1 || { echo OVERLAY_FAIL; tail -5 _derived/check/own/14/work/overlay.log; exit 1; }
echo "overlay done $(date +%T)"; tail -2 _derived/check/own/14/work/overlay.log
