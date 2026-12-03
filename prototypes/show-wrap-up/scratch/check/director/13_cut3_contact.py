"""13 cut 3: contact sheets from the plan (single-frame GPU grabs, sequential, cached under 13_frames/cut3).
  13-contact.jpg            one numbered thumbnail per shot (mid-shot), the deliverable
  13_frames/cut3/rev_N.jpg  review pages: start / middle / end of every shot, with the letter boxes drawn
Usage: py _derived/check/director/13_cut3_contact.py [--review] [--only i,j,...]"""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
BIG = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28)
R = "$VIBECUT_SHOW_ROOT"; DD = R + "/_derived/check/director"; C = DD + "/13_frames/cut3"
P = json.load(open(DD + "/13-plan.json", encoding="utf-8")); cams = json.load(open(R + "/_derived/overnight/cams_13.json"))["cams"]
LET = dict(Nikon=[(38, 294, 1411, 541), (1797, 490, 2447, 642)], GoPro1=[(1997, 720, 2567, 897), (2841, 500, 3342, 764)], GoPro2=[(1219, 866, 1749, 952), (1909, 927, 2179, 986)])
WID = {"Nikon": 3840, "GoPro1": 3342, "GoPro2": 3840}


def full(cam, t):
    t = round(t, 2); o = f"{C}/_t_{cam}_{t:.2f}.png"
    if not os.path.exists(o):
        f, off, a, b = next(x for x in cams[cam] if x[2] <= t <= x[3])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-hwaccel", "cuda", "-ss", f"{t - off:.3f}", "-i", f, "-frames:v", "1", "-vf", "scale=1920:-2", o], check=True)
    return Image.open(o).convert("RGB")


def crop(s, u, w, boxes=False):
    t = s["start"] + (s["end"] - s["start"]) * u; cam = s["camera"]; im = full(cam, min(t, 338.8)); k = im.width / WID[cam]
    r = [a + (b - a) * u for a, b in zip(s["rect_start_px"], s["rect_end_px"])]
    if boxes:
        d = ImageDraw.Draw(im)
        for b in LET[cam]:
            d.rectangle([v * k for v in b], outline=(255, 255, 0), width=2)
    im = im.crop([round(v * k) for v in r]); h = round(w * 9 / 16); iw = round(h * im.width / im.height)
    cell = Image.new("RGB", (w, h), (0, 0, 0)); cell.paste(im.resize((iw, h), Image.LANCZOS), ((w - iw) // 2, 0))
    return cell, t


only = [int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
shots = [s for s in P["shots"] if only is None or s["i"] in only]
if "--review" in sys.argv:
    w = 420; h = round(w * 9 / 16); per = 12
    for pg in range(0, len(shots), per):
        ss = shots[pg:pg + per]; rows = (len(ss) + 2) // 3
        sh = Image.new("RGB", (9 * w + 20, rows * (h + 16)), (25, 25, 25)); d = ImageDraw.Draw(sh)
        for k, s in enumerate(ss):
            for j, u in enumerate((0.03, 0.5, 0.97)):
                cell, t = crop(s, u, w, True); x = (k % 3) * (3 * w + 10) + j * w; y = (k // 3) * (h + 16)
                sh.paste(cell, (x, y + 16))
            d.text(((k % 3) * (3 * w + 10) + 3, (k // 3) * (h + 16) + 2), f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} ({s['dur']:.1f}s) {s['camera']} {s['framing']} {s['aspect']} [{s['subject']}] {s['section']}" + (" SWAY" if "sway" in s else ""), fill=(255, 255, 0))
        name = f"{C}/rev_{'only' if only else pg // per}.jpg"; sh.save(name, quality=88); print(name)
else:
    cols = 9; w = 426; h = round(w * 9 / 16); rows = (len(shots) + cols - 1) // cols
    sh = Image.new("RGB", (cols * w, rows * (h + 16)), (20, 20, 20)); d = ImageDraw.Draw(sh)
    for k, s in enumerate(shots):
        cell, t = crop(s, 0.5, w); x = (k % cols) * w; y = (k // cols) * (h + 16)
        sh.paste(cell, (x, y + 16)); d.text((x + 3, y + 2), f"#{s['i']} {s['start']:.2f}-{s['end']:.2f} {s['camera']} {s['subject']}"[:68], fill=(255, 255, 0))
        d.rectangle([x + 4, y + 20, x + 62, y + 54], fill=(0, 0, 0)); d.text((x + 9, y + 22), str(s["i"]), fill=(255, 255, 0), font=BIG)
    sh.save(DD + "/13-contact.jpg", quality=88); print(DD + "/13-contact.jpg")
