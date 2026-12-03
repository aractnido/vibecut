import sys, subprocess, numpy as np
for f in sys.argv[1:]:
    r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","packet=pts_time","-of","csv=p=0",f],capture_output=True,text=True).stdout.split()
    t = np.sort(np.array([float(x) for x in r if x and x!='N/A'])); d = np.diff(t)
    print(f.split('/')[-1], len(t), f"median {np.median(d)*1000:.1f} ms  max {d.max()*1000:.1f} ms at {t[np.argmax(d)]:.2f}  min {d.min()*1000:.1f}  n>1.5x {int((d>1.5*np.median(d)).sum())}")
