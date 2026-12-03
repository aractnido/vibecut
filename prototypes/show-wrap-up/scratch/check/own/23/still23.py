import os, sys, subprocess, importlib.util, numpy as np, torch
DEV=os.environ.get("DEV","cuda")
from PIL import Image
R="$VIBECUT_SHOW_ROOT"; V=R+"/_derived/ReviewCine-nolyrics/23-Enter Sandman.mp4"
sp=importlib.util.spec_from_file_location("l23",R+"/setup/layers/layer_23.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.dev=DEV; L=m.Layer("23")
for t in map(float, sys.argv[1:]):
    raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",V,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
    x=torch.from_numpy(np.frombuffer(raw,np.uint8).reshape(1440,2560,3).copy()).to(DEV).permute(2,0,1).float()/255
    y=L.apply(x,t).clamp(0,1)
    Image.fromarray((y.permute(1,2,0).cpu().numpy()*255).astype(np.uint8)).save(f"{R}/_derived/check/own/23/st_{t:.2f}.jpg",quality=92)
