# prints "free" when no render-type python runs and GPU memory < 12000 MiB, else "busy procs=N mem=M"
$n = (Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -match 'render_song|overlay_lyrics|people_map|song_timing|retitle' } | Measure-Object).Count
$m = [int]((nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1).Trim())
if ($n -eq 0 -and $m -lt 12000) { "free procs=$n mem=$m" } else { "busy procs=$n mem=$m" }
