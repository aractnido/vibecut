import json, math
B=json.load(open('$VIBECUT_SHOW_ROOT/metadata/song_map/11.json'))['bars']
D=json.load(open('$VIBECUT_SHOW_ROOT/metadata/dynamics/11.json'))
FPS=30
END=226.0
def fr(t): return round(t*FPS)/FPS
def bt(i): return B[i] if i<len(B) else END
def inten(t0,t1):
    xs=[D['bar_intensity'][i] for i in range(len(B)) if t0-0.1<=B[i]<t1] or [0.2]
    return round(sum(xs)/len(xs),2)
def sec(t):
    s='intro'
    for x in D['sections']:
        if x['t0']<=t+1e-6: s=x['name']
    return s
def interp(pts,t):
    for (a,xa),(b,xb) in zip(pts,pts[1:]):
        if a<=t<=b: return xa+(xb-xa)*(t-a)/(b-a)
    return pts[-1][1]
BASS=[(0,2850),(30,2600),(70,2870),(110,2780),(140,3050),(165,3050),(200,2850),(222,3100)]
GUIT=[(0,2000),(30,1920),(70,1980),(110,1950),(140,2150),(165,2000),(222,2050)]
def bass_x(t): return interp(BASS,t)
def guitar_x(t): return interp(GUIT,t)
def rect(cx,cy,w,W=3840,H=2160):
    h=w*9/16
    x0=min(max(cx-w/2,0),W-w); y0=min(max(cy-h/2,0),H-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
def G1(sub,t,size='m'):
    mult={'t':1,'m':1.25,'w':1.7}[size]
    base=1662*mult
    if sub=='guitar': return rect(guitar_x(t),1520,base)
    if sub=='keys': return rect(2230,1440,base*1.0)
    if sub=='drums': return rect(2650,1480,base*1.1)
    if sub=='bass': return rect(bass_x(t)-80,1560,max(base*1.1,1900))
    if sub=='wide': return [1300,732,3820,2150]
def G2(sub,t,size='m'):
    mult={'t':1,'m':1.15,'w':2.0}[size]
    if sub=='keys': return rect(1450,1150,810*mult)
    if sub=='guitar': return rect(1830,1140,900*mult)
    if sub=='bass': return rect(2200,1140,900*mult)
    if sub=='drums': return rect(1860,1170,900*mult)
    if sub=='band': return rect(1850,1140,1200*(1 if size=='t' else 1.3))
    if sub=='wide': return rect(1850,1240,1700)
LIM={'GoPro1':1662,'GoPro2':456*16/9}
OFF={'GoPro1':0.0,'GoPro2':-0.753}
FILE={'GoPro1':"_derived/media/GoPro1/11-We're not gonna take it.mp4",'GoPro2':"_derived/media/GoPro2/11-We're not gonna take it.mp4"}
ROLE={'guitar':['guitar'],'keys':['keys'],'drums':['drums'],'bass':['bass'],'wide':['guitar','keys','drums','bass'],'band':['guitar','keys','drums','bass']}
S=[]
def add(b,n,cam,sub,size='m',mv=None,why=''): S.append((b,n,cam,sub,size,mv,why))
S.append((-1,0,'GoPro1','wide','w','push',"Count-in/banter 0-4.2 (intensity 0): the whole band wide, a slow servo push into the stage; the music has not started."))
add(0,2,'GoPro1','guitar','m','push',"Bars 0-1 (4.2-7.45, intensity 0.2): quiet riff intro, guitar tight with a slow push; long shot while the song breathes.")
add(2,2,'GoPro2','band','m','push',"Bars 2-3 (7.45-10.7, 0.29): second angle for the lead-in, band with a slow push; cut lands on the 10.7 build.")
add(4,2,'GoPro1','guitar','t','pull',"10.70 build (+5 dB), first 'we're not gonna take it' (vocal 10.4): hard cut ON it, guitar singer, pull.")
add(6,2,'GoPro2','bass','m','push',"Chorus 1 second half (13.94, 0.38): bass singer from behind the crowd.")
add(8,2,'GoPro1','bass','m','pull',"B2 17.18 'no we ain't gonna take it' (0.47-0.59): bass on G1, whole body.")
add(10,2,'GoPro2','guitar','m','push',"Intensity jumps to 0.79 at 20.45: guitar + drummer behind, GoPro2 push.")
add(12,1,'GoPro1','drums','m','push',"C3 23.71 short instrumental, one-bar cuts: drummer.")
add(13,1,'GoPro2','keys','m','pull',"C3 25.30 keys one bar, then the breath at 26.9.")
add(14,2,'GoPro1','wide','m','push',"26.90-30.09 breath before verse 1: band wide on G1, slow push, still before the verse.")
add(16,3,'GoPro1','guitar','m','push',"D4 30.09 verse 1 (vocal 30.46, 0.84): 3-bar shot (4.8 s) on the guitar singer, slow push.")
add(19,1,'GoPro2','bass','m','pull',"One bar into C5 (34.92): bass singer, change of camera.")
add(20,2,'GoPro1','keys','m','push',"C5 36.52: keys, size/subject contrast with the previous G1 guitar shot.")
add(22,2,'GoPro2','guitar','m','pull',"39.74-42.96: guitar on the second camera.")
add(24,3,'GoPro1','bass','m','push',"D6 42.96 (guitar fill bar, 0.82): bass 3 bars.")
add(27,1,'GoPro2','drums','t','pull',"47.78 one-bar drummer on the bar before C7.")
add(28,2,'GoPro1','guitar','t','push',"C7 49.39 vocal 'we're not gonna take it' 52.3: the guitar singer tight, push.")
add(30,1,'GoPro2','band','t','push',"Chorus 52.59: both singers and band, G2 tight band.")
add(31,1,'GoPro1','bass','t','push',"54.20 bar into the refrain: bass tight.")
add(32,2,'GoPro2','keys','m','push',"D8 55.80 'no we ain't gonna take it' (vocal 55.5): keys on G2.")
add(34,2,'GoPro1','guitar','m','pull',"'anymore' 58.1-61.9 on the guitar singer, G1 pull.")
add(36,3,'GoPro2','bass','m','pull',"C9 62.21 'Joy of some constant being' 65.0: bass 3 bars.")
add(39,1,'GoPro1','drums','m','push',"One bar before D10 (67.08): drums.")
add(40,2,'GoPro2','guitar','m','push',"D10 68.71 'Your call is never ending': guitar G2.")
add(42,2,'GoPro1','keys','m','pull',"71.95 keys, G1.")
add(44,1,'GoPro2','drums','t','push',"Fill at 75.19: drummer on the fill, hard cut on it.")
add(45,3,'GoPro1','bass','m','push',"C11 76.78-81.57 'We don't want nothing': bass 3 bars.")
add(48,2,'GoPro2','band','m','pull',"D12 81.57 'Your life is trite': band G2.")
add(50,2,'GoPro1','guitar','m','push',"'If not your best, your best won't do' 84.9: guitar before the bridge.")
add(52,1,'GoPro1','bass','t','push',"E13 bridge 87.98 call-and-answer (woah woah 93.3, we're right here 96.9-101): one-bar cuts, a different player each answer.")
add(53,1,'GoPro2','guitar','t','push',"Answer: guitar.")
add(54,1,'GoPro1','keys','t','pull',"Keys.")
add(55,1,'GoPro2','drums','t','push',"Drums.")
add(56,1,'GoPro1','guitar','t','push',"Guitar tight.")
add(57,1,'GoPro2','bass','t','push',"Bass.")
add(58,1,'GoPro1','drums','m','push',"'We're free here' 98.1: drums.")
add(59,1,'GoPro2','band','t','pull',"'We'll fight here / you'll see' 99.7-102.3: band tight on G2, into the fill at 100.73.")
add(60,2,'GoPro1','guitar','t','push',"C14 100.73 chorus returns (fill 100.73, 0.9): hard cut ON the fill, guitar.")
add(62,2,'GoPro2','keys','m','pull',"Keys, G2.")
add(64,2,'GoPro1','bass','m','push',"D15 107.11 'no we ain't gonna take it' 108.3: bass G1.")
add(66,2,'GoPro2','guitar','m','push',"110.32 guitar G2.")
add(68,2,'GoPro1','keys','m','pull',"C16 113.52 keys G1.")
add(70,2,'GoPro2','drums','m','push',"116.72 drums on G2.")
add(72,2,'GoPro1','guitar','t','push',"D17 119.91 'no we ain't gonna take it' x2 (116.9-127.5): guitar tight.")
add(74,2,'GoPro2','bass','t','pull',"123.09 bass G2.")
add(76,2,'GoPro1','wide','m','pull',"C18 126.27 last chorus before the solo: band wide on G1 to settle.")
add(78,2,'GoPro2','guitar','t','push',"129.50 guitar G2, tight: the solo is coming.")
add(80,2,'GoPro1','bass','m','push',"D19 132.72, vocal ends 135.2: bass leading into the solo.")
solo=[('GoPro1','guitar','t'),('GoPro2','guitar','t'),('GoPro1','drums','m'),('GoPro2','bass','t'),('GoPro1','guitar','m'),('GoPro2','band','t'),('GoPro1','bass','t'),('GoPro2','drums','t'),('GoPro1','guitar','t'),('GoPro2','bass','t')]
for k,(c,s_,z) in enumerate(solo):
    b=82+k
    add(b,1,c,s_,z,'push' if k%2==0 else 'pull',("Solo starts 135.95 (bar 82): guitar tight on G1, hard cut on the bar line." if k==0 else "Solo D19 (%.2f), intensity ~0.9-1.0: one-bar cuts, varied subject and camera."%B[b]))
add(92,2,'GoPro1','wide','m','pull',"E20 151.95 ('all right, ladies, sing with me' 151.7): crash chorus 151.95, band wide G1 on the hit.")
add(94,2,'GoPro2','guitar','m','push',"155.16 guitar on the ladies' answer, G2 (keys is behind a blocker here).")
add(96,2,'GoPro1','bass','t','push',"158.36 chorus: bass tight.")
add(98,2,'GoPro2','band','t','push',"161.54 band tight G2.")
add(100,2,'GoPro1','keys','m','pull',"C21 164.72 keys G1.")
add(102,2,'GoPro2','drums','m','push',"167.92 drums G2.")
add(104,2,'GoPro1','guitar','t','push',"B22 171.11 final chorus (170.2-180.5): guitar tight.")
add(106,2,'GoPro2','bass','t','push',"174.35 bass G2, take line 175.66.")
add(108,2,'GoPro1','bass','m','pull',"177.59 bass G1 (wider).")
add(110,2,'GoPro2','band','t','pull',"180.81 band G2, the chorus ends 180.5.")
add(112,1,'GoPro1','guitar','t','push',"D23 184.04 fill: guitar, taunt 'try and make us' 184.27, hard cut ON fill.")
add(113,1,'GoPro2','bass','t','push',"185.66 bass.")
add(114,2,'GoPro1','keys','m','pull',"187.28 keys.")
add(116,2,'GoPro2','guitar','m','push',"C24 190.52 guitar G2.")
add(118,2,'GoPro1','drums','m','push',"193.70 drums G1.")
add(120,1,'GoPro2','guitar','t','push',"D25 196.88 fill: 'worthless and weak' 196.2: guitar tight on the fill.")
add(121,1,'GoPro1','bass','t','push',"198.48 bass.")
add(122,2,'GoPro2','keys','t','pull',"200.09 'drop and give me 20' 200.74: keys G2.")
add(124,2,'GoPro1','guitar','m','push',"C26 203.29 guitar G1.")
add(126,2,'GoPro2','bass','m','pull',"206.45 bass G2.")
add(128,1,'GoPro1','drums','t','push',"D27 209.61 fill: drums.")
add(129,1,'GoPro2','guitar','t','push',"211.21 guitar.")
add(130,1,'GoPro1','bass','t','push',"212.81 bass.")
add(131,1,'GoPro2','keys','t','push',"214.41 keys.")
add(132,1,'GoPro1','guitar','t','push',"C28 216.01 climax approaching (0.9-1.0): one-bar, tightest.")
add(133,1,'GoPro2','band','t','push',"217.59 band tight G2.")
add(134,1,'GoPro1','bass','t','push',"219.16 bass tight.")
add(135,1,'GoPro2','guitar','t','push',"220.73 peak bar (intensity 1.0, 29 drum onsets): guitar tight.")
add(136,1,'GoPro1','drums','m','push',"F29 222.31 finale (0.98): drums.")
add(137,1,'GoPro2','band','t','pull',"223.91: band tight, pull.")
add(138,0,'GoPro1','wide','m','pull',"Final hit 225.51 (drums stem -19 dB, silent by 227): band wide, slow pull, the end; fade 224.6-226.0 before the talk (vocal stem gap 225.25-226.25, talk from ~226.5).")
shots=[]
RATE=0.03
for (b,n,cam,sub,size,mv,why) in S:
    if b==-1: t0,t1=0.0,B[0]
    elif n==0: t0,t1=B[b],END
    else: t0,t1=B[b],bt(b+n)
    t0=fr(t0)
    t1=fr(t1) if t1<END else END
    mid=(t0+t1)/2
    g=G1 if cam=='GoPro1' else G2
    r0=g(sub,t0,size)
    dur=t1-t0
    w=r0[2]-r0[0]
    s=math.exp(RATE*dur)
    if mv=='push': w1=max(w/s,LIM[cam])
    else: w1=min(w*s,3840)
    if sub=='wide' and cam=='GoPro1': w1=min(w1,2540)
    cx=(r0[0]+r0[2])/2; cy=(r0[1]+r0[3])/2
    if sub=='bass' and cam=='GoPro1': cx=bass_x(t1)-80
    if sub=='guitar' and cam=='GoPro1': cx=guitar_x(t1)
    r1=rect(cx,cy,w1)
    mvname='still' if r0==r1 else ('servo push' if mv=='push' else 'servo pull')
    rate=round(-math.log((r1[2]-r1[0])/w)/dur,4) if dur else 0
    sh=dict(i=len(shots),start=round(t0,3),end=round(t1,3),dur=round(dur,2),camera=cam,
        source_file=FILE[cam],file_t_start=round(t0-OFF[cam],3),subject=sub,roles_visible=ROLE.get(sub,[sub]),framing='%s_%s'%(sub,size),
        aspect='16:9',fill=None,panels=None,rect_start_px=r0,rect_end_px=r1,
        zoom_start=round(1440/(r0[3]-r0[1]),2),zoom_end=round(1440/(r1[3]-r1[1]),2),move=mvname,rate_log_per_s=rate,
        cut='plain (hard)',section=sec(t0),intensity=inten(t0,t1),thumb_t=round(mid,3),why=why)
    shots.append(sh)
json.dump(shots,open('$VIBECUT_SHOW_ROOT/_derived/check/director/t11/shots_raw.json','w'),indent=1)
print(len(shots))
