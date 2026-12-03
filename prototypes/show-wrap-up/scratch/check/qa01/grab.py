import json,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\01-Summer Of 69.mp4"
O=r"$VIBECUT_SHOW_ROOT\_derived\check\qa01"
ts=set()
lyr=json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\lyrics\01.json"))
ann=json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\lyric_annotations\01.json"))
words={}
for b in lyr['blocks']:
  for l in b['lines']:
    for w in l['words']: words.setdefault(l['start'],[]).append(w['start'])
for a in ann['lines'][1:]:
  t=a['t'];e=a['exit']
  ts.update([t+0.1,(t+e)/2,e-0.1,e+0.2])
  for ws in words.get(t,[]): ts.add(ws+0.1)
for c in [6.133,34.267,59.733,87.4,114.967,142.533,172.3,186.1,211.533]:
  ts.update([c-0.07,c+0.04,c+0.1])
for s in [6.34,9.9,22.22,36.01,49.84,60.16,77.43,87.79,105.01,118.83,134.33,160.25,168.87,205.04,213.74,220.66,225.12,225.42,226.1,227.8,230.6,230.75]:
  ts.update([s+0.05,s+0.4])
ts.update([171.8+0.5*i for i in range(32)])
ts.update([120.6,121.5,122.3,124.1,128,131,141.4,142.4,142.6,190,195,200,208,212,212.5,216])
ts=sorted(round(t,2) for t in ts if 0<=t<232)
def g(t):
  p=os.path.join(O,f"f{t:07.2f}.jpg")
  if os.path.exists(p): return
  subprocess.run(["ffmpeg","-n","-v","error","-hwaccel","cuda","-ss",str(t),"-i",V,"-frames:v","1","-vf",f"scale=1280:720,drawtext=fontfile='C\\:/Windows/Fonts/segoeuib.ttf':text='{t:.2f}':fontsize=28:fontcolor=yellow:borderw=2:x=1180:y=8","-q:v","3",p],stdin=subprocess.DEVNULL)
with ThreadPoolExecutor(10) as ex: list(ex.map(g,ts))
print(len(ts))
