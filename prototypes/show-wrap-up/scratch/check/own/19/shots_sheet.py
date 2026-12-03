import json, subprocess, sys
from PIL import Image, ImageDraw
R="$VIBECUT_SHOW_ROOT"
p=json.load(open(R+'/_derived/check/director/19-plan.json',encoding='utf-8'))
m=json.load(open(R+'/_derived/overnight/people_19.json'))
V=R+"/_derived/ReviewCine-nolyrics/19-Home Sweet Home.mp4"
ims=[]
for i,s in enumerate(p['shots']):
    t=(s['start']+s['end'])/2
    f=R+f"/_derived/check/own/19/f/s{i:02d}.jpg"
    subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{t:.2f}","-i",V,"-frames:v","1","-vf","scale=640:360",f],check=True)
    im=Image.open(f); d=ImageDraw.Draw(im)
    fr=min(m['frames'],key=lambda q:abs(q['t']-t))
    for b in fr['heads']: d.rectangle([b[0]/4,b[1]/4,b[2]/4,b[3]/4],outline=(255,0,0),width=2)
    for b in fr['people']: d.rectangle([b[0]/4,b[1]/4,b[2]/4,b[3]/4],outline=(0,255,0),width=1)
    d.text((6,4),f"{i} {s['start']:.1f}-{s['end']:.1f} {s['framing']}",fill=(255,255,0))
    ims.append(im)
for k in range(0,len(ims),20):
    sub=ims[k:k+20]; sh=Image.new("RGB",(640*4,360*5))
    for j,im in enumerate(sub): sh.paste(im,((j%4)*640,(j//4)*360))
    sh.save(R+f"/_derived/check/own/19/shots_{k//20}.jpg",quality=80)
