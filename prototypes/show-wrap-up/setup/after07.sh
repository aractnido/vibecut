#!/bin/bash
# After the 07 render: 05 with the corrected GoPro1 (approved by the band leader after the fix), then its lyrics re-placed.
cd $VIBECUT_SHOW_ROOT
while powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { \$_.CommandLine -match 'render_song|overlay_lyrics|tilt_room' }).Count" | grep -q "[1-9]"; do sleep 20; done
py setup/render_song.py --song 05 2>&1 | tail -1
"$WORK/band-analysis/.venv/Scripts/python.exe" setup/tilt_room.py 05 2>&1 | grep -c "^line"
py setup/overlay_lyrics.py --song 05 2>&1 | tail -1
