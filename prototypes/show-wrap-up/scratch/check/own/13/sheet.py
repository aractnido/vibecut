"""Labelled contact sheet from a video: py sheet.py VIDEO OFFSET OUT.jpg t1 t2 ... (song times; OFFSET = song time of
the video's first frame). Frames are pulled with NVDEC; 4 columns, each labelled with its song time."""
import subprocess, sys, os
from PIL import Image, ImageDraw, ImageFont
vid, off, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
ts = [float(v) for v in sys.argv[4:]]
tmp = os.path.join(os.path.dirname(out), "_frames"); os.makedirs(tmp, exist_ok=True)
CW = int(os.environ.get("SHEET_W", 800)); CH = CW * 9 // 16
tiles = []
for t in ts:
    p = os.path.join(tmp, f"{t:.2f}.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t - off:.3f}", "-i", vid, "-frames:v", "1",
                    "-vf", f"scale={CW}:{CH}", "-q:v", "3", p], check=True)
    tiles.append((t, p))
cols = 4; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * CW, rows * CH), (0, 0, 0)); d = ImageDraw.Draw(sheet)
f = ImageFont.truetype("arial.ttf", max(14, CW // 28))
for i, (t, p) in enumerate(tiles):
    x, y = (i % cols) * CW, (i // cols) * CH; sheet.paste(Image.open(p), (x, y))
    d.rectangle([x, y + CH - CW // 22, x + CW // 6, y + CH], fill=(0, 0, 0)); d.text((x + 6, y + CH - CW // 22 + 2), f"{t:.2f}", fill=(255, 255, 0), font=f)
sheet.save(out, quality=88); print("sheet", out, len(tiles))
