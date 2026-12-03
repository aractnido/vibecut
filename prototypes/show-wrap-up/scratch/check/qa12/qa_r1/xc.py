import subprocess, numpy as np, torch
SR=22050
pcm=subprocess.run(["ffmpeg","-v","error","-i",r"$VIBECUT_SHOW_ROOT\_derived\scratch\lyrics\12\vocals.wav","-ac","1","-ar",str(SR),"-f","f32le","-"],capture_output=True).stdout
x=torch.from_numpy(np.frombuffer(pcm,np.float32).copy()).cuda()
S=torch.stft(x,2048,220,window=torch.hann_window(2048,device="cuda"),return_complex=True).abs()
f=torch.fft.rfftfreq(2048,1/SR).cuda()
# chroma-ish: log-mel-ish bands 150-4000
S=S[(f>150)&(f<4000)]
L=torch.log1p(S*20)
L=(L-L.mean(0,keepdim=True))
L=L/ (L.norm(dim=0,keepdim=True)+1e-6)
L=L.cpu().numpy()
def match(a,b,c0,c1):
    q=L[:,int(a*100):int(b*100)]; n=q.shape[1]
    res=[]
    for s in range(int(c0*100),int(c1*100)):
        w=L[:,s:s+n]; res.append(((q*w).sum()/n, s/100))
    res.sort(reverse=True); return [ (round(t,2),round(v,3)) for v,t in res[:4]]
print("ready(127.85-129.3) in final 225-230:", match(127.85,129.3,225.0,230.0))
print("here(129.4-130.6) in final 227.5-231.5:", match(129.4,130.6,227.5,231.5))
print("rock line 124.6-126.4 in final 223-227:", match(124.6,126.4,223.0,227.0))
print("rock 139.7-141.6 in 238.5-241.5:", match(139.7,141.6,238.5,241.5))
print("here 122.0-123.0 in 221-223.5:", match(122.0,123.0,221.0,223.5))
print("hurr 132.9-134.0 in 232-234.5:", match(132.9,134.0,232.0,234.5))
print("check ready 127.85 self:", match(127.85,129.3,126.5,129.0))
print("here 122.0-123.0 in 70-73:", match(122.0,123.0,70.0,73.0))
print("here 122.0-123.0 in 78-80.5:", match(122.0,123.0,77.8,80.5))
print("rock 124.6-126.4 in 73-76:", match(124.6,126.4,73.0,76.0))
print("rock 124.6-126.4 in 139-141:", match(124.6,126.4,139.0,141.0))
print("here 122.0-123.0 in 152-154:", match(122.0,123.0,151.8,154.0))
print("here 122.0-123.0 in 128.8-130.8:", match(122.0,123.0,128.8,130.8))
print("ready 127.85-129.3 in 112.5-114.5:", match(127.85,129.3,112.5,114.5))
import numpy as np
print("HERE1 122.0-123.0 in 228-231.5:", match(122.0,123.0,228.0,231.5))
print("HERE1 122.0-123.0 in 236-238.5:", match(122.0,123.0,236.0,238.5))
print("rock 124.6-126.4 in 239-241:", match(124.6,126.4,239.0,241.0))
