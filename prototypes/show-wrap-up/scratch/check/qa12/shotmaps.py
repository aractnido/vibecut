import numpy as np
from PIL import Image, ImageDraw, ImageFont
a = np.load("lowres.npy").astype(np.float32)
R=4
shots=[(37.0,42.733,"G1 s1"),(50.4,88.733,"N s3"),(88.733,101.333,"G2 s4"),(101.333,148.767,"N s5"),(148.767,164,"G1 s6"),
       (171.733,176.467,"N s8"),(184.1,191.7,"N s10"),(191.7,221.967,"G1 s11"),(221.967,248.733,"N s12"),(252.567,256.4,"N s14")]
fnt=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf",20)
tiles=[]
for t0,t1,name in shots:
    f=a[int(t0*R)+1:int(t1*R)]
    med=np.median(f,0)
    dev=np.abs(f-med).mean(-1)            # per frame deviation from the shot's median
    act=np.percentile(dev,90,axis=0)      # where things move
    m=Image.fromarray(np.clip(med,0,255).astype(np.uint8))
    hm=np.clip(act/40,0,1)
    ov=np.array(m).astype(np.float32)*0.6
    ov[...,0]+=hm*200
    im=Image.fromarray(np.clip(ov,0,255).astype(np.uint8))
    d=ImageDraw.Draw(im)
    for x in range(0,640,40): d.line([(x,0),(x,360)],fill=(80,80,80),width=1)
    for y in range(0,360,40): d.line([(0,y),(640,y)],fill=(80,80,80),width=1)
    for x in range(0,640,80): d.text((x+2,2),str(x*4),fill=(255,255,0),font=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf",11))
    for y in range(80,360,80): d.text((2,y+2),str(y*4),fill=(255,255,0),font=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf",11))
    d.text((8,330),name,fill=(0,255,0),font=fnt)
    tiles.append(im)
S=Image.new("RGB",(1280,360*5))
for i,tl in enumerate(tiles): S.paste(tl,((i%2)*640,(i//2)*360))
S.save("shotmaps.jpg",quality=88)
