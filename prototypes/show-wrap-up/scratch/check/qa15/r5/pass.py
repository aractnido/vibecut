import subprocess, numpy as np, cv2, json
V=r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\15-Creep.mp4"
PL=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v3.json"))["shots"]
AB={'Nikon':'NIK','GoPro1':'GP1','GoPro2':'GP2','Phone1-02':'C02','Phone1-01':'C01','GoPro1src-left':'CRW'}
fr=lambda s:(int(round(s['start']*30)),int(round(s['end']*30)))
pairs=[]; lab={}
for k in range(1,len(PL)-1):
    p,s=PL[k-1],PL[k]; a,b=fr(s); fl=int(s.get('flash_frames') or 0)
    f0=a-1; f1=min(a+(fl+4 if fl else 0), b-1)
    if 'whiteout' in (s.get('special') or []): f1=a
    pairs.append((f0,f1,k)); 
big=[int(t*30) for t in (12.0,24.0,29.0,36.9,54.9,60.5,81.0,100.5,112.0,133.5,143.7,155.2,162.9,170.0,174.7,186.0,187.9,191.8,202.0,215.0,221.6,224.2,233.6,68.3,91.0,131.5)]
want={}
for f0,f1,k in pairs: want.setdefault(f0,[]).append(('a',k)); want.setdefault(f1,[]).append(('b',k))
W,H=1280,720
p=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",V,"-vf","hwdownload,format=nv12","-f","rawvideo","-"],stdout=subprocess.PIPE)
W2,H2=2560,1440; sz=W2*H2*3//2; n=0; rows=[]; th={}; bg={}; prev=None
while True:
    b=p.stdout.read(sz)
    if len(b)<sz: break
    a=np.frombuffer(b,np.uint8).reshape(H2*3//2,W2)
    y=a[:H2:4,320:2240:4]; uv=a[H2:,320:2240].reshape(H2//2,960,2)[::4,::2]
    yf=y.astype(np.float32)
    d=float(np.abs(yf-prev).mean()) if prev is not None else 99; prev=yf
    m=(y>40)&(y<200)
    cb=float(uv[...,0][m[::2]].mean()) if m.sum()>500 else 128
    cr=float(uv[...,1][m[::2]].mean()) if m.sum()>500 else 128
    if n%2==0 or n in want:
        yy=a[:H2,320:2240]; gx=np.abs(np.diff(yy[::3,::1].astype(np.int16),axis=1)); g99=float(np.percentile(gx,99.5))
    rows.append((d,yf.mean(),(y<=28).mean(),(y>=200).mean(),(y>=232).mean(),np.percentile(y,1),np.percentile(y,99),cb,cr,g99))
    if n in want or n in big:
        im=cv2.cvtColor(a,cv2.COLOR_YUV2BGR_NV12)[:,320:2240]
        if n in want: th[n]=cv2.resize(im,(192,144),interpolation=cv2.INTER_AREA)
        if n in big: bg[n]=cv2.resize(im,(960,720),interpolation=cv2.INTER_AREA)
    n+=1
S=np.array(rows); np.save('r5/stats.npy',S); new=S[:,0]>1.0
print('frames',n,'new/s',new[:7170].sum()/239,'cuts off',[(s['i'],s['start']) for s in PL[1:-1] if not new[fr(s)[0]]])
run=0
for i in range(1,7170):
    if not new[i]: run+=1
    else:
        if run>=3: print('hold',run,round(i/30,2))
        run=0
live=S[:7080]; print('global meanY %.3f nearblack %.2f bright %.3f white %.3f'%(live[:,1].mean()/255,live[:,2].mean(),live[:,3].mean(),live[:,4].mean()))
# per shot (exclude flash frames)
sh={}
for s in PL[:-1]:
    a,b=fr(s); fl=int(s.get('flash_frames') or 0); a2=min(a+(fl+4 if fl else 0),b-1); q=S[a2:b]
    sh[s['i']]=dict(Y=q[:,1].mean(),blk=q[:,2].mean(),br=q[:,3].mean(),wh=q[:,4].mean(),p1=q[:,5].mean(),p99=q[:,6].mean(),cb=q[:,7].mean(),cr=q[:,8].mean(),g=q[:,9].mean(),cam=AB[s['camera']],t=s['start'],sp=s.get('special'))
import collections
bycam=collections.defaultdict(list)
for i,v in sh.items(): bycam[v['cam']].append(v)
for c,v in bycam.items():
    print(c,len(v),' '.join('%s %.1f+-%.1f'%(k,np.mean([x[k] for x in v]),np.std([x[k] for x in v])) for k in ('Y','blk','wh','p1','p99','cb','cr','g')))
print('--- shots: i t cam Y blk white p1 cb cr g')
for i,v in sh.items(): print(i,'%.2f'%v['t'],v['cam'],'%.0f %.2f %.3f %.0f %.0f %.0f %.0f'%(v['Y'],v['blk'],v['wh'],v['p1'],v['cb'],v['cr'],v['g']),v['sp'] or '')
def lb(im,t,sc=0.38):
    im=im.copy(); cv2.putText(im,t,(2,11),cv2.FONT_HERSHEY_SIMPLEX,sc,(0,255,255),1,cv2.LINE_AA); return im
t=[]
for f0,f1,k in pairs:
    pa,s=PL[k-1],PL[k]
    t.append(np.hstack([lb(th[f0],f"{pa['i']} {AB[pa['camera']]} {f0/30:.2f}"),lb(th[f1],f"> {s['i']} {AB[s['camera']]}")]))
for j in range(0,len(t),35):
    g=t[j:j+35]
    while len(g)%5: g.append(np.zeros_like(g[0]))
    cv2.imwrite(f"r5/cuts_{j//35+1}.jpg",np.vstack([np.hstack(g[i:i+5]) for i in range(0,len(g),5)]),[cv2.IMWRITE_JPEG_QUALITY,90])
bl=sorted(bg)
for j in range(0,len(bl),4):
    g=[lb(bg[f],f"{f/30:.2f}",0.7) for f in bl[j:j+4]]
    while len(g)<4: g.append(np.zeros_like(g[0]))
    cv2.imwrite(f"r5/big_{j//4+1}.jpg",np.vstack([np.hstack(g[:2]),np.hstack(g[2:])]),[cv2.IMWRITE_JPEG_QUALITY,92])
