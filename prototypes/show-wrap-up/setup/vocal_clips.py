"""Pick blind-test clips WITH VOICE: HTDemucs vocal stem of the final mix (GPU), vocal RMS per second, the two
non-overlapping 25 s windows with the most singing (skipping the first/last 20 s). Prints the starts per song.
Run with the system Python (it has demucs): py vocal_clips.py 22 13"""
import os, subprocess, sys
import numpy as np
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model

FINAL = r"$VIBECUT_SHOW_ROOT\_derived\final"
SR = 44100
model = get_model("htdemucs").cuda().eval()
vi = model.sources.index("vocals")
for num in sys.argv[1:]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(FINAL, f"{num}.wav"), "-f", "f32le", "-ac", "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy())
    ref = x.mean(0)
    with torch.no_grad():
        y = apply_model(model, ((x - ref.mean()) / (ref.std() + 1e-8))[None].cuda(), device="cuda", split=True,
                        overlap=0.25, progress=False)[0]
    v = y[vi].mean(0).cpu().numpy()
    sec = len(v) // SR
    rms = np.sqrt(np.mean(v[:sec * SR].reshape(sec, SR) ** 2, axis=1))
    on = rms > np.percentile(rms, 40)                    # seconds with singing
    W = 25
    best = []
    for s in range(20, sec - W - 20):
        best.append((on[s:s + W].mean() + 0.1 * rms[s:s + W].mean() / (rms.max() + 1e-9), s))
    best.sort(reverse=True)
    picks = []
    for score, s in best:
        if all(abs(s - p) >= W for p in picks):
            picks.append(s)
        if len(picks) == 2:
            break
    print(num, "vocal clips at", [f"{p // 60}:{p % 60:02d} ({p}s, {on[p:p + W].mean():.0%} sung)" for p in sorted(picks)])
