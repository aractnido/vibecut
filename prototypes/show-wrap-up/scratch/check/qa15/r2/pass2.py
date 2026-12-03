import subprocess, numpy as np, cv2, json
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
P={s['i']:s for s in json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json"))["shots"]}
def sh(i,n):
    a=int(round(P[i]['start']*30)); b=int(round(P[i]['end']*30))-1
    return sorted(set(int(round(x)) for x in np.linspace(a,b,n)))
rng=lambda a,b:list(range(a,b+1))
strips={"nikA":sh(8,5)+sh(13,5)+sh(32,5)+sh(46,10),"nikB":sh(56,10)+sh(63,5)+sh(66,5)+sh(73,5),"nikC":sh(76,10)+sh(94,10)+sh(103,5),
"nikD":sh(109,5)+sh(112,5)+sh(122,5)+sh(128,5)+sh(43,5),"cl01":sh(3,5)+sh(7,5)+sh(10,15),"room":sh(29,5)+sh(91,5)+sh(116,10)+sh(118,5),
"new1":sh(2,5)+sh(17,5)+sh(20,10)+sh(24,5),"new2":sh(39,5)+sh(49,5)+sh(52,10)+sh(58,5),"new3":sh(79,5)+sh(82,5)+sh(100,5)+sh(84,5)+sh(89,5),
"fl1":rng(1739,1745)+rng(1865,1871)+[1892,1893,1894,1895,1896,1897],"fl2":rng(1914,1923)+rng(1965,1969)+rng(3276,3282)+[3599,3600,3601,3602,3603,3604,3605,3606],
"fl3":rng(3749,3758)+rng(3853,3859)+[4809,4810,4811,4812,4813,5040,5041,5045,5100,5155],"crowd":sh(33,3)+sh(38,3)+sh(41,3)+sh(75,3)+sh(88,3)+sh(104,3)+sh(107,3)+sh(110,3)+sh(113,6)}
full=[1919,1867,3278,5045,5100,2256,2304,2227,3740,7009,6452,912,2529,4055,4734,3210,2952,1571]
want=set(full); [want.update(v) for v in strips.values()]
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
    cv2.imwrite(f"r2/strip_{k}.jpg",np.vstack([np.hstack(t[i:i+5]) for i in range(0,len(t),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
def sheet(name,fs,sc=0.5):
    t=[]
    for f in fs:
        im=cv2.resize(got[f],None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA)
        cv2.putText(im,f'{f} {f/30:.2f}',(6,22),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,255),2); t.append(im)
    cv2.imwrite(name,np.vstack([np.hstack(t[i:i+2]) for i in range(0,len(t),2)]),[cv2.IMWRITE_JPEG_QUALITY,92])
sheet('r2/big1.jpg',[1919,1867,3278,5045]); sheet('r2/big2.jpg',[2304,2227,3740,7009]); sheet('r2/big3.jpg',[912,2529,4055,4734]); sheet('r2/big4.jpg',[3210,2952,1571,2256])
c=[got[7009][0:600,0:800],got[5100][400:1000,600:1400]]; cv2.imwrite('r2/crop.png',np.hstack(c))
