import dtool,sys,json
from PIL import Image,ImageDraw,ImageFont
def gc(cam,ts,rect,out,step=100,w=1000,cols=2):
    font=ImageFont.truetype('arial.ttf',14)
    ims=[]
    for t in ts:
        im=Image.open(dtool.grab(cam,t,rect,w)).copy()
        d=ImageDraw.Draw(im); s=w/(rect[2]-rect[0])
        for gx in range((rect[0]//step+1)*step,rect[2],step):
            x=(gx-rect[0])*s; d.line([(x,0),(x,im.height)],fill=(255,255,0),width=1); d.text((x+2,2),str(gx),fill=(255,255,0),font=font)
        for gy in range((rect[1]//step+1)*step,rect[3],step):
            y=(gy-rect[1])*s; d.line([(0,y),(w,y)],fill=(255,255,0),width=1); d.text((2,y+2),str(gy),fill=(255,255,0),font=font)
        d.text((w-90,im.height-18),f'{cam} {t}',fill='white',font=font)
        ims.append(im)
    rows=(len(ims)+cols-1)//cols; h=ims[0].height
    S=Image.new('RGB',(cols*w,rows*h))
    for k,im in enumerate(ims): S.paste(im,((k%cols)*w,(k//cols)*h))
    S.save(dtool.OUT+'/'+out,quality=88); print(out,S.size)
if __name__=='__main__':
    a=json.loads(sys.argv[1]); gc(a['cam'],a['ts'],a['rect'],a['out'],a.get('step',100),a.get('w',1000),a.get('cols',2))
