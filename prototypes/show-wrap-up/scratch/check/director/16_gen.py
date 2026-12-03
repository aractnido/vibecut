import json,math,sys
FPS=30
OFF={'GoPro1':0.0,'GoPro2':0.118,'Nikon':-0.592}
MAXZ={'GoPro1':1.54,'GoPro2':3.16,'Nikon':2.0}
SRC={c:f"_derived/media/{c}/16-Don't Cry.mp4" for c in OFF}
W,H=3840,2160
def rect(cx,cy,z,asp=16/9):
    h=1440/z; w=h*asp
    x0=min(max(cx-w/2,0),W-w); y0=min(max(cy-h/2,0),H-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
# subject positions per cam (src px)
P={'Nikon':{'keys':(560,960),'guitar':(1700,880),'bass':(2700,900),'wide':(1760,1130),'drums':(1800,1000)},
   'GoPro1':{'guitar':(1990,1480),'keys':(2150,1450),'drums':(2800,1350),'bass':(3150,1300),'band':(2300,1400),'gk':(2050,1480)},
   'GoPro2':{'guitar':(1850,1100),'keys':(1300,1130),'drums':(1920,1130),'bass':(2300,1100),'band':(1800,1130)}}
# (start,end,cam,subject,z0,z1,aspect,section,why, extra)
S=[]
def add(a,b,cam,sub,z0,z1=None,asp='16:9',sec='',why='',**k):
    S.append(dict(start=a,end=b,camera=cam,subject=sub,z0=z0,z1=z1 if z1 else z0,aspect=asp,section=sec,why=why,**k))
exec(open('$VIBECUT_SHOW_ROOT/_derived/check/director/16_shots.py').read())

bars=json.load(open('$VIBECUT_SHOW_ROOT/metadata/song_map/16.json'))['bars']
dyn=json.load(open('$VIBECUT_SHOW_ROOT/metadata/dynamics/16.json'))
bi=dyn['bar_intensity']
def inten(a,b):
    v=[bi[i] for i,t in enumerate(bars) if i<len(bi) and a-1.9<=t<b]
    return round(sum(v)/len(v),2) if v else None
ROLES={'keys':['keys'],'guitar':['guitar'],'bass':['bass'],'drums':['drums'],'band':['guitar','keys','drums','bass']}
VIS={('Nikon','keys'):['keys'],('Nikon','guitar'):['guitar'],('Nikon','bass'):['bass'],('GoPro1','guitar'):['guitar','keys'],('GoPro1','keys'):['keys','guitar'],('GoPro1','drums'):['drums'],('GoPro1','bass'):['bass'],('GoPro2','keys'):['keys'],('GoPro2','guitar'):['guitar'],('GoPro2','bass'):['bass']}
out=[];sec={r:0.0 for r in['guitar','keys','bass','drums']};vis=dict(sec)
errs=[]
prev=None
def mk(cam,sub,z,asp):
    a={'16:9':16/9,'9:16':9/16}.get(asp)
    if asp.startswith('panel'): a=1
    if z>MAXZ[cam]+1e-6: errs.append(f'zoom {cam} {z}')
    cx,cy=P[cam][('wide' if (cam=='Nikon' and sub=='band') else sub)]
    if asp=='9:16' and cam=='Nikon' and sub=='keys': cx=240
    return rect(cx,cy,z,a)
for i,s in enumerate(S):
    a,b=s['start'],s['end']
    if prev and abs(prev['end']-a)>1e-6: errs.append(f'gap {i}')
    s['i']=i;s['dur']=round(b-a,2)
    asp=s['aspect']
    if asp=='panels':
        pn=[]
        for cam,sub,z in s['panels']:
            h=1440/z;w=h*(2560/len(s['panels']))/1440
            cx,cy=P[cam][('wide' if (cam=='Nikon' and sub=='band') else sub)];r=rect(cx,cy,z,w/h)
            pn.append(dict(camera=cam,role=sub,rect=r,zoom=z,source_file=SRC[cam],file_t_start=round(a-OFF[cam],3)))
        s['panels']=pn
        s['rect0']=s['rect1']=pn[0]['rect']
        roles=[p['role'] for p in pn]
        fmt='panels'
    else:
        s['rect0']=mk(s['camera'],s['subject'],s['z0'],asp);s['rect1']=mk(s['camera'],s['subject'],s['z1'],asp)
        roles=VIS.get((s['camera'],s['subject']),ROLES.get(s['subject'],[])) if s['subject']!='band' else ROLES['band']
        if s['subject']=='band' and s['camera']=='GoPro2' and s['z0']>=2.2: pass
        fmt=asp
    s['fmt']=fmt
    # checks
    if prev and not (prev['fmt']=='16:9' and fmt=='16:9'):
        if prev['camera']==s['camera'] and (prev['fmt']=='9:16' or fmt=='9:16') and fmt!=prev['fmt'] : errs.append(f'vertical pop {i}')
    if prev and prev['camera']==s['camera'] and prev['fmt']=='16:9' and fmt=='16:9':
        if not (prev['subject']!=s['subject'] and True) and max(prev['z1'],s['z0'])/min(prev['z1'],s['z0'])<1.5: errs.append(f'jump cut {i}')
        elif prev['subject']==s['subject'] and max(prev['z1'],s['z0'])/min(prev['z1'],s['z0'])<1.5: errs.append(f'jump cut {i}')
    if fmt=='9:16' and prev and prev['camera']==s['camera']: errs.append(f'vertical same cam neighbor {i}')
    s['roles']=roles
    for r in roles:
        vis[r]+=b-a
    if s['subject'] in sec: sec[s['subject']]+=b-a
    elif s['subject']=='band':
        for r in sec: sec[r]+=(b-a)
    if asp=='panels':
        for r in roles: sec[r]+=(b-a)
    prev=s
for i in range(1,len(S)):
    if S[i]['camera']==S[i-1]['camera']=='GoPro2' and S[i]['fmt']=='9:16': errs.append('gp2 vertical')
print('ERR',errs)
durs=sorted(s['dur'] for s in S)
n=len(S);med=durs[n//2] if n%2 else (durs[n//2-1]+durs[n//2])/2
print(n,'median',med,'mean',round(sum(durs)/n,2))
print('subject',{k:round(v,1) for k,v in sec.items()});print('visible',{k:round(v,1) for k,v in vis.items()})
shots=[]
for s in S:
    cam=s['camera']
    d=dict(i=s['i'],start=s['start'],end=s['end'],dur=s['dur'],start_frame=round(s['start']*FPS),end_frame=round(s['end']*FPS),camera=cam,source_file=SRC[cam],file_t_start=round(s['start']-OFF[cam],3),subject=s['subject'],roles_visible=s['roles'],framing=f"{s['subject'].upper()}_{s['fmt']}",aspect=('panels' if s['fmt']=='panels' else s['aspect']),fill=('blur' if s['aspect']=='9:16' else None),rect_start_px=s['rect0'],rect_end_px=s['rect1'],zoom_start=round(1440/(s['rect0'][3]-s['rect0'][1]),2),zoom_end=round(1440/(s['rect1'][3]-s['rect1'][1]),2),panels=s['panels'] if s['fmt']=='panels' else None,freeze=False,move=('still' if s['z0']==s['z1'] else ('servo push in' if s['z1']>s['z0'] else 'servo pull out')),cut='plain (hard)',cut_on=s['cut'],special=s.get('special',[]),needs=(['fade_out'] if s.get('special') else [])+(['vertical_9_16_fill'] if s['aspect']=='9:16' else [])+(['panels'] if s['fmt']=='panels' else []),thumb_t=round((s['start']+s['end'])/2,2),section=s['section'],intensity=inten(s['start'],s['end']),why=s['why'])
    if s['z0']!=s['z1']: d['rate_log_per_s']=round(math.log(s['z1']/s['z0'])/s['dur'],3)
    else: d['rate_log_per_s']=0.0
    shots.append(d)
plan=dict(song='16',title="Don't Cry",version='v1 director draft 2026-11-30',fps=FPS,n_shots=n,median_shot_s=med,mean_shot_s=round(sum(durs)/n,2),end=274.0,fade_out=[271.0,274.0],
 sources={'GoPro1':"_derived/media/GoPro1/16-Don't Cry.mp4 (raw 3840x2160): file t = song",'GoPro2':"_derived/media/GoPro2/16-Don't Cry.mp4: file t = song - 0.118",'Nikon':"_derived/media/Nikon/16-Don't Cry.mp4: file t = song + 0.592"},
 rect_format="source pixels [x0,y0,x1,y1] in the raw _derived/media files; zoom = 1440 / rect height; 9:16 = vertical slice with blurred fill; panels = N vertical panels of different cameras",
 zoom_limits='GoPro1 1.54, GoPro2 3.16, Nikon 2.0',
 seconds_per_role_as_subject={k:round(v,1) for k,v in sec.items()},seconds_per_role_visible={k:round(v,1) for k,v in vis.items()},
 roles_note='Lead vocal assumed guitar (centre mic); bass and keys backing. Music ends ~272.9 (last chord); song file ends 274.0; fade 271.0-274.0.',shots=shots)
json.dump(plan,open('$VIBECUT_SHOW_ROOT/_derived/check/director/16-plan.json','w'),indent=1)
json.dump(S,open('$VIBECUT_SHOW_ROOT/_derived/check/director/16_S.json','w'),default=str)
