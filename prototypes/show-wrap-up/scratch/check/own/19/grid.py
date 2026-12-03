import sys, subprocess
from PIL import Image, ImageDraw
R="$VIBECUT_SHOW_ROOT"; V=R+"/_derived/ReviewCine-nolyrics/19-Home Sweet Home.mp4"
name=sys.argv[1]; ts=[float(a) for a in sys.argv[2:]]; ims=[]
for t in ts:
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",V,"-frames:v","1","-vf","scale=1280:720","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    im=Image.frombytes("RGB",(1280,720),raw); d=ImageDraw.Draw(im)
    for gx in range(0,2560,320): d.line([gx/2,0,gx/2,720],fill=(255,255,0),width=1); d.text((gx/2+3,3),str(gx),fill=(255,255,0))
    for gy in range(0,1440,240): d.line([0,gy/2,1280,gy/2],fill=(255,255,0),width=1); d.text((3,gy/2+3),str(gy),fill=(255,255,0))
    d.text((600,20),f"t={t}",fill=(0,255,0)); ims.append(im)
cols=3; rows=(len(ims)+cols-1)//cols; sh=Image.new("RGB",(1280*cols,720*rows))
for i,im in enumerate(ims): sh.paste(im,((i%cols)*1280,(i//cols)*720))
sh.save(R+f"/_derived/check/own/19/{name}.jpg",quality=80)
