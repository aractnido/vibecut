#!/bin/bash
# wait for the GPU (< 12000 MiB used for 3 checks in a row), then render one song
cd $VIBECUT_SHOW_ROOT; ok=0
while [ $ok -lt 3 ]; do m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1); if [ "$m" -lt 12000 ]; then ok=$((ok+1)); else ok=0; fi; sleep 10; done
echo "GPU free at $(date +%T), rendering $1"
py setup/render_song.py --song $1 2>&1 | tail -5
