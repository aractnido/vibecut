import json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
R='$VIBECUT_SHOW_ROOT/'
sh=json.load(open(R+'_derived/check/director/20_work/shots.json'))
off={'GoPro1':0.0,'GoPro2':0.246,'Nikon':-1.453}
def g(s):
    t=(s['start']+s['end'])/2; ft=t-off[s['camera']]
    x0,y0,x1,y1=s['rect_start_px']
    o=f"{R}_derived/check/director/20_work/t_{s['i']:03d}.jpg"
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',f"{R}_derived/media/{s['camera']}/20-Crazy Train.mp4",'-frames:v','1','-vf',f'crop={x1-x0}:{y1-y0}:{x0}:{y0},scale=384:216',o])
with ThreadPoolExecutor(6) as ex: list(ex.map(g,sh))
from PIL import Image,ImageDraw
cols=10;rows=(len(sh)+cols-1)//cols
W=Image.new('RGB',(cols*384,rows*216))
for s in sh:
    im=Image.open(f"{R}_derived/check/director/20_work/t_{s['i']:03d}.jpg");d=ImageDraw.Draw(im)
    d.rectangle([0,0,170,16],fill=(0,0,0));d.text((2,2),f"{s['i']} {s['start']:.1f} {s['camera'][:2]}{s['framing']}",fill=(255,255,0))
    W.paste(im,((s['i']%cols)*384,(s['i']//cols)*216))
W.save(R+'_derived/check/director/20-contact.jpg',quality=85)
W.crop((0,0,cols*384,rows*216//2)).save('c1.jpg',quality=80);W.crop((0,rows*216//2,cols*384,rows*216)).save('c2.jpg',quality=80)
