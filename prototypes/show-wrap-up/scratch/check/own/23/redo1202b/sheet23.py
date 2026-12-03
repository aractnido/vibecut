"""Song 23 redo 12-02b: real frames of the lyrics render on both sides of every cut near a card (+-1 s of its life), and the
2:42 moment, labelled with times -> _derived/check/own/23/sync-sheet.jpg (+ frames in redo1202b/frames)."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim23 as S
R = "$VIBECUT_SHOW_ROOT"; V = R + "/_derived/ReviewCine/23-Enter Sandman.lyrics.mp4"; FD = R + "/_derived/check/own/23/redo1202b/frames"
os.makedirs(FD, exist_ok=True)
cs = S.cards(); shots = S.shots
cuts = [s["start"] for s in shots[1:] if any(c["t0"] - 1.0 < s["start"] < c["tg"] + 1.0 for c in cs)]
pairs = [(u - 2 / 30, u + 1 / 30, f"cut {u:.2f}") for u in cuts]
seq = [161.9, 162.4, 162.9, 163.5, 164.3, 165.0, 165.6, 166.2]
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 22)


def grab(t):
    p = f"{FD}/f_{t:08.3f}.jpg"
    if not os.path.exists(p):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf", "scale=480:-1", p], check=True)
    im = Image.open(p).convert("RGB"); d = ImageDraw.Draw(im)
    lab = f"{int(t // 60)}:{t % 60:05.2f} ({t:.2f})"
    d.rectangle([0, 0, 230, 28], fill=(0, 0, 0)); d.text((4, 3), lab, fill=(255, 255, 0), font=font)
    return im


tiles = []
for a, b, lab in pairs:
    tiles += [grab(a), grab(b)]
tiles += [grab(t) for t in seq]
cols = 8; w, h = tiles[0].size; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * w + (cols - 1) * 4, rows * h + (rows - 1) * 4 + 40), (30, 30, 30))
ImageDraw.Draw(sheet).text((8, 8), "23 redo 12-02b: pairs = last frame before / first frame after each cut near a line; last row = 2:42 sequence (161.9-166.2)", fill=(255, 255, 255), font=font)
for k, im in enumerate(tiles):
    sheet.paste(im, ((k % cols) * (w + 4), 40 + (k // cols) * (h + 4)))
sheet.save(R + "/_derived/check/own/23/sync-sheet.jpg", quality=88)
print(len(cuts), "cuts near lines;", "sheet", sheet.size)
