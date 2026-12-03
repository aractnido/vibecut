import json,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
plan=json.load(open('13-plan.json'))
OUT='13_frames/c'
os.makedirs(OUT,exist_ok=True)
cams=json.load(open('$VIBECUT_SHOW_ROOT/_derived/overnight/cams_13.json'))['cams']
def grab(f,ft,rect,out,w):
    x0,y0,x1,y1=rect
    subprocess.run(['ffmpeg','-y','-loglevel','error','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',f,'-frames:v','1','-vf',f'crop={x1-x0}:{y1-y0}:{x0}:{y0},scale={w}:-2',out],check=True)
def lerp(a,b,u): return [round(a[k]+(b[k]-a[k])*u) for k in range(4)]
def job(args):
    s,which=args
    u={'s':0.05,'m':0.5,'e':0.95}[which]
    t=s['start']+(s['end']-s['start'])*u
    out=f"{OUT}/{s['i']:03d}{which}.jpg"
    if s['panels']:
        ims=[]
        for k,p in enumerate(s['panels']):
            o=f"{OUT}/{s['i']:03d}{which}p{k}.jpg"
            grab(p['source_file'],t-(s['start']-p['file_t_start']),p['rect'],o,420);ims.append(Image.open(o))
        W=sum(i.width for i in ims);H=max(i.height for i in ims);c=Image.new('RGB',(W,H))
        x=0
        for i in ims: c.paste(i,(x,0));x+=i.width
        c.save(out)
    else:
        r=lerp(s['rect_start_px'],s['rect_end_px'],u)
        w=240 if s['aspect']=='9:16' else 420
        grab(s['source_file'],t-s['start']+s['file_t_start'],r,out,w)
    return out
which=sys.argv[1] if len(sys.argv)>1 else 'm'
with ThreadPoolExecutor(8) as ex: list(ex.map(job,[(s,which) for s in plan['shots']]))
# sheet
cols=8;cw,ch=420,236
n=len(plan['shots']);rows=(n+cols-1)//cols
pages=[]
per=48
for pg in range((n+per-1)//per):
    ss=plan['shots'][pg*per:(pg+1)*per];rows=(len(ss)+cols-1)//cols
    sheet=Image.new('RGB',(cols*cw,rows*(ch+14)),(20,20,20));d=ImageDraw.Draw(sheet)
    for k,s in enumerate(ss):
        im=Image.open(f"{OUT}/{s['i']:03d}{which}.jpg");im.thumbnail((cw,ch))
        x=(k%cols)*cw;y=(k//cols)*(ch+14)
        sheet.paste(im,(x,y+14));d.text((x+2,y+1),f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['camera'][:5]} {s['subject']}",fill=(255,255,0))
    sheet.save(f'13-contact_{which}_{pg}.jpg',quality=85)
print('pages',(n+per-1)//per)
