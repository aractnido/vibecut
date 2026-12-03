import json, math
FPS=30
B=[3.44,5.4,7.37,9.34,11.31,13.25,15.2,17.14,19.09,20.99,22.88,24.78,26.68,28.58,30.48,32.37,34.27,36.2,38.13,40.05,41.98,43.89,45.8,47.71,49.62,51.54,53.45,55.37,57.28,59.18,61.08,62.98,64.88,66.78,68.69,70.59,72.49,74.37,76.24,78.12,79.99,81.91,83.84,85.76,87.68,89.61,91.53,93.46,95.39,97.33,99.28,101.22,103.17,105.09,107.01,108.93,110.85,112.79,114.73,116.67,118.61,120.51,122.42,124.32,126.22,128.15,130.07,131.99,133.91,135.81,137.72,139.62,141.53,143.46,145.39,147.33,149.26,151.19,153.11,155.04,156.97,158.92,160.87,162.82,164.77,166.7,168.62,170.55,172.48,174.41,176.34,178.28,180.21,182.13,184.04,185.96,187.87,189.81,191.75,193.69,195.63,197.56,199.49,201.43,203.36,205.3,207.25,209.19,211.14,213.07,215.0,216.94,218.87,220.81,222.75,224.69,226.63,228.56,230.49,232.43,234.36,236.28,238.2,240.12,242.04,243.98,245.91,247.84,249.78,251.7,253.63,255.56,257.49,259.4,261.32,263.23,265.15,267.07,268.99,270.91,272.83,274.74,276.65,278.56,280.47,282.35,284.22,286.1,287.97,289.84,291.7,293.56,295.43,297.3,299.17,301.03,302.9,304.78,306.65,308.53,310.4,312.3,314.19,316.08,317.97,319.86,321.75,323.63,325.52,327.39,329.26,331.13,333.0,334.91,336.82,338.73,340.64,342.55,344.46,346.37,348.28]
FADE=[346.6,349.9]
MED="$VIBECUT_SHOW_ROOT/_derived/media/%s/22-Sweet Child O' Mine.mp4"
OFF={'GoPro1':0.0,'GoPro2':0.141,'Nikon':-2.969}
W,H=3840,2160
def clamp(r):
    x0,y0,x1,y1=r; w=x1-x0;h=y1-y0
    x0=max(0,min(W-w,x0)); y0=max(0,min(H-h,y0)); return [round(x0),round(y0),round(x0+w),round(y0+h)]
def box(cx,cy,h,asp=16/9):
    w=h*asp; return clamp([cx-w/2,cy-h/2,cx+w/2,cy+h/2])
def gx(t,lst):  # piecewise x
    for lim,v in lst:
        if t<lim: return v
    return lst[-1][1]
def base(cam,sub,t):
    """returns (cx,cy,h) 16:9"""
    if cam=='GoPro1':
        if sub=='guitar': return (2050,1350,1108)
        if sub=='guitar_t': return (2050,1350,935)
        if sub=='bass': return (gx(t,[(22,2600),(60,2900),(240,3050),(999,3150)]),1270,935)
        if sub=='drums': return (2800,1300,935)
        if sub=='band': return (2300,1350,1181)
        if sub=='wide': return (2300,1310,1575)
        if sub=='couple': return (1000 if t<150 else 1600,1700,935)
    if cam=='Nikon':
        gcx=gx(t,[(60,1650),(140,1500),(170,1300),(190,1150),(240,1500),(300,1850),(999,1780)])
        bcx=gx(t,[(60,2450),(240,2650),(300,2600),(999,3000)])
        if sub=='guitar': return (gcx,980,1080)
        if sub=='guitar_t': return (gcx,980,800)
        if sub=='bass': return (bcx,1000,1080)
        if sub=='drums': return (1800,950,1000)
        if sub=='keys': return (1000,1000,1080)
        if sub=='bandR': return (2300,980,1350)
        if sub=='bandL': return (1200,980,1350)
        if sub=='wide': return (1670,1120,1879)
        if sub=='couple': return (3000,1350,945)
    if cam=='GoPro2':
        if sub=='wide': return (1900,1150,900)
    raise KeyError((cam,sub))
