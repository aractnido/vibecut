"""Square crops of the thumbnail candidates (frames by GPU decode), numbered on one sheet; each also saved at full size.
Usage: python setup/thumb_sheet.py"""
import glob, json, os, subprocess
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; O = R + "/_derived/check/thumb"
PICK = [("Nikon", "23-Enter Sandman", 25.1), ("Nikon", "23-Enter Sandman", 210.5), ("Nikon", "13-Separate Ways", 203.0), ("Nikon", "12-Rock you like a Hurricane", 207.4),
        ("Nikon", "12-Rock you like a Hurricane", 142.8), ("Nikon", "12-Rock you like a Hurricane", 123.6), ("Phone1", "23-Enter Sandman-13", 12.0), ("Phone1", "23-Enter Sandman-13", 39.8),
        ("Phone1", "10-You Give Love A Bad Name-03", 5.9), ("Phone1", "11-We're not gonna take it-01", 3.7), ("Phone1", "15-Creep-02", 188.5), ("Phone1", "23-Enter Sandman-01", 16.5)]
C = json.load(open(O + "/candidates.json")); f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 44); S = 640
sheet = Image.new("RGB", (4 * S, 3 * S), (0, 0, 0))
for i, (cam, clip, t) in enumerate(PICK):
    d = next(c for c in C if c["cam"] == cam and c["clip"] == clip and abs(c["t"] - t) < 0.06)
    src = (glob.glob(f"{R}/_derived/media/Nikon/{clip}.mp4") if cam == "Nikon" else glob.glob(f"{R}/_derived/stabilized/Phone1/{clip}.*") or glob.glob(f"{R}/_derived/media/Phone1/{clip}.*"))[0]
    o = f"{O}/full_{i + 1:02d}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", o], check=True)
    im = Image.open(o).convert("RGB"); W, H = im.size; x0, x1, y0, y1 = d["noses"]; side = min(W, H)
    cx = (x0 + x1) / 2 * W; cy = (y0 + y1) / 2 * H + 0.10 * side
    l = min(max(cx - side / 2, 0), W - side); tp = min(max(cy - side / 2, 0), H - side)
    sq = im.crop((int(l), int(tp), int(l + side), int(tp + side))); sq.save(f"{O}/sq_{i + 1:02d}.png")
    json.dump(dict(cam=cam, clip=clip, t=t, src=src, box=[int(l), int(tp), int(side)]), open(f"{O}/sq_{i + 1:02d}.json", "w"))
    th = sq.resize((S, S), Image.LANCZOS); ImageDraw.Draw(th).text((14, 8), str(i + 1), font=f, fill=(255, 220, 90), stroke_width=3, stroke_fill=(0, 0, 0))
    sheet.paste(th, ((i % 4) * S, (i // 4) * S))
sheet.save(O + "/sheet.jpg", quality=88); print("ok")
