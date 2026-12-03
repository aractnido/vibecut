import subprocess, sys, json
from PIL import Image, ImageDraw
song=sys.argv[1]; times=[float(x) for x in sys.argv[2].split(',')]; rects=json.loads(sys.argv[3]) if len(sys.argv)>3 else []
import glob
cam=sys.argv[4] if len(sys.argv)>4 else 'GoPro2'
f=glob.glob(rf'$VIBECUT_SHOW_ROOT\_derived\media\{cam}\{song}-*.mp4')[0]
C=json.load(open(rf'$VIBECUT_SHOW_ROOT\_derived\overnight\cams_{song}.json',encoding='utf-8'))
off=C['cams'][cam][0][1]
def edge(y):
    if y < 780: return 0
    if y < 990: return 1340
    if y < 1070: return 1245
    if y < 1460: return 1205
    return 1220 + (1490 - 1220) * (y - 1460) / 700
ims=[]
for t in times:
    out=rf'$VIBECUT_SHOW_ROOT\_derived\check\director\tripod_202122\f_{song}_{cam}_{t}.png'
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',str(t-off),'-i',f,'-frames:v','1',out],check=True)
    im=Image.open(out).convert('RGB'); d=ImageDraw.Draw(im)
    if cam=='GoPro2': d.line([(edge(y),y) for y in range(0,2160,5)],fill=(255,0,0),width=6)
    for r,c in zip(rects,[(0,255,0),(0,255,255),(255,255,0),(255,0,255)]): d.rectangle(r,outline=c,width=8)
    d.text((40,40),f'{song} {cam} t={t}',fill=(255,255,0))
    ims.append(im.resize((im.width//2,im.height//2)))
W=ims[0].width; H=ims[0].height
cols=2 if len(ims)>1 else 1; rows=(len(ims)+1)//cols
S=Image.new('RGB',(W*cols,H*rows))
for k,im in enumerate(ims): S.paste(im,((k%cols)*W,(k//cols)*H))
S.save(rf'$VIBECUT_SHOW_ROOT\_derived\check\director\tripod_202122\sheet_{song}_{cam}.jpg',quality=85)
