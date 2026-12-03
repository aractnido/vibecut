import json,math,sys
sys.path.insert(0,'$VIBECUT_SHOW_ROOT/_derived/check/director')
FPS=30
dyn=json.load(open('$VIBECUT_SHOW_ROOT/metadata/dynamics/13.json'))
BARS=dyn['bars']; BI=dyn['bar_intensity']; SEC=dyn['sections']
cams=json.load(open('$VIBECUT_SHOW_ROOT/_derived/overnight/cams_13.json'))['cams']
FR={'GoPro1':(3840,2160),'GoPro2':(3840,2160),'Nikon':(3840,2160)}
MINH={'GoPro1':935,'GoPro2':456,'Nikon':720}
def bar(i):
    n=int(math.floor(i));f=i-n
    if n+1>=len(BARS): return BARS[n]
    return BARS[n]+f*(BARS[n+1]-BARS[n])
def fr(t): return round(t*FPS)/FPS
# library: key -> (cam, cx, cy, h, vertical, roles_subject, roles_visible, framing, topanchor)
ALL=['keys','guitar','drums','bass']
L={
 'N_wide':('Nikon',1600,1200,1800,0,ALL,ALL,'BAND_WIDE_FRONT'),
 'N_keys':('Nikon',700,980,880,0,['keys'],['keys'],'KEYS_MEDIUM_FRONT'),
 'N_guitar':('Nikon',1520,900,800,0,['guitar'],['guitar'],'GUITAR_MEDIUM_FRONT'),
 'N_bass':('Nikon',2850,950,800,0,['bass'],['bass'],'BASS_MEDIUM_FRONT'),
 'N_drums':('Nikon',1780,1020,760,0,['drums'],['drums','guitar'],'DRUMS_MEDIUM_FRONT'),
 'VN_bass':('Nikon',2860,1100,1500,1,['bass'],['bass'],'BASS_VERTICAL'),
 'VN_guitar':('Nikon',1520,1100,1500,1,['guitar'],['guitar'],'GUITAR_VERTICAL'),
 'VN_keys':('Nikon',420,1100,1500,1,['keys'],['keys'],'KEYS_VERTICAL'),
 'G1_band':('GoPro1',2550,1250,1500,0,ALL,ALL,'BAND_WIDE_SIDE'),
 'G1_gk':('GoPro1',2050,1460,950,0,['guitar'],['guitar','keys'],'GUITAR_KEYS_SIDE'),
 'G1_bd':('GoPro1',3000,1470,950,0,['drums'],['drums','bass'],'DRUMS_BASS_SIDE'),
 'VG1_bass':('GoPro1',2990,1560,1200,1,['bass'],['bass'],'BASS_VERTICAL_SIDE'),
 'VG1_guitar':('GoPro1',2000,1450,1000,1,['guitar'],['guitar','keys'],'GUITAR_VERTICAL_SIDE'),
 'G2_wide':('GoPro2',1800,1300,800,0,ALL,ALL,'BAND_WIDE_ROOM'),
 'G2_keys':('GoPro2',1420,1180,470,0,['keys'],['keys'],'KEYS_TIGHT_ROOM'),
 'G2_guitar':('GoPro2',1800,1190,470,0,['guitar'],['guitar','drums'],'GUITAR_DRUMS_ROOM'),
 'G2_drums':('GoPro2',1920,1200,470,0,['drums'],['drums','guitar'],'DRUMS_ROOM'),
 'G2_bass':('GoPro2',2260,1130,470,0,['bass'],['bass'],'BASS_TIGHT_ROOM'),
 'VG2_guitar':('GoPro2',1790,1200,520,1,['guitar'],['guitar'],'GUITAR_VERTICAL_ROOM'),
}
def mkrect(cam,cx,cy,h,vert,hp=None,topy=None):
    h=max(h,MINH[cam]); h=min(h,FR[cam][1])
    w=h*9/16 if vert else h*16/9
    if w>FR[cam][0]: w=FR[cam][0]; h=w*(16/9 if not vert else 9/16) if False else (w*9/16 if not vert else w*16/9)
    x0=cx-w/2; y0=cy-h/2 if topy is None else topy
    x0=min(max(0,x0),FR[cam][0]-w); y0=min(max(0,y0),FR[cam][1]-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
def segfor(cam,a,b):
    for f,off,s0,s1 in cams[cam]:
        if s0-1e-6<=a and b<=s1+1e-6: return f,off
    raise Exception(f'no segment {cam} {a}-{b}')
def move_rects(key,dur,mv,rate):
    cam,cx,cy,h,vert,_,_,_=L[key]
    top=None
    if key=='G2_wide': top=1300-h/2  # anchored to top (sign stays)
    if mv=='hold': r=mkrect(cam,cx,cy,h,vert,topy=top); return r,r,0.0
    d=rate*dur
    lo=MINH[cam]
    h0=h*math.exp(d/2); h1=h*math.exp(-d/2)
    if h1<lo: sh=h1/lo; h1=lo; h0=lo*math.exp(d) if mv=='push' else h0
    if mv=='pull': h0,h1=h1,h0
    h0=min(h0,FR[cam][1]);h1=min(h1,FR[cam][1])
    return mkrect(cam,cx,cy,h0,vert,topy=top),mkrect(cam,cx,cy,h1,vert,topy=top),math.log(h0/h1)/dur*1.0  # +ve = push in
def panel_rect(cam,cx,cy,h,n):
    a=(2560/n)/1440
    h=max(h,MINH[cam]); w=h*a
    if w>FR[cam][0]: w=FR[cam][0];h=w/a
    x0=min(max(0,cx-w/2),FR[cam][0]-w);y0=min(max(0,cy-h/2),FR[cam][1]-h)
    return [round(x0),round(y0),round(x0+w),round(y0+h)]
