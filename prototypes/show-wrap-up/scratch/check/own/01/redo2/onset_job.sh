cd $VIBECUT_SHOW_ROOT
bash _derived/check/own/gpuwait.sh >/dev/null
$WORK/band-analysis/.venv/Scripts/python.exe setup/line_onset_check.py 01 --guess _derived/check/own/01/redo2/guess.json
