import subprocess, numpy as np, json, sys
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\old\09-Sweet Caroline (20261126-120220).mp4"
W,H=2560,1440
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-i",V,"-vf","fps=4,format=gray","-f","rawvideo","-"],stdout=subprocess.PIPE)
gl=[(34.3,64.967),(72.467,78.8),(93.3,128.867),(144.867,201.433),(208.9,233)]
out=[];i=0
while True:
    b=p.stdout.read(W*H)
    if len(b)<W*H: break
    t=(i+0.5)/4; i+=1
    if not any(a+0.2<t<c-0.2 for a,c in gl): continue
    f=np.frombuffer(b,np.uint8).reshape(H,W).astype(np.float32)
    gx=np.abs(np.diff(f[300:1100],axis=1)).mean(0)
    gy=np.abs(np.diff(f[:,500:2000],axis=0)).mean(1)
    L=int(np.argmax(gx[20:400]))+21; R=int(np.argmax(gx[2160:2540]))+2161
    T=int(np.argmax(gy[10:250]))+11; Bt=int(np.argmax(gy[1200:1430]))+1201
    out.append((t,L,R,T,Bt,float(gx[L-1]),float(gy[T-1])))
json.dump(out,open(r"$VIBECUT_SHOW_ROOT\_derived\check\qa09\fix\inset.json","w"))
a=np.array(out)
print(len(a)); print("L max",a[:,1].max(),"R min",a[:,2].min(),"T max",a[:,3].max(),"B min",a[:,4].min())
for lo,hi in gl:
    m=(a[:,0]>lo)&(a[:,0]<hi); s=a[m]
    print(lo,hi,"L",s[:,1].max(),"R",s[:,2].min(),"T",s[:,3].max(),"B",s[:,4].min())
