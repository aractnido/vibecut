import glob, os
from PIL import Image, ImageDraw, ImageFont
Z = {"G1": [(330,120,1500,460)], "N": [(70,150,920,560),(1400,345,2440,600),(640,50,1920,320),(2160,100,2490,640)],
     "G2": [(60,230,900,560),(1300,360,2150,610)], "V": [], "S": [(853,0,1707,1440)]}
def cls(t):
    for a,b,c in [(0,42.733,"G1"),(42.733,50.4,"V"),(50.4,88.733,"N"),(88.733,101.333,"G2"),(101.333,148.767,"N"),(148.767,164,"G1"),
                  (164,171.733,"V"),(171.733,176.467,"N"),(176.467,184.1,"V"),(184.1,191.7,"N"),(191.7,221.967,"G1"),(221.967,248.733,"N"),
                  (248.733,252.567,"S"),(252.567,999,"N")]:
        if a<=t<b: return c
fs = sorted(glob.glob("frames/f_*.jpg"), key=lambda p: float(p[9:-4]))
tiles=[]
for p in fs:
    t=float(os.path.basename(p)[2:-4]); im=Image.open(p).convert("RGB"); d=ImageDraw.Draw(im); c=cls(t)
    for z in Z[c]: d.rectangle(z, outline=(0,255,0), width=6)
    for x in range(0,2560,160): d.line([(x,0),(x,20)],fill=(255,255,0),width=3)
    for y in range(0,1440,160): d.line([(0,y),(20,y)],fill=(255,255,0),width=3)
    d.text((30,1350), f"{t} {c}", fill=(255,255,0), font=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf",70))
    tiles.append(im.resize((640,360)))
cols=4; rows=(len(tiles)+cols-1)//cols
for k in range(0,len(tiles),12):
    part=tiles[k:k+12]; S=Image.new("RGB",(cols*640,((len(part)+cols-1)//cols)*360))
    for i,tl in enumerate(part): S.paste(tl,((i%cols)*640,(i//cols)*360))
    S.save(f"zones_{k//12}.jpg", quality=85)
