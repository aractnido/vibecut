import sys
sys.path.insert(0,'$VIBECUT_SHOW_ROOT/_derived/check/director')
from PIL import Image,ImageDraw
import importlib; g=importlib.import_module('13_grab')
cam=sys.argv[1];t=float(sys.argv[2])
g.grab(cam,t,'C:/tmp_g.jpg',w=3840) if False else None
import os
out=f'$VIBECUT_SHOW_ROOT/_derived/check/director/13_frames/grid_{cam}_{sys.argv[2]}.jpg'
g.grab(cam,t,out,w=3840)
im=Image.open(out).convert('RGB');d=ImageDraw.Draw(im)
for x in range(0,3840,200):
    d.line([(x,0),(x,2160)],fill=(255,255,0),width=2);d.text((x+4,4),str(x),fill=(255,255,0),font=None)
for y in range(0,2160,200):
    d.line([(0,y),(3840,y)],fill=(0,255,255),width=2);d.text((4,y+4),str(y),fill=(0,255,255))
im.resize((1920,1080)).save(out)
