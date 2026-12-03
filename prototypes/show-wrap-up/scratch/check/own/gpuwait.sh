#!/bin/bash
# wait until no GPU job of any agent runs and GPU memory < 12000 MiB
while true; do
  busy=$(powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle|realesrgan' } | Measure-Object | Select-Object -ExpandProperty Count")
  mem=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
  if [ "${busy//[^0-9]/}" = "0" ] && [ "$mem" -lt 12000 ]; then sleep $((5 + RANDOM % 6)); b2=$(powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle|realesrgan' } | Measure-Object | Select-Object -ExpandProperty Count"); m2=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1); if [ "${b2//[^0-9]/}" = "0" ] && [ "$m2" -lt 12000 ]; then echo "GPU free ($m2 MiB)"; break; fi; fi
  echo "waiting: jobs=$busy mem=$mem"; sleep 30
done
