"""QA sheets for song 13's layer (band leader 12-02: "QA the process, minimize mistakes"): the layer applied to chosen frames
of a rendered video, as a contact sheet, so every stage is looked at before a full pass.
  py qa13_frames.py auto  <out.jpg> [--src video] [--debug all_on]     one frame per distinct camera framing of the plan
  py qa13_frames.py times <out.jpg> t1 t2 ... [--src video]             given song times (seconds)
The geometry file of the plan that made the video must be current (_derived/check/director/13-geo.json)."""
import json, os, subprocess, sys
import numpy as np, torch
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; a = sys.argv[1:]; mode, out = a[0], a[1]
src = a[a.index("--src") + 1] if "--src" in a else R + "/_derived/ReviewCine-nolyrics/13-Separate Ways.mp4"
if "--debug" in a:
    os.environ["L13_DEBUG"] = a[a.index("--debug") + 1]
plan = json.load(open(R + "/_derived/check/director/13-plan.json", encoding="utf-8")); S0 = float(plan.get("start_at", 0) or 0)
if mode == "auto":
    seen = {};
    for s in plan["shots"]:
        k = (s["camera"], s.get("framing"), s.get("aspect"), bool(s.get("panels")))
        if k not in seen:
            seen[k] = (round((s["start"] + s["end"]) / 2, 2), f"{s['camera']} {s.get('framing', '')}")
    items = sorted(seen.values())
else:
    items = [(float(t), "") for t in a[2:] if not t.startswith("--") and t.replace(".", "").isdigit()]
import importlib.util
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")
W, H = 2560, 1440; TW, TH = 640, 360; cols = 4; rows = (len(items) + cols - 1) // cols
sh = Image.new("RGB", (cols * TW, rows * TH), (0, 0, 0)); dd = ImageDraw.Draw(sh); f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 17)
for i, (t, lab) in enumerate(items):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t - S0:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(raw) < W * H * 3:
        continue
    x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(H, W, 3).cuda().permute(2, 0, 1).float() / 255
    tt = round(t * 30) / 30
    with torch.inference_mode():
        y = L.apply(x.clone(), tt)
    im = Image.fromarray((y.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()).resize((TW, TH), Image.LANCZOS)
    sh.paste(im, ((i % cols) * TW, (i // cols) * TH)); dd.text(((i % cols) * TW + 6, (i // cols) * TH + 4), f"{i + 1}  {int(t // 60)}:{t % 60:05.2f}  {lab}", font=f, fill=(255, 230, 0))
    if "--full" in a:
        Image.fromarray((y.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()).save(out.replace(".jpg", f"_{i + 1}.jpg"), quality=92)
sh.save(out, quality=90); print("ok", out, len(items), "frames")
