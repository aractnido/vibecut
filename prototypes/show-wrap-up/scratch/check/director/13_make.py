import sys,json,math,os
sys.path.insert(0,'$VIBECUT_SHOW_ROOT/_derived/check/director')
from importlib import import_module
b=import_module('13_build'); sp=import_module('13_spec')
L=b.L
def T(s): return b.fr(b.bar(s[1])) if isinstance(s,tuple) else b.fr(s)
spec=sp.SPEC
starts=[T(x[0]) for x in spec]+[b.fr(sp.END)]
def sec_at(t):
    for s in b.SEC:
        if s['t0']<=t<s['t1']: return s['name']
    return 'F15'
def inten(t0,t1):
    xs=[b.BI[i] for i in range(len(b.BARS)) if t0-0.9<=b.BARS[i]<t1]
    return round(sum(xs)/len(xs),2) if xs else None
shots=[];prev=None
for i,x in enumerate(spec):
    s0,s1=starts[i],starts[i+1];dur=s1-s0
    assert dur>0.7,(i,s0,s1)
    key=x[1];note=x[3] if len(x)>3 and key not in('PANELS2','PANELS3') else x[2]
    note=x[3] if key not in ('PANELS2','PANELS3') else x[2]
    it=inten(s0,s1);sec=sec_at(s0)
    rate=0.02 if (it or 0)<0.65 else 0.03 if (it or 0)<0.8 else 0.04
    if dur<2.0: rate=min(rate,0.03)
    d={'i':i,'start':s0,'end':s1,'dur':round(dur,3),'start_frame':round(s0*30),'end_frame':round(s1*30)}
    if key in('PANELS2','PANELS3'):
        if key=='PANELS2':
            ps=[('Nikon','N_bass',2850,980,900,'bass'),('GoPro2','G2_keys',1420,1180,470,'keys')]
        else:
            ps=[('Nikon','N_guitar',1520,920,900,'guitar'),('GoPro2','G2_drums',1920,1200,470,'drums'),('GoPro1','VG1_bass',2990,1560,1200,'bass')]
        n=len(ps);panels=[]
        for cam,k,cx,cy,h,role in ps:
            r=b.panel_rect(cam,cx,cy,h,n);f,off=b.segfor(cam,s0,s1)
            panels.append({'camera':cam,'role':role,'rect':r,'zoom':round(1440/(r[3]-r[1]),2),'source_file':f,'file_t_start':round(s0-off,3)})
        d.update(camera='panels',source_file=None,file_t_start=None,subject='+'.join(p['role'] for p in panels),roles_visible=[p['role'] for p in panels],framing='%d_PANELS'%n,aspect='panels',fill=None,rect_start_px=None,rect_end_px=None,zoom_start=None,zoom_end=None,panels=panels,move='still',rate_log_per_s=0.0,needs=['panels'],camera_set=[p['camera'] for p in panels])
        cam='panels'
    else:
        cam,cx,cy,h,vert,subj,vis,framing=L[key]
        mv=x[2]
        r0,r1,rate_eff=b.move_rects(key,dur,mv,rate)
        f,off=b.segfor(cam,s0,s1)
        mvname={'push':'servo push in','pull':'servo pull out','hold':'still'}[mv]
        if mv!='hold' and r0==r1: mvname='still';
        d.update(camera=cam,source_file=f,file_t_start=round(s0-off,3),subject=subj[0],roles_visible=vis,framing=framing,aspect='9:16' if vert else '16:9',fill='blur' if vert else None,rect_start_px=r0,rect_end_px=r1,zoom_start=round(1440/(r0[3]-r0[1]),2),zoom_end=round(1440/(r1[3]-r1[1]),2),panels=None,move=mvname,rate_log_per_s=round(rate_eff,4),needs=['vertical_9_16_fill'] if vert else [])
        d['_key']=key
    d.update(freeze=False,cut='plain (hard)',cut_on=note.split(':')[0][:60],special=[],thumb_t=round((s0+s1)/2,3),section=sec,intensity=it,why=note+' (int %s)'%it)
    shots.append(d)
shots[-1]['special']=['fade_out'];shots[-1]['needs']=shots[-1]['needs']+['fade_out']
# adjacency check
for a,c in zip(shots,shots[1:]):
    ca=a['camera'];cc=c['camera']
    if ca==cc and ca!='panels':
        va=a['aspect']=='9:16';vc=c['aspect']=='9:16'
        za=a['zoom_end'];zc=c['zoom_start']
        ratio=max(za,zc)/min(za,zc)
        if va!=vc: print('VERT POP',a['i'],c['i'])
        elif ratio<1.5 and a['subject']==c['subject'] and a['_key']==c['_key'] or (ratio<1.5 and a['subject']==c['subject']): print('JUMP',a['i'],c['i'],a['_key'],c['_key'],round(ratio,2))
        else: print('same cam ok?',a['i'],c['i'],a['_key'],c['_key'])
# seconds per role
sub={'keys':0,'guitar':0,'drums':0,'bass':0,'band':0};vis={'keys':0,'guitar':0,'drums':0,'bass':0}
for s in shots:
    if s['camera']=='panels':
        for p in s['panels']: sub[p['role']]+=s['dur']/len(s['panels'])
    elif len(s['roles_visible'])==4: sub['band']+=s['dur']
    else: sub[s['subject']]+=s['dur']
    for r in s['roles_visible']: vis[r]+=s['dur']
durs=sorted(s['dur'] for s in shots)
for s in shots: s.pop('_key',None)
plan={'song':'13','title':'Separate Ways','version':'v1 director draft 2026-11-30','fps':30,'n_shots':len(shots),'median_shot_s':round(durs[len(durs)//2],2),'mean_shot_s':round(sum(durs)/len(durs),2),'end':b.fr(sp.END),'fade_out':sp.FADE,
'sources':{'GoPro1':'_derived/media/GoPro1/13-Separate Ways.mp4 (song 0-37.753, file t = song+0.267); 13-Separate Ways-02.mp4 (song 37.82-340.84, file t = song-37.82). No shot straddles 37.753-37.82.','GoPro2':'_derived/media/GoPro2/13-Separate Ways.mp4: file t = song','Nikon':'_derived/media/Nikon/13-Separate Ways.mp4: file t = song+4.617, covers song 0-334.24 (not used after 334.24)'},
'rect_format':'source pixels [x0,y0,x1,y1] in the RAW _derived/media files, zoom = 1440 / rect height; 9:16 = vertical slice with blurred fill; panels = N vertical panels',
'zoom_limits':'GoPro1 <=1.54x, GoPro2 <=3.16x, Nikon <=2.0x (all shots inside)',
'music_end':'Last chord ~335.0 (drums stem -46 dB at 335.2, drop 335.67); applause/ring to 340.8; "Jump to the 90s?" talk 340.8. Fade 335.4-338.9.',
'seconds_per_role_as_subject':{k:round(v,1) for k,v in sub.items()},'seconds_per_role_visible':{k:round(v,1) for k,v in vis.items()},
'roles_note':'subject "band" = wide shots showing all four; lead vocal = bass (verses F#4-A4), keys sings harmony; guitar solos 12-34, 110-122, 197-234, 237-255, 283-317.',
'text_room':'lower third: crops keep stage floor/monitors/crowd heads in the bottom part; GoPro1 dead areas ceiling rig (y<700) and left wall.',
'shots':shots}
json.dump(plan,open('$VIBECUT_SHOW_ROOT/_derived/check/director/13-plan.json','w'),indent=1)
print(len(shots),plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_role_as_subject'],plan['seconds_per_role_visible'])
