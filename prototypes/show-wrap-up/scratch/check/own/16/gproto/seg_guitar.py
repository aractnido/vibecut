"""16 guitar moment: SAM 2.1 (video predictor, propagated) on the two shots on screen while the guitar is up
(Nikon shot 147.03-150.88, GoPro1 shot 150.88-154.74), on the rendered frames (= output coords, 1280x720 = half of 2560x1440).
Objects per shot: 0 = guitar (box prompt), 1 = the guitar player (box prompt; used only to keep the effect BEHIND him).
Out: seg.npz  per shot: masks [n, 2, 720, 1280] bool (packed) + an overlay sheet seg_check.jpg"""
import sys, numpy as np, torch
from PIL import Image
from ultralytics.models.sam import SAM2VideoPredictor
D = "$VIBECUT_SHOW_ROOT/_derived/check/own/16/gproto/"
SHOTS = {  # clip, first song frame, box prompts on its first frame (1280x720)
    "38": ("clip38.mp4", 4411, [[828, 268, 1122, 720], [668, 252, 1078, 720]]),
    "39": ("clip39.mp4", 4526, [[664, 136, 730, 514], [622, 168, 852, 720]]),
}
out = {}
for k, (clip, f0, boxes) in SHOTS.items():
    pr = SAM2VideoPredictor(overrides=dict(conf=0.25, task="segment", mode="predict", imgsz=1024,
                                           model="$VIBECUT_SHOW_ROOT/_derived/people_seg/models/sam2.1_l.pt", save=False, verbose=False))
    ms = []
    for r in pr(source=D + clip, bboxes=boxes, stream=True):
        m = r.masks.data.cpu().numpy() > 0.5 if r.masks is not None else np.zeros((2, 720, 1280), bool)
        if m.shape[0] < 2:
            m = np.concatenate([m, np.zeros((2 - m.shape[0],) + m.shape[1:], bool)])
        if m.shape[1:] != (720, 1280):
            m = np.stack([np.asarray(Image.fromarray(x.astype(np.uint8) * 255).resize((1280, 720))) > 127 for x in m])
        ms.append(m[:2])
    ms = np.stack(ms); print(k, ms.shape, "guitar px per frame min/med", ms[:, 0].sum((1, 2)).min(), np.median(ms[:, 0].sum((1, 2))))
    out[f"m{k}"] = np.packbits(ms, axis=-1); out[f"f{k}"] = np.int32(f0)
    del pr; torch.cuda.empty_cache()
np.savez_compressed(D + "seg.npz", **out)
# check sheet: 6 frames per shot, guitar red, player blue
import subprocess
rows = []
for k, (clip, f0, _) in SHOTS.items():
    ms = np.unpackbits(out[f"m{k}"], axis=-1)[..., :1280].astype(bool); n = len(ms)
    for i in np.linspace(0, n - 1, 6).astype(int):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", D + clip, "-vf", f"select=eq(n\\,{i})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        im = np.frombuffer(raw, np.uint8).reshape(720, 1280, 3).astype(np.float32)
        im[ms[i, 1]] = im[ms[i, 1]] * 0.6 + np.array([0, 60, 255]) * 0.4; im[ms[i, 0]] = im[ms[i, 0]] * 0.4 + np.array([255, 0, 0]) * 0.6
        rows.append(Image.fromarray(im.astype(np.uint8)).resize((427, 240)))
S = Image.new("RGB", (427 * 6, 240 * 2))
for j, im in enumerate(rows):
    S.paste(im, ((j % 6) * 427, (j // 6) * 240))
S.save(D + "seg_check.jpg"); print("ok")
