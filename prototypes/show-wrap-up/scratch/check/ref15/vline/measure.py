"""Left-edge vertical line in the official Creep video: per-column profile of the first 48 columns over every new frame (GPU)."""
import json, os, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO/scripts")
import stage_text as STX
REF = r"$VIBECUT_SHOW_ROOT/_derived/refs/15-official"
SRC = os.path.join(REF, "creep full.mp4")
W, H = 1380, 1072; NC = 48
z = np.load(os.path.join(REF, "scan.npz")); mad = z["mad"]
U = set([0] + [i for i in range(1, len(mad)) if mad[i] >= 0.002])
d = json.load(open(r"$VIBECUT_SHOW_ROOT/metadata/reference/15-official.json", encoding="utf-8")); fps = float(d["fps_file"])
rd = STX.NV12Reader(SRC, 0, int(d["duration"] * fps) + 2, W, H)
Ys, Us, Vs, rows, idx = [], [], [], [], []
with torch.inference_mode():
    for k, nv in enumerate(rd):
        if k not in U: continue
        Y = nv[:H, :NC].float() / 255
        uv = nv[H:, :NC].float().view(H // 2, NC // 2, 2) / 255 - 0.5
        Ys.append(Y.mean(0).cpu()); Us.append(uv[..., 0].mean(0).cpu()); Vs.append(uv[..., 1].mean(0).cpu())
        rows.append(Y[:, :12].cpu().half())     # full height, first 12 columns, for vertical structure
        idx.append(k)
Ys = torch.stack(Ys).numpy(); Us = torch.stack(Us).numpy(); Vs = torch.stack(Vs).numpy()
np.savez_compressed(os.path.join(os.path.dirname(__file__), "edge.npz"), Y=Ys, U=Us, V=Vs, idx=np.array(idx),
                    rows=torch.stack(rows).float().numpy().astype(np.float16))
print("frames", len(idx))
np.set_printoptions(precision=3, suppress=True, linewidth=200)
print("col mean Y   ", Ys.mean(0)[:24])
print("col median Y ", np.median(Ys, 0)[:24])
print("col mean U   ", Us.mean(0)[:12]); print("col mean V   ", Vs.mean(0)[:12])
ref = Ys[:, 16:32].mean(1)
for c in range(12):
    r = np.corrcoef(Ys[:, c], ref)[0, 1]
    print(f"col {c:2d}: Y-ref mean {np.mean(Ys[:,c]-ref):+.3f}  ratio {np.median(Ys[:,c]/np.maximum(ref,1e-3)):.2f}  corr w/ picture {r:.2f}  share frames brighter than picture {(Ys[:,c]>ref+0.02).mean():.2f}")
