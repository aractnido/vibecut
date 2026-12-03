"""Check the decoupled lyric layer (62 drawing processes + N NVENC sessions) against the old serial path:
same frames (decoded framemd5 equal) and the speed-up. Synthetic placeholder words, a 2560x1440 test pattern."""
import hashlib, os, shutil, subprocess, sys, time
os.environ["VIBECUT_SHOW_ROOT"] = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import lyric_layer as LL  # noqa: E402
import render_cached as R  # noqa: E402

TMP = r"$VIBECUT_SHOW_ROOT\_derived\scratch\test_lyric_pool"


def framemd5(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", p, "-f", "framemd5", "-"],
                       capture_output=True, text=True, check=True).stdout
    return hashlib.sha1("\n".join(l.split(",")[-1] for l in r.splitlines() if not l.startswith("#")).encode()).hexdigest()


if __name__ == "__main__":
    import faulthandler; faulthandler.dump_traceback_later(240, exit=True)
    shutil.rmtree(TMP, ignore_errors=True)
    os.makedirs(TMP, exist_ok=True)
    piece = os.path.join(TMP, "piece.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=2560x1440:rate=30", "-t", "20",
                    "-pix_fmt", "yuv420p10le"] + R.NVENC + [piece], check=True)
    words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel"]
    evs = []
    for k in range(9):
        t = 0.5 + k * 2.1
        evs.append({"words": [[w, t + 0.25 * i] for i, w in enumerate(words[k % 3:k % 3 + 4])], "start": t,
                    "end": t + 1.6, "side": "L" if k % 2 == 0 else "R", "emph": [1]})
    n = 600
    LL.CACHE = TMP
    ctx = {"events": evs, "side_fn": lambda t: 640.0, "style": "harsh", "beat0": 0.0, "beat": 0.5, "nvenc": R.NVENC}
    # old path: one serial chunk, drawn in this process
    sides = [640.0] * n
    serial = os.path.join(TMP, "serial.mp4")
    import copy
    ev_s = copy.deepcopy(evs)
    for e in ev_s:
        e["panel_w"] = 640.0
    t0 = time.time()
    LL._chunk((piece, 0, 0, n, ev_s, sides, "harsh", 0.0, 0.5, "auto", R.NVENC, serial))
    ts = time.time() - t0
    # new path
    t0 = time.time()
    out, rendered = LL.apply(piece, 0, n, ctx)
    tp = time.time() - t0
    a, b = framemd5(serial), framemd5(out)
    print(f"serial {ts:.1f}s ({n / ts:.1f} fps)   parallel {tp:.1f}s ({n / tp:.1f} fps)   speed-up x{ts / tp:.1f}")
    print("frames identical" if a == b else f"FRAMES DIFFER {a} vs {b}")
    # chunk boundaries change the encode (keyframes), so compare pictures, not hashes
    r = subprocess.run(["ffmpeg", "-v", "info", "-hwaccel", "cuda", "-i", serial, "-hwaccel", "cuda", "-i", out,
                        "-lavfi", "psnr", "-f", "null", "-"], capture_output=True, text=True)
    print([l for l in r.stderr.splitlines() if "PSNR" in l][-1].split("] ")[-1])
