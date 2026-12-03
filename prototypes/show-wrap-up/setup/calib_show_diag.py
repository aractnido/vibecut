"""Diagnostic: per song, one mid-song frame of each camera with every person box (track id) drawn -> who stands where.
Out: _derived/check/calib_show/diag/positions_NN.jpg"""
import sys
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT/setup")
import calib_show_cams as CS
font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 34)
for n in sys.argv[1:] or CS.SONGS:
    es = CS.cams(n); tiles = []
    for e in es:
        t = (e["t0"] + e["t1"]) / 2
        if e["cam"] in ("Nikon", "GoPro1", "GoPro2"):
            t = 0.5 * (max(x["t0"] for x in es if x["cam"] == "Nikon") + min(x["t1"] for x in es if x["cam"] == "Nikon"))
        got = list(CS.frames(e, [t]))
        if not got: continue
        img = Image.fromarray((got[0][1].permute(1, 2, 0) * 255).byte().cpu().numpy()); d = ImageDraw.Draw(img)
        P = CS.people(e)
        if P is not None:
            fi = int(round((t - e["off"]) * P["fps"])); m = P["f"] == fi
            for b, tid in zip(P["box"][m], P["tid"][m]):
                d.rectangle([float(v) for v in b], outline=(0, 255, 0), width=3); d.text((b[0] + 4, b[1] + 4), str(tid), font=font, fill=(255, 255, 0))
        d.text((10, 10), f"{e['cam']} {e['clip'][:30]} t={t:.1f}", font=font, fill=(255, 80, 80))
        img.thumbnail((960, 960)); tiles.append(img); print(n, e["cam"], e["clip"], img.size, flush=True)
    Wt = sum(i.size[0] for i in tiles); S = Image.new("RGB", (Wt, max(i.size[1] for i in tiles))); x = 0
    for i in tiles: S.paste(i, (x, 0)); x += i.size[0]
    S.save(f"{CS.D}/check/calib_show/diag/positions_{n}.jpg", quality=85)
