"""Contact sheet for the sync review: for each unverified clip, its middle frame (left) next to the anchor's frame at
the proposed position (right), numbered 1, 2, 3 ... the band leader answers which pairs show the same moment.
Out: _derived\\check\\sync_review_sheet.jpg (+ sync_review_pairs.json with the numbering)."""
import json, os, subprocess
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

ROOT = r"$VIBECUT_SHOW_ROOT"
t = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
anchor = {c["song_num"]: c for c in t["cameras"]["anchor"]}
OUT = os.path.join(ROOT, "_derived", "check")
TW, TH = 480, 270


def frame(path, sec, w=TW, h=TH):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, sec):.2f}", "-i", path,
                        "-frames:v", "1", "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
                        f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2", "-f", "image2pipe", "-vcodec", "png", "-"],
                       capture_output=True)
    from io import BytesIO
    return Image.open(BytesIO(r.stdout)).convert("RGB") if r.stdout else Image.new("RGB", (w, h), (40, 0, 0))


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout.strip() or 0)


pairs = []
for cam, v in t["cameras"].items():
    if cam in ("anchor",):
        continue
    for c in v:
        if not c["verified"] and c["song_num"] in anchor and c["file"].lower().endswith((".mp4", ".mov")):
            pairs.append((cam, c))
font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)
small = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 16)
rows = []
for i, (cam, c) in enumerate(pairs, 1):
    d = dur(c["file"])
    mid = d / 2
    a = anchor[c["song_num"]]
    left = frame(c["file"], mid)
    right = frame(a["file"], c["offset_in_song"] + mid)
    tile = Image.new("RGB", (2 * TW + 30, TH + 34), (18, 18, 18))
    tile.paste(left, (0, 34))
    tile.paste(right, (TW + 30, 34))
    g = ImageDraw.Draw(tile)
    g.text((6, 4), f"{i}.  {cam}  {os.path.basename(c['file'])[:44]}", font=font, fill=(255, 230, 120))
    g.text((TW + 36, 8), f"anchor song {c['song_num']} at {c['offset_in_song'] + mid:.1f}s", font=small,
           fill=(200, 200, 200))
    rows.append(tile)
    print(i, cam, os.path.basename(c["file"]), f"proposed {c['offset_in_song']:.2f}s")
cols = 2
W, H = rows[0].width, rows[0].height
sheet = Image.new("RGB", (cols * W + (cols - 1) * 16, ((len(rows) + cols - 1) // cols) * (H + 16)), (0, 0, 0))
for i, r in enumerate(rows):
    sheet.paste(r, ((i % cols) * (W + 16), (i // cols) * (H + 16)))
sheet.save(os.path.join(OUT, "sync_review_sheet.jpg"), quality=88)
json.dump([{"n": i, "camera": cam, "file": c["file"], "proposed_offset": c["offset_in_song"]}
           for i, (cam, c) in enumerate(pairs, 1)], open(os.path.join(OUT, "sync_review_pairs.json"), "w"), indent=1)
print("sheet:", os.path.join(OUT, "sync_review_sheet.jpg"))
