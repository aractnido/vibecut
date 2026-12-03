"""Pre-render the published 01 chalkboard (lyric_fx/lyric_fx_01.py, the band leader's approved "Chalkboard at the venue")
frame by frame, cropped to the board, so setup/layers/layer_01.py can place it per shot (redo 2026-12-02: side bands of
slices, free space of wide shots, never over the guitarist's head). CPU pool (PIL), ~62 processes.
Out: _derived/cache/board01/NNNNN.png (frame index k at song time k/30), RGBA, box BOX of the 2560x1440 canvas.
Usage: py setup/board_01_frames.py"""
import os, sys
from multiprocessing import Pool

R = r"$VIBECUT_SHOW_ROOT"; OUT = R + r"\_derived\cache\board01"
BOX = (228, 112, 812, 480)
K0, K1 = int(6.34 * 30) - 1, int(219.0 * 30) + 1


def init():
    sys.path[:0] = [R + r"\lyric_fx", r"$VIBECUT_STAGING\scripts",
                    r"$VIBECUT_STAGING\library\designs\Summer Of 69"]
    os.chdir(R)
    global L
    import lyric_fx_01 as L


def job(ks):
    for k in ks:
        p = os.path.join(OUT, f"{k:05d}.png")
        if not os.path.exists(p):
            L.draw(k / 30, None, None, None, None).crop(BOX).save(p, compress_level=1)
    return len(ks)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    ks = list(range(K0, K1)); chunks = [ks[i::61] for i in range(61)]
    with Pool(61, initializer=init) as pool:
        print(sum(pool.map(job, chunks)), "frames", OUT)
