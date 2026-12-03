"""03 Just Like Heaven, redo 2026-12-02 (band leader). The published cut 9 (render_03.py --plan 03-plan.v4.json --vhs 0
--new-fps 30) can no longer be re-rendered whole: its GoPro1 shots used the October-straightened GoPro1 files, replaced on
2026-11-30 by the corrected ones (the v4 rects are in the old picture). So: the published no-lyrics picture is kept frame for
frame, and only the GoPro2 shots that broke the tripod rule are replaced by render_03.py renders of plan v5 (same flags,
_derived/check/own/03/seg/sNN.mp4). The lyrics version = that picture + render_03.py's own lyric layer ('Her Colour',
times: FIX_T before 170.3 s, the band leader's taps after), drawn where render_03.py draws it (before dust and the fade:
in the fade the frame is un-faded, lettered and faded again). GPU decode/encode, one pass, both outputs.
Usage: <gpu python> setup/redo_03_1202.py"""
import json, math, os, re, subprocess, sys, types
import numpy as np, torch
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"; ROOT = r"$VIBECUT_SHOW_ROOT"; FPS, OW, OH = 30, 2560, 1440; RL.FPS = FPS
# 12-03 (band leader: no bass-only shots on GoPro1): the same splice with plan v6 and the shots flagged "bass_1203", on the local copy
# of the PUBLISHED no-lyrics file (sha1 78e5c550f1b8, checked 12-03); outputs under new names (the base is not overwritten).
PUB = ROOT + r"\_derived\ReviewCine-nolyrics\03-Just Like Heaven.mp4"
SEG = ROOT + r"\_derived\check\own\03\seg6"
OUT_N = ROOT + r"\_derived\ReviewCine-nolyrics\03-Just Like Heaven.v7.mp4"
OUT_L = ROOT + r"\_derived\ReviewCine\03-Just Like Heaven.v7.lyrics.mp4"
plan = json.load(open(ROOT + r"\_derived\check\director\03-plan.v7.json", encoding="utf-8"))
FADE_OUT = plan.get("fade_out", [208.0, 210.3])
segs = {}                                                     # first frame -> (file, n)
for s in plan["shots"]:
    if "bass_1203" in s:
        p = SEG + rf"\s{s['i']}.mp4"; f0 = int(round(s["start"] * FPS)); f1 = int(round(s["end"] * FPS))
        segs[f0] = (p, f1 - f0)
# render_03.py's lyric layer, executed from its own source (one definition of the look and the times)
src = open(ROOT + r"\setup\render_03.py", encoding="utf-8").read()
blk = src[src.index("# ---------------- lyrics"):src.index("if a.lyrics and")]
G = dict(json=json, math=math, np=np, torch=torch, dev=dev, ROOT=ROOT, FADE_OUT=FADE_OUT, Image=Image, ImageDraw=ImageDraw,
         ImageFont=ImageFont, ImageFilter=ImageFilter, a=types.SimpleNamespace(lyrics=True))
exec(blk, G)
for d in G["LINES"]:
    print(f"  {d['t']:7.2f}-{d['t1']:7.2f} {d['panel']} {len(d['words'])} words")
W, H, full = RL.probe(PUB); N = int(round(210.3 * FPS))
wn = STX.NV12Writer(OUT_N + ".video.mkv", OW, OH, FPS, codec="av1_nvenc", cq="22")
wl = STX.NV12Writer(OUT_L + ".video.mkv", OW, OH, FPS, codec="av1_nvenc", cq="22")
pub = iter(RL.Reader(PUB, 0.0, N, W, H)); seg = None; seg_left = 0; f = 0
for f in range(N):
    nv = next(pub)
    if f in segs:
        p, n = segs[f]; seg = iter(RL.Reader(p, 0.0, n, W, H)); seg_left = n
    if seg_left > 0:
        try:
            nv = next(seg)
        except StopIteration:
            print("seg short at", f)
        seg_left -= 1
    wn.write(nv)
    t = f / FPS
    if any(d["t"] - 0.1 <= t < d["t1"] for d in G["LINES"]):
        x = STX.nv12_to_rgb(nv, W, H, full)
        g = (1 - min(1.0, (t - FADE_OUT[0]) / (FADE_OUT[1] - FADE_OUT[0]))) ** 1.6 if t >= FADE_OUT[0] else 1.0
        if g > 1e-3:
            sh = next(s_ for s_ in plan["shots"] if s_["start"] <= t < s_["end"] or s_ is plan["shots"][-1])
            PW = OW if sh.get("aspect", "4:3") == "16:9" else 1920; c0 = (OW - PW) // 2   # the picture window, as rendered
            x = (x / g).clamp(0, 1); x[:, :, c0:c0 + PW] = G["lyrics"](x[:, :, c0:c0 + PW].contiguous(), t, PW, OH); x = x * g
        wl.write(STX.rgb_to_nv12(x.clamp(0, 1)))
    else:
        wl.write(nv)
    if f % 600 == 0:
        print(f"  {f}/{N}", flush=True)
wn.close(); wl.close()
for o in (OUT_N, OUT_L):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", o + ".video.mkv", "-i", PUB, "-map", "0:v", "-map", "1:a", "-c", "copy",
                    "-shortest", o], check=True)
    os.remove(o + ".video.mkv"); print("ok", o)
