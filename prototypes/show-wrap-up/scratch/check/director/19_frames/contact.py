import json
from PIL import Image,ImageDraw
p=json.load(open('$VIBECUT_SHOW_ROOT/_derived/check/director/19-plan.json'))
sh=p['shots'];cols=6
def sheet(lst,out):
    rows=(len(lst)+cols-1)//cols
    im=Image.new('RGB',(cols*384,rows*216))
    d=ImageDraw.Draw(im)
    for k,s in enumerate(lst):
        t=Image.open(f"$VIBECUT_SHOW_ROOT/_derived/check/director/19_frames/th/{s['i']:02d}.jpg")
        x,y=(k%cols)*384,(k//cols)*216;im.paste(t,(x,y))
        d.rectangle([x,y,x+210,y+16],fill='black');d.text((x+3,y+2),f"{s['i']} {s['start']:.1f}-{s['end']:.1f} {s['camera'][:4]}",fill='yellow')
    im.save(out,quality=85)
sheet(sh,'$VIBECUT_SHOW_ROOT/_derived/check/director/19-contact.jpg')
sheet(sh[:36],'$VIBECUT_SHOW_ROOT/_derived/check/director/19_frames/ca.jpg')
sheet(sh[36:],'$VIBECUT_SHOW_ROOT/_derived/check/director/19_frames/cb.jpg')
