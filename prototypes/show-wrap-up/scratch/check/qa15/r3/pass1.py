import subprocess, numpy as np, json, cv2, os
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
P=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json"))["shots"]
W,H=1280,720
want={}
for s in P:
    f0=int(round(s["start"]*30)); f1=int(round(s["end"]*30))
    fr=[(f0+f1)//2]
    if s["end"]-s["start"]>=2: fr=[f0,(f0+f1)//2,f1-1]
    for f in fr: want[f]=s
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf",f"scale_cuda={W}:{H}:format=nv12,hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
sz=W*H*3//2; prev=None; rows=[]; thumbs=[]
n=0
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    a=np.frombuffer(b,np.uint8).reshape(H*3//2,W)
    y=a[:H,160:1120].astype(np.int16)
    d=float(np.abs(y-prev).mean()) if prev is not None else 99
    # structural diff insensitive to grain: blurred downsample
    rows.append((d,float(y.mean()),float((y>=230).mean()),float((y<=20).mean()),float(a[:H,:150].mean()),float(y.max())))
    prev=y
    if n in want:
        bgr=cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,160:1120]
        s=want[n]; t=cv2.resize(bgr,(384,288),interpolation=cv2.INTER_AREA)
        cv2.putText(t,f"{s['i']} {n/30:.2f} {s['camera']} {s['framing']}",(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.42,(0,255,255),1,cv2.LINE_AA)
        thumbs.append(t)
    n+=1
    if n%1500==0: print(n,flush=True)
np.save("r3/stats.npy",np.array(rows))
for i in range(0,len(thumbs),20):
    g=thumbs[i:i+20]
    while len(g)<20: g.append(np.zeros_like(g[0]))
    sheet=np.vstack([np.hstack(g[r*5:r*5+5]) for r in range(4)])
    cv2.imwrite(f"r3/sheet_{i//20+1:02d}.jpg",sheet,[cv2.IMWRITE_JPEG_QUALITY,88])
print(n,len(thumbs))
