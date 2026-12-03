import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
R="$VIBECUT_SHOW_ROOT"; W=R+"/_derived/check/own/17/work"
src=sys.argv[1] if len(sys.argv)>1 else R+"/_derived/ReviewCine-nolyrics/17-Cum On Feel The Noize.mp4"
tag=sys.argv[2] if len(sys.argv)>2 else "src"
p=json.load(open(R+"/_derived/check/director/17-plan.json",encoding="utf-8"))
pm=json.load(open(R+"/_derived/overnight/people_17.json"))
ts=[(s["start"]+s["end"])/2 for s in p["shots"]]
os.makedirs(W+"/f_"+tag,exist_ok=True)
from concurrent.futures import ThreadPoolExecutor
def grab(i):
    o=f"{W}/f_{tag}/{i:03d}.jpg"
    subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{ts[i]:.3f}","-i",src,"-frames:v","1","-vf","scale=640:360","-q:v","4",o])
    return o
with ThreadPoolExecutor(16) as ex: fs=list(ex.map(grab,range(len(ts))))
f=ImageFont.truetype("arial.ttf",22)
for k in range(0,len(ts),30):
    sh=Image.new("RGB",(640*5,360*6))
    for j,i in enumerate(range(k,min(k+30,len(ts)))):
        im=Image.open(fs[i]); d=ImageDraw.Draw(im)
        fr=min(pm["frames"],key=lambda q:abs(q["t"]-ts[i]))
        if tag=="src":
            for b in fr["heads"]: d.rectangle([b[0]/4,b[1]/4,b[2]/4,b[3]/4],outline=(255,0,0),width=2)
        s=p["shots"][i]; d.rectangle([0,0,330,26],fill=(0,0,0)); d.text((4,1),f"{i} {s['start']:.1f}-{s['end']:.1f} {s['framing']}",font=f,fill=(255,255,0))
        sh.paste(im,((j%5)*640,(j//5)*360))
    sh.save(f"{W}/shots_{tag}_{k//30}.jpg",quality=80)
