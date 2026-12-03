import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
R="$VIBECUT_SHOW_ROOT"; W=R+"/_derived/check/own/17/work"
src=R+"/_derived/ReviewCine-nolyrics/17-Cum On Feel The Noize.mp4"
p=json.load(open(R+"/_derived/check/director/17-plan.json",encoding="utf-8")); pm=json.load(open(R+"/_derived/overnight/people_17.json"))
ids=[int(a) for a in sys.argv[2:]]; f=ImageFont.truetype("arial.ttf",26)
sh=Image.new("RGB",(1280*3,720*len(ids)))
for r,i in enumerate(ids):
    s=p["shots"][i]
    for c,u in enumerate((0.08,0.5,0.95)):
        t=s["start"]+u*(s["end"]-s["start"]); o=f"{W}/tmp.jpg"
        subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{t:.3f}","-i",src,"-frames:v","1","-vf","scale=1280:720","-q:v","3",o])
        im=Image.open(o).convert("RGB"); d=ImageDraw.Draw(im)
        fr=min(pm["frames"],key=lambda q:abs(q["t"]-t))
        for b in fr["heads"]: d.rectangle([b[0]/2,b[1]/2,b[2]/2,b[3]/2],outline=(255,0,0),width=2)
        for g in range(1,8): d.line([g*160,0,g*160,720],fill=(255,255,255,60)); d.text((g*160+2,700),str(g*320),font=f,fill=(255,255,255))
        for g in range(1,4): d.line([0,g*180,1280,g*180],fill=(255,255,255)); d.text((2,g*180),str(g*360),font=f,fill=(255,255,255))
        d.rectangle([0,0,300,30],fill=(0,0,0)); d.text((4,1),f"{i} t={t:.2f} {s['framing']}",font=f,fill=(255,255,0))
        sh.paste(im,(c*1280,r*720))
sh.save(f"{W}/{sys.argv[1]}.jpg",quality=80)
