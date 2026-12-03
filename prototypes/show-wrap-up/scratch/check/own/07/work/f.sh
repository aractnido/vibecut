#!/bin/bash
# usage: f.sh outname videofile t0 time1 time2 ...  (2-column sheet from an existing file)
cd $VIBECUT_SHOW_ROOT; name=$1; file=$2; t0=$3; shift 3
W=_derived/check/own/07/work; rm -f $W/f_*.jpg; n=0
for t in "$@"; do n=$((n+1)); rel=$(py -c "print(f'{$t-$t0:.3f}')"); ffmpeg -y -v error -ss $rel -i "$file" -frames:v 1 -vf "scale=1280:720,drawtext=text='$t':x=20:y=20:fontsize=36:fontcolor=yellow:box=1:boxcolor=black@0.6" -q:v 3 $W/f_$(printf %02d $n).jpg 2>/dev/null; done
py - <<P
import glob
from PIL import Image
fs=sorted(glob.glob(r'$VIBECUT_SHOW_ROOT/_derived/check/own/07/work/f_*.jpg')); 
sh=Image.new('RGB',(2560,720*((len(fs)+1)//2)))
for j,f in enumerate(fs): sh.paste(Image.open(f),((j%2)*1280,(j//2)*720))
sh.save(r'$VIBECUT_SHOW_ROOT/_derived/check/own/07/work/sheet_$name.jpg',quality=85)
P
