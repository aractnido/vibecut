# r.sh cam t out x0 y0 x1 y1
cam=$1; t=$2; out=$3; x0=$4; y0=$5; x1=$6; y1=$7
case $cam in GoPro1) off=0;; GoPro2) off=0.251;; Nikon) off=37.439;; esac
ft=$(py -c "print(round($t-$off,3))")
ffmpeg -v error -y -hwaccel cuda -ss $ft -i "$VIBECUT_SHOW_ROOT/_derived/media/$cam/12-Rock you like a Hurricane.mp4" -frames:v 1 -vf "crop=$((x1-x0)):$((y1-y0)):$x0:$y0,scale=800:-2,setsar=1" $out
