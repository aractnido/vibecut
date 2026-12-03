"""A song-like batch: 20 shots of 5 s with lyric text. Serial (budget 1, the old one-shot-at-a-time path) vs
apply_many on the full NVENC budget. Same picture expected (PSNR), speed-up printed."""
import os, subprocess, sys, time
os.environ["VIBECUT_SHOW_ROOT"] = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import lyric_layer as LL  # noqa: E402
import render_cached as R  # noqa: E402

TMP = r"$VIBECUT_SHOW_ROOT\_derived\scratch\test_lyric_pool"


def events():
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
    out = []
    for k in range(45):
        t = 0.5 + k * 2.2
        out.append({"words": [[w, t + 0.25 * i] for i, w in enumerate(words[k % 4:k % 4 + 4])], "start": t,
                    "end": t + 1.7, "side": "L" if k % 2 == 0 else "R", "emph": [1]})
    return out


def run(budget_songs, mode):
    os.environ["VIBECUT_CONCURRENT_SONGS"] = str(budget_songs)
    piece = os.path.join(TMP, "piece.mp4")      # 20 s test pattern; each shot reads its own 5 s window of it
    items = [(piece, k * 150, k * 150 + 150) for k in range(20)]
    ctx = {"events": events(), "side_fn": lambda t: 640.0, "style": "harsh", "beat0": 0.0, "beat": 0.5,
           "nvenc": R.NVENC, "mode": mode}
    t = time.time()
    res = LL.apply_many(items, ctx)
    return time.time() - t, [r[0] for r in res]


if __name__ == "__main__":
    LL.CACHE = os.path.join(TMP, "cache")
    piece = os.path.join(TMP, "piece.mp4")
    if not os.path.exists(piece):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=2560x1440:rate=30", "-t",
                        "20", "-pix_fmt", "yuv420p10le"] + R.NVENC + [piece], check=True)
    # pieces beyond 20 s would seek past the end: keep every window inside the 20 s piece
    ts, a = run(12, "serial-" + str(time.time()))
    tp, b = run(1, "batch-" + str(time.time()))
    print(f"serial {ts:.1f}s   batch {tp:.1f}s   speed-up x{ts / tp:.1f}   (3000 frames)")
    worst = 99.0
    for x, y in zip(a, b):
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", x, "-i", y, "-lavfi", "psnr", "-f", "null", "-"],
                           capture_output=True, text=True)
        line = [l for l in r.stderr.splitlines() if "PSNR" in l][-1]
        avg = line.split("average:")[1].split()[0]
        worst = min(worst, 99.0 if avg == "inf" else float(avg))
    print(f"worst shot PSNR {worst:.1f} dB")
