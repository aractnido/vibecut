# GPU decode (NVDEC + scale_cuda) -> raw RGB pipe -> numpy stats. No cv2 decode loops.
import numpy as np, subprocess, json, sys, os
from concurrent.futures import ThreadPoolExecutor
R=r'$VIBECUT_SHOW_ROOT\_derived'
OUT=R+r'\check\creep_light'
CAMS={ # name: (file, offset_in_song, rotate)
 'Nikon':(R+r'\media\Nikon\15-Creep.mp4',1.106,0),
 'GoPro1':(R+r'\corrected\GoPro1\15-Creep.mp4',0.0,0),
 'GoPro2':(R+r'\corrected\GoPro2\15-Creep.mp4',1.12,0),
 'Phone101':(R+r'\stabilized\Phone1\15-Creep-01 (the band leader).MOV',1.656,-90),
 'Phone102':(R+r'\stabilized\Phone1\15-Creep-02.MOV',48.942,0),
}
def frames(path,w,h,fps=None,rot=0):
    vf=(f'fps={fps},' if fps else '')+f'scale_cuda={w}:{h}:format=nv12,hwdownload,format=nv12'
    cmd=['ffmpeg','-v','error','-hwaccel','cuda','-hwaccel_output_format','cuda']+(['-noautorotate'] if rot else [])+['-i',path,'-vf',vf,'-f','rawvideo','-pix_fmt','rgb24','-']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE,bufsize=10**8)
    n=w*h*3; i=0
    while True:
        b=p.stdout.read(n)
        if len(b)<n: break
        a=np.frombuffer(b,np.uint8).reshape(h,w,3)
        if rot==-90: a=np.rot90(a,-1)   # display matrix -90 => rotate clockwise
        yield i,a; i+=1
    p.wait()

def hsv_stats(px):
    """px: Nx3 float 0..1 (unclipped). returns dict"""
    if len(px)<50: return None
    Y=px@[0.2126,0.7152,0.0722]
    mx=px.max(1); mn=px.min(1); c=mx-mn
    r,g,b=px.T
    h=np.zeros(len(px))
    k=c>1e-6
    hr=((g-b)/np.where(k,c,1))%6; hg=(b-r)/np.where(k,c,1)+2; hb=(r-g)/np.where(k,c,1)+4
    h=np.where(mx==r,hr,np.where(mx==g,hg,hb))*60
    valid=(mx>0.05)
    w=c*valid
    hist,_=np.histogram(h[valid],bins=24,range=(0,360),weights=w[valid])
    # mean colour (linear light) -> hue/sat/CCT
    lin=np.where(px<=0.04045,px/12.92,((px+0.055)/1.055)**2.4)
    m=lin.mean(0); ms=np.where(m<=0.0031308,m*12.92,1.055*m**(1/2.4)-0.055)
    mx_,mn_=ms.max(),ms.min(); sat=(mx_-mn_)/max(mx_,1e-6)
    r_,g_,b_=ms; c_=mx_-mn_
    if c_<1e-6: hue=0
    elif mx_==r_: hue=60*(((g_-b_)/c_)%6)
    elif mx_==g_: hue=60*((b_-r_)/c_+2)
    else: hue=60*((r_-g_)/c_+4)
    M=np.array([[0.4124,0.3576,0.1805],[0.2126,0.7152,0.0722],[0.0193,0.1192,0.9505]])
    X,Yy,Z=M@m; s=X+Yy+Z
    if s>1e-6:
        x,y=X/s,Yy/s; n=(x-0.3320)/(0.1858-y); cct=449*n**3+3525*n**2+6823.3*n+5520.33
        # duv approx via uv distance to planckian (Krystek)
        u=4*x/(-2*x+12*y+3); v=6*y/(-2*x+12*y+3)
        T=np.clip(cct,1000,15000)
        up=(0.860117757+1.54118254e-4*T+1.28641212e-7*T*T)/(1+8.42420235e-4*T+7.08145163e-7*T*T)
        vp=(0.317398726+4.22806245e-5*T+4.20481691e-8*T*T)/(1-2.89741816e-5*T+1.61456053e-7*T*T)
        duv=float(np.sign(v-vp)*np.hypot(u-up,v-vp))
    else: cct,duv=np.nan,np.nan
    return dict(luma=float(Y.mean()),luma_p90=float(np.percentile(Y,90)),meanRGB=[float(v) for v in ms],hue=float(hue),sat=float(sat),
        cct=float(np.clip(cct,1000,30000)),duv=duv,chroma_mean=float(c.mean()),hist=(hist/max(hist.sum(),1e-9)).round(4).tolist(),
        warm=float((m[0]-m[2])/(m[0]+m[2]+1e-6)))

