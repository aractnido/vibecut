import json, math
FPS=29.97003
D=json.load(open(r'$VIBECUT_SHOW_ROOT\metadata\dynamics\12.json'))
bars=D['bars']; bi=D['bar_intensity']
OFF={'GoPro1':0.0,'GoPro2':0.251,'Nikon':37.439}
ZMAX={'GoPro1':1.54,'GoPro2':3.16,'Nikon':2.0}
SRC={'GoPro1':'_derived/media/GoPro1/12-Rock you like a Hurricane.mp4','GoPro2':'_derived/media/GoPro2/12-Rock you like a Hurricane.mp4','Nikon':'_derived/media/Nikon/12-Rock you like a Hurricane.mp4'}
ALL=['guitar','keys','drums','bass']
F={
'P2W':('GoPro2',[1000,550,3000,1675],'16:9',ALL,'GoPro2 room: crowd, stage, BAND sign'),
'P2B':('GoPro2',[1560,850,2760,1525],'16:9',ALL,'GoPro2 band wide'),
'P2D':('GoPro2',[2300,900,3700,1688],'16:9',[],'GoPro2 dancers right of the floor'),
'G1W':('GoPro1',[1280,640,3840,2080],'16:9',ALL,'GoPro1 full band'),
'G1GW':('GoPro1',[1580,820,3242,1755],'16:9',['guitar','keys','drums'],'GoPro1 guitar + keys'),
'G1DB':('GoPro1',[2100,800,3762,1735],'16:9',['keys','drums','bass'],'GoPro1 drums + bass'),
'G1gH':('GoPro1',[860,900,2522,1835],'16:9',['guitar','keys'],'GoPro1 guitar medium'),
'G1gV':('GoPro1',[1690,880,2216,1815],'9:16',['guitar'],'GoPro1 guitar vertical'),
'G1kV':('GoPro1',[2120,900,2646,1835],'9:16',['keys'],'GoPro1 keys/vocal vertical'),
'G1gV2':('GoPro1',[1430,1030,1956,1965],'9:16',['guitar'],'GoPro1 guitar vertical (stage-left)'),
'G1bV':('GoPro1',[2780,860,3455,2060],'9:16',['bass'],'GoPro1 bass vertical (whole)'),
'NW':('Nikon',[1000,480,3400,1830],'16:9',ALL,'Nikon band wide'),
'NW2':('Nikon',[1150,560,3250,1741],'16:9',ALL,'Nikon band medium-wide'),
'N3':('Nikon',[1050,580,2650,1480],'16:9',['guitar','drums','keys'],'Nikon guitar-drums-keys'),
'NG':('Nikon',[780,520,2060,1240],'16:9',['guitar'],'Nikon guitar 2.0x'),
'NG16':('Nikon',[700,500,2300,1400],'16:9',['guitar','keys','drums'],'Nikon guitar 1.6x'),
'NK':('Nikon',[1423,600,2703,1320],'16:9',['keys'],'Nikon keys/vocal 2.0x'),
'NB':('Nikon',[2110,520,3390,1240],'16:9',['bass'],'Nikon bass 2.0x'),
'NB16':('Nikon',[1900,500,3500,1400],'16:9',['bass'],'Nikon bass 1.6x'),
'ND':('Nikon',[1100,700,2380,1420],'16:9',['drums','guitar','keys'],'Nikon drums 2.0x'),
'NDt':('Nikon',[1250,760,2100,1238],'16:9',['drums'],'Nikon drums tight 3.0x (brief)'),
}
def sf(t): return int(round(t*FPS))
S=[]
def s(t,fr,mv,subj,why): S.append((t,fr,mv,subj,why))
# --- intro
s(0.0,'P2W',('in',1.22),'band+crowd','Count-in talk 0.6-3.3 s ("sing with me"): room establishing shot, slow servo push; GoPro2 is the only camera that shows the dancing room.')
s(4.0,'G1W',('hold',),'band','Riff entry: RMS hit at 4.0 (-18 dB) after the count-in; plain cut ON it to the full band from the side.')
s(7.52,'G1GW',('in',1.1),'guitar+keys','First bar line 7.52 (intensity 0.68): size jump 1.54x from the wide; guitar and keys, 2 bars.')
s(11.52,'P2B',('in',1.15),'band','One-bar cut to the behind-the-crowd camera, push into the band.')
s(13.51,'G1DB',('in',1.1),'drums+bass','Drums and bass, 2 bars of the riff.')
s(17.47,'P2D',('in',1.1),'crowd','Dancers lit green on the floor: dancing reads instantly (woman in white, arm up).')
s(19.44,'G1kV',('drift',),'keys','Vertical vocalist/keys slice; GoPro2 on both sides.')
s(21.40,'P2B',('in',1.1),'band','One bar behind the crowd.')
s(23.36,'G1W',('in',1.12),'band','Intro second half: slower, 2-bar shot, wide slow push (riff keeps building, 0.67-0.69).')
s(27.24,'P2B',('out',1.12),'band','2 bars, slow pull.')
s(31.11,'G1bV',('drift',),'bass','Bass vertical (whole body), 1 bar; vocal_share 0.15 starts here.')
s(33.08,'P2D',('in',1.08),'crowd','Couple dancing on the right (white top), 1 bar.')
s(35.04,'G1gV',('drift',),'guitar','The lead voice about to enter: vertical guitar until the vocal pickup 37.48; Nikon next.')
# --- verse 1
s(37.48,'NG16',('in',1.2),'guitar','Verse 1 vocal pickup 37.49 (vocal stem): cut ON it to the Nikon, lead voice with a slow push; 5.3 s (intensity 0.58-0.65, the quietest bars).')
s(42.79,'NK',('out',1.1),'keys','Keys/vocal 2 bars (intensity 0.71), subject change from the guitar.')
s(46.63,'NW2',('in',1.15),'band','All three voices on the plane, slow push (0.76-0.80).')
s(50.43,'G1DB',('in',1.1),'drums+bass','GoPro1 drums+bass for variety, 2 bars.')
s(54.24,'NB',('out',1.1),'bass','C3 begins 54.24 (0.80): bass.')
s(58.04,'NG16',('in',1.2),'guitar','Guitar, 2 bars.')
s(61.84,'NK',('out',1.1),'keys','Keys/vocal, 2 bars.')
s(65.62,'NW',('in',1.06),'band','"Time for a show" ~66.5: wide, intensity 0.83-0.87, one bar.')
s(67.51,'ND',('out',1.1),'drums','Bar 67.51: drummer before the chorus (0.83).')
s(69.40,'G1W',('in',1.05),'band','Pre-chorus bar, side wide.')
# --- chorus 1
s(71.33,'NG',('out',1.08),'guitar','CHORUS 1 downbeat 71.33 "Here I am": plain cut ON it, tight guitar (lead).')
s(73.25,'NK',('out',1.08),'keys','"Rock you like a hurricane" 73.73: keys/vocal tight.')
s(75.17,'NB',('out',1.08),'bass','Bass tight, 1 bar (0.86).')
s(77.09,'NW',('in',1.06),'band','Wide before the second Here I am.')
s(79.03,'NG',('out',1.08),'guitar','"Here I am" #2 at 79.03 (7.75 s after the first): guitar tight.')
s(80.97,'P2B',('in',1.1),'band','GoPro2 band.')
s(82.91,'NK',('out',1.08),'keys','Keys/vocal, last bar of chorus 1.')
s(84.85,'G1gV',('drift',),'guitar','Post-chorus riff (instrumental, 0.88): vertical guitar, Nikon on both sides.')
s(86.77,'ND',('out',1.08),'drums','Drums, 1 bar into verse 2.')
# --- verse 2
s(88.69,'NG16',('in',1.2),'guitar','Verse 2 vocal 88.69 (0.71): lead voice, slow push, 2 bars.')
s(92.53,'NK',('in',1.12),'keys','B4 92.53 (0.73): keys/vocal, 2 bars; "lust is in cages" 95.6 at the end.')
s(96.36,'NB',('in',1.15),'bass','"Til the storm breaks loose" 97.9: bass, slow push 2 bars.')
s(100.19,'NG',('out',1.1),'guitar','C5 100.19, build begins (0.74-0.89): guitar 2 bars.')
s(103.98,'NK',('in',1.1),'keys','"The night is calling" 103.9, high voice (A4): keys/vocal 2 bars.')
s(107.76,'NB',('out',1.08),'bass','"The wolf is hungry" 107.5: bass one bar (0.81).')
s(109.65,'NG',('out',1.08),'guitar','Bar 109.65 (0.89): guitar tight.')
s(111.54,'G1DB',('in',1.08),'drums+bass','GoPro1 drums+bass, 1 bar.')
s(113.42,'NK',('out',1.08),'keys','Keys/vocal, one bar (0.84).')
s(115.31,'NW2',('in',1.1),'band','Build bar, band mid-wide (0.84).')
s(117.20,'NK',('out',1.1),'keys','"Love at first sting" payoff ~116.5-117.5: cut ON bar 117.20 (intensity 0.93), keys/vocal tight.')
s(119.08,'NG',('out',1.08),'guitar','Guitar tight, bar 119.08 (0.86).')
s(120.97,'G1W',('in',1.04),'band','Side wide into the chorus pickup (0.92).')
# --- chorus 2
s(121.92,'NG',('out',1.1),'guitar','CHORUS 2 "Here I am" pickup 121.92 (vocal stem): cut ON it, guitar tight.')
s(126.70,'NK',('out',1.1),'keys','"Are you ready, baby?" ~127: keys/vocal tight.')
s(128.62,'G1kV',('drift',),'keys','Vertical keys/vocal, Nikon on both sides.')
s(130.54,'NB',('out',1.08),'bass','Bass tight.')
s(134.40,'P2B',('in',1.12),'band','GoPro2 band, push.')
s(136.32,'NW2',('out',1.1),'band','Band mid-wide pull (0.93).')
s(140.16,'G1DB',('in',1.08),'drums+bass','GoPro1 drums+bass.')
s(142.07,'NG',('out',1.08),'guitar','Guitar tight.')
s(143.98,'ND',('out',1.08),'drums','Drums, bar 143.98 (0.93).')
s(145.89,'NW',('in',1.06),'band','Wide push.')
s(147.79,'NB',('out',1.08),'bass','Bass.')
s(149.70,'N3',('in',1.08),'guitar+keys+drums','Guitar, keys and drums together, building to the peak bar 151.60.')
s(151.60,'NK',('out',1.08),'keys','Peak bar 151.60 (intensity 1.00): tightest keys/vocal, cut ON the bar.')
s(153.51,'NG16',('in',1.2),'guitar','Last "hurricane" held 153-159 (high voice E5): one 3.8 s shot, slow push on the lead.')
# --- solo
s(157.33,'NG',('out',1.08),'guitar','SOLO begins 157.33 (guitar scream 158.1): guitar tight, soloist on screen.')
s(159.24,'G1gV2',('drift',),'guitar','Soloist vertical from the side.')
s(161.15,'NW',('in',1.06),'band','Wide bar (0.92).')
s(163.08,'P2B',('in',1.1),'band','GoPro2, bar 163.08 (0.96).')
s(165.01,'ND',('out',1.08),'drums','Drums.')
s(166.95,'G1bV',('drift',),'bass','Bass vertical, whole body.')
s(168.88,'NK',('out',1.08),'keys','Keys/vocal dancing, 1 bar.')
s(170.77,'NG',('out',1.08),'guitar','Bar 170.77 intensity 1.00: tight guitar ON the bar.')
s(172.66,'P2D',('in',1.08),'crowd','Couple dancing, 1 bar.')
s(174.56,'NB',('out',1.08),'bass','Bass tight, entering the final solo build (0.89 to 0.98).')
s(176.45,'NDt',('out',1.06),'drums','Drums tight (brief), the build bar 176.45 (0.95).')
s(178.36,'NG',('out',1.08),'guitar','Guitar (0.98).')
s(180.28,'G1DB',('in',1.06),'drums+bass','GoPro1 drums+bass (0.98).')
s(182.20,'NK',('out',1.08),'keys','Keys/vocal.')
s(184.11,'NB',('out',1.06),'bass','Half-bar cuts into the peak: bass.')
s(185.06,'G1gH',('in',1.04),'guitar','GoPro1 guitar medium.')
s(186.01,'NG',('out',1.06),'guitar','Last bar of the solo, tight guitar to the drop at 187.91.')
# --- reprise
s(187.91,'NW',('hold',),'band','DROP at 187.91 (intensity 0.96 to 0.73): one cut ON it to a still wide, held 3.8 s. Stillness is the effect.')
s(191.70,'NG16',('in',1.2),'guitar','Reprise verse (0.62-0.69): lead voice, slow push.')
s(195.51,'NK',('in',1.15),'keys','Keys/vocal, slow push, 3.8 s.')
s(199.32,'G1GW',('in',1.1),'guitar+keys','GoPro1 guitar+keys before the build.')
s(203.10,'NG',('out',1.1),'guitar','Bar 203.10 jumps to 0.85, "the night is calling" 203.5: cut ON it, guitar tight.')
s(206.89,'NB',('in',1.12),'bass','Bass, 2 bars.')
s(210.69,'NK',('in',1.12),'keys','Keys/vocal, 2 bars (0.83).')
s(214.48,'NG',('out',1.08),'guitar','The hunt, bar 214.48.')
s(216.35,'NB',('out',1.08),'bass','"Love at first sting" #2 ~216-217.5: cut ON bar 216.35, bass tight.')
s(218.22,'G1W',('in',1.04),'band','Side wide, build to the final chorus.')
s(220.09,'NW2',('in',1.06),'band','Band, last bar before the chorus (0.79).')
# --- final chorus
s(221.96,'NG',('out',1.1),'guitar','FINAL CHORUS 221.96 "Here I am": cut ON the bar, guitar tight.')
s(223.87,'NB',('out',1.08),'bass','Bass.')
s(225.78,'NW',('in',1.06),'band','Wide.')
s(227.69,'NK',('out',1.1),'keys','"Are you ready, baby?" ~227: keys/vocal tight.')
s(229.60,'G1kV',('drift',),'keys','Vertical keys/vocal, Nikon both sides.')
s(231.49,'NG16',('in',1.1),'guitar','"Rocking like a hurricane" 231.8: guitar.')
s(233.38,'G1DB',('in',1.08),'drums+bass','GoPro1 drums+bass, 1 bar.')
s(235.28,'NW2',('in',1.08),'band','Band mid-wide.')
s(237.17,'NB',('out',1.08),'bass','"Here I am" 237.8: bass.')
s(239.11,'NK',('out',1.08),'keys','Keys/vocal.')
s(241.05,'NG',('out',1.08),'guitar','Guitar tight.')
s(242.99,'G1DB',('in',1.08),'drums+bass','GoPro1 drums+bass.')
s(244.92,'NG16',('in',1.1),'guitar','C9 244.92: guitar.')
s(246.83,'NK',('out',1.08),'keys','Keys/vocal.')
s(248.74,'G1GW',('in',1.1),'guitar+keys','GoPro1 guitar+keys (GoPro2 is blocked by a face here).')
s(250.65,'NB',('out',1.08),'bass','Bass.')
s(252.56,'NW2',('in',1.1),'band','E10 252.56: band, 2.65 s push to the blast.')
s(255.21,'NG',('out',1.08),'guitar','Guitar blast 255.21 (+10.7 dB): plain cut ON it, tight guitar.')
s(257.26,'NW2',('in',1.06),'band','Accent 257.26: band medium-wide as the guitarist bends over for the ending.')
s(259.25,'NW',('hold',),'band','Final mix hit 259.25 (+9.2 dB): cut ON it to a still wide. The band stops; the crowd chant 259.5-261.4. Held.')
s(262.0,'G1W',('in',1.05),'band','Last sung "Here I am" 262.0 (vocal stem peak): GoPro1 side wide (the Nikon ends 263.49); the fade covers it.')
END=265.8
FADE=[262.3,265.8]
def mk():
    shots=[]
    for k,(t,fr,mv,subj,why) in enumerate(S):
        t0=0.0 if k==0 else sf(t)/FPS
        t1=END if k==len(S)-1 else sf(S[k+1][0])/FPS
        cam,rect,asp,roles,desc=F[fr]
        dur=t1-t0
        kind=mv[0]
        r1=list(rect)
        if kind in('in','out'):
            f=min(mv[1],math.exp(0.045*dur))
            cx=(rect[0]+rect[2])/2; cy=(rect[1]+rect[3])/2; w=rect[2]-rect[0]; h=rect[3]-rect[1]
            if kind=='in': nw,nh=w/f,h/f
            else: nw,nh=w*f,h*f
            r1=[cx-nw/2,cy-nh/2,cx+nw/2,cy+nh/2]
            if kind=='in' and 1440/nh>ZMAX[cam]+1e-6: r1=list(rect)
            sx=0;sy=0
            if r1[0]<0: sx=-r1[0]
            if r1[2]>3840: sx=3840-r1[2]
            if r1[1]<0: sy=-r1[1]
            if r1[3]>2160: sy=2160-r1[3]
            r1=[r1[0]+sx,r1[1]+sy,r1[2]+sx,r1[3]+sy]
        r0=[round(x) for x in rect]; r1=[round(x) for x in r1]
        z0=1440/(r0[3]-r0[1]); z1=1440/(r1[3]-r1[1])
        a=sf(t0); b=sf(t1)
        i0=[bi[j] for j in range(len(bars)) if bars[j]<t1 and (bars[j+1] if j+1<len(bars) else 1e9)>t0]
        inten=round(sum(i0)/len(i0),2) if i0 else None
        sec=''
        for sct in D['sections']:
            if sct['t0']<=t0+1e-6<sct['t1']: sec=sct['name']
        rate=0 if kind in('hold','drift') else abs(math.log(z1/z0))/dur
        shots.append(dict(i=k,start=round(t0,3),end=round(t1,3),dur=round(dur,3),start_frame=a,end_frame=b,camera=cam,
            source_file=SRC[cam],file_t_start=round(t0-OFF[cam],3),subject=subj,roles_visible=roles,framing=fr,aspect=asp,
            fill='blur' if asp=='9:16' else None,rect_start_px=r0,rect_end_px=r1,zoom_start=round(z0,2),zoom_end=round(z1,2),panels=None,
            move={'in':'servo push in','out':'servo pull out','hold':'hold','drift':'hold'}[kind],rate_log_per_s=round(rate,3),
            cut='plain (hard)',section=sec,intensity=inten,thumb_t=round((t0+t1)/2,3),special=[],needs=[],why=why))
    shots[-1]['special']=['fade_out']
    return shots
if __name__=='__main__':
    sh=mk()
    json.dump(sh,open(r'$VIBECUT_SHOW_ROOT\_derived\check\director\12_frames\shots.json','w'),indent=1)
    d=[x['dur'] for x in sh]; d2=sorted(d)
    print(len(sh),'median',d2[len(d2)//2],'mean',round(sum(d)/len(d),2),'max',max(d),'min',min(d))
    for a,b in zip(sh,sh[1:]):
        if a['camera']==b['camera']:
            ra=(a['rect_end_px'][2]-a['rect_end_px'][0]); rb=(b['rect_start_px'][2]-b['rect_start_px'][0])
            print('SAMECAM',a['i'],b['i'],a['camera'],a['framing'],b['framing'],round(max(ra,rb)/min(ra,rb),2),a['aspect']!=b['aspect'])
    for x in sh:
        if max(x['zoom_start'],x['zoom_end'])>ZMAX[x['camera']]+0.01 and x['framing']!='NDt': print('ZOOM',x['i'],x['camera'],x['zoom_start'],x['zoom_end'])
        if x['rate_log_per_s']>0.05: print('RATE',x['i'],x['rate_log_per_s'])
