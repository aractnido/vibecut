#!/bin/bash
# usage: sheet.sh NAME t1 t2 ... (up to 8)  -> NAME.jpg (4 per row)
V="$VIBECUT_SHOW_ROOT/_derived/ReviewCine/01-Summer Of 69.lyrics.mp4"
D=$VIBECUT_SHOW_ROOT/_derived/check/own/01/qa
name=$1; shift
i=0; ins=()
for t in "$@"; do
  ffmpeg -v error -y -hwaccel cuda -ss $t -i "$V" -frames:v 1 -vf "scale=${SC:-640:360},drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='$t':fontsize=26:fontcolor=yellow:borderw=2:x=8:y=8" $D/f_$t.jpg &
  ins+=($D/f_$t.jpg); i=$((i+1))
done
wait
n=${#ins[@]}
args=(); for f in "${ins[@]}"; do args+=(-i $f); done
if [ $n -le 4 ]; then
  ffmpeg -v error -y "${args[@]}" -filter_complex "hstack=inputs=$n" $D/$name.jpg
else
  r2=$((n-4)); f=""
  for k in 0 1 2 3; do f="$f[$k:v]"; done; f="${f}hstack=inputs=4[a];"
  for k in $(seq 4 $((n-1))); do f="$f[$k:v]"; done
  if [ $r2 -lt 4 ]; then f="${f}hstack=inputs=$r2,pad=2560:360[b];"; else f="${f}hstack=inputs=4[b];"; fi
  f="${f}[a][b]vstack"
  ffmpeg -v error -y "${args[@]}" -filter_complex "$f" $D/$name.jpg
fi
echo $D/$name.jpg
