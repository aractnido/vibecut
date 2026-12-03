import json,subprocess,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
P=json.load(open('$VIBECUT_SHOW_ROOT/_derived/check/director/14-plan.json'))
M='$VIBECUT_SHOW_ROOT/_derived/media/%s/14-Come As You Are.mp4'
OFF={'GoPro1':0,'GoPro2':-0.118,'Nikon':0.116}
os.makedirs('t',exist_ok=True)
def grab(cam,t,rect,out,w,h):
    x0,y0,x1,y1=rect
    ft=t+OFF[cam]
    if os.path.exists(out): return
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',M%cam,'-frames:v','1','-vf',f'crop={x1-x0}:{y1-y0}:{x0}:{y0},scale={w}:{h}',out],timeout=120)
jobs=[]
for s in P['shots']:
    t=(s['start']+s['end'])/2
    if s['panels']:
        n=len(s['panels'])
        for k,p in enumerate(s['panels']): jobs.append((p['camera'],t,p['rect'],f"t/{s['i']}_{k}.jpg",320//n,180))
    else:
        w=102 if s['aspect']=='9:16' else 320
        r=s['rect_start_px'] if s['aspect']!='9:16' else s['rect_start_px']
        jobs.append((s['camera'],t,r,f"t/{s['i']}_0.jpg",w if s['aspect']!='9:16' else 101,180))
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j:grab(*j),jobs))
cols=9;n=len(P['shots']);rows=(n+cols-1)//cols
sheet=Image.new('RGB',(cols*324,rows*200),'black');d=ImageDraw.Draw(sheet)
for s in P['shots']:
    i=s['i'];x=(i%cols)*324;y=(i//cols)*200
    n_=len(s['panels']) if s['panels'] else 1
    xx=x
    for k in range(n_):
        f=f"t/{i}_{k}.jpg"
        if os.path.exists(f):
            im=Image.open(f);sheet.paste(im,(xx,y+20));xx+=im.width+2
    d.text((x+2,y+4),f"{i} {s['start']:.1f}-{s['end']:.1f} {s['camera'][:6]}",fill='white')
sheet.save('$VIBECUT_SHOW_ROOT/_derived/check/director/14-contact.jpg',quality=85)
print('ok')
