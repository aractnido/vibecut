import json, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
R="$VIBECUT_SHOW_ROOT"; V=R+"/_derived/ReviewCine-nolyrics/10-You Give Love A Bad Name.mp4"
p=json.load(open(R+"/_derived/check/director/10-plan.json",encoding="utf-8"))
pm=json.load(open(R+"/_derived/overnight/people_10.json"))
import numpy as np
ts=np.array([f["t"] for f in pm["frames"]])
times=[(s["start"]+s["end"])/2 for s in p["shots"]]
f=ImageFont.truetype("arial.ttf",26)
for page in range(0,len(times),20):
    sheet=Image.new("RGB",(5*640,4*360),(0,0,0))
    for k,t in enumerate(times[page:page+20]):
        o=f"{R}/_derived/check/own/10/src/s{page+k:02d}.jpg"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{t:.3f}","-i",V,"-frames:v","1","-vf","scale=640:360",o],check=True)
        im=Image.open(o); d=ImageDraw.Draw(im)
        fr=pm["frames"][int(np.argmin(abs(ts-t)))]
        for b in fr["heads"]: d.rectangle([b[0]/4,b[1]/4,b[2]/4,b[3]/4],outline=(255,0,0),width=2)
        s=p["shots"][page+k]
        d.text((6,4),f"{s['start']:.1f}-{s['end']:.1f} {s['framing']}",font=f,fill=(255,255,0),stroke_width=2,stroke_fill=(0,0,0))
        sheet.paste(im,((k%5)*640,(k//5)*360))
    sheet.save(f"{R}/_derived/check/own/10/src/shots_{page//20}.jpg",quality=85)
