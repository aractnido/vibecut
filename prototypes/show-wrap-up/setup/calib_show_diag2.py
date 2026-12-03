"""Diagnostic: GoPro2 stage crop (x 560-1360, y 330-780 of 1920x1080, x1.2) per song with every person box (track id), at the
same mid-song moment as positions_NN.jpg -> which box is the guitarist. Out: _derived/check/calib_show/diag/gopro2_stage.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r"$VIBECUT_SHOW_ROOT/setup")
import calib_show_cams as CS
font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)
X0, Y0, X1, Y1 = 560, 330, 1360, 780
tiles = []
for n in CS.SONGS:
    es = CS.cams(n); nk = [x for x in es if x["cam"] == "Nikon"]; t = 0.5 * (nk[0]["t0"] + nk[-1]["t1"])
    e = [x for x in es if x["cam"] == "GoPro2"][0]
    img = Image.fromarray((list(CS.frames(e, [t]))[0][1].permute(1, 2, 0) * 255).byte().cpu().numpy()); d = ImageDraw.Draw(img)
    P = CS.people(e); fi = int(round((t - e["off"]) * P["fps"])); m = P["f"] == fi
    for b, tid in zip(P["box"][m], P["tid"][m]):
        d.rectangle([float(v) for v in b], outline=(0, 255, 0), width=2); d.text((b[0] + 3, b[1] + 3), str(tid), font=font, fill=(255, 255, 0))
    c = img.crop((X0, Y0, X1, Y1)).resize((960, 540)); ImageDraw.Draw(c).text((8, 8), f"{n} t={t:.1f}", font=font, fill=(255, 80, 80)); tiles.append(c)
    print(n, flush=True)
S = Image.new("RGB", (3 * 960, 4 * 540))
for i, c in enumerate(tiles):
    S.paste(c, ((i % 3) * 960, (i // 3) * 540))
S.save(CS.D + "/check/calib_show/diag/gopro2_stage.jpg", quality=85)
