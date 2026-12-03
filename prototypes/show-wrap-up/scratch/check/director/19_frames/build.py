import json,subprocess,os,sys
BASE='$VIBECUT_SHOW_ROOT/'
R={ 'N_wide':[0,240,3200,2040],'N_wide2':[100,330,2900,1905],'N_keys':[30,720,1310,1440],'N_keys2':[100,780,1180,1387],
'N_gtr':[1000,600,2280,1320],'N_gtr_w':[800,480,2720,1560],'N_bass':[2400,560,3680,1280],'N_bass_w':[2150,440,3750,1340],
'N_kg':[100,560,2020,1640],'N_gb':[1300,560,3220,1640],
'G1_band':[1300,650,3700,2000],'G1_band2':[1450,700,3500,1853],'G1_gtr':[1200,780,2864,1716],'G1_gtr_w':[1000,700,3000,1825],
'G1_drum':[2178,760,3840,1695],'G1_drum_w':[1900,700,3840,1792],'G1_dt':[2080,880,3360,1600],
'G1_dance':[100,1230,1700,2130],
'G2_wide':[1050,880,2650,1780],'G2_wide2':[1150,900,2550,1688]}
exec(open(BASE+'_derived/check/director/19_frames/shots.py').read())
def fix(r):
    x0,y0,x1,y1=r;w=x1-x0;h=round(w*9/16);y1=y0+h
    if y1>2160: y0-=y1-2160;y1=2160
    return [x0,y0,x1,y1]
dy=json.load(open(BASE+'metadata/dynamics/19.json'))
bars=dy['bars'];bi=dy['bar_intensity']
def inten(a,b):
    v=[bi[i] for i,t in enumerate(bars) if a-1.6<t<b]
    return round(sum(v)/len(v),2) if v else None
sec=dy['sections']
def secn(t):
    for s in sec:
        if s['t0']<=t<s['t1']: return s['name']
    return sec[-1]['name']
cams={'N':('Nikon',-0.693,'_derived/media/Nikon/19-Home Sweet Home.mp4'),'G1':('GoPro1',0.0,'_derived/media/GoPro1/19-Home Sweet Home.mp4'),'G2':('GoPro2',0.246,'_derived/media/GoPro2/19-Home Sweet Home.mp4')}
shots=[];t=0.0;role={'keys':0,'guitar':0,'drums':0,'bass':0}
nm={'k':'keys','g':'guitar','d':'drums','b':'bass'}
for i,(e,c,subj,rl,r0,r1,why) in enumerate(S):
    cam=cams[c][0]
    a=round(t*30)/30;b=round(e*30)/30
    s0=fix(R[r0]);s1=fix(R[r1])
    z=lambda r:round(1440/(r[3]-r[1]),2)
    mv='hold' if s0==s1 else 'push' if z(s1)>z(s0) else 'pull'
    shots.append(dict(i=i,start=round(a,3),end=round(b,3),dur=round(b-a,2),start_frame=round(a*30),end_frame=round(b*30),camera=cam,
      source_file=cams[c][2],file_t_start=round(a-cams[c][1],3),subject=subj,roles_visible=[nm[x] for x in rl],framing=r0+('->'+r1 if r0!=r1 else ''),
      aspect='16:9',fill=None,panels=None,rect_start_px=s0,rect_end_px=s1,zoom_start=z(s0),zoom_end=z(s1),move=mv,
      cut='hard plain',section=secn(a),intensity=inten(a,b),why=why))
    for x in rl: role[nm[x]]+=b-a
    t=b
d=[s['dur'] for s in shots]
d2=sorted(d)
plan=dict(song='19',title='Home Sweet Home',version='v1 director draft',fps=30,n_shots=len(shots),median_shot_s=d2[len(d2)//2],mean_shot_s=round(sum(d)/len(d),2),end=240.0,
 fade_out=[236.2,240.0],
 sources={'GoPro1':'raw 3840x2160, file t = song','GoPro2':'raw, file t = song - 0.246 (song 0.246-239.26)','Nikon':'raw, file t = song + 0.693'},
 rect_format='source pixels [x0,y0,x1,y1] in RAW _derived/media files; zoom = 1440/rect height',
 seconds_per_role_visible={k:round(v,1) for k,v in role.items()},
 note='audio runs to 240.0 without a stop (no talk found in the stems; "for Phone3" at 230 in whisper is likely wrong), so the fade is at the clip end',
 shots=shots)
shots[-1]['special']=['fade_out']
json.dump(plan,open(BASE+'_derived/check/director/19-plan.json','w'),indent=1)
print(len(shots),plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_role_visible'])
if len(sys.argv)>1:
    os.makedirs(BASE+'_derived/check/director/19_frames/th',exist_ok=True)
    cm={v[0]:v for v in cams.values()}
    for s in shots:
        c=cm[s['camera']]
        mid=(s['start']+s['end'])/2; ft=mid-c[1]
        x0,y0,x1,y1=s['rect_start_px']
        out=f"{BASE}_derived/check/director/19_frames/th/{s['i']:02d}.jpg"
        vf=f"crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=384:216"
        subprocess.run(['ffmpeg','-v','error','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',BASE+c[2],'-frames:v','1','-vf',vf,'-y',out])
