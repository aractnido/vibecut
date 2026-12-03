import glob,sys
from PIL import Image, ImageDraw
cam=sys.argv[1]; fs=sorted(glob.glob(cam+"_*.jpg")); fs=[f for f in fs if 'full' not in f]
ims=[Image.open(f) for f in fs]; w=480
ims=[i.resize((w,int(i.height*w/i.width))) for i in ims]; h=max(i.height for i in ims)
cols=4; rows=(len(ims)+cols-1)//cols
S=Image.new("RGB",(cols*w,rows*h))
for k,(i,f) in enumerate(zip(ims,fs)):
    S.paste(i,((k%cols)*w,(k//cols)*h)); ImageDraw.Draw(S).text(((k%cols)*w+5,(k//cols)*h+5),f,fill=(255,255,0))
S.save("sheet_"+cam+".jpg",quality=85)
