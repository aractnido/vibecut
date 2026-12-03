#!/bin/sh
# wait until no other GPU render job runs and the GPU has < 12000 MiB used
while true; do
  busy=$(powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle' } | Measure-Object).Count" | tr -d '\r')
  mem=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -d '\r ')
  if [ "$busy" = "0" ] && [ "$mem" -lt 12000 ]; then echo "gpu free (mem $mem)"; break; fi
  echo "waiting: busy=$busy mem=$mem"; sleep 20
done
