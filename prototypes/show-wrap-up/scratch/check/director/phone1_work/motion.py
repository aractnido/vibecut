"""motion.py FILE OFFSET : per 0.5 s song time, pan speed (px/s, source px displayed orientation) and jitter (px rms)."""
import sys, numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts"); import window_stabilize as WS
f, off = sys.argv[1], float(sys.argv[2])
sw, sh = WS._dims(f)
import subprocess, json
dur = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
fr = WS._frames(f, 0.0, dur - 0.1, sw, sh)
y0, y1 = int(0.25 * fr.shape[1]), int(0.95 * fr.shape[1]); roi = fr[:, y0:y1]
steps = []
for i in range(0, len(roi) - 1, 128):
    x = torch.from_numpy(np.ascontiguousarray(roi[i:i + 129])).to("cuda", torch.float32); steps.append(WS.global_lk(x).cpu().numpy())
d = np.concatenate(steps) * WS.DOWN
p = np.cumsum(d, 0); sm = np.stack([WS._smooth(p[:, k], 18) for k in (0, 1)], 1)
vel = np.gradient(sm, axis=0) * 30; jit = p - sm
out = []
for k in range(0, len(d), 15):
    v = np.abs(vel[k:k + 15]).max(0); j = np.sqrt((jit[k:k + 15] ** 2).mean(0))
    out.append((off + k / 30, v[0], v[1], j[0], j[1]))
    print(f"song {off + k/30:7.2f}  pan {v[0]:6.0f} {v[1]:6.0f} px/s   jitter {j[0]:5.1f} {j[1]:5.1f}")
np.save(sys.argv[3] if len(sys.argv) > 3 else "motion.npy", np.array(out))
