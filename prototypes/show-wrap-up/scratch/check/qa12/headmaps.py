import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
a = np.load("lowres.npy")
H = json.load(open("heads.json"))
R = 4
shots=[(37.0,42.733,"G1 s1"),(50.4,88.733,"N s3"),(88.733,101.333,"G2 s4"),(101.333,148.767,"N s5"),(148.767,164,"G1 s6"),
       (171.733,176.467,"N s8"),(184.1,191.7,"N s10"),(191.7,221.967,"G1 s11"),(221.967,248.733,"N s12"),(252.567,256.4,"N s14")]
Z = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
fs = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 11)
tiles = []
for t0, t1, name in shots:
    k0, k1 = int(t0 * R) + 1, int(t1 * R)
    mid = a[(k0 + k1) // 2]
    im = Image.fromarray(mid).convert("RGB")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for k in range(k0, k1):
        for p in H[k]["people"]:
            b = p["box"]
            if p["head"]:
                h = [v / 4 for v in p["head"]]
                d.rectangle(h, outline=(255, 255, 0, 90), width=1)
    im = im.convert("RGBA"); im.alpha_composite(ov); d = ImageDraw.Draw(im)
    for x in range(0, 640, 40): d.line([(x, 0), (x, 4)], fill=(255, 255, 255), width=1)
    for x in range(0, 640, 80): d.text((x + 2, 5), str(x * 4), fill=(255, 255, 255), font=fs)
    for y in range(80, 360, 80): d.text((2, y), str(y * 4), fill=(255, 255, 255), font=fs)
    for zn, (zc, zb) in Z.items():
        if name.startswith(zc):
            d.rectangle([v / 4 for v in zb], outline=(0, 255, 0), width=2); d.text((zb[0] / 4 + 3, zb[1] / 4 + 3), zn, fill=(0, 255, 0), font=fs)
    d.text((8, 335), name, fill=(0, 255, 0), font=ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 20))
    tiles.append(im.convert("RGB"))
S = Image.new("RGB", (1280, 360 * 5))
for i, tl in enumerate(tiles): S.paste(tl, ((i % 2) * 640, (i // 2) * 360))
S.save(sys.argv[2] if len(sys.argv) > 2 else "headmaps.jpg", quality=90)
