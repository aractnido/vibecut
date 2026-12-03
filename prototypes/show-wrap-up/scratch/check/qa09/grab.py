import json,subprocess,os,sys
from concurrent.futures import ThreadPoolExecutor
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\09-Sweet Caroline.mp4"
O=r"$VIBECUT_SHOW_ROOT\_derived\check\qa09"
A=json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\lyric_annotations\09.json"))
ts=set()
for l in A['lines']:
    t=float(l['t']); te=float(l['cfg']['text_exit']); ex=float(l['exit'])
    for x in (t+0.1,(t+te)/2,te-0.1,te+0.2,ex-0.1,ex+0.2): ts.add(round(x,2))
cuts=[18.533,34.3,64.967,72.467,78.8,93.3,113.3,128.867,144.867,174.467,201.433,208.9]
for c in cuts:
    for d in (-0.2,-0.04,0.04,0.2,0.5): ts.add(round(c+d,2))
for x in [1,5,10,15,66,67,68,69,70,71,202,203,204,205,206,207,208,163,166,170,224,227,230,232]: ts.add(float(x))
ts=sorted(t for t in ts if 0<=t<232.95)
def g(t):
    out=os.path.join(O,"f_%07.2f.jpg"%t)
    if os.path.exists(out): return
    subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-ss",str(t),"-i",V,"-frames:v","1","-vf",
      "scale=960:540,drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='%.2f':fontsize=28:fontcolor=yellow:borderw=2:x=8:y=8"%t,"-q:v","3",out])
with ThreadPoolExecutor(16) as ex: list(ex.map(g,ts))
print(len(ts))
