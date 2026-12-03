import math, subprocess, numpy as np
from PIL import Image
R="$VIBECUT_SHOW_ROOT"
r0=[874,552,2748,1606]; r1=[1057,655,2565,1502]; a,b=19.34,25.1
def crop(t):
    u=(t-a)/(b-a); w0,w1=r0[2]-r0[0],r1[2]-r1[0]; w=math.exp(math.log(w0)+(math.log(w1)-math.log(w0))*u); e=u*u*(3-2*u)
    cx=(r0[0]+r0[2])/2+((r1[0]+r1[2])/2-(r0[0]+r0[2])/2)*e; cy=(r0[1]+r0[3])/2+((r1[1]+r1[3])/2-(r0[1]+r0[3])/2)*e
    w=min(w,3342,1880*2560/1440); h=w*1440/2560; return min(max(cx-w/2,0),3342-w),min(max(cy-h/2,0),1880-h),w
def frame(path,t,W,H):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",path,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw,np.uint8).reshape(H,W,3)
for t in (20.0, 24.5):
    x,y,w=crop(t); h=w*1440/2560
    g=Image.fromarray(frame(R+"/_derived/media/GoPro1/14-Come As You Are.mp4",t,3342,1880)).crop((x,y,x+w,y+h)).resize((1280,720))
    v=Image.fromarray(frame(R+"/_derived/ReviewCine-nolyrics/14-Come As You Are.mp4",t-1.0,2560,1440)).resize((1280,720))
    A=np.asarray(g,np.float32);B=np.asarray(v,np.float32)
    best=None
    for dx in range(-6,7,2):
        for dy in range(-6,7,2):
            d=np.abs(np.roll(A,(dy,dx),(0,1))[20:-20,20:-20]-B[20:-20,20:-20]).mean()
            if best is None or d<best[0]: best=(d,dx,dy)
    print(t,(round(x),round(y),round(w)),best)
