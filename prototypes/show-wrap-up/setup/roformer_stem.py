"""Vocal stem with Mel-Band RoFormer (python-audio-separator) instead of Demucs: a live rock mix leaves guitar, cymbals and
room in the Demucs vocal stem, and every tool after it (alignment, singing map) reads that bleed.
Writes _derived/scratch/stems/NN/vocals_roformer.flac from the song's soundtrack (_derived/overnight/cams_NN.json "audio").
The model file is downloaded once to _derived/scratch/models. GPU.
Usage: <gpu python> setup/roformer_stem.py NN [NN ...]   (env ROFORMER_MODEL = another audio-separator model file name)"""
import glob, json, os, shutil, sys, time
from audio_separator.separator import Separator

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
MODEL = os.environ.get("ROFORMER_MODEL", "model_mel_band_roformer_ep_3005_sdr_11.4360.ckpt")
tmp = os.path.join(R, "_derived", "scratch", "roformer_tmp"); os.makedirs(tmp, exist_ok=True)
sep = Separator(output_dir=tmp, output_format="FLAC", model_file_dir=os.path.join(R, "_derived", "scratch", "models"), output_single_stem="Vocals")
sep.load_model(model_filename=MODEL)
for n in sys.argv[1:]:
    out = os.path.join(R, "_derived", "scratch", "stems", n, "vocals_roformer.flac")
    if os.path.exists(out):
        print(n, "already there"); continue
    audio = json.load(open(os.path.join(R, "_derived", "overnight", f"cams_{n}.json"), encoding="utf-8"))["audio"]
    t0 = time.time(); files = sep.separate(audio)
    got = [f if os.path.isabs(f) else os.path.join(tmp, f) for f in files]
    voc = next((f for f in got if "vocal" in os.path.basename(f).lower()), got[0])
    os.makedirs(os.path.dirname(out), exist_ok=True); shutil.move(voc, out)
    for f in glob.glob(os.path.join(tmp, "*")):
        os.remove(f)
    print(f"{n}: {out}  ({time.time() - t0:.0f} s, model {MODEL})", flush=True)
