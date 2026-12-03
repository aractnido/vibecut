"""sheet.py NN : frames from the rendered no-lyrics video at the middle of every shot that changed vs NN-plan.pre-phone1.json."""
import sys, json, glob, subprocess, io
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
R = r"$VIBECUT_SHOW_ROOT"; n = sys.argv[1]
new = json.load(open(R + rf"\_derived\check\director\{n}-plan.json", encoding="utf-8"))["shots"]
old = json.load(open(R + rf"\_derived\check\director\{n}-plan.pre-phone1.json", encoding="utf-8"))["shots"]
k = lambda s: (s["start"], s["end"], s["camera"], json.dumps(s.get("rect_start_px")), s.get("aspect"))
ok = {k(s) for s in old}
ch = [s for s in new if k(s) not in ok]
vid = [v for v in glob.glob(R + rf"\_derived\ReviewCine-nolyrics\{n}-*.mp4") if "." not in v.split("\\")[-1][:-4].replace(" ", "")[3:] or True]
vid = sorted(vid, key=len)[0]
S0 = json.load(open(R + rf"\_derived\check\director\{n}-plan.json", encoding="utf-8")).get("start_at", 0)
def g(s):
    t = (s["start"] + s["end"]) / 2
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - S0:.3f}", "-i", vid, "-frames:v", "1", "-vf", "scale=640:-2", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True)
    return Image.open(io.BytesIO(r.stdout)).convert("RGB")
with ThreadPoolExecutor(4) as ex: ims = list(ex.map(g, ch))
cols = 4; W, H = 640, 360; rows = (len(ims) + cols - 1) // cols
S = Image.new("RGB", (cols * W, rows * (H + 30)), (15, 15, 15)); d = ImageDraw.Draw(S); f = ImageFont.truetype("arial.ttf", 18)
for i, (s, im) in enumerate(zip(ch, ims)):
    x, y = (i % cols) * W, (i // cols) * (H + 30); S.paste(im, (x, y + 30))
    m, sec = divmod((s["start"] + s["end"]) / 2, 60)
    d.text((x + 4, y + 5), f"{int(m)}:{sec:04.1f}  {s['camera']}  {s.get('subject')}  {s.get('aspect')}  [{s['start']}-{s['end']}]", fill=(255, 230, 0), font=f)
out = R + rf"\_derived\check\director\{n}-phone1-sheet.jpg"; S.save(out, quality=88); print(out, vid, len(ch))
