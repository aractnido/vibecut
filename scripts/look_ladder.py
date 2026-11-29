"""Look ladder: start from how each camera sees the light (the untouched source) and add the look ONE STEP at a time, with
the song's look.json, so the user can say at which step it stops looking good ("we took the washed thing too far").
Per sheet: one moment (e.g. one per stage light, from light_states.py); rows = source, per-light match (if configured),
then every grade step (ref_look.grade_steps), soft analog chroma + cast rule, vignette + grain; columns = cameras.
Optional --variant name='{"look_mult": {...}, "lift": 0.065, ...}' adds that look's final row next to the current one
(option rounds: render the candidates for a reviewer, pick, repeat).
Full scene (no crop, no silhouettes, no cadence): confirm the winner on real rendered stretches before a full render.
GPU (torch). Usage: python look_ladder.py look.json --cameras A,B,C --moments 165.5,132.25 --out-dir dir [--variant n=json ...]"""
import argparse, copy, json, os, subprocess, sys
import torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ref_look_render as RR
LK = RR.LK
from PIL import Image, ImageDraw, ImageFont
ap = argparse.ArgumentParser()
ap.add_argument("config"); ap.add_argument("--cameras", required=True); ap.add_argument("--moments", required=True)
ap.add_argument("--out-dir", required=True); ap.add_argument("--variant", action="append", default=[])
ap.add_argument("--font", default=r"C:\Windows\Fonts\bahnschrift.ttf")
a = ap.parse_args()
W4, H4 = 1920, 1080; dev = "cuda"


def frame(cam, t):
    c = RR.CAMS[cam]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-noautorotate", "-ss", "%.3f" % (t - float(c["offset"])), "-i", c["path"], "-frames:v", "1",
                          "-vf", f"scale={W4}:{H4}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(raw[:W4 * H4 * 3]), dtype=torch.uint8).to(dev).view(H4, W4, 3).permute(2, 0, 1).float() / 255
    return torch.rot90(x, {-90: -1, 90: 1}.get(int(c.get("rotation", 0)), 0), dims=(1, 2)) if c.get("rotation") else x


def run_look(x, cam, t, cfg):
    """The renderer's per-frame look on a full frame; returns [(row name, image)]."""
    cc = cfg["cameras"][cam]; lcam = cc["look"]; rows = [("0 source", x)]
    sec = dict(LK.SEC[RR.sec_at(t)])
    if cc.get("ev_offset"): sec["ev"] += float(cc["ev_offset"])
    for k_, m_ in (cc.get("palette") or {}).items(): sec[k_] = sec[k_] * m_
    for k_, m_ in (cfg.get("look_mult") or {}).items(): sec[k_] = sec[k_] * m_
    if cfg.get("lift"): sec["lift"] = float(cfg["lift"])
    light = RR.LIGHT.get(int(t), "all"); gcam = lcam
    mt = cc.get("mag_tame")
    if mt and light in mt.get("lights", []): sec["mag_tame"] = float(mt.get("amount", 0.5))
    pal = LK.palette(cfg.get("palette_role", "gold"), sec)
    if RR.CALIB and cc.get("match"):
        x = RR.match_light(x, cc["match"], light); gcam = "m_" + lcam; rows.append(("0b per-light match", x))
    Ys = LK.luma(x)[0].flatten()[::7]; cf = LK.CAM[gcam][0]
    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
    g_s = min(max((0.30 / max(float(lit.median()) if lit.numel() > 2000 else 0.30, 0.05)) ** 0.7, 0.60), 1.9)
    if cc.get("meter") == "highlights":
        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
    sec = dict(sec, floor=fl_s, gain=g_s)
    if cfg.get("purple_tamer"):
        ps = LK.purple_share(LK.grade(F.interpolate(x[None], size=(240, 320), mode="area")[0], gcam, pal, dict(sec, purple_k=0)))
        sec["purple_k"] = min(max((ps - 0.15) / 0.40, 0.0), 1.0)
    steps = LK.grade_steps(x, gcam, pal, sec); rows += steps; y = steps[-1][1]
    Y = LK.luma(y); Cc = LK.gblur(y - Y, float(cc.get("chroma_blur", 5.0)))
    Cc = Cc * LK.ss(0.06, float(cc.get("shadow_chroma", 0.18)), Y); y = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
    hh, _, _ = LK.rgb2hsv(y)
    if cfg.get("cast_rule", "classic") == "green":
        kk = 1 - float(cfg.get("green_tamer", 0.40)) * LK.band(hh, 80, 160, 20)
    else:
        Yg = LK.luma(y)[0]; kk = 1 - 0.85 * torch.maximum(LK.band(hh, 80, 200, 25), LK.band(hh, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
    Y = LK.luma(y); y = (Y + (y - Y) * kk[None]).clamp(0, 1); rows.append(("8 soft chroma + cast rule", y))
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H4, device=dev), torch.linspace(-1, 1, W4, device=dev), indexing="ij")
    rr = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2); y = y * (1 - 0.45 * ((rr - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    gc = cfg.get("grain", {}); y = LK.grain(y.clamp(0, 1), int(t * 30), amt=float(gc.get("default", 0.016)) * float(cc.get("grain_scale", 1.0)))
    rows.append(("9 vignette + grain (full look)", y))
    return rows


RR.load_config(a.config)
base = copy.deepcopy(RR.CFG)
variants = []
for v in a.variant:
    name, js = v.split("=", 1); cfg = copy.deepcopy(base); RR.deep_update(cfg, json.loads(js)); variants.append((name, cfg))
cams = a.cameras.split(","); os.makedirs(a.out_dir, exist_ok=True)
font = ImageFont.truetype(a.font, 21); big = ImageFont.truetype(a.font, 26); TW, TH = 480, 270
with torch.inference_mode():
    for t in [float(m) for m in a.moments.split(",")]:
        cols = []
        for cam in cams:
            x = frame(cam, t); rows = run_look(x, cam, t, base)
            for name, cfg in variants:
                rows.append((f"V {name}", run_look(x, cam, t, cfg)[-1][1]))
            cols.append(rows)
        names = [r[0] for r in max(cols, key=len)]
        S = Image.new("RGB", (260 + len(cams) * TW, 40 + len(names) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
        d0.text((10, 6), f"{int(t // 60)}:{t % 60:05.2f}   section: {RR.sec_at(t)}   light: {RR.LIGHT.get(int(t), '-')}", font=big, fill=(255, 220, 60))
        for r, nm in enumerate(names):
            d0.text((10, 40 + r * TH + 115), nm, font=font, fill=(255, 220, 60) if nm.startswith("V ") else (220, 220, 220))
            for c, cam in enumerate(cams):
                row = dict(cols[c]).get(nm)
                if row is None: continue
                im = Image.fromarray((row.clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
                if r == 0: ImageDraw.Draw(im).text((6, 4), cam, font=font, fill=(255, 255, 255))
                S.paste(im, (260 + c * TW, 40 + r * TH))
        p = os.path.join(a.out_dir, f"ladder_{int(t // 60)}m{t % 60:05.2f}s.jpg"); S.save(p, quality=88); print(p)
