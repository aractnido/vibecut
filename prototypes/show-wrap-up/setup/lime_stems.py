"""Song map step 1 for the venue: the 4 HTDemucs stems of every published song (GPU), on the anchor timeline (the
published FLAC = the whole GoPro1 per-song file, so song time 0 = file time 0). Out: _derived\\scratch\\stems\\NN\\
{vocals,drums,bass,other}.flac (mono 22.05 kHz 16-bit), the layout staging song_map.py reads.
Run with the system Python (it has demucs): py lime_stems.py [NN ...]"""
import glob, os, subprocess, sys, time
import numpy as np, soundfile as sf, torch
import torchaudio
from demucs.pretrained import get_model
from demucs.apply import apply_model

AUDIO = r"$VIBECUT_ARCHIVE\Audio"
OUT = r"$VIBECUT_SHOW_ROOT\_derived\scratch\stems"
model = get_model("htdemucs").cuda().eval()
want = sys.argv[1:]
for f in sorted(glob.glob(os.path.join(AUDIO, "[0-9][0-9]-*.flac"))):
    num = os.path.basename(f)[:2]
    if want and num not in want:
        continue
    od = os.path.join(OUT, num)
    if all(os.path.exists(os.path.join(od, k + ".flac")) for k in model.sources):
        print(num, "cached", flush=True); continue
    os.makedirs(od, exist_ok=True)
    t0 = time.time()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "2", "-ar", str(model.samplerate), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = torch.from_numpy(np.frombuffer(raw, np.float32).reshape(-1, 2).T.copy())
    ref = x.mean(0)
    with torch.no_grad():
        y = apply_model(model, ((x - ref.mean()) / (ref.std() + 1e-8))[None].cuda(), device="cuda", split=True,
                        overlap=0.25, progress=False)[0]
    y = (y * ref.std() + ref.mean()).mean(1).cpu().numpy()          # (sources, samples) mono
    for k, s in zip(model.sources, y):
        sf.write(os.path.join(od, k + ".flac"), np.clip(torchaudio.functional.resample(torch.from_numpy(s), model.samplerate, 22050).numpy(), -1, 1), 22050,
                 subtype="PCM_16")
    print(f"{num} stems in {time.time() - t0:5.1f}s", flush=True)
