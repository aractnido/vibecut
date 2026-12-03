import json,subprocess,sys,os
from PIL import Image,ImageDraw
from concurrent.futures import ThreadPoolExecutor
R='$VIBECUT_SHOW_ROOT/'
Z=R+'_derived/check/director/z21/'
off={'Nikon':4.785,'GoPro1':0.0,'GoPro2':1.137}
d=json.load(open(Z+'draft.json'))['shots']
which=sys.argv[2] if len(sys.argv)>2 else 'mid'
def grab(cam,t):
    fn=Z+f's/{cam}_{t:.2f}.jpg'
    if not os.path.exists(fn):
        subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{t-off[cam]:.3f}','-i',R+f'_derived/media/{cam}/21-Zombie.mp4','-frames:v','1','-vf','scale=1920:-1',fn])
    return Image.open(fn).convert('RGB')
def thumb(s):
    t=(s['start']+s['end'])/2 if which=='mid' else s['start']+0.1
    f=0.5 if which=='mid' else 0.0
    def crop(cam,r,tw,th):
        im=grab(cam,t); c=im.crop([int(v/2) for v in r]); return c.resize((tw,th))
    if s['panels']:
        n=len(s['panels']); tw=320//n
        out=Image.new('RGB',(320,180))
        for j,p in enumerate(s['panels']): out.paste(crop(p['camera'],p['rect'],tw,180),(j*tw,0))
        return out
    r=s['rect_start_px'];
    if which=='mid' and s['rect_end_px']!=r:
        r=[(a+b)/2 for a,b in zip(r,s['rect_end_px'])]
    if s['aspect']=='9:16':
        out=Image.new('RGB',(320,180)); c=crop(s['camera'],r,101,180); out.paste(c,(110,0)); return out
    return crop(s['camera'],r,320,180)
with ThreadPoolExecutor(6) as ex: th=list(ex.map(thumb,d))
cols=10; rows=(len(th)+cols-1)//cols
part=int(sys.argv[1]) if len(sys.argv)>1 else 0
per=cols*20
sub=th[part*per:(part+1)*per]; ds=d[part*per:(part+1)*per]
W=Image.new('RGB',(cols*320,((len(sub)+cols-1)//cols)*180))
dr=ImageDraw.Draw(W)
for k,(im,s) in enumerate(zip(sub,ds)):
    x,y=(k%cols)*320,(k//cols)*180; W.paste(im,(x,y))
    dr.rectangle([x,y,x+150,y+13],fill=(0,0,0)); dr.text((x+2,y+1),f"{s['i']} {s['start']:.1f} {s['camera'][:6]} {s['subject'][:10]}",fill=(255,255,0))
W.save(Z+f'sheet{part}.jpg',quality=85)
print(len(th))
