"""Look ladder 3 (round 3, after a second reviewer's notes on round 2):
- step 1 for GoPro1 / GoPro2 / Phone1-02 = the per-light match to the Nikon (calib_15.json: black floor, linear RGB
  gains, contrast gamma, by the Nikon's light class) + a measured saturation factor; cut 12's GoPro1 workarounds
  (cooler gains, crush x2, reduced split tone / pull / saturation) and the old per-camera gains/gamma/presat are gone.
  The Nikon is unchanged. Per-shot exposure as before (measured after the match).
- steps 2-4 as before, but the black crush x0.3 (the 0.065 lift that follows stays milky, not flat grey).
- step 5 in three versions: A = remap off, B1 = gentle pull x0.18, B2 = gentle pull x0.30.
- step 6 = light split tone (x0.35), saturation x0.9, blacks lifted to 0.065; GoPro1 under blue/violet/cyan light: its
  magenta spots (hue 290-345) x0.5 saturation (light only it sees).
- step 8: the blue/violet cast rule REMOVED; the green rule replaced by a gentle green tamer (-40 % saturation).
Rows: 0 source | 1 per-light match | 4 steps 2-4 (soft crush) | 6A | 6B1 | 6B2 | 9A | 9B1 | 9B2 | 9 CURRENT (cut 12)
Out: _derived/check/calib3/ladder3_<light>.jpg"""
import json, os, subprocess, sys
import torch
sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_creep as R
import look_ladder2 as L2            # frame(), steps_1_4 (current), remap(), split(), finish() (current)
LK = R.LK
from PIL import Image, ImageDraw, ImageFont
D = r"$VIBECUT_SHOW_ROOT/_derived"; OUT = D + "/check/calib3"; os.makedirs(OUT, exist_ok=True); dev = "cuda"
C = json.load(open(r"$VIBECUT_SHOW_ROOT/metadata/cameras/calib_15.json"))
LS = L2.LS; cams = L2.cams; W4, H4 = L2.W4, L2.H4
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
enc = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)