def roi_pixels(a,boxes,W,H):
    out=[]
    for (x0,y0,x1,y1) in boxes:
        out.append(a[int(y0*H):int(y1*H),int(x0*W):int(x1*W)].reshape(-1,3))
    px=np.concatenate(out).astype(np.float32)/255
    clipped=px.max(1)>=0.97
    return px[~clipped], float(clipped.mean())

NIKON_BG=[(0.81,0.20,0.97,0.44),(0.20,0.17,0.32,0.40),(0.60,0.20,0.69,0.40)]
GENERIC_UP=[(0.0,0.0,1.0,0.45)]

def nikon_main():
    W,H=960,540
    pose=np.load(R+r'\people\Nikon\15-Creep.npz')
    fi=pose['frame_idx'];kp=pose['kp']
    order=np.argsort(fi); fi=fi[order]; kp=kp[order]
    rows=[]
    for i,a in frames(CAMS['Nikon'][0],W,H,fps=4):
        t=i/4.0
        px,clip=roi_pixels(a,NIKON_BG,W,H)
        bg=hsv_stats(px)
        up,_=roi_pixels(a,GENERIC_UP,W,H); gen=hsv_stats(up)
        whole=float((a.astype(np.float32)/255@[0.2126,0.7152,0.0722]).mean())
        # skin from stage faces
        f=int(round(t*10)); lo,hi=np.searchsorted(fi,[f,f+1])
        skins={}
        for k in kp[lo:hi]:
            nose,le,re=k[0],k[1],k[2]
            if nose[2]<0.5 or nose[1]/1080>0.52 or nose[1]/1080<0.2: continue
            cx=(nose[0]+le[0]+re[0])/3/2; cy=(nose[1]+le[1]+re[1])/3/2  # 1920->960
            ed=max(abs(le[0]-re[0])/2,6); rad=ed*1.1
            x0,x1=int(cx-rad),int(cx+rad); y0,y1=int(cy-rad*0.6),int(cy+rad*1.3)
            p=a[max(y0,0):y1,max(x0,0):x1].reshape(-1,3).astype(np.float32)/255
            if len(p)<20: continue
            Y=p@[0.2126,0.7152,0.0722]
            p=p[(Y>0.06)&(p.max(1)<0.97)]
            who='Phone3' if nose[0]/1920<0.2 else ('the guitarist' if nose[0]/1920<0.55 else 'the band leader')
            s=hsv_stats(p) if len(p)>=50 else None
            if s: skins[who]=dict(luma=s['luma'],hue=s['hue'],sat=s['sat'],meanRGB=s['meanRGB'],warm=s['warm'])
        rows.append(dict(t_file=t,t_song=t+CAMS['Nikon'][1],bg=bg,clip_frac=clip,gen=gen,whole_luma=whole,skin=skins))
        if i%100==0: print('nikon',i,flush=True)
    json.dump(rows,open(OUT+r'\nikon_samples.json','w'))

def fullrate(cam):
    path,off,rot=CAMS[cam]
    W,H=(192,108)
    res=[]
    for i,a in frames(path,W,H,rot=rot):
        h,w=a.shape[:2]
        f=a.astype(np.float32)/255
        Y=f@[0.2126,0.7152,0.0722]
        bgm=None
        if cam=='Nikon':
            px,_=roi_pixels(a,NIKON_BG,w,h); bgm=px.mean(0).tolist()
        res.append([float(Y.mean()),float(Y[:int(h*0.45)].mean())]+f.reshape(-1,3).mean(0).tolist()+(bgm or [0,0,0]))
    json.dump(dict(cam=cam,data=res),open(OUT+rf'\fullrate_{cam}.json','w'))
    print('fullrate',cam,len(res),flush=True)

def other(cam):
    path,off,rot=CAMS[cam]
    W,H=(640,360)
    rows=[]
    for i,a in frames(path,W,H,fps=4,rot=rot):
        h,w=a.shape[:2]
        up,clip=roi_pixels(a,GENERIC_UP,w,h)
        rows.append(dict(t_file=i/4,t_song=i/4+off,gen=hsv_stats(up),clip_frac=clip,whole_luma=float((a.astype(np.float32)/255@[0.2126,0.7152,0.0722]).mean())))
    json.dump(rows,open(OUT+rf'\samples_{cam}.json','w'))
    print('other',cam,len(rows),flush=True)

if __name__=='__main__':
    with ThreadPoolExecutor(6) as ex:
        fs=[ex.submit(nikon_main)]+[ex.submit(fullrate,c) for c in ['Nikon','GoPro1','GoPro2','Phone102']]+[ex.submit(other,c) for c in ['GoPro1','GoPro2','Phone101','Phone102']]
        for f in fs: f.result()
