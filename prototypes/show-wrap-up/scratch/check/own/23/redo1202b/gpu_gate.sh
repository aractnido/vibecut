#!/bin/sh
# wait until no python holds the GPU and memory.used < 12000 MiB (twice in a row, 20 s apart)
ok=0
while [ $ok -lt 2 ]; do
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1 | tr -d ' ')
  p=$(nvidia-smi --query-compute-apps=process_name --format=csv,noheader | grep -ci python)
  if [ "$m" -lt 12000 ] && [ "$p" -eq 0 ]; then ok=$((ok+1)); else ok=0; fi
  [ $ok -lt 2 ] && sleep 20
done
echo "gpu free $(date +%T) mem=$m"
