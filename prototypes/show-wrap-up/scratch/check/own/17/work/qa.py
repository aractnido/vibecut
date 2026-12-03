import json, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
R="$VIBECUT_SHOW_ROOT"; W=R+"/_derived/check/own/17"
src=R+"/_derived/ReviewCine/17-Cum On Feel The Noize.lyrics.mp4"
p=json.load(open(R+"/_derived/check/director/17-plan.json",encoding="utf-8")); S=p["shots"]
main=[6.5,8.2,9.6,12.4,35.6,37.4,39.2,52.5,57.45,58.5,59.6,70.75,71.8,73.0,81.6,82.6,108.5,112.0,141.0,142.6,170.3,146.5,201.5,221.95,222.9,224.2,228.0,245.8,254.0,279.5,283.0,285.2,287.2,287.9,288.6]
def grab(t,w=640):
    o=f"{W}/work/q_{t:.2f}_{w}.jpg"
    subprocess.run(["ffmpeg","-y","-v","error","-ss",f"{t:.3f}","-i",src,"-frames:v","1","-vf",f"scale={w}:-1","-q:v","3",o]); return o
def sheet(ts,out,cols=4,w=640):
    with ThreadPoolExecutor(12) as ex: fs=list(ex.map(lambda t:grab(t,w),ts))
    h=w*9//16; f=ImageFont.truetype("arial.ttf",26); rows=(len(ts)+cols-1)//cols
    sh=Image.new("RGB",(w*cols,h*rows))
    for j,(t,o) in enumerate(zip(ts,fs)):
        im=Image.open(o).convert("RGB"); d=ImageDraw.Draw(im); d.rectangle([0,im.size[1]-32,150,im.size[1]],fill=(0,0,0)); d.text((5,im.size[1]-30),f"{int(t//60)}:{t%60:05.2f}",font=f,fill=(255,255,0))
        sh.paste(im,((j%cols)*w,(j//cols)*h))
    sh.save(out,quality=85)
if sys.argv[1]=="main": sheet(main[:36],W+"/sheet.jpg")
elif sys.argv[1]=="rig":
    ids=[i for i,x in enumerate(S) if any(abs(x["start"]-k)<0.06 for k in [5.5,10.87,34.43,51.07,107.1,110.4,140.2,141.83,169.5,198.93,227.13,245.03,253.23,277.77,281.1,284.4,286.07])]; ts=[]
    for i in ids: ts+=[S[i]["start"]+0.1,(S[i]["start"]+S[i]["end"])/2,min(S[i]["end"]-0.1,290.0)]
    sheet(ts[:27],W+"/work/rigA.jpg",3,853); sheet(ts[27:],W+"/work/rigB.jpg",3,853)

elif sys.argv[1]=="full":
    for t in [8.2,9.7,36.9,39.3,57.5,59.7,70.8,73.2,82.0,222.0,224.4,287.6]:
        o=grab(t,2560); print(o)

elif sys.argv[1]=="segs":
    G=json.load(open(W+"/work/segs.json")); ts=[max(g[3]+0.1,g[4]-0.12) for g in G]
    for k in range(0,len(ts),24): sheet(ts[k:k+24],W+f"/work/segs_{k//24}.jpg",4,640)

elif sys.argv[1]=="final":
    G=json.load(open(W+"/work/segs.json")); ts=[max(g[3]+0.1,g[4]-0.12) for g in G]+[6.5,36.5,52.5,108.5,141.0,142.6,201.5,228.0,245.8,254.0,279.5,283.0,285.2,287.2,287.9,288.6]
    sheet(sorted(set(ts)),W+"/sheet.jpg",4,640)
