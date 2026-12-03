import subprocess, sys, os, json
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R=r'$VIBECUT_SHOW_ROOT\_derived\media'
SRC={'GoPro1':(R+r'\GoPro1\03-Just Like Heaven.mp4',0.0),'GoPro2':(R+r'\GoPro2\03-Just Like Heaven.mp4',0.3)}
OUT=os.path.dirname(os.path.abspath(__file__))
def grab(cam,t,rect=None,w=640,h=None):
    f,off=SRC[cam]
    vf=[]
    if rect:
        x0,y0,x1,y1=rect; vf.append(f'crop={x1-x0}:{y1-y0}:{x0}:{y0}')
        if h is None: h=round(w*(y1-y0)/(x1-x0)/2)*2
    else:
        if h is None: h=round(w*9/16/2)*2
    vf.append(f'scale={w}:{h}')
    name=os.path.join(OUT,'raw',f'{cam}_{t:.2f}_{"-".join(map(str,rect)) if rect else "full"}_{w}.jpg')
    os.makedirs(os.path.dirname(name),exist_ok=True)
    if not os.path.exists(name):
        subprocess.run(['ffmpeg','-v','error','-y','-hwaccel','cuda','-ss',f'{max(0,t-off):.3f}','-i',f,'-frames:v','1','-vf',','.join(vf),'-q:v','3',name],check=True)
    return name
def sheet(items,out,cols=4,w=640,labels=None,grid=False):
    # items: list of (cam,t,rect or None,label)
    with ThreadPoolExecutor(6) as ex:
        files=list(ex.map(lambda it: grab(it[0],it[1],it[2],w),items))
    ims=[Image.open(f) for f in files]
    hh=max(i.height for i in ims)
    rows=(len(ims)+cols-1)//cols
    S=Image.new('RGB',(cols*w,rows*(hh+22)),'black')
    d=ImageDraw.Draw(S)
    try: font=ImageFont.truetype('arial.ttf',16)
    except: font=None
    for k,(im,it) in enumerate(zip(ims,items)):
        x=(k%cols)*w; y=(k//cols)*(hh+22)
        if grid and it[2] is None:
            dd=ImageDraw.Draw(im)
            for gx in range(0,3840,480):
                dd.line([(gx*w/3840,0),(gx*w/3840,im.height)],fill=(255,255,0),width=1); dd.text((gx*w/3840+2,2),str(gx),fill=(255,255,0),font=font)
            for gy in range(0,2160,360):
                dd.line([(0,gy*w/3840),(w,gy*w/3840)],fill=(255,255,0),width=1); dd.text((2,gy*w/3840+2),str(gy),fill=(255,255,0),font=font)
        S.paste(im,(x,y+22))
        d.text((x+4,y+2),it[3],fill='white',font=font)
    S.save(out,quality=88)
    print(out,S.size)
if __name__=='__main__':
    spec=json.loads(sys.argv[1]); sheet([tuple(x) for x in spec['items']],os.path.join(OUT,spec['out']),spec.get('cols',4),spec.get('w',640),grid=spec.get('grid',False))
