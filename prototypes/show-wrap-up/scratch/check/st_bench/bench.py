import sys, time, subprocess, numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as st
F=torch.nn.functional
cam=st.load_camera(r"metadata\cameras\nikon.json"); W,H=cam["W"],cam["H"]; OW,OH=1920,1080; n=150; fps=30
spr=st.text_sprite("Hello, World!", r"C:\Windows\Fonts\seguibl.ttf"); sh,sw=spr.shape[:2]
t=time.perf_counter(); Hs=st.sprite_homography(st.plane_quad(cam,1920,650,2000,sh/sw),sw,sh)
crops=st.keyframe_crops([(0,1,1920,1080),(1.6,2.3,1150,900),(4.99,2.3,2750,900)],n,fps,W,H); Ht=st.h_track(Hs,crops,OW)
print(f"geometry (H track, {n} frames): {(time.perf_counter()-t)*1e3:.2f} ms")
comp=st.PlaneCompositor(spr,OW,OH)
fr=torch.rand(3,OH,OW,device="cuda")
for f in range(5): comp.composite(fr,Ht[f])
torch.cuda.synchronize(); t=time.perf_counter()
for f in range(n): comp.composite(fr,Ht[f])
torch.cuda.synchronize(); print(f"composite only (1080p, on GPU): {(time.perf_counter()-t)/n*1e3:.2f} ms/frame")
T={k:0.0 for k in ["read","upload","crop","composite","download","write"]}
dec=subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-ss","213.466","-i",r"_derived\media\Nikon\12-Rock you like a Hurricane.mp4","-frames:v",str(n),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{OW}x{OH}","-r","30","-i","-","-c:v","h264_nvenc","-cq","19","-pix_fmt","yuv420p",r"_derived\check\st_bench\b.mp4"],stdin=subprocess.PIPE)
t00=time.perf_counter()
for f in range(n):
    a=time.perf_counter(); buf=dec.stdout.read(W*H*3); b=time.perf_counter(); T["read"]+=b-a
    img=torch.frombuffer(bytearray(buf),dtype=torch.uint8).cuda().view(H,W,3).permute(2,0,1)[None].float(); torch.cuda.synchronize(); c=time.perf_counter(); T["upload"]+=c-b
    cx,cy,cw=crops[f]; ch=cw*H/W
    gy=torch.linspace(cy,cy+ch,OH,device="cuda")/(H-1)*2-1; gx=torch.linspace(cx,cx+cw,OW,device="cuda")/(W-1)*2-1
    g=torch.stack(torch.meshgrid(gy,gx,indexing="ij")[::-1],-1)[None]
    o=F.grid_sample(img,g,mode="bilinear",align_corners=True)[0]/255; torch.cuda.synchronize(); d=time.perf_counter(); T["crop"]+=d-c
    comp.composite(o,Ht[f]); torch.cuda.synchronize(); e=time.perf_counter(); T["composite"]+=e-d
    by=(o.permute(1,2,0).clamp(0,1)*255).byte().cpu().numpy().tobytes(); g_=time.perf_counter(); T["download"]+=g_-e
    enc.stdin.write(by); T["write"]+=time.perf_counter()-g_
enc.stdin.close(); enc.wait(); tot=time.perf_counter()-t00
print(f"check clip: {n/tot:.1f} fps total; per frame ms:", {k:round(v/n*1e3,1) for k,v in T.items()})