def rect(cam,sub,t,k=1.0):
    cx,cy,h=base(cam,sub,t); return box(cx,cy,h/k)
ROLES={'guitar':['guitar'],'guitar_t':['guitar'],'bass':['bass'],'drums':['drums'],'keys':['keys'],'band':['keys','guitar','drums','bass'],'wide':['keys','guitar','drums','bass'],'bandR':['guitar','drums','bass'],'bandL':['keys','guitar','drums'],'couple':['crowd']}
SH=[]
def S(a,b,cam,sub,mv='still',sec='',why='',cut='',panels=None,aspect='16:9',needs=None):
    SH.append(dict(a=a,b=b,cam=cam,sub=sub,mv=mv,sec=sec,why=why,cut=cut,panels=panels,aspect=aspect,needs=needs or []))
def bi(t):
    import bisect; return B[max(0,min(len(B)-1,bisect.bisect_right(B,t)-1))]
exec(open('$VIBECUT_SHOW_ROOT/_derived/check/director/22_work/shots.py').read())

import subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor
OUT='$VIBECUT_SHOW_ROOT/_derived/check/director/'
INT=json.load(open('$VIBECUT_SHOW_ROOT/metadata/dynamics/22.json'))['bar_intensity']
def inten(t):
    import bisect
    i=max(0,min(len(INT)-1,bisect.bisect_right(B,t)-1)); return INT[i] if t>=B[0] else INT[0]
PANOV={(Nikon:='Nikon','drums'):(1550,950)}
def panel_rects(cam,sub,t,n):
    cx,cy,h=base(cam,sub,t)
    if (cam,sub)==('Nikon','drums'): cx,cy=1550,950
    h=1000 if cam=='GoPro1' else 1000
    return box(cx,cy,h,(2560/n)/1440)
shots=[]
for i,s in enumerate(SH):
    a,b=s['a'],s['b']; dur=b-a; mid=(a+b)/2
    d=dict(i=i,start=a,end=b,dur=round(dur,2),start_frame=round(a*FPS),end_frame=round(b*FPS))
    k=math.exp(min(0.035*dur,0.14))
    if s['cam']=='multi':
        n=len(s['panels']);
        pans=[dict(camera=c,subject=sub,rect=panel_rects(c,sub,mid,n)) for c,sub in s['panels']]
        d.update(camera='+'.join(sorted(set(p['camera'] for p in pans))),subject='panels: '+' / '.join(p['subject'] for p in pans),
                 roles_visible=sorted(set(r for p in pans for r in ROLES[p['subject'].replace('_t','')] if True)) ,
                 panels=pans,rect_start_px=None,rect_end_px=None,zoom_start=None,zoom_end=None)
        d['roles_visible']=sorted(set(r for p in pans for r in ROLES.get(p['subject'],[])))
        d['framing']='PANELS_%d'%n
        mv='still'; rate=0
    else:
        rs=rect(s['cam'],s['sub'],mid, 1.0)
        if s['mv']=='push': r0,r1=rect(s['cam'],s['sub'],mid,1/k),rs
        elif s['mv']=='pull': r0,r1=rs,rect(s['cam'],s['sub'],mid,1/k)
        else: r0=r1=rs
        z0=round(1440/(r0[3]-r0[1]),2); z1=round(1440/(r1[3]-r1[1]),2)
        mv={'push':'servo push in','pull':'servo pull out','still':'still'}[s['mv']]
        rate=0 if s['mv']=='still' else round(math.log(k)/dur,3)
        d.update(camera=s['cam'],subject=s['sub'].replace('_t',''),roles_visible=ROLES[s['sub']],framing=s['sub'].upper(),
                 rect_start_px=r0,rect_end_px=r1,zoom_start=z0,zoom_end=z1,panels=None)
        d['source_file']='_derived/media/%s/22-Sweet Child O\' Mine.mp4'%s['cam']
        d['file_t_start']=round(a-OFF[s['cam']],3)
    d.update(aspect=s['aspect'],fill=None,freeze=False,move=mv,rate_log_per_s=rate,cut='plain (hard)',special=[],needs=s['needs'],
             thumb_t=round(mid,2),section=s['sec'],intensity=round(inten(mid),2),why=s['why'])
    shots.append(d)
