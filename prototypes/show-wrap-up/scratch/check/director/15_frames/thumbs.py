import json, subprocess, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
D = r"$VIBECUT_SHOW_ROOT\_derived"
SRC = {"Nikon": (D + r"\media\Nikon\15-Creep.mp4", 1.106), "GoPro1": (D + r"\corrected\GoPro1\15-Creep.mp4", 0),
       "GoPro2": (D + r"\corrected\GoPro2\15-Creep.mp4", 1.12), "Phone1-02": (D + r"\stabilized\Phone1\15-Creep-02.MOV", 48.942),
       "Phone1-01": (D + r"\stabilized\Phone1\15-Creep-01 (the band leader).MOV", 1.656), "GoPro1src-left": (D + r"\media\GoPro1src\15-Creep.mp4", 0)}
P = json.load(open(D + r"\check\director\15-plan.json"))["shots"]
OUT = D + r"\check\director\15_thumbs"
def g(p):
    f, o = SRC[p["camera"]]; t = p["thumb_t"]; r = p["rect_end_px"] if p["dur"] < 1 else [(a + b) // 2 for a, b in zip(p["rect_start_px"], p["rect_end_px"])]
    out = os.path.join(OUT, "%03d.jpg" % p["i"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", "%.3f" % (t - o), "-i", f, "-frames:v", "1", "-vf",
                    "crop=%d:%d:%d:%d,scale=240:180" % (r[2] - r[0], r[3] - r[1], r[0], r[1]), "-strict", "unofficial", "-q:v", "4", out])
    return out
with ThreadPoolExecutor(12) as ex: fs = list(ex.map(g, P))
cols = 12; rows = (len(P) + cols - 1) // cols
S = Image.new("RGB", (cols * 240, rows * 180))
for k, (p, f) in enumerate(zip(P, fs)):
    try: im = Image.open(f)
    except Exception: continue
    S.paste(im, ((k % cols) * 240, (k // cols) * 180))
    ImageDraw.Draw(S).text(((k % cols) * 240 + 3, (k // cols) * 180 + 3), "%d %.1f %s %s" % (p["i"], p["start"], p["camera"][:6], p["framing"][:10]), fill=(255, 255, 0))
S.save(D + r"\check\director\15-contact.jpg", quality=80)
print("ok")
