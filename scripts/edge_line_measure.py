"""Measure the hot vertical line on the LEFT edge of an analog-tape reference (what ref_look_render.edge_line simulates).
1. All new frames: per-column brightness ratio vs the frame centre and vs the local columns 28-40, colour (Cr) excess, and
   a gain/offset fit per column (added light vs multiplied) -> profile, decay, tint.
2. Single frames (dark and bright): RGB of the first 14 columns. MEASURE THESE: the line moves, so the all-frame average
   smears it into a soft glow (the first simulation built from the average looked nothing like it).
3. Row structure: peak column per 16-row band and its spread (per-scan-line variation).
Also prints the right edge for comparison. GPU decode.
Usage: python edge_line_measure.py ref.mp4 [--single 22,64,120,175] [--width 1380]"""
import argparse, subprocess
import numpy as np, torch
ap = argparse.ArgumentParser()
ap.add_argument("ref"); ap.add_argument("--single", default="22,64,120,175"); ap.add_argument("--fps", type=float, default=8)
a = ap.parse_args()
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", a.ref], capture_output=True, text=True).stdout.split()[0].strip(",").split(",")
W, H = int(r[0]), int(r[1])
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", a.ref, "-vf", f"fps={a.fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                        stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
C, V, rows = [], [], []
with torch.inference_mode():                     # streamed frame by frame (a whole video in RAM would be gigabytes)
    while True:
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        x = torch.frombuffer(bytearray(buf), dtype=torch.uint8).cuda().view(H, W, 3).float() / 255
        Y = 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]
        C.append(Y.mean(0).cpu().numpy()); V.append((0.5 * x[..., 0] - 0.4187 * x[..., 1] - 0.0813 * x[..., 2]).mean(0)[:48].cpu().numpy())
        rows.append(Y[:, :12].cpu().numpy())
fr = rows
C, V = np.array(C), np.array(V); np.set_printoptions(precision=3, suppress=True, linewidth=200)
mid = np.median(C[:, W // 3:2 * W // 3], 1, keepdims=True); rel = np.median(C / np.maximum(mid, 0.02), 0)
print(f"{len(rows)} frames at {a.fps} fps, {W}x{H}")
print("left ratio vs centre, cols 0..40 step 4:", rel[0:41:4]); print("right ratio, last 40 step 4:", rel[-41::4])
loc = C[:, 28:40].mean(1)
for c in (0, 2, 4, 6, 8, 12, 16, 20, 24):
    A = np.vstack([loc, np.ones_like(loc)]).T; g, o = np.linalg.lstsq(A, C[:, c], rcond=None)[0]
    print(f"  col {c:2d}: picture x{g:.2f} + added {o:+.3f}")
print("Cr excess cols 0..14:", np.median(V[:, :15] - V[:, 16:24].mean(1, keepdims=True), 0))
R = np.array(rows); b = R.reshape(len(R), H // 16, 16, 12).mean(2) if H % 16 == 0 else R[:, :H // 16 * 16].reshape(len(R), H // 16, 16, 12).mean(2)
pk = b[..., :8].argmax(-1); print("peak column per row band (median over frames, every 4th band):", np.median(pk, 0)[::4])
for t in [float(v) for v in a.single.split(",")]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", a.ref, "-frames:v", "1", "-vf", "crop=20:ih:0:0", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    p = np.median(np.frombuffer(raw, np.uint8).reshape(H, 20, 3).astype(float)[H // 5:H * 5 // 6], 0)
    print(f"single frame {t:6.1f}s cols 0-13 RGB:", " ".join("%d/%d/%d" % tuple(p[c]) for c in range(14)))
