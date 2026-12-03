"""Per-shot verification: output-like crops at start/mid/end (and the contact sheet with --contact)."""
import json, sys, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grab

D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
plan = json.load(open(os.path.join(D, "06-plan.json"), encoding="utf-8"))
W, H = 480, 270


def lerp(a, b, u):
    return [a[i] + (b[i] - a[i]) * u for i in range(4)]


def frame(shot, t):
    out = Image.new("RGB", (W, H))
    if shot["panels"]:
        n = len(shot["panels"]); pw = W // n
        for k, p in enumerate(shot["panels"]):
            im = grab.grab(p["camera"], t, 1920)
            r = [v / 2 for v in p["rect"]]
            out.paste(im.crop(r).resize((pw - 1, H)), (k * pw, 0))
        return out
    im = grab.grab(shot["camera"], t, 1920)
    u = (t - shot["start"]) / max(1e-6, shot["end"] - shot["start"])
    u = u * u * u * (u * (u * 6 - 15) + 10)
    r = [v / 2 for v in lerp(shot["rect_start_px"], shot["rect_end_px"], u)]
    c = im.crop(r)
    if shot["aspect"] == "9:16":
        bg = im.crop(r).resize((W, H)).point(lambda v: v * 0.35)
        vw = int(H * 9 / 16)
        bg.paste(c.resize((vw, H)), ((W - vw) // 2, 0))
        return bg
    if shot["aspect"] == "4:3":
        vw = int(H * 4 / 3); out.paste(c.resize((vw, H)), ((W - vw) // 2, 0)); return out
    return c.resize((W, H))


def label(im, txt):
    ImageDraw.Draw(im).text((4, 4), txt, fill=(255, 255, 0))
    return im


if __name__ == "__main__":
    shots = plan["shots"]
    if sys.argv[1] == "contact":
        cols = 8; tw, th = 320, 180
        def thumb(s):
            im = frame(s, s["thumb_t"]).resize((tw, th))
            m, sec = divmod(s["start"], 60)
            return label(im, f"{s['i']}  {int(m)}:{sec:05.2f}  {s['camera']} {s['subject']}")
        with ThreadPoolExecutor(8) as ex:
            ims = list(ex.map(thumb, shots))
        rows = (len(ims) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * th))
        for k, im in enumerate(ims):
            sheet.paste(im, ((k % cols) * tw, (k // cols) * th))
        sheet.save(os.path.join(D, "06-contact.jpg"), quality=86)
    else:
        a, b, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
        sel = shots[a:b]
        def row(s):
            ts = [s["start"] + 0.15, (s["start"] + s["end"]) / 2, s["end"] - 0.15]
            ims = [label(frame(s, t), f"{s['i']} {t:.2f} {s['camera']} {s['framing']}") for t in ts]
            r = Image.new("RGB", (3 * W, H))
            for k, im in enumerate(ims):
                r.paste(im, (k * W, 0))
            return r
        with ThreadPoolExecutor(8) as ex:
            rows = list(ex.map(row, sel))
        sheet = Image.new("RGB", (3 * W, H * len(rows)))
        for k, r in enumerate(rows):
            sheet.paste(r, (0, k * H))
        sheet.save(out, quality=82)
