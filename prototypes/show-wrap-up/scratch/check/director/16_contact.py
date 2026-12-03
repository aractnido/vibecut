import json,math
from PIL import Image,ImageDraw
D='$VIBECUT_SHOW_ROOT/_derived/check/director/'
OFF={'GoPro1':0.0,'GoPro2':0.118,'Nikon':-0.592}
p=json.load(open(D+'16-plan.json'))
def frame(cam,t):
    k=max(1,round(t-OFF[cam])+1)
    return Image.open(f'{D}16_all/{cam}/{k:04d}.jpg')
def crop(cam,r,t,size):
    im=frame(cam,t);f=im.width/3840
    c=im.crop(tuple(int(v*f) for v in r)).resize(size);return c
cw,ch=427,240;cols=6
shots=p['shots'];rows=math.ceil(len(shots)/cols)
sheet=Image.new('RGB',(cols*cw,rows*ch))
for s in shots:
    t=s['thumb_t'];u=(t-s['start'])/s['dur']
    if s['panels']:
        n=len(s['panels']);cell=Image.new('RGB',(cw,ch));pw=cw//n
        for j,pn in enumerate(s['panels']):
            cell.paste(crop(pn['camera'],pn['rect'],t,(pw-2,ch)),(j*pw,0))
    else:
        r0,r1=s['rect_start_px'],s['rect_end_px']
        r=[a+(b-a)*u for a,b in zip(r0,r1)]
        if s['aspect']=='9:16':
            c=crop(s['camera'],r,t,(135,240));cell=Image.new('RGB',(cw,ch));cell.paste(c,((cw-135)//2,0))
        else: cell=crop(s['camera'],r,t,(cw,ch))
    d=ImageDraw.Draw(cell);d.rectangle((0,0,cw,14),fill=(0,0,0))
    d.text((2,1),f"{s['i']} {s['start']:.1f}-{s['end']:.1f} {s['camera'][:5]} {s['subject']}",fill=(255,255,0))
    sheet.paste(cell,((s['i']%cols)*cw,(s['i']//cols)*ch))
sheet.save(D+'16-contact.jpg',quality=85)
h=sheet.height//2
sheet.crop((0,0,sheet.width,h)).save(D+'16_c1.jpg');sheet.crop((0,h,sheet.width,sheet.height)).save(D+'16_c2.jpg')
