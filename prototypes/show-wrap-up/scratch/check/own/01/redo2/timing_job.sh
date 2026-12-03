#!/bin/bash
# 01 redo2: RoFormer vocal stem -> machine timing -> anchor method. One GPU job at a time (shared gate).
cd $VIBECUT_SHOW_ROOT
GP=$WORK/band-analysis/.venv/Scripts/python.exe
bash _derived/check/own/gpuwait.sh
echo "== roformer $(date +%T)"; $GP setup/roformer_stem.py 01 || exit 1
bash _derived/check/own/gpuwait.sh
echo "== song_timing $(date +%T)"; $GP setup/song_timing.py 01 || exit 1
cp metadata/timing/01.json metadata/timing/01.machine.json
bash _derived/check/own/gpuwait.sh
echo "== anchor_confirm $(date +%T)"; $GP setup/anchor_confirm.py 01
echo "== done $(date +%T)"
