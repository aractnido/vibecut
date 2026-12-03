import json, os, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO/scripts")
import stage_text as STX
REF = r"$VIBECUT_SHOW_ROOT/_derived/refs/15-official"; SRC = os.path.join(REF, "creep full.mp4"); W, H = 1380, 1072
z = np.load(os.path.join(REF, "scan.npz")); mad = z["mad"]
U = set([0] + [i for i in range(1, len(mad)) if mad[i] >= 0.002])
d = json.load(open(r"$VIBECUT_SHOW_ROOT/metadata/reference/15-official.json", encoding="utf-8")); fps = float(d["fps_file"])
rd = STX.NV12Reader(SRC, 0, int(d["duration"] * fps) + 2, W, H)
C, R, V = [], [], []
with torch.inference_mode():
    for k, nv in enumerate(rd):
        if k not in U: continue
        Y = nv[:H].float() / 255
        C.append(Y.mean(0).cpu()); R.append(Y.mean(1).cpu())
        V.append((nv[H:].float().view(H // 2, W // 2, 2)[..., 1] / 255 - 0.5).mean(0).cpu())
C = torch.stack(C).numpy(); R = torch.stack(R).numpy(); V = torch.stack(V).numpy()
np.savez_compressed(os.path.join(os.path.dirname(__file__), "cols.npz"), C=C, R=R, V=V)
mid = np.median(C[:, 500:880], 1, keepdims=True)
rel = np.median(C / np.maximum(mid, 0.02), 0)
np.set_printoptions(precision=3, suppress=True, linewidth=220)
print("left  ratio cols 0..80 step 4:", rel[0:81:4])
print("left  ratio cols 80..400 step 20:", rel[80:401:20])
print("right ratio last 80 step 4:", rel[-81::4])
print("V left 0..40 step 2:", np.median(V, 0)[:20], " V mid", np.median(V[:, 250:440]))
