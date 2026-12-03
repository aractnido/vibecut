"""Tone for song 13, per stage light (band leader 12-02: "the lights of the place mess everything ... you need to build
an index to understand what the lights are showing so you can over or undercompensate"; "a little bit like the tone of
gemini, but considering we have different quality in camera").
1. The index: _derived/check/calib/light_states_13.json (setup/light_index.py 13): the dominant light colour every
   second, measured on the Nikon.
2. Match per light: for every light colour, GoPro1 and GoPro2 are brought to the Nikon ON THE SAME SURFACE (the back
   curtain region with whoever stands in front, known in every camera from the calibrated curtain plane): colour
   balance (linear RGB gains, brightness-neutral), brightness curve (4 anchors, monotone), saturation factor.
   A camera that overdoes one light is pulled back under that light only.
3. Tone, shared: the Nikon frame of the reference moment against its Gemini panel gives one brightness curve and one
   saturation factor; colours are pulled toward the reference's dominant (cold) colour. Strength 0..1.
Static numbers per (light, camera); nothing is fitted per frame. GPU (torch).
Out: tone_13.json, tone_match_per_light.jpg, tone_ladder.jpg. Usage: <gpu python> tone_lights.py"""
import collections, json, subprocess
import numpy as np, cv2, torch, torch.nn.functional as F
from scipy.interpolate import PchipInterpolator
from PIL import Image, ImageDraw, ImageFont
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\own\13\st"; dev = "cuda"; AW, AH = 480, 270
CAMS = dict(GoPro1=(R + r"\_derived\media\GoPro1\13-Separate Ways.mp4", 0.2, "curtain_gopro1_x"), GoPro2=(R + r"\_derived\media\GoPro2\13-Separate Ways.mp4", 0.0, "curtain_gopro2_x"),
            Nikon=(R + r"\_derived\media\Nikon\13-Separate Ways.mp4", 4.617, "curtain_nikon_x"))           # file, file t - song t, curtain plane
REF_T = 98.383; QS = [0.02, 0.6, 0.9, 0.995]; PULL = 0.6; REGION = (0.0, 4.0, 0.1, 3.0)                   # curtain region: columns A..E, from the top fixtures down past the players
RECT1 = (0.17507, 3.33926, 0.15999, 0.43985)                                                             # GoPro1's approved quad in curtain units (plane_xcam.py)
LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1); luma = lambda x: (x * LW).sum(-3, keepdim=True)
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4); unlin = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=1e-8) ** (1 / 2.4) - 0.055)
PL = {p["name"]: p for p in json.load(open(R + r"\metadata\planes\13.json", encoding="utf-8"))["planes"]}
LS = {s["t"]: s for s in json.load(open(R + r"\_derived\check\calib\light_states_13.json"))["per_second"]}


def grab(path, t, w=AW, h=AH):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(h, w, 3).to(dev).permute(2, 0, 1).float() / 255


def region_mask(cam):
    P = PL[CAMS[cam][2]]; W, H = P["size"]; x0, x1, y0, y1 = REGION; pts = []; ox, oy = SRC_OFF.get(cam, (0, 0)); FW, FH = SRC_SIZE.get(cam, (W, H))
    if "H" in P:
        Hm = np.float64(P["H"]); f = lambda X, Y: Hm @ np.array([X, Y, 1.0])
    else:
        Hq = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(P["quad"])).astype(np.float64); a0, a1, b0, b1 = RECT1
        f = lambda X, Y: Hq @ np.array([(X - a0) / (a1 - a0), (Y - b0) / (b1 - b0), 1.0])
    for X, Y in [(x, y0) for x in np.linspace(x0, x1, 30)] + [(x1, y) for y in np.linspace(y0, y1, 30)] + [(x, y1) for x in np.linspace(x1, x0, 30)] + [(x0, y) for y in np.linspace(y1, y0, 30)]:
        v = f(X, Y)
        if v[2] > 1e-6:
            pts.append([(np.clip(v[0] / v[2], -2 * W, 3 * W) + ox) * AW / FW, (np.clip(v[1] / v[2], -2 * H, 3 * H) + oy) * AH / FH])
    POLY[cam] = [[round(q[0] * FW / AW, 1), round(q[1] * FH / AH, 1)] for q in pts]                        # in the pixels of the file the renderer reads
    m = np.zeros((AH, AW), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 1); return torch.from_numpy(m.astype(bool)).to(dev)


# GoPro2's plane was calibrated on the old lens-corrected copy (a 2151x1209 crop at 1075,540 of the corrected 4K frame, with brightness tweaks
# baked in); the renderer reads the RAW 4K file, so the numbers are measured there. Plane px + offset = corrected 4K px (lens distortion is
# ignored for this soft region).
SRC_OFF = dict(GoPro2=(1075, 540)); SRC_SIZE = dict(GoPro2=(3840, 2160)); POLY = {}
MASK = {c: region_mask(c) for c in CAMS}; print("curtain region, share of the frame:", {c: round(float(m.float().mean()), 2) for c, m in MASK.items()})


