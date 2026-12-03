import json, subprocess, sys, glob
from PIL import Image, ImageDraw, ImageFont
n=sys.argv[1]; R=r'$VIBECUT_SHOW_ROOT\_derived\check\director'
P=json.load(open(rf'{R}\{n}-plan.json',encoding='utf-8'))['shots']; O=json.load(open(rf'{R}\{n}-plan.pre-tripod.json',encoding='utf-8'))['shots']
ch=[s for s,o in zip(P,O) if (s['camera'],s.get('rect_start_px'),s.get('rect_end_px'))!=(o['camera'],o.get('rect_start_px'),o.get('rect_end_px'))]
vid=glob.glob(rf'$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\{n}-*.mp4')[0]
font=ImageFont.truetype('arial.ttf',28); tiles=[]
for s in ch:
    t=(s['start']+s['end'])/2; out=rf'{R}\tripod_202122\t_{n}_{s["i"]}.jpg'
    subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{t:.3f}','-i',vid,'-frames:v','1','-vf','scale=640:360',out],check=True)
    im=Image.open(out).convert('RGB'); d=ImageDraw.Draw(im)
    d.rectangle([0,0,640,36],fill=(0,0,0)); d.text((6,3),f'#{s["i"]} {t:.1f}s {s["camera"]} {s["subject"]} ({s["move"]})',font=font,fill=(255,255,0)); tiles.append(im)
cols=min(4,len(tiles)); rows=(len(tiles)+cols-1)//cols; S=Image.new('RGB',(640*cols,360*rows))
for k,im in enumerate(tiles): S.paste(im,((k%cols)*640,(k//cols)*360))
S.save(rf'{R}\{n}-tripod-sheet.jpg',quality=88); print(len(ch),'changed ->',rf'{R}\{n}-tripod-sheet.jpg')
