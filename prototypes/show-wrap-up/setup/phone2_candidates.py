"""Phone2's short clips: candidate positions from audio (envelope candidates, narrow GCC) and from her clock, then a
picture sheet: her frame (left) and the reference frame at each candidate (a, b, c, d), numbered per clip.
Reference = the Nikon for songs 12-23 (closest angle to the front), else GoPro1. Out: _derived\\check\\phone2_sheet.jpg"""
import json, os, sys
from io import BytesIO
import subprocess
os.environ["VIBECUT_SHOW_ROOT"] = r"$VIBECUT_SHOW_ROOT"
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import sync_audio_first as S  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = r"$VIBECUT_SHOW_ROOT"
STD = os.path.join(ROOT, "_derived", "standard", "Phone2")
t = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
anchor = {c["song_num"]: c for c in t["cameras"]["anchor"]}
nikon = {c["song_num"]: c for c in t["cameras"].get("Nikon", []) if c["verified"]}
ale = {os.path.basename(c["file"]): c for c in t["cameras"]["Phone2"]}
CLIPS = ["12-Rock you like a Hurricane-02 (the guitarist, the drummer).mp4", "15-Creep-01.mp4", "16-Don't Cry-04 (the guitarist).mp4",
         "18-Smells Like Teen Spirit-10 (the guitarist).mp4"]
TW, TH = 300, 300


def frame(path, sec, w=TW, h=TH):
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, sec):.2f}", "-i", path, "-frames:v", "1",
                        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
                        "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    return Image.open(BytesIO(r.stdout)).convert("RGB") if r.stdout else Image.new("RGB", (w, h), (60, 0, 0))


font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 20)
small = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 15)
rows, record = [], []
for i, name in enumerate(CLIPS, 1):
    num = name[:2]
    clip_path = os.path.join(STD, name)
    clip, ref = S.aud(clip_path), S.aud(anchor[num]["file"])
    cands = []
    for o in S.env_candidates(clip, ref):
        o2, s, n = S.score(clip, ref, o - S.NARROW, o + S.NARROW)
        cands.append((o2 if o2 is not None else o, f"audio {s}/{n}"))
    if name in ale:
        cands.append((ale[name]["offset_in_song"], "clock"))
    seen = []
    for o, why in cands:
        if all(abs(o - x[0]) > 1.0 for x in seen):
            seen.append((o, why))
    seen = seen[:4]
    mid = len(clip) / S.SR / 2
    tile = Image.new("RGB", (TW * (1 + len(seen)) + 20 * len(seen), TH + 56), (16, 16, 16))
    tile.paste(frame(clip_path, mid), (0, 50))
    g = ImageDraw.Draw(tile)
    g.text((6, 4), f"{i}. Phone2 {name[:40]}", font=font, fill=(255, 230, 120))
    for j, (o, why) in enumerate(seen):
        at = o + mid                                 # anchor time of the clip's middle frame
        if num in nikon:
            src, sec, cam = nikon[num]["file"], at - nikon[num]["offset_in_song"], "Nikon"
        else:
            src, sec, cam = anchor[num]["file"], at, "GoPro1"
        x = TW * (j + 1) + 20 * (j + 1)
        tile.paste(frame(src, sec), (x, 50))
        g.text((x + 4, 28), f"{chr(97 + j)}) {cam} {at:.1f}s  [{why}]", font=small, fill=(210, 210, 210))
        record.append({"n": i, "pick": chr(97 + j), "clip": name, "offset_in_song": round(o, 3), "why": why})
    rows.append(tile)
    print(i, name, [(round(o, 2), w) for o, w in seen])
W = max(r.width for r in rows)
sheet = Image.new("RGB", (W, sum(r.height + 12 for r in rows)), (0, 0, 0))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height + 12
out = os.path.join(ROOT, "_derived", "check", "phone2_sheet.jpg")
sheet.save(out, quality=88)
json.dump(record, open(os.path.join(ROOT, "_derived", "check", "phone2_candidates.json"), "w"), indent=1)
print("sheet:", out)
