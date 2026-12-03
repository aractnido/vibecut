"""Does the layer's crop model reproduce the published picture? For each t: the Nikon 4K source frame, cropped with
Cut.S and scaled to 2560x1440, vs the video frame at t. Reports the residual shift (phase correlation) in the left and
right halves (a scale error shows as opposite shifts) and the mean abs difference."""
import sys, subprocess, numpy as np, cv2
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup\layers")
import layer_12 as L
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock You Like A Hurricane.mp4"
N = r"$VIBECUT_SHOW_ROOT\_derived\media\Nikon\12-Rock you like a Hurricane.mp4"
cut = L.Cut(256.4)
def grab(p, t, w, h, fps_in):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", p, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(raw[:w * h], np.uint8).reshape(h, w).astype(np.float32)
for t in [float(a) for a in sys.argv[1:]]:
    i = cut.index(t); S = cut.S(i, t)
    k = round(t * 30); tv = k / 30
    vid = grab(V, tv + 0.002, 2560, 1440, 30)
    local = tv - cut.off[i]
    src = grab(N, round(local * 30) / 30 * 1.0 + 0.002 if False else local + 0.001, 3840, 2160, 29.97)
    warped = cv2.warpAffine(src, S[:2], (2560, 1440), flags=cv2.INTER_LINEAR)
    res = []
    for sl in (slice(200, 1240), ):
        for xs in (slice(100, 1180), slice(1380, 2460)):
            a, b = vid[sl, xs], warped[sl, xs]
            (dx, dy), r = cv2.phaseCorrelate(a.astype(np.float64), b.astype(np.float64))
            res.append((round(dx, 2), round(dy, 2), round(r, 2)))
    print(f"t {t:7.2f} shot {i} crop {[round(v,1) for v in cut.shots[i][3](tv)]}  L/R shift {res}  mad {np.abs(vid - warped)[100:1340, 100:2460].mean():.1f}", flush=True)
    cv2.imwrite(rf"$VIBECUT_SHOW_ROOT\_derived\check\own\12\verify\cmp_{t:.2f}.jpg", np.hstack([cv2.resize(vid, (960, 540)), cv2.resize(warped, (960, 540))]).astype(np.uint8))
