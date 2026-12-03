#!/bin/bash
# rw.sh NN : wait for GPU memory <= 12000 MiB, then render the song (cached shots reused)
while [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -gt 12000 ]; do sleep 20; done
cd $VIBECUT_SHOW_ROOT && py setup/render_song.py --song "$1" 2>&1 | tail -5
