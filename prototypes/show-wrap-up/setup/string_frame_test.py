"""Song 13: test frames of the ray-traced string, composited the new way (after an outside review, 2026-12-02), before it goes into
the layer. The string is the Blender scene of setup/render_string.py (one light layer per bulb). Everything is LINEAR light and keeps
its full range until the last step:
  string  = env_top x (the real fixtures' colours along the truss) + env_room x room + env_back x fixtures + sum_k I_k warm(I_k) emit_k
  letters = paint x (room + sum_k I_k warm(I_k) wall_k)     the ray-traced light on a white surface, so any word is lit correctly
  warp to the frame (same geometry as the layer), 0.8 px blur to match the cameras, alpha-over in linear light
  glow    = the lit part alone, warped, blurred at four sizes IN THE PICTURE (haze + lens), tight sizes hidden by what stands in front,
            a little of the wide ones passes over it
  roll-off only where light was added (the footage itself is untouched), then encode.
Usage: <gpu python> setup/string_frame_test.py t1 t2 ...   -> _derived/check/own/13/rt_<t>.jpg and rt_sheet.jpg"""
import importlib.util, json, math, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image
R = "$VIBECUT_SHOW_ROOT"; A = R + "/setup/layers/assets_13"; S = A + "/string"; O = R + "/_derived/check/own/13/"; dev = "cuda"; W, H = 2560, 1440
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")
CW, CH, SLOTS = m.CW, m.CH, m.SLOTS; lin, unlin = m.lin, m.unlin
ld = lambda n: torch.from_numpy(np.load(f"{S}/{n}.npy").astype(np.float32)).to(dev).permute(2, 0, 1)
ENV = {k: ld("env_" + k) for k in ("top", "room", "back")}; ALPHA = ENV["top"][3:4].clamp(0, 1); EMIT = {s: ld(f"emit_{s}") for s in SLOTS}
WALL = {s: F.interpolate(ld(f"wall_{s}")[None], size=(CH, CW), mode="bilinear", align_corners=False)[0] for s in SLOTS}
K_TOP, K_ROOM, K_BACK, G_E, G_W = 0.9, 0.25, 0.12, 0.42, float(sys.argv[sys.argv.index("--gw") + 1]) if "--gw" in sys.argv else 1.0
print("ranges: env_top max %.2f, emit max %.1f p99.9 %.2f, wall max %.3f" % (float(ENV["top"][:3].max()), float(EMIT[0].max()), float(torch.quantile(EMIT[0].flatten()[::7], 0.999)), float(WALL[0].max())))


def gblur(x, s):
    if s < 0.3:
        return x
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum(); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="replicate"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="replicate"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def bigblur(x, s):                                           # a wide blur on a smaller copy
    f = 1 if s < 8 else (4 if s < 50 else 8)
    if f == 1:
        return gblur(x, s)
    y = gblur(F.avg_pool2d(x[None], f)[0], s / f); return F.interpolate(y[None], size=x.shape[1:], mode="bilinear", align_corners=False)[0]


soft = lambda x: torch.where(x <= 0.8, x, 0.8 + 0.2 * (1 - torch.exp(-(x - 0.8).clamp(min=0) / 0.2)))


