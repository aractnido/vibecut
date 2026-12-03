import json, math, statistics
W,H=3840,2160
def gcx(cam,subj,t):
    if cam=='Nikon':
        return {'guitar':1500 if t<120 else (1550 if t<180 else 1400),'bass':2650 if t<110 else (2480 if t<178 else 2700),'drums':1700,'keys':640,'band':1700,'gd':1550}[subj]
    if cam=='GoPro1':
        return {'guitar':2040,'bass':2900 if t<110 else 2840,'band':2400,'drums':2800,'gd':2400}[subj]
    return 1780
CY={'Nikon':{'guitar':1000,'bass':1050,'drums':1100,'keys':1030,'band':1100,'gd':1050},
    'GoPro1':{'guitar':1330,'bass':1380,'band':1350,'drums':1400,'gd':1350},'GoPro2':{'band':1260}}
MINH={'GoPro1':935,'Nikon':720,'GoPro2':456}
def rect(cam,cx,cy,h,asp):
    w=h*asp
    if h>H: h=H;w=h*asp
    if w>W: w=W;h=w/asp
    x0=min(max(cx-w/2,0),W-w); y0=min(max(cy-h/2,0),H-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
ROLE={'guitar':['guitar'],'bass':['bass'],'keys':['keys'],'drums':['drums'],'band':['guitar','keys','drums','bass'],'gd':['guitar','drums']}
S=[]
def a(s,e,cam,subj,h,mv,sec,why,**kw): S.append(dict(start=s,end=e,camera=cam,subj=subj,h=h,mv=mv,sec=sec,why=why,**kw))
NW=1800
a(0,2.16,'Nikon','band',NW,'push','A1','riff alone, hits 0.47/1.03: band wide establishes the room')
a(2.16,5.03,'GoPro1','guitar',935,'pull','A1','quiet bar 2.16 (intensity 0), riff guitar on the side camera')
a(5.03,7.88,'Nikon','keys',720,'push','A1','build 5.98; keys high voice 5.42-6.76 on screen')
a(7.88,9.79,'GoPro2','band',675,'push','A1','bar cut, the back-of-room view; band and sign clear before the crowd closes in')
a(9.79,11.70,'Nikon','gd',1080,'push','A1','bar cut, guitar with drummer behind before the kick-in')
a(11.70,13.60,'GoPro1','bass',1200,None,'A1','drums enter at 11.70: cut ON the kick-in to the bassist, whole')
a(13.60,15.51,'Nikon','drums',720,None,'A1','drum groove bar, drummer tight')
a(15.51,19.34,'Nikon','bass',1080,'push','B2','verse start 15.51, breath before the voice at 19.34; slow push on bass')
a(19.34,25.10,'GoPro1','guitar',1200,'push','B2','vocal entry 19.34 "Come as you are": singer, slow push over 3 bars')
a(25.10,28.94,'Nikon','keys',1080,'push','B2','keys high harmony 25.3-26.75, then "as a friend" 27.96')
a(28.94,32.79,'Nikon','bass',720,None,'B2','bass medium-tight on "as a friend, as an old enemy"')
a(32.79,36.64,'Nikon','keys',1200,'pull','B2','keys harmony 33.7-34.3; wider than the 25.1 keys shot')
a(36.64,42.39,'GoPro1','guitar',1000,'pull','B2','"take a climb, hurry up" 35.5-42.86: singer, long slow pull (5.8 s)')
a(42.39,46.21,'Nikon','guitar',900,'push','B2','"take a breath" 43.74, intimate push on singer')
a(46.21,50.04,'GoPro1','bass',1200,'push','B2','"as a friend, as an old memory" 43.7-50.5; bass whole, harmony 49.05')
a(50.04,51.95,'Nikon','drums',720,None,'B2','intensity 0.716 -> 0.92: drummer on the lead-in bar')
a(51.95,53.87,'Nikon','band',NW,None,'B2','bar 51.95 intensity 0.92 hit, band wide still')
a(53.87,55.80,'GoPro1','guitar',935,'push','C3','refrain 1 downbeat 53.87 (intensity 0.80): tight on singer')
a(55.80,57.72,'Nikon','bass',720,None,'C3','refrain bar cut, bass')
a(57.72,59.65,'Nikon','keys',1080,None,'C3','refrain bar cut, keys (changes subject)')
a(59.65,61.58,'GoPro1','band',1250,None,'C3','refrain end 0.91: GoPro1 wide of the whole stage')
a(61.58,65.43,'Nikon','band',NW,'push','B4','verse 2 (0.75 -> 0.62): wide, slow push')
a(65.43,69.29,'GoPro1','guitar',1200,'push','B4','"Come, just come" 65.62 entry: singer')
a(69.29,71.22,'GoPro1','band',1250,None,'B4','quietest bars 69-75 (0.49-0.50): GoPro1 stage wide')
a(71.22,75.07,'Nikon','keys',900,'push','B4','keys high voice 71.49-72.98, 0.65 -> 0.49')
a(75.07,78.94,'GoPro1','bass',1200,'push','B4','"as a trend, as a brand" to 81.4: bass whole, lift 0.68 -> 0.72')
a(78.94,82.83,'Nikon','guitar',1000,'push','B4','guitar into the refrain, 79.97 harmony; push')
a(82.83,84.78,'Nikon','drums',720,None,'B4','intensity 0.99 at 82.83: drum fill into refrain 2')
a(84.78,86.70,'GoPro1','band',1250,None,'C5','refrain 2 crash 84.78 (0.80): stage wide')
a(86.70,88.63,'Nikon','bass',720,None,'C5','bar cut, bass tight (0.92)')
a(88.63,90.56,'GoPro1','guitar',935,None,'C5','"memoria" 88.14: singer tight')
a(90.56,92.48,'Nikon','keys',720,None,'C5','keys tight, bar 90.56 0.93')
a(92.48,94.41,'Nikon','band',NW,None,'C5','band wide (2.5x from the keys shot)')
a(94.41,96.33,'GoPro1','bass',1200,None,'C5','bass whole')
a(96.33,98.25,'Nikon','drums',720,None,'C5','bar 96.33 intensity 1.00 peak of the refrain: drummer')
a(98.25,102.06,'GoPro1','guitar',1100,'push','C5','"I dont, no I dont" 98.98: vertical portrait, held 2 bars',aspect='9:16')
a(102.06,103.94,'Nikon','bass',720,None,'C5','back to horizontal on another camera, bass')
a(103.94,105.83,'GoPro1','guitar',935,None,'C5','guitar tight')
a(105.83,107.72,'Nikon','band',NW,'push','C5','refrain 2 closing bar, wide before the instrumental')
a(107.72,111.53,'Nikon','guitar',1080,'push','D6','instrumental D6 107.72 (0.87): guitar, push over 2 bars')
a(111.53,113.43,'GoPro1','bass',1200,None,'D6','bar cut, bass whole')
a(113.43,115.33,'Nikon','drums',720,None,'D6','drummer, bar cut')
a(115.33,117.22,'GoPro1','guitar',935,None,'D6','guitar tight')
a(117.22,119.11,'Nikon','keys',720,None,'D6','bar 117.22 dip (0.71): keys')
a(119.11,120.99,'Nikon','band',NW,None,'D6','intensity back to 0.88: wide')
a(120.99,124.77,'Nikon','keys',1080,None,'D6','three panels, 2 bars, bar 120.99 (0.92): keys | guitar | bass, three different angles',panels=[('Nikon','keys'),('GoPro1','guitar'),('Nikon','bass')])
a(124.77,128.54,'GoPro1','guitar',1200,'pull','D6','2 bars guitar, slow pull')
a(128.54,130.43,'Nikon','drums',720,None,'D6','drummer bar cut')
a(130.43,132.31,'GoPro1','bass',1200,None,'D6','bass whole')
a(132.31,136.09,'Nikon','gd',1080,'push','D6','guitar + drummer medium, 2 bars push')
a(136.09,137.97,'GoPro1','band',1250,None,'D6','stage wide')
a(137.97,139.85,'Nikon','keys',720,None,'D6','keys tight')
a(139.85,141.73,'GoPro1','bass',1200,None,'D6','vertical bass whole, bar cut',aspect='9:16')
a(141.73,143.62,'Nikon','guitar',720,None,'D6','guitar tight, back to horizontal on Nikon')
a(143.62,145.50,'GoPro1','drums',935,None,'D6','drummer + bass side view')
a(145.50,147.38,'Nikon','drums',720,None,'D6','drummer tight (second angle)')
a(147.38,149.27,'Nikon','band',NW,None,'D6','wide, 2.5x from the drummer')
a(149.27,151.16,'GoPro1','guitar',935,None,'D6','guitar tight')
a(151.16,153.04,'Nikon','bass',720,None,'D6','bass tight into refrain 3')
a(153.04,156.86,'GoPro1','band',1250,'push','C7','refrain 3 (bar 153.04 dip .77 then .89): GoPro1 stage wide, slow push, 2 bars')
a(156.86,158.77,'Nikon','guitar',900,None,'C7','guitar')
a(158.77,160.68,'GoPro1','bass',1200,None,'C7','bass whole')
a(160.68,162.60,'Nikon','keys',720,None,'C7','keys')
a(162.60,164.51,'GoPro1','guitar',935,None,'C7','build into the peak bar 164.51')
a(164.51,166.43,'Nikon','drums',720,None,'C7','PEAK bar 164.51 (0.97): cut ON the bar, drummer')
a(166.43,168.34,'GoPro1','bass',1200,None,'C7','bass whole (0.95)')
a(168.34,170.23,'Nikon','guitar',720,None,'C7','guitar tight')
a(170.23,172.12,'Nikon','keys',1000,None,'C7','two panels: keys (Nikon) | bass (GoPro1)',panels=[('Nikon','keys'),('GoPro1','bass')])
a(172.12,174.00,'Nikon','band',NW,None,'C7','wide breath')
a(174.00,175.89,'GoPro1','guitar',935,None,'C7','guitar tight')
a(175.89,177.75,'Nikon','bass',720,None,'C7','bass tight')
a(177.75,181.48,'Nikon','gd',1080,'push','C7','2 bars, guitar + drums medium, slow push to the end of the refrain')
a(181.48,183.34,'GoPro1','band',1250,None,'C7','stage wide before the last section')
a(183.34,187.12,'Nikon','band',NW,'push','D8','D8 begins (0.88 -> 0.78), "I dont know how to talk about it" 185: wide, slow push')
a(187.12,190.89,'Nikon','keys',1000,'push','D8','keys high voice 188.33-189.97, slow push')
a(190.89,196.59,'GoPro1','guitar',1200,'push','D8','quiet section 0.72-0.76: long 5.7 s singer shot, slow push')
a(196.59,202.20,'Nikon','bass',1000,'pull','D8','5.6 s bass, slow pull; memoria 194-205')
a(202.20,205.91,'Nikon','drums',720,'push','D8','build 0.82 -> 0.87 into the finale, drummer')
a(205.91,207.74,'GoPro1','guitar',935,None,'E9','finale E9 205.91 (0.88): guitar')
a(207.74,211.38,'Nikon','keys',1080,'push','E9','keys high voice 207-208.5 and 210.2, slow push 3.6 s')
a(211.38,214.80,'Nikon','band',NW,'pull','E9','final held wide through the last vocal; fade 211.2-214.8, finishes before the talk at 214.94',special=['fade_out'])
fps=30
shots=[]
for i,s in enumerate(S):
    cam=s['camera'];t0=s['start'];t1=s['end'];dur=t1-t0
    asp=16/9
    sub=s['subj']
    vert=s.get('aspect')=='9:16'
    if vert: asp=0.5625
    cx=gcx(cam,sub,t0);cy=CY[cam][sub]
    h0=s['h']
    h1=h0
    if s['mv']:
        r=math.exp(0.035*dur); h1=h0/r if s['mv']=='push' else h0*r
        h1=max(h1,MINH[cam]); h1=min(h1,H)
    mvs=None if h1==h0 else s['mv']
    sh=dict(i=i,start=t0,end=t1,camera=cam,subject=sub,framing=None,aspect=s.get('aspect','16:9'),fill='blur' if vert else None,
            panels=None,rect_start_px=rect(cam,cx,cy,h0,asp),rect_end_px=rect(cam,cx,cy,h1,asp),
            move=mvs,cut='plain',section=s['sec'],why=s['why'])
    if 'panels' in s:
        pl=[]
        n=len(s['panels'])
        for pc,ps in s['panels']:
            hh=1000
            if n==3: hh=1080 if pc=='Nikon' else 935
            if n==2: hh=1000 if pc=='Nikon' else 1200
            pa=(2560/n)/1440
            pl.append(dict(camera=pc,subject=ps,rect=rect(pc,gcx(pc,ps,t0),CY[pc][ps],hh,pa)))
        sh['panels']=pl; sh['camera']='panels'
        sh['subject']='+'.join(p['subject'] for p in pl)
    if 'special' in s: sh['special']=s['special']
    sh['zoom_start']=round(1440/(sh['rect_start_px'][3]-sh['rect_start_px'][1]),2)
    sh['zoom_end']=round(1440/(sh['rect_end_px'][3]-sh['rect_end_px'][1]),2)
    sh['framing']=f"{sub} {'wide' if h0>=1700 else ('medium' if h0>=1000 else 'tight')}"
    shots.append(sh)
for p,q in zip(shots,shots[1:]):
    assert abs(p['end']-q['start'])<1e-6,(p['i'],)
    if p['camera']==q['camera'] and p['camera']!='panels' and p['subject']==q['subject']:
        print('jump same cam+subject',p['i'],q['i'])
    if p['camera']==q['camera'] and p['camera']!='panels':
        zp=1440/(p['rect_end_px'][3]-p['rect_end_px'][1]); zq=q['zoom_start']
        if max(zp,zq)/min(zp,zq)<1.5 and p['subject']==q['subject']: print('size',p['i'],q['i'])
dur=[s['end']-s['start'] for s in shots]
subj={'guitar':0,'keys':0,'drums':0,'bass':0,'band':0,'gd':0}
vis={'guitar':0,'keys':0,'drums':0,'bass':0}
for s in shots:
    d=s['end']-s['start']
    items=[(p['subject'],d/len(s['panels'])) for p in s['panels']] if s['panels'] else [(s['subject'],d)]
    for k,v in items:
        subj[k]+=v
        for r in ROLE[k]: vis[r]+=v
SRC={'GoPro1':"_derived/media/GoPro1/14-Come As You Are.mp4 raw 3840x2160: file t = song",
'GoPro2':"_derived/media/GoPro2/14-Come As You Are.mp4 raw: file t = song - 0.118 (one shot, 7.88-9.79; the crowd blocks the band afterwards)",
'Nikon':"_derived/media/Nikon/14-Come As You Are.mp4 raw 4K: file t = song + 0.116"}
plan=dict(song='14',title='Come As You Are',version='v1 director draft 2026-11-30',fps=fps,n_shots=len(shots),
 median_shot_s=round(statistics.median(dur),2),mean_shot_s=round(statistics.mean(dur),2),end=214.8,fade_out=[211.2,214.8],sources=SRC,
 rect_format="source pixels [x0,y0,x1,y1] in the RAW _derived/media files; zoom = 1440 / rect height; vertical = 9:16 slice, blur fill; panels = N vertical panels, rect aspect (2560/N)/1440",
 seconds_per_subject={k:round(v,1) for k,v in subj.items()},
 seconds_per_role_visible={k:round(v,1) for k,v in vis.items()},
 roles_note="lead vocal not verified per line: guitar and bass alternate on sung lines; keys sings the high harmonies (25.3, 33.7, 41.4, 49.05, 71.5, 188.3, 207-214) and is shown on most of them",
 music_end="band plays to ~214.2 (last vocal 214.17); 'God bless you' at 214.94, so fade 211.2-214.8",
 shots=shots)
json.dump(plan,open('$VIBECUT_SHOW_ROOT/_derived/check/director/14-plan.json','w'),indent=1)
print(len(shots),plan['median_shot_s'],plan['mean_shot_s'],plan['seconds_per_subject'],plan['seconds_per_role_visible'])
