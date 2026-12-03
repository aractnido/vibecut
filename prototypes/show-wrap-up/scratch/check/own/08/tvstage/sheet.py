"""Sheet of the rendered 08 lyrics video at the TV moment: five real frames (GPU decode), full width, numbered 1-5."""
import subprocess
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"
SRC = R + r"\_derived\ReviewCine\08-Fallen Angel.lyrics.mp4"
D = R + r"\_derived\check\own\08\tvstage"
TS = [46.7, 47.5, 48.3, 49.0, 49.7]
tiles = []
for t in TS:
    p = rf"{D}\out-{t}.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t}", "-i", SRC, "-frames:v", "1", p], check=True)
    tiles.append(Image.open(p).convert("RGB"))
w = 1280; h = 720; f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 34)
sheet = Image.new("RGB", (w * 2, h * 3), (12, 12, 12))
for i, im in enumerate(tiles):
    im = im.resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 190, 50], fill=(0, 0, 0)); d.text((10, 6), f"{i + 1}  {TS[i]:.1f}s", font=f, fill=(255, 255, 255))
    sheet.paste(im, ((i % 2) * w, (i // 2) * h))
z = tiles[1].crop((1150, 850, 1850, 1330)).resize((1000, 686), Image.LANCZOS)
d = ImageDraw.Draw(z); d.rectangle([0, 0, 300, 50], fill=(0, 0, 0)); d.text((10, 6), "2 zoomed", font=f, fill=(255, 255, 255))
sheet.paste(z, (w + 140, 2 * h + 17))
sheet.save(R + r"\_derived\check\own\08\tv-stage-sheet.jpg", quality=88)
print("ok")
