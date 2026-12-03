"""Creep v3: the colorist's recipe (REPORT.md: per-camera normalise, diffusion, crush, HUE REMAP blue->rose, rose/gold
split, halation, mid-weighted mono grain) on every camera, through one palette and two related palettes (M / Y)."""
import subprocess, math, numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
dev = "cuda"
def grab(path, t):
    r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",path],capture_output=True,text=True).stdout.split(",")
    raw = subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",path,"-frames:v","1","-vf","format=rgb24","-f","rawvideo","-"],capture_output=True).stdout
    w, h = int(r[0]), int(r[1])
    if len(raw)//3 != w*h: w, h = h, w
    return torch.from_numpy(np.frombuffer(raw,np.uint8).reshape(h,w,3).copy()).to(dev).permute(2,0,1).float()/255
def crop43(img, cx, cy=None, zoom=1.0):
    _, H, W = img.shape; ch = H/zoom; cw = ch*4/3
    if cw > W: cw = W; ch = W*3/4
    cy = H/2 if cy is None else cy
    x0 = int(min(max(cx-cw/2,0),W-cw)); y0 = int(min(max(cy-ch/2,0),H-ch))
    return F.interpolate(img[:, y0:y0+int(ch), x0:x0+int(cw)][None], size=(1440,1920), mode="bilinear", antialias=True)[0]
