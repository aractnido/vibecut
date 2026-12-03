import subprocess, numpy as np, json
R="$VIBECUT_SHOW_ROOT/_derived/"
def rd(f):
    raw=subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-i",f,"-vf","scale=320:180","-pix_fmt","rgb24","-f","rawvideo","-"],capture_output=True).stdout
    return np.frombuffer(raw,np.uint8).reshape(-1,180,320,3).astype(np.int16)
a=rd(R+"ReviewCine-nolyrics/06-I Was Made For Lovin' You.mp4"); b=rd(R+"ReviewCine/06-I Was Made For Lovin' You.lyrics.mp4")
n=min(len(a),len(b)); d=(np.abs(a[:n]-b[:n]).max(-1)>40).reshape(n,-1).mean(1)
cuts=json.load(open(R+"check/own/06/cut_frames.json"))
for k in cuts:
    if d[k-1]>0.002 or d[k]>0.002: print("cut frame",k,round(k/30,3),"before",round(float(d[k-1]),4),"after",round(float(d[k]),4))
on=d>0.002; edges=[i for i in range(1,n) if on[i]!=on[i-1]]
print("overlay spans:", [(round(edges[i]/30,2), round(edges[i+1]/30,2)) for i in range(0,len(edges)-1,2)])
