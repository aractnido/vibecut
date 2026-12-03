"""QA contact sheet from the finished lyrics video: 4 columns, each frame labelled with its time and a note.
Writes sheet.jpg (all) and sheet_1..n.jpg (parts of 24 for viewing)."""
import subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; V = R + r"\_derived\ReviewCine\19-Home Sweet Home.lyrics.mp4"; O = R + r"\_derived\check\own\19"
T = [(9.5, "intro warm"), (12.0, "intro warm"), (19.3, "row 0"), (20.6, "row 0 key"), (25.7, "row 2"), (27.6, "row 2 rises"),
     (29.0, "row 3 after cut"), (31.3, "row 3 sinks"), (38.5, "row 6"), (39.7, "row 6 key"), (40.03, "cut"), (40.1, "after cut"),
     (42.9, "row 8"), (44.7, "row 8 alone"), (55.6, "row 13"), (57.0, "wind"), (57.58, "cut"), (59.4, "row 13 end"),
     (61.0, "row 14"), (62.2, "row 14 key"), (66.0, "row 16"), (66.9, "row 16"), (67.6, "row 16 end"), (69.0, "row 17"),
     (71.5, "row 17"), (78.6, "row 20"), (79.4, "row 20"), (83.9, "row 20 end"), (88.0, "row 22"), (90.2, "row 22 key"),
     (92.35, "row 23 flare"), (93.1, "row 23"), (93.9, "row 24"), (94.9, "falls"), (96.2, "row 24 b"), (97.3, "row 24 key"),
     (99.0, "row 25"), (100.6, "row 25 key"), (105.5, "row 27"), (107.45, "row 28"), (108.2, "row 28 drums"), (109.10, "cut"),
     (109.5, "row 29"), (110.0, "seams tear"), (110.9, "row 30"), (111.6, "row 30 key"), (125.6, "row 35"), (127.7, "free"),
     (133.0, "row 36"), (134.5, "row 36 home"), (142.5, "row 38"), (146.2, "row 38 home"), (156.6, "row 42"), (158.4, "row 42 key"),
     (169.3, "row 46"), (172.4, "row 46 home"), (174.38, "cut"), (216.0, "warm"), (226.0, "warm"), (230.5, "warm"),
     (231.6, "build"), (233.5, "warm"), (234.8, "peak"), (238.0, "fade")]
f = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22); tw, th = 640, 360; tiles = []
for t, note in T:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf", f"scale={tw}:{th}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    im = Image.fromarray(np.frombuffer(raw, np.uint8).reshape(th, tw, 3).copy()); d = ImageDraw.Draw(im)
    d.rectangle([0, th - 30, 260, th], fill=(0, 0, 0)); d.text((6, th - 27), f"{t:.2f}  {note}", font=f, fill=(255, 255, 0)); tiles.append(im)


def sheet(ts, path):
    rows = (len(ts) + 3) // 4; s = Image.new("RGB", (4 * tw, rows * th))
    for i, im in enumerate(ts):
        s.paste(im, ((i % 4) * tw, (i // 4) * th))
    s.save(path, quality=86)


sheet(tiles, O + r"\sheet.jpg")
for k in range(0, len(tiles), 24):
    sheet(tiles[k:k + 24], O + rf"\sheet_{k // 24 + 1}.jpg")
print("ok", len(tiles))
