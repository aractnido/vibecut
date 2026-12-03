"""Per-frame chalk activity of the board frames (_derived/cache/board01): mean |frame k - frame k-1| over the slate (x1000).
CPU pool. Usage: py activity.py [dir] [out.npy]"""
import glob, os, sys
import numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
D = sys.argv[1] if len(sys.argv) > 1 else r"$VIBECUT_SHOW_ROOT\_derived\cache\board01"
OUT = sys.argv[2] if len(sys.argv) > 2 else r"$VIBECUT_SHOW_ROOT\_derived\check\own\01\redo2\activity.npy"
def load(p):
    a = np.asarray(Image.open(p).convert("RGBA"), np.float32) / 255
    return a[..., :3] * a[..., 3:4]
def job(pair):
    a, b = pair
    if a is None:
        return 0.0
    return float(np.abs(load(b) - load(a)).mean() * 1000)
if __name__ == "__main__":
    fs = sorted(glob.glob(D + "/*.png")); k0 = int(os.path.basename(fs[0])[:5])
    pairs = [(None, fs[0])] + list(zip(fs, fs[1:]))
    with ProcessPoolExecutor(61) as ex:
        v = np.array(list(ex.map(job, pairs, chunksize=32)), np.float32)
    np.save(OUT, np.stack([np.arange(k0, k0 + len(v)), v]))
    print(len(v), "frames from", k0)
