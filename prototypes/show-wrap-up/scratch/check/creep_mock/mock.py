"""Creep look mocks: rows = moments, columns = treatments (numbered for the band leader's picks). GPU (torch) grading."""
import subprocess, numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
dev = "cuda"
NIK = r"_derived\media\Nikon\15-Creep.mp4"
CLA = r"_derived\stabilized\Phone1\15-Creep-02.MOV"

def grab(path, t, vf="scale=in_color_matrix=bt709:in_range=pc"):
    r = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","csv=p=0",path],capture_output=True,text=True).stdout.split(",")
    raw = subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",path,"-frames:v","1","-vf",vf+",format=rgb24","-f","rawvideo","-"],capture_output=True).stdout
    w, h = int(r[0]), int(r[1]); n = len(raw)//3
    if n != w*h: w, h = h, w
    return torch.from_numpy(np.frombuffer(raw,np.uint8).reshape(h,w,3).copy()).to(dev).permute(2,0,1).float()/255

def crop43(img, cx, cy=None, zoom=1.0):
    _, H, W = img.shape
    ch = H/zoom; cw = ch*4/3
    cy = H/2 if cy is None else cy
    x0 = int(min(max(cx-cw/2,0),W-cw)); y0 = int(min(max(cy-ch/2,0),H-ch))
    c = img[:, y0:y0+int(ch), x0:x0+int(cw)]
    return F.interpolate(c[None], size=(1080,1440), mode="bilinear", antialias=True, align_corners=False)[0]

def luma(x): return (0.2126*x[0]+0.7152*x[1]+0.0722*x[2])[None]
def gblur(x, s):
    k = int(s*3)*2+1; t = torch.arange(k,device=dev)-k//2; g = torch.exp(-t**2/(2*s*s)); g/=g.sum()
    x = F.conv2d(F.pad(x[None],(k//2,k//2,0,0),mode="reflect"), g.view(1,1,1,k).repeat(3,1,1,1), groups=3)
    return F.conv2d(F.pad(x,(0,0,k//2,k//2),mode="reflect"), g.view(1,1,k,1).repeat(3,1,1,1), groups=3)[0]
def tone(x, crush=0.05, gamma=1.08):
    return ((x-crush)/(1-crush)).clamp(0,1)**gamma
def grain(x, amt=0.07, chroma=0.035, size=2.6, seed=1):
    g = torch.Generator(device=dev).manual_seed(seed); _, H, W = x.shape
    h, w = int(H/size), int(W/size)
    m = F.interpolate(torch.randn(1,1,h,w,generator=g,device=dev),size=(H,W),mode="bilinear")[0]
    c = F.interpolate(torch.randn(1,3,h,w,generator=g,device=dev),size=(H,W),mode="bilinear")[0]
    L = luma(x); wgt = (4*L*(1-L)).clamp(0.15,1) + 0.4*(1-L)**4
    return (x + amt*wgt*m + chroma*(1-L)*c).clamp(0,1)
def halation(x, thr=0.78, s=28, tint=(1.0,0.55,0.3), k=0.55):
    hi = ((luma(x)-thr)/(1-thr)).clamp(0,1).repeat(3,1,1)*x
    return (x + k*gblur(hi,s)*torch.tensor(tint,device=dev).view(3,1,1)).clamp(0,1)
def split(x, sh, hl, k, sat=1.0):
    L = luma(x); s = torch.tensor(sh,device=dev).view(3,1,1); h = torch.tensor(hl,device=dev).view(3,1,1)
    m = (L*1.2).clamp(0,1); m = m*m*(3-2*m)
    tint = s*(1-m)+h*m; tint = tint/ (0.2126*tint[0]+0.7152*tint[1]+0.0722*tint[2]).clamp(1e-3)
    tg = (L*tint).clamp(0,1)
    y = x*(1-k)+tg*k
    return (luma(y)+(y-luma(y))*sat).clamp(0,1)
def film(x, soft=1.1): return grain(halation(tone(gblur(x,soft))))
AMBER, MAGENTA = (1.0,0.68,0.32), (0.62,0.16,0.50)
T = {
 "grain only": lambda x,sec: film(x),
 "song palette (amber/magenta)": lambda x,sec: film(split(x, MAGENTA, AMBER, 0.55)),
 "arc palette (per section)": lambda x,sec: film({
     "verse":   lambda y: split(y,(0.35,0.40,0.62),(0.80,0.82,0.90),0.45,0.6)*0.85,
     "chorus":  lambda y: split(y,MAGENTA,AMBER,0.55),
     "scream":  lambda y: split(y,(0.85,0.10,0.30),(1.0,0.62,0.22),0.70,1.25),
     "ending":  lambda y: split(y,(0.30,0.22,0.24),(0.95,0.80,0.62),0.92,0.15)*0.8,
     "phone1": lambda y: split(y,MAGENTA,AMBER,0.5)}[sec](x)),
}
# Phone1 close-up: frame with the band leader's largest box (sampled pose, 10 fps)
z = np.load(r"_derived\people\Phone1\15-Creep-02.npz"); i = int(np.argmax(z["box"][:,3]-z["box"][:,1]))
fi, bx = int(z["frame_idx"][i]), z["box"][i]; sc = 3840/float(z["frame_w"])
ct = fi/float(z["fps"])
ROWS = [("verse", grab(NIK,40), 2600, None, 1.0, "Nikon 0:40"),
        ("chorus", grab(NIK,62), 2600, None, 1.0, "Nikon 1:02"),
        ("scream", grab(NIK,161), 2600, None, 1.0, "Nikon 2:41"),
        ("ending", grab(NIK,215), 2600, None, 1.0, "Nikon 3:35"),
        ("phone1", grab(CLA,ct), (bx[0]+bx[2])/2*sc, (bx[1]*0.85+bx[3]*0.15)*sc, 2.2, f"Phone1 {ct:.1f}s, face zoom")]
TW, TH = 640, 480; RW = 853
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
sheet = Image.new("RGB", (RW+3*TW, len(ROWS)*(TH+34)+40), (18,18,20)); d = ImageDraw.Draw(sheet)
cols = ["original 16:9"]+list(T)
for j,c in enumerate(cols): d.text(((0 if j==0 else RW+(j-1)*TW)+10, 8), f"{chr(65+j)}  {c}", font=font, fill=(235,235,235))
for r,(sec,img,cx,cy,zm,lab) in enumerate(ROWS):
    y0 = 40+r*(TH+34)
    _,H,W = img.shape
    o = F.interpolate(img[None],size=(480,853),mode="bilinear",antialias=True)[0]
    sheet.paste(Image.fromarray((o.permute(1,2,0)*255).byte().cpu().numpy()),(0,y0))
    c43 = crop43(img,cx,cy,zm)
    for j,(name,fn) in enumerate(T.items()):
        t = F.interpolate(fn(c43,sec)[None],size=(TH,TW),mode="bilinear",antialias=True)[0]
        sheet.paste(Image.fromarray((t.permute(1,2,0)*255).byte().cpu().numpy()),(RW+j*TW,y0))
    d.text((10,y0+TH+4), f"{r+1}  {sec}  ({lab})", font=font, fill=(200,200,200))
sheet.save(r"_derived\check\creep_mock\creep_looks.jpg", quality=92); print("ok", ct)
