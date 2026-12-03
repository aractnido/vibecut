import json,subprocess,sys,os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageDraw
sys.path.insert(0,'.')
sh=json.load(open('shots.json'))
OFF={'GoPro1':0.0,'GoPro2':0.251,'Nikon':37.439}
os.makedirs('t',exist_ok=True)
def one(x):
    r=[(a+b)/2 for a,b in zip(x['rect_start_px'],x['rect_end_px'])]
    w=int(r[2]-r[0]);h=int(r[3]-r[1]);w-=w%2;h-=h%2
    ft=x['thumb_t']-OFF[x['camera']]
    out=f"t/{x['i']:03d}.jpg"
    th=270
    tw=int(th*w/h)
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',x['source_file'].replace('_derived','$VIBECUT_SHOW_ROOT/_derived',1),'-frames:v','1','-vf',f'crop={w}:{h}:{int(r[0])}:{int(r[1])},scale={tw}:{th},setsar=1',out],check=True)
    return out
with ThreadPoolExecutor(6) as ex: outs=list(ex.map(one,sh))
W,H=480,270
per=24;cols=4
for sidx in range(0,len(sh),per):
    chunk=sh[sidx:sidx+per]; rows=(len(chunk)+cols-1)//cols
    M=Image.new('RGB',(cols*W,rows*H),(0,0,0)); d=ImageDraw.Draw(M)
    for k,x in enumerate(chunk):
        im=Image.open(outs[sidx+k]); 
        im.thumbnail((W,H)); ox=(k%cols)*W+(W-im.width)//2; oy=(k//cols)*H
        M.paste(im,(ox,oy))
        d.rectangle([(k%cols)*W,oy,(k%cols)*W+190,oy+16],fill=(0,0,0))
        d.text(((k%cols)*W+3,oy+2),f"#{x['i']} {x['start']:.1f}-{x['end']:.1f} {x['framing']}",fill=(255,255,0))
    M.save(f'cs_{sidx//per}.jpg',quality=82)
print('ok',len(sh))
