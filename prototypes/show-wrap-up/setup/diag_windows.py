"""Per-window wide offsets of a clip against its anchor song (diagnose gaps / weak matches).
Usage: py diag_windows.py <clip> <anchor> [step]"""
import os, sys
os.environ.setdefault("VIBECUT_SHOW_ROOT", r"$VIBECUT_SHOW_ROOT")
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import numpy as np  # noqa: E402
import sync_audio_first as S  # noqa: E402

clip, anchor = S.aud(sys.argv[1]), S.aud(sys.argv[2])
step = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
SR = S.SR
for at in np.arange(0.5, len(clip) / SR - 4.5, step):
    sig = S.prep(clip[int(at * SR):int((at + 4) * SR)])
    pos, z = S._xcorr(sig, S.prep(anchor))
    print(f"{os.path.basename(sys.argv[1])[:28]:28s} at {at:6.1f}s -> offset {pos - at:+8.3f}  z {z:5.1f}")