shots[-1]['special']=['fade_out']
# stats
durs=sorted(x['dur'] for x in shots)
role={'guitar':0,'keys':0,'drums':0,'bass':0,'crowd':0}
vis={'guitar':0,'keys':0,'drums':0,'bass':0}
for x in shots:
    sub=x['subject']
    if x['panels']:
        for p in x['panels']:
            r=ROLES[p['subject']][0] if len(ROLES[p['subject']])==1 else None
            if r: role[r]+=x['dur']/len(x['panels'])
    elif sub in role: role[sub]+=x['dur']
    elif sub=='couple': role['crowd']+=x['dur']
    for r in x['roles_visible']:
        if r in vis: vis[r]+=x['dur']
plan=dict(song='22',title="Sweet Child O' Mine",version='v1 director draft 2026-11-30',fps=FPS,n_shots=len(shots),
  median_shot_s=round(durs[len(durs)//2],2),mean_shot_s=round(sum(durs)/len(durs),2),end=FADE[1],fade_out=FADE,
  sources={'GoPro1':"_derived/media/GoPro1/22-Sweet Child O' Mine.mp4 (raw 3840x2160): file t = song, one segment 0-365.",
           'GoPro2':"_derived/media/GoPro2/22-Sweet Child O' Mine.mp4: file t = song - 0.141 (used only in the first 10 s, where the crowd does not block).",
           'Nikon':"_derived/media/Nikon/22-Sweet Child O' Mine.mp4 (static 4K): file t = song + 2.969."},
  rect_format='source pixels [x0,y0,x1,y1]; zoom = 1440 / rect height; panels = N vertical panels of (2560/N)x1440',
  seconds_per_role_as_subject={k:round(v,1) for k,v in role.items()},seconds_per_role_visible={k:round(v,1) for k,v in vis.items()},
  shots=shots)
json.dump(plan,open(OUT+'22-plan.json','w'),indent=1)
print(plan['n_shots'],plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_role_as_subject'],plan['seconds_per_role_visible'])
# frames
os.makedirs(OUT+'22_work/th',exist_ok=True)
def grab(args):
    i,cam,t,rect_,w,h,tag=args
    f=OUT+'22_work/th/%03d_%s.jpg'%(i,tag)
    ft=t-OFF[cam]
    x0,y0,x1,y1=rect_
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',str(ft),'-i',MED%cam,'-frames:v','1','-vf','crop=%d:%d:%d:%d,scale=%d:%d'%(x1-x0,y1-y0,x0,y0,w,h),f],check=True)
    return f
jobs=[]
for x in shots:
    t=x['thumb_t']
    if x['panels']:
        n=len(x['panels'])
        for j,p in enumerate(x['panels']): jobs.append((x['i'],p['camera'],t,p['rect'],int(320/n),180,'p%d'%j))
    else:
        for tag,tt,r in (('a',x['start']+0.1,x['rect_start_px']),('b',x['thumb_t'],x['rect_end_px'] if x['move']=='still' else [ (a+b)//2 for a,b in zip(x['rect_start_px'],x['rect_end_px'])])):
            jobs.append((x['i'],x['camera'],tt,r,320,180,tag))
if '--nothumbs' not in sys.argv:
    with ThreadPoolExecutor(8) as ex: list(ex.map(grab,jobs))
