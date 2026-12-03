import subprocess,sys,os,json
from concurrent.futures import ThreadPoolExecutor
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\09-Sweet Caroline.mp4"
O=r"$VIBECUT_SHOW_ROOT\_derived\check\qa09r2"
ts=set()
for t in [x*1.0 for x in range(0,233)]: ts.add(round(t,2))
for c in [18.9,34.3,64.967,72.467,78.8,93.3,113.3,129.2,144.6,174.467,201.433,208.9]:
    for d in [-0.5,-0.2,-0.07,-0.02,0.02,0.07,0.2,0.5]: ts.add(round(c+d,2))
for t in [61.5,62.0,62.5,63.0,63.5,64.0,64.5,64.9,144.81,145.0,145.3,195.9,196.3,196.6,195.5,218.3,218.6,218.0,69.5,70.5,71.5,203,205,207]: ts.add(round(t,2))
def g(t):
    p=os.path.join(O,f"f_{t:07.2f}.jpg")
    if os.path.exists(p): return
    subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-ss",str(t),"-i",V,"-frames:v","1","-vf","scale=1280:720","-q:v","3",p])
with ThreadPoolExecutor(24) as ex: list(ex.map(g,sorted(ts)))
print(len(ts))
