import sys,glob,os
from PIL import Image,ImageDraw,ImageFont
O=r"$VIBECUT_SHOW_ROOT\_derived\check\qa09r2"
fs=sorted(glob.glob(O+r"\f_*.jpg"),key=lambda p:float(os.path.basename(p)[2:-4]))
def sheet(name,times=None,lo=None,hi=None,cols=4,w=480):
    sel=[p for p in fs if (times is None or round(float(os.path.basename(p)[2:-4]),2) in times) and (lo is None or lo<=float(os.path.basename(p)[2:-4])<=hi)]
    h=w*9//16; rows=(len(sel)+cols-1)//cols
    S=Image.new("RGB",(cols*w,rows*h)); f=ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf",22)
    for i,p in enumerate(sel):
        im=Image.open(p).resize((w,h)); d=ImageDraw.Draw(im); t=float(os.path.basename(p)[2:-4])
        d.text((6,4),f"{t:.2f} {int(t//60)}:{t%60:05.2f}",font=f,fill="yellow",stroke_width=2,stroke_fill="black")
        S.paste(im,((i%cols)*w,(i//cols)*h))
    S.save(os.path.join(O,name),quality=85); print(name,len(sel))
a=sys.argv
sheet(a[1],lo=float(a[2]),hi=float(a[3]),cols=int(a[4]) if len(a)>4 else 4)
