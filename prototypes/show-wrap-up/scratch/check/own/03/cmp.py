import subprocess, numpy as np, sys
def grab(p, t, ss_in=True):
    r = subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.4f}","-i",p,"-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True)
    return np.frombuffer(r.stdout,np.uint8).reshape(1440,2560,3).astype(float)
a, ta, b, tb = sys.argv[1], float(sys.argv[2]), sys.argv[3], float(sys.argv[4])
A, B = grab(a, ta), grab(b, tb); d = np.abs(A-B)
print(f"mean abs diff {d.mean():.2f}  p99 {np.percentile(d,99):.1f}  psnr {10*np.log10(255**2/((A-B)**2).mean()):.1f} dB")
