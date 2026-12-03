"""Fit the crop (x, y, w) of the Nikon 4K frame that the video shows at t (ORB + RANSAC similarity, no rotation)."""
import sys, subprocess, numpy as np, cv2
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT\setup\layers")
import layer_12 as L
V = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine-nolyrics\12-Rock You Like A Hurricane.mp4"
N = r"$VIBECUT_SHOW_ROOT\_derived\media\Nikon\12-Rock you like a Hurricane.mp4"
cut = L.Cut(256.4)
def grab(p, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.4f}", "-i", p, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(raw[:w * h], np.uint8).reshape(h, w)
orb = cv2.ORB_create(6000)
for t in [float(a) for a in sys.argv[1:]]:
    i = cut.index(t); tv = round(t * 30) / 30
    vid = grab(V, tv + 0.002, 2560, 1440); src = grab(N, tv - cut.off[i] + 0.001, 3840, 2160)
    k1, d1 = orb.detectAndCompute(vid, None); k2, d2 = orb.detectAndCompute(src, None)
    m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
    a = np.float32([k1[x.queryIdx].pt for x in m]); b = np.float32([k2[x.trainIdx].pt for x in m])
    M, inl = cv2.estimateAffinePartial2D(a, b, ransacReprojThreshold=2.0)      # video px -> src px
    s = np.hypot(M[0, 0], M[1, 0])
    print(f"t {t:7.2f} shot {i}: crop x {M[0,2]:.1f} y {M[1,2]:.1f} w {s*2560:.1f}  rot {np.degrees(np.arctan2(M[1,0],M[0,0])):.3f}  inliers {int(inl.sum())}/{len(m)}")
