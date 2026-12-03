"""Sample sheet: the Nikon a little less crisp, to sit closer to the GoPros (band leader 12-02). Same song moment
(98.383 s) on the Nikon and GoPro1, through the renderer's own crop (ref_look_render.crop) at the output size, then
1:1 windows. Softening = a floor on crispness: blur is added only where the Nikon shot is crisper than T output pixels
(sigma_add = sqrt(T^2 - (0.55 * scale)^2), scale = output px per source px), so wide shots (downscaled, the crispest)
get the most and tight shots (already enlarged) little or none. GPU (torch). Usage: <gpu python> soften_sheet.py"""
import json, math, sys
import numpy as np, torch
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import ref_look as LK
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; OW, OH = 2560, 1440; WW, WH = 640, 420; NATIVE = 0.55
P = json.load(open(R + r"\_derived\check\director\13-plan.json", encoding="utf-8"))
first = lambda cam, fr: next(s["rect_start_px"] for s in P["shots"] if s["camera"] == cam and s["framing"] == fr and not s.get("panels"))
load = lambda n: torch.from_numpy(np.asarray(Image.open(D + rf"\at_{n}.png").convert("RGB"))).to("cuda").permute(2, 0, 1).float() / 255
NK, G1 = load("nikon"), load("gopro1"); GUITAR = dict(nikon=(1500, 1250), gopro1=(1760, 1090))        # the guitarist's chest in each full frame


def shot(img, rect, T, who):
    x0, y0, x1, y1 = rect; w = x1 - x0; h = w * OH / OW; y0 = (y0 + y1) / 2 - h / 2; z = OW / w
    x = RL.crop(img, x0, y0, w, h, OW, OH); s = math.sqrt(max(0.0, T * T - (NATIVE * z) ** 2)) if T else 0.0
    x = LK.gblur(x, s) if s > 0.05 else x
    cx = int(np.clip((GUITAR[who][0] - x0) / w * OW - WW / 2, 0, OW - WW)); cy = int(np.clip((GUITAR[who][1] - y0) / h * OH - WH / 2, 0, OH - WH))
    win = x[:, cy:cy + WH, cx:cx + WW]; y = (win * torch.tensor([0.2126, 0.7152, 0.0722], device="cuda").view(3, 1, 1)).sum(0)
    lap = (4 * y[1:-1, 1:-1] - y[:-2, 1:-1] - y[2:, 1:-1] - y[1:-1, :-2] - y[1:-1, 2:]).var().item() * 1e4
    return Image.fromarray((win.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()), z, s, lap


ROWS = [("wide shot", first("Nikon", "BAND_WIDE_FRONT"), first("GoPro1", "BAND_WIDE_SIDE")),
        ("medium shot", first("Nikon", "GUITAR_MEDIUM_FRONT"), first("GoPro1", "GUITAR_KEYS_SIDE"))]
TS = [float(v) for v in sys.argv[1:]] or [0.72]
COLS = [("1  Nikon now", 0.0)] + [((f"1.5  in between" if len(TS) == 1 else f"{chr(97 + i)}  between ({t})"), t) for i, t in enumerate(TS)] + [("2  a little softer", 1.0)]
F = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", s); sh = Image.new("RGB", (WW * len(COLS) + 10 * (len(COLS) - 1), (WH + 44) * 2 + 10), (0, 0, 0)); dd = ImageDraw.Draw(sh)
for r, (nm, rn, rg) in enumerate(ROWS):
    for c, (lab, T) in enumerate(COLS):
        im, z, s, lap = shot(G1, rg, 0.0, "gopro1") if T is None else shot(NK, rn, T, "nikon")
        x, y = 10 * c + WW * c, (WH + 44) * r; sh.paste(im, (x, y + 40)); dd.text((x + 6, y + 6), f"{lab}  ({nm})", font=F(24), fill=(255, 220, 0))
        print(f"{nm:12s} {lab:28s} scale {z:.2f}  added blur {s:.2f} px  detail {lap:.2f}")
sh.save(D + r"\soften_nikon_between.jpg", quality=95); print("ok")
