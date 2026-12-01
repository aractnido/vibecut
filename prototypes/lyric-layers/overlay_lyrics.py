"""Lyrics version = the finished no-lyrics video + the lyric layer (napkin / chalk / impact / neon / led), composited on the
GPU frame by frame. Same picture as a full render (lyrics sit on top of the shot, like render_song.py draws them), but it
decodes one 1440p file instead of the 4K sources: the overnight queue's lyrics pass in a fraction of the time.
The plan's end fade is applied to the lyrics too. Not for 12's stage-plane lyrics (they need each shot's crop).
Usage: python overlay_lyrics.py --song NN"""
import argparse, json, os, subprocess, sys, time
import numpy as np, torch
sys.path[:0] = [os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"setup"), r"D:\tmp\vibecut\scripts"]
import stage_text as STX
ap = argparse.ArgumentParser(); ap.add_argument("--song", required=True); ap.add_argument("--out", default=None)
ap.add_argument("--src", default=None); ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None); a = ap.parse_args()
R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); n = a.song
C = json.load(open(R + f"/_derived/overnight/cams_{n}.json", encoding="utf-8")); title = os.path.basename(C["audio"])[3:].rsplit(".", 1)[0]
src = R + f"/_derived/ReviewCine-nolyrics/{n}-{title}.mp4"
if n == "04":
    src = os.path.join(os.environ["VIBECUT_ARCHIVE"], "Videos", "04-When I Come Around.mp4")
src = a.src or src
out = a.out or R + f"/_derived/ReviewCine/{n}-{title}.lyrics.mp4"
ev = json.load(open(R + f"/_derived/overnight/lyrics_{n}.json", encoding="utf-8"))
TILT = R + f"/_derived/overnight/tilt_{n}_lines.json"
OWN = {"06": ("made_layer", "MadeLayer")}                  # songs with their own layer on the generic events (lines_NN.json)
FXSPEC = R + f"/metadata/specs/{n}-fx.json"
if n not in OWN and os.path.exists(FXSPEC) and os.path.exists(R + f"/_derived/overnight/lines_{n}.json"):   # a song designed for the effects engine
    import fx_layer as FXL
    LYR = FXL.FxLayer(json.load(open(R + f"/_derived/overnight/lines_{n}.json", encoding="utf-8")), json.load(open(FXSPEC, encoding="utf-8")))
elif n in OWN:
    import importlib; LYR = getattr(importlib.import_module(OWN[n][0]), OWN[n][1])(json.load(open(R + f"/_derived/overnight/lines_{n}.json", encoding="utf-8")))
elif os.path.exists(TILT):                                   # a song with its own layer (05 "Tilt")
    import tilt_layer as TL; LYR = TL.TiltLayer(json.load(open(TILT, encoding="utf-8")))
elif ev.get("style") == "napkin":
    import napkin_layer as NL; LYR = NL.NapkinLayer(ev["events"])
else:
    import lyric_styles as LS; LYR = LS.StyleLayer(ev)
plan = json.load(open(R + f"/_derived/check/director/{n}-plan.json", encoding="utf-8"))
FO = plan.get("fade_out") or [plan["shots"][-1]["end"] - 2.5, plan["shots"][-1]["end"]]
W, H, FPS = 2560, 1440, 30
seek = ["-ss", f"{a.t0:.3f}"] + (["-t", f"{a.t1 - a.t0:.3f}"] if a.t1 else [])
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda"] + seek + ["-i", src, "-f", "rawvideo", "-pix_fmt", "nv12", "-"], stdout=subprocess.PIPE, bufsize=W * H * 3 // 2 * 4)
tmp = out + ".video.mkv"
wr = STX.NV12Writer(tmp, W, H, FPS, codec="av1_nvenc", cq=26)
fs = W * H * 3 // 2; k = 0; t0 = time.time()
while True:
    buf = p.stdout.read(fs)
    if len(buf) < fs:
        break
    t = a.t0 + k / FPS
    nv = torch.frombuffer(bytearray(buf), dtype=torch.uint8).cuda().view(H * 3 // 2, W)
    x = STX.nv12_to_rgb(nv, W, H, False)
    y = LYR.apply(x.clone(), t)
    if t >= FO[0]:
        f = (1 - min(1.0, (t - FO[0]) / max(FO[1] - FO[0], 1e-3))) ** 1.6
        y = x + (y - x) * f
    wr.write(STX.rgb_to_nv12(y.clamp(0, 1))); k += 1
wr.close(); p.wait()
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp] + seek + ["-i", src, "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", out], check=True)
os.remove(tmp)
print(f"ok {out}  {k} frames ({k / FPS:.2f} s) overlay, {time.time() - t0:.0f} s")
