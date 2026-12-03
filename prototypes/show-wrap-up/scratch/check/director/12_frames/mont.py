import sys
from PIL import Image
out=sys.argv[1]; cols=int(sys.argv[2]); fs=sys.argv[3:]
ims=[Image.open(f).convert('RGB') for f in fs]
w=800; ims=[i.resize((w,int(i.height*w/i.width))) for i in ims]
h=max(i.height for i in ims); rows=(len(ims)+cols-1)//cols
M=Image.new('RGB',(cols*w,rows*h))
for k,i in enumerate(ims): M.paste(i,((k%cols)*w,(k//cols)*h))
M.save(out,quality=85)
