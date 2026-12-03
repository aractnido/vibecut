import subprocess, numpy as np, cv2, json
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
PL=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json"))["shots"]
P={s['i']:s for s in PL}
S=np.load('r3/stats.npy'); new=S[:,0]>1.0
print('new/s',new[:7170].sum()/239,'cuts off',[(s['i'],s['start']) for s in PL[1:-1] if not new[int(round(s['start']*30))]])
run=0
for i in range(1,7170):
    if not new[i]: run+=1
    else:
        if run>=3: print('hold',run,round(i/30,2))
        run=0
fr=lambda i:(int(round(P[i]['start']*30)),int(round(P[i]['end']*30)))
dense=[]
for s in PL:
    a,b=fr(s['i']); q=S[a:b,1]
    if s['camera'] in('Nikon','Phone1-01') and 'black' not in (s.get('special') or []):
        dense+= [f for f in range(a,b) if new[f]][::2]
        print(s['i'],s['start'],s['end'],s['camera'],s['framing'],s.get('special'),'Y med %.0f min %.0f'%(np.median(q),q.min()))
def sh(i,n):
    a,b=fr(i); return sorted(set(int(round(x)) for x in np.linspace(a,b-1,n)))
strips={"newA":sh(45,2)+sh(46,6)+sh(47,2)+sh(55,2)+sh(56,6)+sh(57,2),"newB":sh(65,3)+sh(66,5)+sh(67,2)+sh(72,2)+sh(73,5)+sh(74,3),
"newC":sh(75,2)+sh(76,5)+sh(77,3)+sh(93,2)+sh(94,6)+sh(95,2),"newD":sh(108,3)+sh(109,5)+sh(110,2)+sh(51,2)+sh(52,6)+sh(53,2),
"newE":sh(19,2)+sh(20,8)+sh(41,5)+sh(67,5),"crowd":sh(33,3)+sh(38,3)+sh(75,3)+sh(88,3)+sh(104,3)+sh(107,3)+sh(110,3)+sh(113,4),
"misc":sh(24,5)+sh(49,5)+sh(131,10)}
want=set(dense); [want.update(v) for v in strips.values()]
W,H=2560,1440
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf","hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
sz=W*H*3//2; n=0; got={}
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    if n in want:
        a=np.frombuffer(b,np.uint8).reshape(H*3//2,W)
        got[n]=cv2.resize(cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,320:2240],(384,288),interpolation=cv2.INTER_AREA)
    n+=1
def lab(im,f,sc=0.45):
    im=im.copy(); cv2.putText(im,f"{f/30:.2f}",(3,13),cv2.FONT_HERSHEY_SIMPLEX,sc,(0,255,255),1,cv2.LINE_AA); return im
for k,v in strips.items():
    t=[lab(got[f],f) for f in v]
    while len(t)%5: t.append(np.zeros_like(t[0]))
    cv2.imwrite(f"r3/strip_{k}.jpg",np.vstack([np.hstack(t[i:i+5]) for i in range(0,len(t),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
t=[lab(cv2.resize(got[f],(192,144),interpolation=cv2.INTER_AREA),f,0.4) for f in dense]
print('dense',len(t))
for j in range(0,len(t),100):
    g=t[j:j+100]
    while len(g)%10: g.append(np.zeros_like(g[0]))
    cv2.imwrite(f"r3/dense_{j//100+1:02d}.jpg",np.vstack([np.hstack(g[i:i+10]) for i in range(0,len(g),10)]),[cv2.IMWRITE_JPEG_QUALITY,90])
