"""Profile: lyric drawing alone (serial vs warm pool of 56), no encoding."""
import copy, os, sys, time
os.environ["VIBECUT_SHOW_ROOT"] = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import multiprocessing as mp  # noqa: E402
import lyric_layer as LL  # noqa: E402

if __name__ == "__main__":
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
    evs = []
    for k in range(9):
        t = 0.5 + k * 2.1
        evs.append({"words": [[w, t + 0.25 * i] for i, w in enumerate(words[k % 3:k % 3 + 4])], "start": t,
                    "end": t + 1.6, "side": "L" if k % 2 == 0 else "R", "emph": [1], "panel_w": 640.0})
    n = 600
    sides = [640.0] * n
    LL._draw_init(0, evs, sides, "harsh", 0.0, 0.5, "auto")
    t = time.time()
    drawn = sum(LL._draw_frame(i) is not None for i in range(0, n, 5))
    ser = (n / 5) / (time.time() - t)
    print(f"serial draw: {ser:.1f} fps ({drawn} of {n // 5} sampled frames had text)")
    pool = mp.get_context("spawn").Pool(56, initializer=LL._draw_init,
                                        initargs=(0, evs, sides, "harsh", 0.0, 0.5, "auto"))
    pool.map(LL._ping, range(56), chunksize=1)
    for cs in (1, 2, 8):
        t = time.time()
        nb = 0
        for r in pool.imap(LL._draw_frame, range(n), chunksize=cs):
            nb += len(r[1]) if r else 0
        dt = time.time() - t
        print(f"pool draw chunksize {cs}: {n / dt:.1f} fps, {nb / dt / 1e6:.0f} MB/s returned")
    pool.close()
    pool.join()
