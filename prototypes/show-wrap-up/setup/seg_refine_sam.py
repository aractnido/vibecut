"""Refine the audience masks of seg_shot.py with SAM 2.1 (box prompts): YOLO's masks of an out-of-focus person in the
foreground miss the soft hair edge and the blurred shoulder (08 shot 15). Per frame, each AUDIENCE detection (its track
reaches the frame bottom with real mass low in the frame; not a player whose legs reach it) is re-segmented by SAM from
its box widened a little and run to the frame bottom; the occluder = union of YOLO's and SAM's masks.
GPU decode + GPU SAM. Out: <in>-sam.npz  frame_idx, occ (bit-packed MW x MH union per frame), audience tracks.
Usage: seg_refine_sam.py <video> <yolo.npz>"""
import os, subprocess, sys, time
import numpy as np, torch
from ultralytics import SAM

src, yz = sys.argv[1], sys.argv[2]
z = np.load(yz); fi, tr, box = z["frame_idx"], z["track_id"], z["box"]; MW, MH, OW, OH = int(z["mask_w"]), int(z["mask_h"]), int(z["frame_w"]), int(z["frame_h"])
M = np.unpackbits(z["mask"], axis=1)[:, :MW * MH].reshape(-1, MH, MW).astype(bool)
low = lambda i: M[i, int(MH * 1300 / OH):].sum() / max(1, M[i].sum())
aud = [k for k in set(tr.tolist()) if np.median(box[tr == k, 3]) >= 1415 and np.median([low(i) for i in np.nonzero(tr == k)[0]]) >= 0.14]
n0, n1 = int(fi.min()), int(fi.max())
sam = SAM(r"$VIBECUT_SHOW_ROOT\_derived\people_seg\models\sam2.1_l.pt")
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", src,
                        "-vf", f"select='between(n\\,{n0}\\,{n1})',scale_cuda={MW}:{MH},hwdownload,format=nv12",
                        "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=MW * MH * 3 * 4)
F_, O_ = [], []
k, t0 = 0, time.time(); s = MW / OW
while True:
    buf = dec.stdout.read(MW * MH * 3)
    if len(buf) < MW * MH * 3:
        break
    img = np.frombuffer(buf, np.uint8).reshape(MH, MW, 3); n = n0 + k; k += 1
    sel = np.nonzero((fi == n) & np.isin(tr, aud))[0]
    occ = np.zeros((MH, MW), bool)
    for i in sel:
        x0, y0, x1, y1 = box[i] * s; w = x1 - x0
        bb = [max(0, x0 - 0.08 * w), max(0, y0 - 6), min(MW - 1, x1 + 0.15 * w), MH - 1]
        r = sam(img, bboxes=[bb], verbose=False)[0]
        sm = (r.masks.data[0] > 0.5).cpu().numpy() if (r.masks is not None and len(r.masks.data)) else np.zeros((MH, MW), bool)
        occ |= M[i] | sm
    F_.append(n); O_.append(np.packbits(occ))
dec.wait()
out = yz[:-4] + "-sam.npz"
np.savez_compressed(out, fps=30, frame_w=OW, frame_h=OH, mask_w=MW, mask_h=MH, frame_idx=np.array(F_), occ=np.array(O_), audience=np.array(aud))
print(f"done: {k} frames, audience tracks {aud} -> {out} in {time.time() - t0:.0f} s")