def match(x, cam, light):
    """Layer 1: per-light source match to the Nikon + saturation factor."""
    if cam == "Nikon":
        return x
    p = (C[light] if light in C and cam in C[light] else C["all"])[cam]
    l = lin(((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1)) * torch.tensor(p["gains"], device=dev).view(3, 1, 1)
    y = enc((0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"])
    Y = LK.luma(y); return (Y + (y - Y) * C["sat"][cam]).clamp(0, 1)


def steps_2_4(y, lcam, sec, nikon_like):
    """Per-shot exposure + steps 2-4; after the match every camera normalizes like the Nikon (floor ~0, no extra
    gains/gamma/presat), but keeps its own diffusion (softness differs with the source's resolution)."""
    Ys = LK.luma(y)[0].flatten()[::7]; cf = LK.CAM["nikon"][0] if nikon_like else LK.CAM[lcam][0]
    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
    med = float(lit.median()) if lit.numel() > 2000 else 0.30
    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)
    if lcam == "gopro2":
        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
    y = ((y - fl_s) / (1 - fl_s)).clamp(0, 1)
    y = enc(lin(y) * g_s)
    soft = LK.CAM[lcam][1]
    y = torch.lerp(y, LK.gblur(y, soft * 0.75), 0.85)
    Y = LK.luma(y); y = (y - 0.25 * (Y - LK.gblur(Y, 9)) * 4 * Y * (1 - Y)).clamp(0, 1)
    y = (y * 2 ** sec['ev']).clamp(0, 1)
    crush = sec['crush'] * 0.3
    Y = LK.luma(y); xx = ((Y - crush) / (1 - crush)).clamp(0, 1)
    toe = xx ** 1.15; yy = torch.lerp(toe, xx, LK.ss(0.5, 0.6, xx)); kn = LK.KNEE.get(lcam, 0.85)
    yy = torch.where(yy > kn, kn + (1 - kn) * torch.tanh((yy - kn) / (1 - kn)), yy)
    return (y * (yy / Y.clamp(min=1e-4))).clamp(0, 1)


def finish_new(y, lcam, f):
    kh = LK.CAM[lcam][3]
    Y = LK.luma(y); hi = ((Y - 0.8) / 0.2).clamp(0, 1) * y
    y = (y + kh * (0.6 * LK.gblur(hi, 7.5) + 0.4 * LK.gblur(hi, 21)) * torch.tensor([1.0, 0.70, 0.35], device=dev).view(3, 1, 1)).clamp(0, 1)
    Y = LK.luma(y); Cc = LK.gblur(y - Y, (8.0 if lcam == "phone1" else 5.0) * 0.75)
    Cc = Cc * LK.ss(0.06, 0.30 if lcam in ("gopro1", "phone1") else 0.18, Y); y = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
    hh, _, _ = LK.rgb2hsv(y)                                # gentle green tamer only (no blue/violet cast rule)
    Y = LK.luma(y); y = (Y + (y - Y) * (1 - 0.40 * LK.band(hh, 80, 160, 20))[None]).clamp(0, 1)
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, H4, device=dev), torch.linspace(-1, 1, W4, device=dev), indexing="ij")
    rr = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2); y = y * (1 - 0.45 * ((rr - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    return LK.grain(y.clamp(0, 1), f, amt=0.016 * R.GRAIN_CAM.get(lcam, 1.0))


def rows_for(x, cam, lcam, t, light):
    f = int(t * 30)
    sec = dict(LK.SEC[R.sec_at(t)])                          # NEW pipeline: no per-camera palette multipliers
    pal = LK.palette("gold", sec)
    y1 = match(x, cam, light)
    y4 = steps_2_4(y1, lcam, sec, nikon_like=(cam != "Nikon") or True)
    g1 = (cam == "GoPro1" and light in ("blue", "violet", "cyan"))
    ys6 = [L2.split(L2.remap(y4, pal, sec["pull"] * pm), pal, sec["k"] * 0.35, sec["sat"] * 0.9, lift=0.065, g1_magenta=g1) for pm in (0.0, 0.18, 0.30)]
    # CURRENT (cut 12) for reference
    sec_c = dict(sec)
    for k_, m_ in R.SEC_CAM.get(lcam, {}).items():
        sec_c[k_] = sec_c[k_] * m_
    pal_c = LK.palette("gold", sec_c)
    cur = L2.finish(L2.split(L2.remap(L2.steps_1_4(x, lcam, sec_c), pal_c, sec_c["pull"]), pal_c, sec_c["k"], sec_c["sat"]), lcam, f)
    return [x, y1, y4] + ys6 + [finish_new(y, lcam, f) for y in ys6] + [cur]


STEPS = ["0 source", "1 NEW per-light match", "4 steps 2-4, soft crush", "6A remap off + light tone", "6B1 pull x0.18 + light tone",
         "6B2 pull x0.30 + light tone", "9A full look (new step 8)", "9B1 full look (new step 8)", "9B2 full look (new step 8)", "9 CURRENT = cut 12"]
if __name__ == "__main__":
    font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 21); big = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 26)
    TW, TH = 480, 270
    with torch.inference_mode():
        for lab, t in L2.moments:
            light = LS.get(int(t), {}).get("dominant", "all")
            S = Image.new("RGB", (250 + 4 * TW, 40 + len(STEPS) * TH), (12, 12, 14)); d0 = ImageDraw.Draw(S)
            d0.text((10, 6), f"{lab}   {int(t // 60)}:{t % 60:05.2f}   section: {R.sec_at(t)}   Nikon light: {light}", font=big, fill=(255, 220, 60))
            cols = [rows_for(L2.frame(nm, t), nm, lc, t, light) for nm, lc in cams]
            for r, st in enumerate(STEPS):
                d0.text((10, 40 + r * TH + 115), st, font=font, fill=(220, 220, 220) if st.startswith(("0", "9 C")) else (255, 220, 60))
                for c, (nm, _) in enumerate(cams):
                    im = Image.fromarray((cols[c][r].clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()).resize((TW, TH), Image.LANCZOS)
                    if r == 0:
                        ImageDraw.Draw(im).text((6, 4), nm, font=font, fill=(255, 255, 255))
                    S.paste(im, (250 + c * TW, 40 + r * TH))
            p = os.path.join(OUT, "ladder3_" + lab.split(" ")[0].replace(":", "") + ".jpg"); S.save(p, quality=88); print(p)