def frame(t):
    n = int(round(t * 30)) - L.f0; e = L.frames[n][0]; cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", R + "/_derived/ReviewCine-nolyrics/13-Separate Ways.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(H, W, 3).to(dev).permute(2, 0, 1).float() / 255
    I, LT = L.state(round(t * 30) / 30); room, tops = L.lights(x, e); warm = {s: torch.tensor([1.0, 0.62 + 0.38 * min(I[s], 1), 0.32 + 0.68 * min(I[s], 1)], device=dev).view(3, 1, 1) for s in SLOTS}
    gain = {s: G_E * min(I[s], 1.0) + 0.33 * max(0.0, min(I[s], 2.4) - 1.0) for s in SLOTS}
    xs = [L.pos[s][0] for s in SLOTS]; dflt = (room / float(room.max()) * 0.6).flatten().cpu().numpy(); cols = np.array([(tops[s].flatten().cpu().numpy() if s in tops else dflt) for s in SLOTS])
    field = torch.tensor(np.stack([np.interp(np.arange(CW), xs, cols[:, c]) for c in range(3)]), device=dev, dtype=torch.float32).view(3, 1, CW)   # the fixtures' colour along the truss
    emit = sum(EMIT[s] * warm[s] * gain[s] for s in SLOTS if gain[s] > 0) if any(g > 0 for g in gain.values()) else torch.zeros(3, CH, CW, device=dev)
    string = ENV["top"][:3] * field * K_TOP + ENV["room"][:3] * room * K_ROOM + ENV["back"][:3] * field * K_BACK + emit
    lrgb = torch.zeros(3, CH, CW, device=dev); la_ = torch.zeros(1, CH, CW, device=dev)
    for s, (c, a) in LT.items():                             # the letters: paint in the ray-traced light of every lit bulb
        lx, ly, lm = L._glyph(s, c); sl = (slice(None), slice(ly, ly + 420), slice(lx, lx + 420))
        irr = room * 0.5 + sum(WALL[k][sl] * warm[k] * gain[k] for k in SLOTS if gain[k] > 0) * G_W + 0.34 * min(I[s], 1.0)
        la = lm * a; lrgb[sl] = lrgb[sl] * (1 - la) + 0.86 * irr * la; la_[sl] = la_[sl] * (1 - la) + la
    can = torch.cat([lrgb * (1 - ALPHA) + string, la_ * (1 - ALPHA) + ALPHA, emit])               # letters behind the string; premultiplied, linear
    M = np.array([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h], [0, 0, 1.0]]) @ L.Hc[cam]
    cn = (M @ np.array([[0, 0, 1.0], [CW, 0, 1], [CW, CH, 1], [0, CH, 1]]).T).T; cn = cn[:, :2] / cn[:, 2:]
    bx0, by0 = max(int(ox), int(math.floor(cn[:, 0].min()))), max(int(oy), int(math.floor(cn[:, 1].min()))); bx1, by1 = min(int(ox + ow), int(math.ceil(cn[:, 0].max()))), min(int(oy + oh), int(math.ceil(cn[:, 1].max())))
    c0 = np.array([CW / 2, CH / 2, 1.0]); p0 = M @ c0; p1 = M @ (c0 + [1, 0, 0]); p2 = M @ (c0 + [0, 1, 0])
    sc = math.sqrt(abs(np.linalg.det(np.stack([p1[:2] / p1[2] - p0[:2] / p0[2], p2[:2] / p2[2] - p0[:2] / p0[2]])))); k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3)))))
    src = F.avg_pool2d(can[None], k)[0] if k > 1 else can; Mi = torch.tensor(np.linalg.inv(M @ np.diag([k, k, 1.0])), device=dev, dtype=torch.float64)
    gy, gx = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5, torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
    q = Mi @ torch.stack([gx.flatten(), gy.flatten(), torch.ones_like(gx).flatten()]); q = q[:2] / q[2:].clamp(min=1e-9); hh, ww = src.shape[1:]
    smp = F.grid_sample(src[None], torch.stack([q[0] / ww * 2 - 1, q[1] / hh * 2 - 1], -1).view(1, by1 - by0, bx1 - bx0, 2).float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0]
    ppl = L.people(x); fx = L.fixed(e); occ = ppl if fx is None else torch.maximum(ppl, fx); keep = 1 - occ
    rgba = gblur(smp[:4], 0.8); kb = keep[:, by0:by1, bx0:bx1]; fl = lin(x); out = fl.clone()
    out[:, by0:by1, bx0:bx1] = fl[:, by0:by1, bx0:bx1] * (1 - rgba[3:4] * kb) + rgba[:3] * kb
    B = torch.zeros(3, H, W, device=dev); B[:, by0:by1, bx0:bx1] = smp[4:7] * kb; z = (ow / w) * 1.0                                   # the lit part alone, in the picture
    tight = 0.50 * bigblur(B, 3 * max(z, 0.6)) + 0.25 * bigblur(B, 12 * max(z, 0.6)); wide = 0.10 * bigblur(B, 36 * max(z, 0.6)) + 0.04 * bigblur(B, 96 * max(z, 0.6))
    out = out + tight * keep + wide * (keep + 0.12 * (1 - keep))
    wgt = ((out - fl).amax(0, keepdim=True) / 0.02).clamp(0, 1); out = soft(out) * wgt + out * (1 - wgt)
    return unlin(out.clamp(0, 1)), (bx0, by0, bx1, by1), I


ts = [float(v) for v in sys.argv[1:] if v.replace(".", "").isdigit()]; crops = []
with torch.inference_mode():
    for t in ts:
        y, bb, I = frame(t); im = Image.fromarray((y.clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()); im.save(O + f"rt_{t:.1f}.jpg", quality=94)
        x0, y0, x1, y1 = bb; cw = min(1800, x1 - x0); c = im.crop((x0, max(0, y0 - 10), x0 + cw, min(H, max(0, y0 - 10) + 620))); crops.append(c); print(t, bb, {s: round(v, 2) for s, v in I.items()})
sh = Image.new("RGB", (1800, 620 * len(crops)))
for i, c in enumerate(crops):
    sh.paste(c, (0, 620 * i))
sh.save(O + "rt_sheet.jpg", quality=92); print("ok")
