"""Place every phone clip of a camera on its song's timeline by audio cross-correlation (GCC-PHAT at 8 kHz) against the
song's soundtrack, checked on both halves of the clip (the two halves must agree within 0.05 s, else "unverified").
Writes _derived/check/sync/phones_<Camera>.json: [{song, file, start (song time of the clip's first sample), dur, verified}]
Usage: py setup/sync_phone_clips.py Phone1 [Phone2 ...]"""
import glob, json, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf

R = r"$VIBECUT_SHOW_ROOT"; A = r"$VIBECUT_ARCHIVE\Audio"; T = tempfile.gettempdir()


def wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1", "-ar", "8000", "-f", "wav", dst], check=True)
    x, _ = sf.read(dst); x = x - x.mean(); return x / (np.abs(x).max() + 1e-9)


def lag(s, c):
    n = 1 << int(np.ceil(np.log2(len(s) + len(c))))
    X = np.fft.rfft(s, n) * np.conj(np.fft.rfft(c, n)); X /= np.abs(X) + 1e-9; r = np.fft.irfft(X, n); k = int(np.argmax(r))
    return (k - n if k > n // 2 else k) / 8000.0


songs = {}
for cam in sys.argv[1:]:
    out = []
    for f in sorted(glob.glob(os.path.join(R, "_derived", "media", cam, "*"))):
        b = os.path.basename(f); n = b[:2]
        if not n.isdigit() or n == "00":
            continue
        if n not in songs:
            fl = glob.glob(os.path.join(A, f"{n}-*.flac"))
            if not fl:
                continue
            songs[n] = wav(fl[0], os.path.join(T, f"song_{n}.wav")); subprocess.run(["attrib", "+U", "-P", fl[0]], shell=True)
        c = wav(f, os.path.join(T, "clip.wav")); s = songs[n]; h = len(c) // 2
        st = lag(s, c); a = lag(s, c[:h]); b2 = lag(s, c[h:]) - h / 8000.0
        ok = abs(a - st) < 0.05 and abs(b2 - st) < 0.05
        out.append(dict(song=n, file=b, start=round(st, 3), dur=round(len(c) / 8000.0, 2), end=round(st + len(c) / 8000.0, 2), verified=ok))
        print(cam, n, b, f"start {st:8.2f}  dur {len(c) / 8000:6.1f}  {'ok' if ok else 'UNVERIFIED'} ({a:.2f}/{b2:.2f})", flush=True)
    os.makedirs(os.path.join(R, "_derived", "check", "sync"), exist_ok=True)
    json.dump(out, open(os.path.join(R, "_derived", "check", "sync", f"phones_{cam}.json"), "w", encoding="utf-8"), indent=1)
