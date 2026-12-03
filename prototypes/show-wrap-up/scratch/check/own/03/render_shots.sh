cd $VIBECUT_SHOW_ROOT
PY=$GPU_PYTHON
for r in "$@"; do i=${r%%:*}; tt=${r#*:}; t0=${tt%%-*}; t1=${tt#*-}
  $PY setup/render_03.py --plan _derived/check/director/03-plan.v5.json --vhs 0 --new-fps 30 --t0 $t0 --t1 $t1 --out "$VIBECUT_SHOW_ROOT/_derived/check/own/03/seg/s$i.mp4" 2>&1 | tail -1
done
