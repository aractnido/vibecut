# usage g.sh cam song_t out
cam=$1; t=$2; out=$3
case $cam in GoPro1) off=0;; GoPro2) off=0.246;; Nikon) off=-0.693;; esac
ft=$(awk "BEGIN{print $t-($off)}")
f=$(ls $VIBECUT_SHOW_ROOT/_derived/media/$cam/19-Home*.mp4)
ffmpeg -v error -hwaccel cuda -ss $ft -i "$f" -frames:v 1 -vf scale=640:-1 -y $out
