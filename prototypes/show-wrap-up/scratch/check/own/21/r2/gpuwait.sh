#!/bin/bash
# wait until no python runs on the GPU and memory.used < 12000 MiB
while true; do
  m=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
  py=$(nvidia-smi --query-compute-apps=process_name --format=csv,noheader | grep -ci python)
  if [ "$m" -lt 12000 ] && [ "$py" -eq 0 ]; then break; fi
  echo "gpu busy ($m MiB, $py python) $(date +%T)"; sleep 30
done
