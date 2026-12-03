"""Render lyric stills for song 09 over real frames. Usage: stills.py name:t:cam [...]
cam: g1 (GoPro1, landscape: corner tier), g2 (GoPro2, landscape), cl (Phone1's vertical clip with blurred side
panels, 875 px each: panel tier). Writes $VIBECUT_SHOW_ROOT\\_derived\\check\\design09\\NN-name-t.png (+ a 1280 jpg)."""
import json, os, subprocess, sys, io
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
import lyric_annot as LA
import lyric_fx_09 as FX

R = r"$VIBECUT_SHOW_ROOT"
OUT = os.path.join(R, "_derived", "check", "design09")
TL = json.load(open(os.path.join(R, "timeline.json"), encoding="utf-8"))["cameras"]
G1 = os.path.join(R, "_derived", "corrected", "GoPro1", "09-Sweet Caroline.mp4")
G2 = os.path.join(R, "_derived", "corrected", "GoPro2", "09-Sweet Caroline.mp4")
G2_OFF = next(c["offset_in_song"] for c in TL["gopro2"] if c["song_num"] == "09")
CL = [(c["offset_in_song"], c["file"]) for c in TL["phone1"] if c["song_num"] == "09"]


def grab(path, ct, rot_ok=True):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{ct:.3f}", "-i", path, "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGB")


def frame(t, cam):
    if cam == "g1":
        return grab(G1, t).resize((2560, 1440), Image.LANCZOS), 0
    if cam == "g2":
        return grab(G2, t - G2_OFF).resize((2560, 1440), Image.LANCZOS), 0
    if cam == "clx":                                      # design check of the panel tier outside Phone1's clips
        off, f = CL[-1][0], CL[-1][1]
        im = grab(f, 9.0)
    else:
        off, f = max([c for c in CL if c[0] <= t], key=lambda c: c[0])
        im = grab(f, t - off)
    if im.width > im.height:
        im = im.rotate(90, expand=True)
    v = im.resize((int(1440 * im.width / im.height), 1440), Image.LANCZOS)
    side = (2560 - v.width) // 2
    bg = im.resize((2560, int(2560 * im.height / im.width))).crop((0, 0, 2560, 1440)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.eval(bg, lambda x: int(x * 0.6))
    bg.paste(v, (side, 0))
    return bg, side


ev = LA.holds(LA.events("09"), 0.4675)
for k, arg in enumerate(sys.argv[1:]):
    name, t, cam = arg.split(":")
    t = float(t)
    base, side = frame(t, cam)
    act = [e for e in ev if e["start"] - 0.1 <= t <= (e.get("exit") or e["end"]) + 0.5]
    for e in act:
        e["panel_w"] = float(side) if side else 0.0
    lay = FX.draw(t, act, side, 0, 0.4675)
    out = base.convert("RGBA")
    out.alpha_composite(lay)
    d = ImageDraw.Draw(out)
    d.text((1180, 1392), f"{name}  t={t:.2f}  {cam}", font=ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30),
           fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    fn = os.path.join(OUT, f"{name}-{t:.2f}-{cam}")
    out.convert("RGB").save(fn + ".png")
    out.convert("RGB").resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, "work", os.path.basename(fn) + ".jpg"), quality=88)
    print(fn, [round(e["start"], 2) for e in act])