def ss(a,b,x): t=((x-a)/(b-a)).clamp(0,1); return t*t*(3-2*t)
def luma(x): return (0.2126*x[0]+0.7152*x[1]+0.0722*x[2])[None]
def gblur(x, s):
    c = x.shape[0]; k = int(s*3)*2+1; t = torch.arange(k,device=dev)-k//2; g = torch.exp(-t**2/(2*s*s)); g/=g.sum()
    y = F.conv2d(F.pad(x[None],(k//2,k//2,0,0),mode="reflect"), g.view(1,1,1,k).repeat(c,1,1,1), groups=c)
    return F.conv2d(F.pad(y,(0,0,k//2,k//2),mode="reflect"), g.view(1,1,k,1).repeat(c,1,1,1), groups=c)[0]
def rgb2hsv(x):
    r,g,b = x; mx,_ = x.max(0); mn,_ = x.min(0); d = mx-mn+1e-6
    h = torch.where(mx==r, ((g-b)/d)%6, torch.where(mx==g, (b-r)/d+2, (r-g)/d+4))*60
    return h, d/(mx+1e-6), mx
def hsv2rgb(h,s,v):
    c = v*s; hp = (h%360)/60; x_ = c*(1-((hp%2)-1).abs()); z = torch.zeros_like(h)
    conds = [(hp<1,(c,x_,z)),(hp<2,(x_,c,z)),(hp<3,(z,c,x_)),(hp<4,(z,x_,c)),(hp<5,(x_,z,c)),(hp>=5,(c,z,x_))]
    out = torch.zeros(3,*h.shape,device=dev)
    for cond,(a,b,cc) in reversed(conds):
        out = torch.where(cond[None], torch.stack([a,b,cc]), out)
    return out+(v-c)[None]
def hx(s): return tuple(int(s[i:i+2],16)/255 for i in (1,3,5))
CAM = {"nikon":(0.015,0,2.3,0.35),"gopro1":(0.065,-15,2.0,0.30),"gopro2":(0.145,-20,1.6,0.30),"phone1":(0.035,-12,1.6,0.30)}
def grade(x, cam, pal, sec="chorus", seed=1):
    floor, hrot, sig, kh = CAM[cam]
    x = ((x-floor)/(1-floor)).clamp(0,1)
    if hrot: h,s,v = rgb2hsv(x); x = hsv2rgb(h+hrot,s*(1.3 if cam=="gopro2" else 1),v).clamp(0,1)
    if cam=="gopro2":
        L=luma(x); x = (L + gblur(x-L,2.5)).clamp(0,1)
    x = x*0.15 + gblur(x,sig)*0.85                                   # 1 diffusion
    L = luma(x); dY = -0.25*(L-gblur(L,12))*4*L*(1-L); x = (x+dY).clamp(0,1)
    L = luma(x); y = ((L-0.035)/0.965).clamp(0,1)                    # 2 tone
    y = torch.where(y<0.6, torch.lerp(y**1.15, y, ss(0.5,0.6,y)), y)
    y = torch.where(y>0.85, 0.85+0.15*torch.tanh((y-0.85)/0.15), y)
    x = (x*(y/L.clamp(1e-4))).clamp(0,1)
    h,s,v = rgb2hsv(x); L = luma(x)[0]                                # 3 hue remap (+ skin key)
    skin = ss(-10,5,h)*(1-ss(45,55,h))*ss(0.10,0.14,s)*(1-ss(0.63,0.67,s))*ss(0.13,0.17,L)
    def band(a,b): return ss(a-20,a,h)*(1-ss(b,b+20,h))
    def toward(h,t): d = ((t-h+540)%360)-180; return d
    wl = ss(0.04,0.12,L)*(1-0.65*skin)
    dh = torch.zeros_like(h); cs = torch.ones_like(h)
    for (a,b,t,c,p) in pal["remap"]:
        m = band(a,b)*p*wl; dh = dh + m*toward(h,t); cs = cs*(1-m*(1-c))
    x = hsv2rgb(h+dh, (s*cs).clamp(0,1), v).clamp(0,1)
    L = luma(x); lo, hi = torch.tensor(pal["lo"],device=dev).view(3,1,1), torch.tensor(pal["hi"],device=dev).view(3,1,1)   # 4 split
    wh = ss(0.25,0.55,L); tint = lo*(1-wh)+hi*wh; tint = tint/luma(tint).clamp(1e-3)
    k = pal["k"]*(1-0.65*skin[None]); x = (x*(1-k)+(L*tint).clamp(0,1)*k).clamp(0,1)
    L = luma(x); hl = ss(0.80,1.0,L)*x                               # 5 halation
    x = (x + kh*(0.6*gblur(hl,10)+0.4*gblur(hl,28))*torch.tensor((1,0.70,0.35),device=dev).view(3,1,1)).clamp(0,1)
    g = torch.Generator(device=dev).manual_seed(seed)                # 6 grain
    n = F.interpolate(torch.randn(1,1,int(1440/2.2),int(1920/2.2),generator=g,device=dev),size=(1440,1920),mode="bicubic")[0]
    n = gblur(n,0.6); n = n/n.std()
    L = luma(x); w = ss(0,0.12,L)*(1-0.3*ss(0.6,0.9,L))
    return (x + 0.024*w*n).clamp(0,1)
BASE = [(200,285,352,0.55,1.0),(140,200,165,0.45,0.7),(285,340,345,0.8,0.3),(15,35,42,1.0,0.5)]
PALS = {"one palette (rose/gold)": {"remap":BASE, "lo":hx("#A0606A"), "hi":hx("#F0C040"), "k":0.55},
        "M: magenta-lean (mauve/peach)": {"remap":[(200,285,338,0.6,1.0),(140,200,170,0.45,0.7),(285,340,330,0.85,0.3),(15,35,35,1.0,0.4)], "lo":hx("#9A5878"), "hi":hx("#F0B080"), "k":0.55},
        "Y: gold-lean (warm rose/gold)": {"remap":[(200,285,8,0.5,1.0),(140,200,160,0.4,0.7),(285,340,355,0.75,0.4),(15,35,45,1.0,0.6)], "lo":hx("#8E6252"), "hi":hx("#F5CC48"), "k":0.6}}
z = np.load(r"_derived\people\Phone1\15-Creep-02.npz"); i = int(np.argmax(z["box"][:,3]-z["box"][:,1]))
bx = z["box"][i]; sc = 3840/float(z["frame_w"]); ct = int(z["frame_idx"][i])/float(z["fps"])
SONG = 70.0
CAMS = [("Nikon (wide)","nikon",grab(r"_derived\media\Nikon\15-Creep.mp4",SONG-1.106),2600,None,1.0),
        ("GoPro1","gopro1",grab(r"_derived\corrected\GoPro1\15-Creep.mp4",SONG),1229,None,1.0),
        ("GoPro2","gopro2",grab(r"_derived\corrected\GoPro2\15-Creep.mp4",SONG+1.12),1075,None,1.0),
        ("Phone1 (close)","phone1",grab(r"_derived\stabilized\Phone1\15-Creep-02.MOV",ct),(bx[0]+bx[2])/2*sc,(bx[1]*0.85+bx[3]*0.15)*sc,2.2)]
TW, TH, RW = 640, 480, 853
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
sheet = Image.new("RGB",(RW+3*TW,len(CAMS)*(TH+34)+40),(18,18,20)); d = ImageDraw.Draw(sheet)
for j,c in enumerate(["original"]+list(PALS)): d.text(((0 if j==0 else RW+(j-1)*TW)+10,8),f"{chr(65+j)}  {c}",font=font,fill=(235,235,235))
for r,(name,cam,img,cx,cy,zm) in enumerate(CAMS):
    y0 = 40+r*(TH+34); _,H,W = img.shape
    o = F.interpolate(img[None],size=(480,min(853,int(480*W/H))),mode="bilinear",antialias=True)[0]
    sheet.paste(Image.fromarray((o.permute(1,2,0)*255).byte().cpu().numpy()),(0,y0))
    c = crop43(img,cx,cy,zm)
    for j,(pn,pal) in enumerate(PALS.items()):
        gr = grade(c,cam,pal,seed=r*7+j)
        if r==0 or r==3: Image.fromarray((gr.permute(1,2,0)*255).byte().cpu().numpy()).save(rf"_derived\check\creep_mock\v3_{cam}_{chr(66+j)}.png")
        t = F.interpolate(gr[None],size=(TH,TW),mode="bilinear",antialias=True)[0]
        sheet.paste(Image.fromarray((t.permute(1,2,0)*255).byte().cpu().numpy()),(RW+j*TW,y0))
    d.text((10,y0+TH+4),f"{r+1}  {name}",font=font,fill=(200,200,200))
sheet.save(r"_derived\check\creep_mock\creep_cameras_v3.jpg",quality=92); print("ok")
