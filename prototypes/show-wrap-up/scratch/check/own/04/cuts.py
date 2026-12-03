import subprocess, numpy as np, json
SRC = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\04-When I Come Around.mp4"
print(subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate,nb_frames,start_time","-of","csv=p=0",SRC],capture_output=True,text=True).stdout)
p = subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-hwaccel_output_format","cuda","-i",SRC,"-vf","scale_cuda=160:90,hwdownload,format=nv12","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
a = np.frombuffer(p, np.uint8)[: (len(p)//(160*90))*160*90].reshape(-1, 90, 160).astype(np.float32)
d = np.abs(np.diff(a, axis=0)).mean((1, 2))
plan = json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\04-plan.json", encoding="utf-8"))
for s in plan["shots"]:
    c = s["start"]; k = int(round(c * 30)); lo, hi = max(0, k - 8), min(len(d), k + 8)
    j = lo + int(np.argmax(d[lo:hi])); print(f"plan {c:7.2f}  video cut between frame {j} and {j+1} -> t={((j+1)/30):7.3f}  diff {d[j]:.1f}")
