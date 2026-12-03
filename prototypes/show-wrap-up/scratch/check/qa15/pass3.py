import subprocess, numpy as np, cv2
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
strips={"s17":list(range(1300,1378,6)),"s24":list(range(1767,1866,7)),"s49":list(range(2707,2758,4)),"s39":list(range(2237,2276,3)),
"s116":list(range(5522,5561,3)),"s52":list(range(2923,2982,5)),"s2":list(range(173,305,10)),"s20":list(range(1533,1610,6)),"s82_79":list(range(4105,4126,2))+list(range(4223,4243,2)),
"s118":list(range(5600,5677,6)),"s56":list(range(3178,3257,6)),"s73":list(range(3933,3986,4))}
crops={5541:(450,300),5543:(450,300),5545:(450,300),5547:(450,300),2256:(1000,700),7009:(0,0),239:(700,400),4656:(200,300),3740:(0,0)}
want=set(crops); [want.update(v) for v in strips.values()]
W,H=2560,1440
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf","hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
sz=W*H*3//2; n=0; got={}
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    if n in want:
        a=np.frombuffer(b,np.uint8).reshape(H*3//2,W)
        got[n]=cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,320:2240].copy()
    n+=1
for k,v in strips.items():
    t=[]
    for f in v:
        im=cv2.resize(got[f],(384,288),interpolation=cv2.INTER_AREA)
        cv2.putText(im,f"{f} {f/30:.2f}",(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1,cv2.LINE_AA); t.append(im)
    while len(t)%5: t.append(np.zeros_like(t[0]))
    cv2.imwrite(f"strip_{k}.jpg",np.vstack([np.hstack(t[i:i+5]) for i in range(0,len(t),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
t=[]
for f,(x,y) in crops.items():
    im=got[f][y:y+600,x:x+800].copy(); cv2.putText(im,f"{f} {f/30:.2f} 100%",(6,22),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,255),2); t.append(im)
cv2.imwrite("crop_a.png",np.vstack([np.hstack(t[0:2]),np.hstack(t[2:4])]))
cv2.imwrite("crop_b.png",np.vstack([np.hstack(t[4:6]),np.hstack(t[6:8])]))
# grain numbers: flat region stats on a few frames
for f in (239,5541,7009,4656):
    g=cv2.cvtColor(got[f],cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp=g-cv2.GaussianBlur(g,(0,0),4); m=cv2.GaussianBlur(g,(0,0),8)
    for lo,hi in ((0,6),(6,25),(25,60),(60,120),(120,200)):
        s=(m>=lo)&(m<hi)
        if s.sum()>5000: print(f,lo,hi,'sigma %.2f'%hp[s].std(), 'n',int(s.sum()))
