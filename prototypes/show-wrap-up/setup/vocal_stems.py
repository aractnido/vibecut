"""L2: vocal stem of every song for lyric alignment: HTDemucs on the GPU over the published final mix (whole song, the
anchor timeline = the videos' clock). Out: _derived\\scratch\\lyrics\\NN\\vocals.wav (44.1 kHz stereo float).
Run with the system Python (it has demucs): py vocal_stems.py [NN ...]"""
import glob, os, subprocess, sys, time
import numpy as np
import soundfile as sf
import torch
from demucs.pretrained import get_model
from demucs.apply import apply_model

AUDIO = r"$VIBECUT_ARCHIVE\Audio"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\scratch\lyrics"
model = get_model("htdemucs").cuda().eval()
vi = model.sources.index("vocals")
want = sys.argv[1:]
for f in sorted(glob.glob(os.path.join(AUDIO, "[0-9][0-9]-*.flac"))):
    num = os.path.basename(f)[:2]
    if want and num not in want:
        continue
    out = os.path.join(OUT, num, "vocals.wav")
    if os.path.exists(out):
        print(num, "cached", flush=True)
        continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "2", "-ar", str(model.samplerate), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy())
    ref = x.mean(0)
    with torch.no_grad():
        y = apply_model(model, ((x - ref.mean()) / (ref.std() + 1e-8))[None].cuda(), device="cuda", split=True,
                        overlap=0.25, progress=False)[0]
    v = (y[vi] * ref.std() + ref.mean()).cpu().numpy().T
    sf.write(out, v, model.samplerate, subtype="FLOAT")
    print(f"{num} vocals {len(v) / model.samplerate:6.1f}s in {time.time() - t0:5.1f}s", flush=True)
