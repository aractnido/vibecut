#!/bin/bash
# usage: t.sh name t0 t1 time1 time2 ...   (waits for the GPU, renders the stretch, makes a 2-column sheet of the given times)
cd $VIBECUT_SHOW_ROOT; name=$1; t0=$2; t1=$3; shift 3
for i in $(seq 1 90); do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1); [ "$m" -lt 12000 ] && break; echo "gpu busy $m"; powershell -c "Start-Sleep 20" ; done
py setup/overlay_lyrics.py --song 07 --t0 $t0 --t1 $t1 --out $VIBECUT_SHOW_ROOT/_derived/check/own/07/test_$name.mp4 2>&1 | tail -4
W=_derived/check/own/07/work; rm -f $W/f_*.jpg; n=0
for t in "$@"; do n=$((n+1)); rel=$(py -c "print(f'{$t-$t0:.3f}')"); ffmpeg -y -v error -ss $rel -i _derived/check/own/07/test_$name.mp4 -frames:v 1 -vf "scale=1280:720,drawtext=text='$t':x=20:y=20:fontsize=36:fontcolor=yellow:box=1:boxcolor=black@0.6" -q:v 3 $W/f_$(printf %02d $n).jpg; done
py - <<P
import glob
from PIL import Image
fs=sorted(glob.glob(r'$VIBECUT_SHOW_ROOT/_derived/check/own/07/work/f_*.jpg')); 
sh=Image.new('RGB',(2560,720*((len(fs)+1)//2)))
for j,f in enumerate(fs): sh.paste(Image.open(f),((j%2)*1280,(j//2)*720))
sh.save(r'$VIBECUT_SHOW_ROOT/_derived/check/own/07/work/sheet_$name.jpg',quality=85)
P
