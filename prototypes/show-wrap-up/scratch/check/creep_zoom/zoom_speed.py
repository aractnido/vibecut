"""Frame-to-frame zoom (scale), pan and duplicate frames of a screen recording of a reference video.
Decode: NVDEC. Feature matching: OpenCV ORB on 488 small frames (CPU; tiny, no GPU ORB in this OpenCV build)."""
import subprocess, numpy as np, cv2, json, sys
F = sys.argv[1]; W, H = 1390, 1056; w, h = 695, 528
raw = subprocess.run(["ffmpeg","-v","error","-hwaccel","cuda","-i",F,"-vf",f"scale={w}:{h},format=gray","-f","rawvideo","-"],capture_output=True).stdout
fr = np.frombuffer(raw,np.uint8).reshape(-1,h,w)
orb = cv2.ORB_create(3000); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
rows = []
for i in range(1,len(fr)):
    a, b = fr[i-1], fr[i]
    diff = float(np.abs(a.astype(int)-b.astype(int)).mean())
    s = tx = ty = None
    if diff > 0.3:
        ka, da = orb.detectAndCompute(a, None); kb, db = orb.detectAndCompute(b, None)
        if da is not None and db is not None:
            m = bf.match(da, db)
            if len(m) > 40:
                pa = np.float32([ka[x.queryIdx].pt for x in m]); pb = np.float32([kb[x.trainIdx].pt for x in m])
                M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=2.0)
                if M is not None and inl.sum() > 30:
                    s = float(np.hypot(M[0,0], M[1,0])); tx, ty = float(M[0,2]), float(M[1,2])
    rows.append({"f": i, "t": round(i/30,3), "diff": round(diff,2), "scale": s, "tx": tx, "ty": ty})
json.dump(rows, open(r"_derived\check\creep_zoom\zoom_rows.json","w"), indent=0)
dup = sum(1 for r in rows if r["diff"] <= 0.3)
print(f"frames {len(fr)}, duplicates {dup} ({dup/len(rows):.0%})")
cut = [r["t"] for r in rows if r["diff"] > 25 or (r["diff"]>0.3 and r["scale"] is None)]
print("cuts/unmatched at", cut[:40])
# zoom segments: runs of frames whose log-scale per frame exceeds a threshold
ls = [(r["t"], np.log(r["scale"]) if r["scale"] else 0.0, r["diff"]) for r in rows]
print("t, log-scale/frame (x1000), diff  [only frames with |zoom|>0.5/1000 or duplicates inside zoom runs]")
for t, l, d in ls:
    if abs(l) > 0.0005: print(f"{t:6.2f} {l*1000:+6.2f} {d:5.1f}")
