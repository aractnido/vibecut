import subprocess, numpy as np, cv2, json
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
PL=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json"))["shots"]
P={s['i']:s for s in PL}
S=np.load('r4/stats.npy'); new=S[:,0]>1.0
print('new/s',new[:7170].sum()/239,'cuts off',[(s['i'],s['start']) for s in PL[1:-1] if not new[int(round(s['start']*30))]])
run=0
for i in range(1,7170):
    if not new[i]: run+=1
    else:
        if run>=3: print('hold',run,round(i/30,2))
        run=0
fr=lambda i:(int(round(P[i]['start']*30)),int(round(P[i]['end']*30)))
gp=[]; lab_={}
for k,s in enumerate(PL):
    if s['camera']=='GoPro1':
        a,b=fr(s['i']); q=S[a:b]
        fl=int(s.get('flash_frames') or 0)
        nf=[f for f in range(a,b) if new[f]]
        pick=[a-1, a+fl+4 if a+fl+4<b else a, (a+b)//2, b-1, b]
        prev=PL[k-1]['camera'] if k else '-'; nxt=PL[k+1]['camera'] if k+1<len(PL) else '-'
        print(s['i'],s['start'],s['end'],s['framing'],'fl',fl,'prev',prev,'next',nxt,'Y %.0f clip %.3f blk %.2f'%(np.median(q[:,1]),np.median(q[:,2]),np.median(q[:,3])))
        for j,f in enumerate(pick):
            f=max(0,f); gp.append(f); lab_[f]=f"{s['i']} {'<' if j==0 else '>' if j==4 else ''}{f/30:.2f}"
def sh(i,n):
    a,b=fr(i); return sorted(set(int(round(x)) for x in np.linspace(a,b-1,n)))
strips={"r3":sh(31,1)+sh(32,8)+sh(33,1)+sh(65,2)+sh(66,4)+sh(67,2)+sh(73,2)+sh(74,4)+sh(75,1)+sh(24,8)+sh(108,2)+sh(109,8)+sh(110,2)}
full=[int(25.5*30),int(227*30),int(124.6*30),int(143.7*30),int(155.2*30),int(186.0*30),int(66.9*30),int(129.2*30),int(61.5*30),int(176.5*30)]
want=set(gp)|set(full); [want.update(v) for v in strips.values()]
W,H=2560,1440
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf","hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
sz=W*H*3//2; n=0; got={}; big={}
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    if n in want:
        a=np.frombuffer(b,np.uint8).reshape(H*3//2,W)
        im=cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,320:2240]
        got[n]=cv2.resize(im,(384,288),interpolation=cv2.INTER_AREA)
        if n in full: big[n]=cv2.resize(im,(960,720),interpolation=cv2.INTER_AREA)
    n+=1
def lab(im,t,sc=0.45):
    im=im.copy(); cv2.putText(im,t,(3,13),cv2.FONT_HERSHEY_SIMPLEX,sc,(0,255,255),1,cv2.LINE_AA); return im
for k,v in strips.items():
    t=[lab(got[f],f"{f/30:.2f}") for f in v]
    while len(t)%5: t.append(np.zeros_like(t[0]))
    cv2.imwrite(f"r4/strip_{k}.jpg",np.vstack([np.hstack(t[i:i+5]) for i in range(0,len(t),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
t=[lab(got[f],lab_[f]) for f in gp]
for j in range(0,len(t),30):
    g=t[j:j+30]
    while len(g)%5: g.append(np.zeros_like(g[0]))
    cv2.imwrite(f"r4/gp_{j//30+1}.jpg",np.vstack([np.hstack(g[i:i+5]) for i in range(0,len(g),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
for j in range(0,len(full),4):
    g=[lab(big[f],f"{f/30:.2f}",0.7) for f in full[j:j+4]]
    while len(g)<4: g.append(np.zeros_like(g[0]))
    cv2.imwrite(f"r4/big_{j//4+1}.jpg",np.vstack([np.hstack(g[:2]),np.hstack(g[2:])]),[cv2.IMWRITE_JPEG_QUALITY,92])
