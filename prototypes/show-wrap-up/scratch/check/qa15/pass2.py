import subprocess, numpy as np, cv2
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
rng=lambda a,b:list(range(a,b+1))
strips={"b5799":rng(1736,1747),"b6220":rng(1862,1873),"b6310":rng(1889,1900),"b6383":rng(1912,1927),"b6553":rng(1963,1974),
"b10924":rng(3273,3284),"b11999":rng(3596,3607),"b12499":rng(3747,3766),"b12681":rng(3800,3811),"b12846":rng(3850,3861),
"fadein":[0,5,10,15,20,25,30,40,50,60,70,79,90,120,134,136,140,150],"fadeout":[6846,6900,6960,7020,7060,7081,7095,7110,7125,7140,7155,7165,7172,7173,7174,7180,7229],
"haze":[5038,5039,5040,5041,5042,5043,5044,5050,5070,5100,5130,5155,5156,5157],
"title":[30,60,100,119,121,125,130,134,135,136]}
full=[86,239,303,1338,1571,1865,1870,1919,2227,2256,2304,2732,2952,3272,3278,3740,4656,5045,5100,5541,6452,6500,7009,7110,1741,1916,3751,4810,1066,2451,3020,4110,5300,5700,6100]
want=set(full); [want.update(v) for v in strips.values()]
W,H=2560,1440
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf","hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
sz=W*H*3//2; n=0; got={}
buf=bytearray(sz)
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    if n in want:
        a=np.frombuffer(b,np.uint8).reshape(H*3//2,W)
        got[n]=cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,320:2240].copy()
        if n in full: cv2.imwrite(f"fr/f{n:04d}.png",got[n])
    n+=1
for k,v in strips.items():
    t=[]
    for f in v:
        im=cv2.resize(got[f],(384,288),interpolation=cv2.INTER_AREA)
        cv2.putText(im,f"{f} {f/30:.3f}",(4,14),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,255,255),1,cv2.LINE_AA); t.append(im)
    while len(t)%5: t.append(np.zeros_like(t[0]))
    cv2.imwrite(f"strip_{k}.jpg",np.vstack([np.hstack(t[i:i+5]) for i in range(0,len(t),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
print(n)
