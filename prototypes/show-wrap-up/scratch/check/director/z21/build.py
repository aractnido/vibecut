import json,math
R='$VIBECUT_SHOW_ROOT/'
dyn=json.load(open(R+'metadata/dynamics/21.json'))
bars=dyn['bars']; bi=dyn['bar_intensity']; secs=dyn['sections']
cams={'N':'Nikon','A':'GoPro1','B':'GoPro2'}
MINW={'N':1280,'A':1662,'B':810}
F={
'N':{'wide':(1700,1000,3400,'band'),'guitar':(1450,880,1500,'guitar'),'gt':(1450,860,1280,'guitar'),
 'keys':(640,900,1280,'keys'),'keysp':(330,900,1400,'keys'),'bass':(2750,1150,1500,'bass'),'gk':(1000,980,2000,'guitar+keys')},
'A':{'wide':(2400,1250,2900,'band'),'guitar':(2050,1300,1800,'guitar'),'keys':(2160,1300,1800,'keys'),
 'gk':(2100,1300,1900,'guitar+keys'),'drums':(2750,1300,1700,'drums'),'bass':(3000,1400,2200,'bass')},
'B':{'wide':(1850,1262,2000,'band'),'guitar':(1744,1130,900,'guitar'),'gt':(1744,1130,820,'guitar'),
 'keys':(1313,1170,900,'keys'),'bass':(2291,1130,900,'bass'),'drums':(1980,1130,900,'drums')},
}
OV=json.load(open(R+'_derived/check/director/z21/ov.json')) if __import__('os').path.exists(R+'_derived/check/director/z21/ov.json') else {}
for c,d in OV.items():
    for f,v in d.items(): F[c][f]=tuple(v)
def rect(cx,cy,w,top=None):
    h=w*9/16
    x0=min(max(cx-w/2,0),3840-w)
    y0=cy-h/2 if top is None else top
    y0=min(max(y0,0),2160-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
def vrect(cx,cy,w):
    h=w*9/16; ww=h*9/16
    x0=min(max(cx-ww/2,0),3840-ww); y0=min(max(cy-h/2,0),2160-h)
    return [round(x0),round(y0),round(x0+ww),round(y0+h)]
def prect(cx,cy,w,n):
    h=w*9/16; ww=h*(2560/n)/1440
    x0=min(max(cx-ww/2,0),3840-ww); y0=min(max(cy-h/2,0),2160-h)
    return [round(x0),round(y0),round(x0+ww),round(y0+h)]
S=[]
def add(a,b,c,f,m='hold',**k): S.append(dict(a=a,b=b,c=c,f=f,m=m,**k))
def bt(k): return bars[k]
add(0,5.13,'A','wide','push')
add(5.13,5.88,'N','wide'); add(5.88,6.61,'A','guitar'); add(6.61,7.32,'N','bass')
add(7.32,bt(6),'A','drums','push'); add(bt(6),bt(8),'N','guitar','push')
spec=open(R+'_derived/check/director/z21/spec.txt').read()
for ln in spec.splitlines():
    p=ln.split()
    if not p: continue
    k=int(p[0]); n=float(p[1]); kind=p[2]
    b=bt(k+int(n)) if n==int(n) else 248.8
    if kind=='P': add(bt(k),b,'P','panel',panels=p[3])
    elif kind=='V': add(bt(k),b,'V','vert',vert=p[3])
    else: add(bt(k),b,kind,p[3],p[4])
for i,s in enumerate(S): s['i']=i
END=248.8
for a,b in zip(S,S[1:]): a['b']=b['a']
S[-1]['b']=END
def sec(t):
    for s in secs:
        if s['t0']<=t<s['t1']: return s['name']
    return secs[-1]['name']
def inten(t):
    k=max(0,min(len(bars)-1,sum(1 for x in bars if x<=t)-1)); return round(bi[k],2)
shots=[];role={'guitar':0,'keys':0,'drums':0,'bass':0}
def addrole(sub,d):
    for r in role:
        if r in sub or sub=='band': role[r]+=d
for s in S:
    a,b=s['a'],s['b']; d=b-a
    sh=dict(i=s['i'],start=round(a,3),end=round(b,3))
    if s['c']=='P':
        parts=s['panels'].split('+'); n=len(parts); pl=[];subs=[]
        for pp in parts:
            c,f=pp.split(':'); cx,cy,w,sub=F[c][f]
            w=max(w,MINW[c]); subs.append(sub)
            pl.append(dict(camera=cams[c],rect=prect(cx,cy,w,n)))
        sh.update(camera='panels',subject='+'.join(subs),framing=f'{n} panels',aspect='16:9',fill=None,panels=pl,rect_start_px=None,rect_end_px=None,move='hold')
        for x in subs: addrole(x,d)
    elif s['c']=='V':
        c,f=s['vert'].split(':'); cx,cy,w,sub=F[c][f]
        r=vrect(cx,cy,w*0.6 if c=='N' else w)
        sh.update(camera=cams[c],subject=sub,framing='vertical single-player slice',aspect='9:16',fill='blur',panels=None,rect_start_px=r,rect_end_px=r,move='hold'); addrole(sub,d)
    else:
        c=s['c']; cx,cy,w,sub=F[c][s['f']]
        top=700 if (c=='B' and s['f']=='wide') else None
        mv=s['m']; lg=0
        if d>=2.4 and mv!='hold': lg=0.03*d
        w1=w*math.exp(lg) if mv=='pull' else w*math.exp(-lg)
        if mv=='push' and w1<MINW[c]: w1=MINW[c]
        r0=rect(cx,cy,w,top); r1=rect(cx,cy,w1,top)
        if mv=='hold' or lg==0: r1=r0; mv='hold'
        sh.update(camera=cams[c],subject=sub,framing=s['f'],aspect='16:9',fill=None,panels=None,rect_start_px=r0,rect_end_px=r1,move=mv); addrole(sub,d)
    sh['cut']='plain'; sh['section']=sec(a+0.01); sh['intensity']=inten(a+0.01)
    shots.append(sh)
json.dump(dict(shots=shots,role=role),open(R+'_derived/check/director/z21/draft.json','w'),indent=1)
print(len(shots),{k:round(v,1) for k,v in role.items()})
for a,b in zip(shots,shots[1:]):
    if a['camera']==b['camera'] and a['camera']!='panels' and a['aspect']==b['aspect']:
        wa=a['rect_start_px'][2]-a['rect_start_px'][0];wb=b['rect_start_px'][2]-b['rect_start_px'][0]
        if max(wa,wb)/min(wa,wb)<1.5 and a['subject']==b['subject']: print('JUMP',a['i'],b['i'])
