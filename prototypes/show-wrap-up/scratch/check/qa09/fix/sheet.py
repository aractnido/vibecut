import sys
from PIL import Image, ImageDraw
out=sys.argv[1]; fs=sys.argv[2:]
n=len(fs); rows=(n+1)//2
W=Image.new('RGB',(2560,720*rows))
for i,f in enumerate(fs):
  im=Image.open(f).convert('RGB'); d=ImageDraw.Draw(im)
  for x in range(0,2560,100): d.line([(x,0),(x,25 if x%500 else 70)],fill=(255,255,0),width=5)
  for y in range(0,1440,100): d.line([(0,y),(25 if y%500 else 70,y)],fill=(255,255,0),width=5)
  d.rectangle([263,148,2297,1292],outline=(0,255,0),width=3)
  d.text((90,90),f,fill=(255,255,0),font_size=40)
  W.paste(im.resize((1280,720)),((i%2)*1280,(i//2)*720))
W.save(out,quality=88)
