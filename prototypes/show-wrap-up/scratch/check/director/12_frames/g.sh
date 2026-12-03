# usage: g.sh cam t out [crop x0 y0 w h] 
cam=$1; t=$2; out=$3
case $cam in GoPro1) off=0;; GoPro2) off=0.251;; Nikon) off=37.439;; esac
ft=$(py -c "print(round($t-$off,3))")
vf="scale=960:-1"
[ -n "$4" ] && vf="crop=$4:$5:$6:$7,scale=960:-1"
ffmpeg -v error -y -hwaccel cuda -ss $ft -i "$VIBECUT_SHOW_ROOT/_derived/media/$cam/12-Rock you like a Hurricane.mp4" -frames:v 1 -vf "$vf" $out
