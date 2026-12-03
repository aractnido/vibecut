import json
from PIL import Image,ImageDraw
D='$VIBECUT_SHOW_ROOT/_derived/check/director/'
p=json.load(open(D+'22-plan.json'))
def thumb(x):
    im=Image.new('RGB',(320,180))
    if x['panels']:
        n=len(x['panels']);w=320//n
        for j in range(n): im.paste(Image.open(D+'22_work/th/%03d_p%d.jpg'%(x['i'],j)),(j*w,0))
    else: im=Image.open(D+'22_work/th/%03d_b.jpg'%x['i'])
    d=ImageDraw.Draw(im);d.rectangle([0,0,150,12],fill='black')
    d.text((2,0),'%d %.1f %s %s'%(x['i'],x['start'],x['camera'][:2] if not x['panels'] else 'PAN',x['subject'][:8]),fill='yellow')
    return im
S=p['shots'];cols=6;per=36
import sys
for c in range(0,len(S),per):
    ch=S[c:c+per];rows=(len(ch)+cols-1)//cols
    sh=Image.new('RGB',(320*cols,180*rows))
    for k,x in enumerate(ch): sh.paste(thumb(x),((k%cols)*320,(k//cols)*180))
    sh.save(D+'22_work/c%d.jpg'%(c//per),quality=75)
# full contact (downscaled)
cols=10;rows=(len(S)+cols-1)//cols
sh=Image.new('RGB',(320*cols,180*rows))
for k,x in enumerate(S): sh.paste(thumb(x),((k%cols)*320,(k//cols)*180))
sh.save(D+'22-contact.jpg',quality=70)
