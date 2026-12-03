#!/bin/sh
cd $VIBECUT_SHOW_ROOT
while :; do
  n=$(powershell -NoProfile -Command "@(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle|realesrgan' }).Count" | tr -d '\r ')
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -d '\r ')
  [ "$n" = "0" ] && [ "$m" -lt 12000 ] && break
  sleep 15
done
echo "GPU free $(date +%T)"
py setup/render_song.py --song 14 > _derived/check/own/14/work/render.log 2>&1 || { echo RENDER_FAIL; exit 1; }
echo "render done $(date +%T)"
$GPU_PYTHON setup/people_map.py 14 > _derived/check/own/14/work/pm.log 2>&1 || { echo PM_FAIL; exit 1; }
echo "people_map done $(date +%T)"
