cd $VIBECUT_SHOW_ROOT
GP=$WORK/band-analysis/.venv/Scripts/python.exe
bash _derived/check/own/gpuwait.sh >/dev/null; echo "== render_song $(date +%T)"; py setup/render_song.py --song 01 2>&1 | tail -3 || exit 1
bash _derived/check/own/gpuwait.sh >/dev/null; echo "== people_map $(date +%T)"; $GP setup/people_map.py 01 2>&1 | tail -2
bash _derived/check/own/gpuwait.sh >/dev/null; echo "== overlay $(date +%T)"; py setup/overlay_lyrics.py --song 01 2>&1 | tail -3
echo "== done $(date +%T)"
