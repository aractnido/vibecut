import glob
from PIL import Image
fs=sorted(glob.glob('f*.jpg'))
C,R=5,4;W,H=560,320
for i in range(0,len(fs),C*R):
  sh=Image.new('RGB',(C*W,R*H))
  for j,f in enumerate(fs[i:i+C*R]):
    im=Image.open(f).crop((0,0,700,400)).resize((W,H))
    from PIL import ImageDraw
    ImageDraw.Draw(im).text((470,300),f[1:8],fill='yellow')
    sh.paste(im,((j%C)*W,(j//C)*H))
  sh.save(f'sheet_{i//(C*R):02d}.jpg',quality=85)
print(len(fs))
