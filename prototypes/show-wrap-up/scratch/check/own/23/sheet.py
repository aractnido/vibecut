import subprocess
from PIL import Image, ImageDraw, ImageFont
R="$VIBECUT_SHOW_ROOT"; V=R+"/_derived/ReviewCine/23-Enter Sandman.lyrics.mp4"; O=R+"/_derived/check/own/23/"
T=[3,76.3,84.6,87.6,92.8,98.6,110.0,128.0,129.1,133.0,136.0,138.7,152.0,155.5,213.0,216.8,220.5,225.6,228.0,236.0,240.6,243.0,251.6,258.95,266.5,309.6,336.0,338.5]
fnt=ImageFont.truetype("arial.ttf",28); tiles=[]
for t in T:
    p=O+f"full_{t:.2f}.jpg"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{t}","-i",V,"-frames:v","1","-q:v","3",p],check=True)
    im=Image.open(p).resize((640,360)); d=ImageDraw.Draw(im); d.rectangle([0,320,150,360],fill=(0,0,0)); d.text((8,325),f"{t:.2f} s",font=fnt,fill=(255,255,0)); tiles.append(im)
S=Image.new("RGB",(640*4,360*((len(tiles)+3)//4)))
for i,im in enumerate(tiles): S.paste(im,((i%4)*640,(i//4)*360))
S.save(O+"sheet.jpg",quality=90)
