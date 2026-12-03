import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
BASE='$VIBECUT_SHOW_ROOT/'
plan=sys.argv[1]; out=sys.argv[2]; which=sys.argv[3] if len(sys.argv)>3 else 'mid'
shots=json.load(open(plan))
if isinstance(shots,dict): shots=shots['shots']
T='$VIBECUT_SHOW_ROOT/_derived/check/director/t11/fr/'
os.makedirs(T,exist_ok=True)
def interp(r0,r1,u): return [r0[k]+(r1[k]-r0[k])*u for k in range(4)]
def grab(a):
    s,u,tag=a
    t=s['start']+0.05+(s['end']-s['start']-0.1)*u
    r=interp(s['rect_start_px'],s['rect_end_px'],u)
    ft=t-(0 if s['camera']=='GoPro1' else -0.753)
    f=T+'%d_%s.jpg'%(s['i'],tag)
    x0,y0,x1,y1=r
    vf='crop=%d:%d:%d:%d,scale=480:270'%(x1-x0,y1-y0,x0,y0)
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss','%.3f'%ft,'-i',BASE+s['source_file'],'-frames:v','1','-vf',vf,f])
    return f
jobs=[]
tags={'mid':[(0.5,'m')],'all':[(0.0,'s'),(0.5,'m'),(1.0,'e')]}[which]
for s in shots:
    if s.get('panels'): continue
    for u,tag in tags: jobs.append((s,u,tag))
with ThreadPoolExecutor(6) as ex: list(ex.map(grab,jobs))
n=len(tags); cols=4 if n==1 else 2
per=cols*0+ (cols if n==1 else 2)
# layout: n frames per shot in a row group
cellw=480*n; cols=max(1,1920//cellw); rows=(len(shots)+cols-1)//cols
im=Image.new('RGB',(cols*cellw,rows*270))
for k,s in enumerate(shots):
    for j,(u,tag) in enumerate(tags):
        f=T+'%d_%s.jpg'%(s['i'],tag)
        if os.path.exists(f):
            a=Image.open(f); d=ImageDraw.Draw(a)
            d.rectangle([0,0,200,14],fill='black'); d.text((3,2),'%d %s %.1f %s'%(s['i'],s['subject'],s['start'],s['camera'][-1]),fill='yellow')
            im.paste(a,((k%cols)*cellw+j*480,(k//cols)*270))
im.save(out,quality=80)
print(im.size)