def measure(frames, m):
    """frames: Nx3xHxW display values, m: HxW mask -> brightness anchors, mean linear RGB, saturation"""
    px_ = frames[:, :, m]; Y = luma(px_.permute(0, 2, 1).reshape(-1, 3, 1)).flatten() if False else (px_ * LW.view(1, 3, 1)).sum(1).flatten()
    q = torch.quantile(Y[::max(1, Y.numel() // 2_000_000)], torch.tensor(QS, device=dev)).cpu().numpy(); l = lin(px_).mean((0, 2)).cpu().numpy()
    Yk = (px_ * LW.view(1, 3, 1)).sum(1, keepdim=True); return q, l, float(((px_ - Yk).abs() / (Yk + 0.05)).mean())


def curve_from(qs, qd):
    xs = np.maximum.accumulate(np.r_[0.0, qs, 1.0]) + np.arange(len(qs) + 2) * 1e-4; ys = np.maximum.accumulate(np.r_[0.0, qd, min(1.0, qd[-1] + (1 - qs[-1]) * 0.6)])
    return np.clip(PchipInterpolator(xs, ys)(np.linspace(0, 1, 65)), 0, 1)


def bright(x, curve, a):
    Y = luma(x); lut = torch.as_tensor(curve, device=dev, dtype=torch.float32); q = Y.clamp(0, 1) * (len(lut) - 1); i0 = q.floor().long().clamp(max=len(lut) - 2)
    Yn = Y + a * (lut[i0] + (lut[i0 + 1] - lut[i0]) * (q - i0) - Y); return Yn, (x - Y) * (Yn / Y.clamp(min=1e-4))


def match(x, p, m=1.0):
    """a GoPro to the Nikon under one light. p: gains, curve, sat"""
    if not p or m <= 0:
        return x
    g = torch.tensor(p["gains"], device=dev, dtype=torch.float32).view(3, 1, 1); y = unlin(lin(x) * (1 + m * (g - 1))).clamp(0, 1)
    Yn, c = bright(y, p["curve"], m); return (Yn + c * p["sat"] ** m).clamp(0, 1)


def tone(x, T, a):
    if a <= 0:
        return x
    Yn, c = bright(x, T["curve"], a); k = T["pull"] * a
    c = (1 - k) * c + k * c.norm(dim=-3, keepdim=True) * torch.tensor(T["cold"], device=dev, dtype=torch.float32).view(3, 1, 1)
    return (Yn + c * T["sat"] ** a).clamp(0, 1)


# ---- samples per light
cnt = collections.Counter(s["dominant"] for s in LS.values() if 8 <= s["t"] <= 330); CL = [k for k, n in cnt.most_common() if n >= 8]; SAMP = {}
for k in CL:
    ss = sorted([s for s in LS.values() if s["dominant"] == k and 8 <= s["t"] <= 330], key=lambda s: -s["purity"]); ss = sorted(ss[:max(8, len(ss) * 2 // 3)], key=lambda s: s["t"])
    SAMP[k] = [ss[i]["t"] + 0.5 for i in np.unique(np.linspace(0, len(ss) - 1, 14 if k == CL[0] else 10).round().astype(int))]
print("light index:", dict(cnt.most_common()), "| samples:", {k: len(v) for k, v in SAMP.items()})
FR = {k: {c: torch.stack([grab(CAMS[c][0], t + CAMS[c][1]) for t in ts]) for c in CAMS} for k, ts in SAMP.items()}
FR["all"] = {c: torch.cat([FR[k][c] for k in CL]) for c in CAMS}; PAR = {}
for k in CL + ["all"]:
    qn, ln, sn = measure(FR[k]["Nikon"], MASK["Nikon"]); PAR[k] = {}
    for c in ("GoPro1", "GoPro2"):
        q0, l0, s0 = measure(FR[k][c], MASK[c]); g = (ln / (ln @ LW.flatten().cpu().numpy())) / (l0 / (l0 @ LW.flatten().cpu().numpy())); g = np.clip(g, 0.6, 1.7)
        p = dict(gains=g.round(3).tolist(), curve=np.linspace(0, 1, 65).tolist(), sat=1.0); q1, _, _ = measure(match(FR[k][c], p), MASK[c])
        p["curve"] = curve_from(q1, qn).round(4).tolist(); _, _, s1 = measure(match(FR[k][c], p), MASK[c]); p["sat"] = round(float(np.clip(sn / max(s1, 1e-4), 0.4, 1.6)), 3)
        q2, l2, s2 = measure(match(FR[k][c], p), MASK[c]); PAR[k][c] = p
        print(f"{k:8s} {c}: gains {p['gains']}  levels {q0.round(2).tolist()} -> {q2.round(2).tolist()} (Nikon {qn.round(2).tolist()})  saturation {s0:.2f} -> {s2:.2f} (Nikon {sn:.2f}), factor {p['sat']}")
# ---- the shared tone, from the Nikon at the reference moment against its Gemini panel
gem = torch.from_numpy(np.asarray(Image.open(D + r"\gemini_ref.jpg").convert("RGB")).copy()).to(dev).permute(2, 0, 1).float() / 255
GH, GW = gem.shape[1] / 3, gem.shape[2] / 2; gpan = {c: gem[:, int(r * GH) + 2:int((r + 1) * GH) - 2, 2:int(GW) - 2] for r, c in enumerate(CAMS)}
cv_ = torch.cat([(g - luma(g)).flatten(1) for g in gpan.values()], 1).sum(1); COLD = (cv_ / cv_.norm()).cpu().numpy().round(4).tolist()
nk = grab(CAMS["Nikon"][0], REF_T + CAMS["Nikon"][1])[None]; gn = F.interpolate(gpan["Nikon"][None], size=(AH, AW), mode="area")
qa, _, _ = measure(nk, MASK["Nikon"]); qb, _, sb = measure(gn, MASK["Nikon"]); T = dict(curve=curve_from(qa, qb).round(4).tolist(), sat=1.0, pull=PULL, cold=COLD)
_, _, s1 = measure(tone(nk, T, 1.0), MASK["Nikon"]); T["sat"] = round(float(np.clip(sb / max(s1, 1e-4), 0.4, 1.3)), 3)
print(f"tone: Nikon levels {qa.round(2).tolist()} -> Gemini {qb.round(2).tolist()}; saturation factor {T['sat']}; cold colour (rgb) {COLD}; light at the reference moment: {LS[int(REF_T)]['dominant']}")
json.dump(dict(note="song 13: per-light camera match to the Nikon, then one shared tone toward the band leader's Gemini reference (tone_lights.py). match[light][camera]: linear RGB "
                    "gains (brightness-neutral), brightness curve (65 points over 0..1), saturation factor; 'all' = fallback. tone: curve, sat, pull, cold. The light of a second comes "
                    "from _derived/check/calib/light_states_13.json.", lights=CL, match=PAR, tone=T, stage_poly=POLY, sources={c: v[0] for c, v in CAMS.items()}), open(D + r"\tone_13.json", "w"), indent=1)


def graded(cam, ts, m, a, w=1280, h=720):
    x = grab(CAMS[cam][0], ts + CAMS[cam][1], w, h); k = LS.get(int(ts), {}).get("dominant"); p = (PAR.get(k) or PAR["all"]).get(cam)
    return tone(match(x, p, m), T, a)


Fn = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", s); PW, PH = 500, 281
to_im = lambda x: Image.fromarray((F.interpolate(x[None], size=(PH, PW), mode="area")[0].clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy())
# sheet A: the index at work. One moment per light: the three cameras now, then the two GoPros matched
sh = Image.new("RGB", (5 * (PW + 6), len(CL) * (PH + 6) + 44), (0, 0, 0)); dd = ImageDraw.Draw(sh)
for c, lab in enumerate(["1  GoPro1 now", "2  GoPro2 now", "3  Nikon (the reference)", "4  GoPro1 matched", "5  GoPro2 matched"]):
    dd.text((c * (PW + 6) + 8, 8), lab, font=Fn(26), fill=(255, 220, 0))
for r, k in enumerate(CL):
    ts = max([s for s in LS.values() if s["dominant"] == k and 20 <= s["t"] <= 320], key=lambda s: s["purity"])["t"] + 0.5; y = 44 + r * (PH + 6)
    for c, (cam, m) in enumerate([("GoPro1", 0), ("GoPro2", 0), ("Nikon", 0), ("GoPro1", 1), ("GoPro2", 1)]):
        sh.paste(to_im(graded(cam, ts, m, 0)), (c * (PW + 6), y))
    dd.text((8, y + PH - 30), f"{k} light  {int(ts) // 60}:{ts % 60:04.1f}", font=Fn(20), fill=(255, 255, 255))
sh.save(D + r"\tone_match_per_light.jpg", quality=92)
# sheet B: the tone on top of the match
MOM = [("chorus 1", REF_T), ("solo", 205.0)]; sh = Image.new("RGB", (5 * (PW + 6), len(MOM) * 3 * (PH + 6) + 44), (0, 0, 0)); dd = ImageDraw.Draw(sh)
for c, lab in enumerate(["1  matched, no tone", "2  a little (0.4)", "3  more (0.7)", "4  full (1.0)", "5  Gemini (chorus only)"]):
    dd.text((c * (PW + 6) + 8, 8), lab, font=Fn(26), fill=(255, 220, 0))
for mi, (nm, ts) in enumerate(MOM):
    for ci, cam in enumerate(CAMS):
        y = 44 + (mi * 3 + ci) * (PH + 6)
        for c, a in enumerate([0.0, 0.4, 0.7, 1.0]):
            sh.paste(to_im(graded(cam, ts, 1, a)), (c * (PW + 6), y))
        if mi == 0:
            sh.paste(to_im(gpan[cam]), (4 * (PW + 6), y))
        dd.text((8, y + PH - 30), f"{cam}  {nm}  ({LS[int(ts)]['dominant']} light)", font=Fn(20), fill=(255, 255, 255))
sh.save(D + r"\tone_ladder.jpg", quality=92); print("ok")
