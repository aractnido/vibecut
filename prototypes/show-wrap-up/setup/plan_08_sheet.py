"""Frames for the 08 director plan: start/mid/end crops per shot (verify sheets) + the numbered contact sheet.
GPU decode (ffmpeg -hwaccel cuda). Usage: py setup/plan_08_sheet.py [verify|contact] [first last]"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFilter
R = r"$VIBECUT_SHOW_ROOT"
P = json.load(open(R + r"\_derived\check\director\08-plan.json"))
OUT = R + r"\_derived\check\director\08_frames"
os.makedirs(OUT, exist_ok=True)
OFF = {"GoPro1": 0.0, "GoPro2": -0.851}


def grab(cam, t):
    f = os.path.join(OUT, f"{cam}_{t:.2f}.jpg")
    if not os.path.exists(f):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-ss", f"{t - OFF[cam]:.3f}", "-i", os.path.join(R, "_derived", "media", cam, "08-Fallen Angel.mp4"),
                        "-frames:v", "1", "-q:v", "2", f], check=True)
    return f


def lerp(a, b, u):
    return [a[k] + (b[k] - a[k]) * u for k in range(4)]


def render(s, u, W=640):
    t = s["start"] + (s["end"] - s["start"]) * u
    t = min(max(t, s["start"] + 0.05), s["end"] - 0.05)
    H = W * 9 // 16
    canvas = Image.new("RGB", (W, H))
    if s["panels"]:
        n = len(s["panels"]); pw = W // n
        for k, p in enumerate(s["panels"]):
            im = Image.open(grab(p["camera"], t)).crop(tuple(p["rect"])).resize((pw - 2, H))
            canvas.paste(im, (k * pw, 0))
    else:
        r = [round(v) for v in lerp(s["rect_start_px"], s["rect_end_px"], u * u * u * (u * (6 * u - 15) + 10))]
        im = Image.open(grab(s["camera"], t)).crop(tuple(r))
        if s["aspect"] == "9:16":
            bg = im.resize((W, H)).filter(ImageFilter.GaussianBlur(18)).point(lambda v: v * 0.45)
            canvas.paste(bg, (0, 0)); vw = round(H * 9 / 16); canvas.paste(im.resize((vw, H)), ((W - vw) // 2, 0))
        else:
            canvas.paste(im.resize((W, H)), (0, 0))
    return canvas, t


def label(im, txt, size=22):
    d = ImageDraw.Draw(im); d.rectangle([0, 0, 12 * len(txt) + 10, size + 8], fill=0); d.text((5, 3), txt, fill=(255, 255, 0), font_size=size)


def mmss(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


mode = sys.argv[1] if len(sys.argv) > 1 else "verify"
sh = P["shots"]
if len(sys.argv) > 3:
    sh = [s for s in sh if int(sys.argv[2]) <= s["i"] <= int(sys.argv[3])]
# prefetch frames in parallel
need = []
for s in sh:
    for u in ((0.0, 0.5, 1.0) if mode == "verify" else (0.5,)):
        t = min(max(s["start"] + (s["end"] - s["start"]) * u, s["start"] + 0.05), s["end"] - 0.05)
        for c in ({p["camera"] for p in s["panels"]} if s["panels"] else {s["camera"]}):
            need.append((c, t))
def batch(cam, ts):
    """one sequential GPU decode per camera, selecting the needed frames (much faster than one seek per frame)"""
    ts = sorted({t for t in ts if not os.path.exists(os.path.join(OUT, f"{cam}_{t:.2f}.jpg"))})
    if not ts: return
    fps = 30000 / 1001
    idx = sorted({round((t - OFF[cam]) * fps): t for t in ts}.items())
    tmp = os.path.join(OUT, "_tmp_" + cam); os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    expr = "+".join(f"eq(n\,{n})" for n, _ in idx)
    script = os.path.join(tmp, "sel.txt"); open(script, "w").write(f"select={expr}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-hwaccel", "cuda", "-i", os.path.join(R, "_derived", "media", cam, "08-Fallen Angel.mp4"),
                    "-filter_script:v", script, "-fps_mode", "passthrough", "-q:v", "2", os.path.join(tmp, "%04d.jpg")], check=True)
    outs = sorted(f for f in os.listdir(tmp) if f.endswith(".jpg"))
    for (n, t), f in zip(idx, outs):
        os.replace(os.path.join(tmp, f), os.path.join(OUT, f"{cam}_{t:.2f}.jpg"))
    print(cam, len(outs), "of", len(idx), "frames", flush=True)
with ThreadPoolExecutor(12) as ex:   # one keyframe seek per frame (AV1 4K; faster than a full decode on a busy box)
    list(ex.map(lambda a: grab(*a), sorted(set(need))))
if mode == "verify":
    rows = []
    for s in sh:
        row = Image.new("RGB", (640 * 3, 360))
        for k, u in enumerate((0.0, 0.5, 1.0)):
            im, t = render(s, u); label(im, f"#{s['i']} {s['camera']} {s['subject']} {s['aspect']} t={t:.1f}"); row.paste(im, (640 * k, 0))
        rows.append(row)
    for g in range(0, len(rows), 8):
        sheet = Image.new("RGB", (1920, 360 * len(rows[g:g + 8])))
        for k, r in enumerate(rows[g:g + 8]): sheet.paste(r, (0, 360 * k))
        sheet.save(os.path.join(OUT, f"verify_{sh[g]['i']:02d}.jpg"), quality=80)
        print(os.path.join(OUT, f"verify_{sh[g]['i']:02d}.jpg"))
else:
    cols = 8; W = 480; H = 270
    rows = (len(sh) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * W, rows * (H + 30)), (20, 20, 20))
    for k, s in enumerate(sh):
        im, t = render(s, 0.5, W)
        label(im, f"{s['i']}  {mmss(s['start'])}", 24)
        x, y = (k % cols) * W, (k // cols) * (H + 30)
        sheet.paste(im, (x, y)); d = ImageDraw.Draw(sheet)
        d.text((x + 5, y + H + 4), f"{s['camera'].replace('GoPro', 'G')} {s['subject']} {s['aspect']} {s['dur']:.1f}s", fill=(220, 220, 220), font_size=18)
    f = R + r"\_derived\check\director\08-contact.jpg"
    sheet.save(f, quality=82); print(f)
