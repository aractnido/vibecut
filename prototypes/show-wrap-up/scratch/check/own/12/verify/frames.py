"""Layer 12 on single frames of the no-lyrics video: frames.py OUTDIR t1 t2 ... -> OUTDIR/l_<t>.jpg (1280 wide)."""
import sys, subprocess, numpy as np, torch, cv2, time
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup\layers")
import layer_12 as L12
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock You Like A Hurricane.mp4"
out = sys.argv[1]; ts = [float(a) for a in sys.argv[2:]]
t0 = time.time(); Lr = L12.Layer("12"); print(f"init {time.time() - t0:.1f}s")
print("HERE:", [(round(h['t0'], 2), round(h['t1'], 2)) for h in Lr.here])
for l in Lr.lines: print("LINE", l["kind"], [w for w, _ in l["words"]], round(l["t0"], 2), round(l["t1"], 2), [round(v) for v in l["xy"]])
for t in ts:
    k = round(t * 30); tv = k / 30
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{tv + 0.002:.4f}", "-i", V, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.from_numpy(np.frombuffer(raw[:2560 * 1440 * 3], np.uint8).reshape(1440, 2560, 3).copy()).cuda().permute(2, 0, 1).float() / 255
    y = Lr.apply(x.clone(), tv).clamp(0, 1)
    im = np.ascontiguousarray((y.permute(1, 2, 0).cpu().numpy() * 255).astype(np.uint8)[..., ::-1])
    cv2.putText(im, f"{tv:.2f}", (30, 80), 0, 2.2, (0, 255, 255), 4)
    cv2.imwrite(rf"{out}\l_{tv:.2f}.jpg", cv2.resize(im, (1280, 720), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(rf"{out}\full_{tv:.2f}.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 90])
