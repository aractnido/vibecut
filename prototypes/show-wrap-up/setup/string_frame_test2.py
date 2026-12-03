"""Song 13: test frame of the NEW string (band leader 2026-12-02: a number of bulbs that looks nice on stage, never over the band sign;
any number of letters, lit by the bulbs; nothing drawn over the microphone). 20 ray-traced bulbs (setup/string_layout2.py,
setup/render_string.py -> assets_13/string2), words painted under each string and lit by the ray-traced light of the bulbs near them.
Same linear-light composite as string_frame_test.py. The microphone and its stand (Nikon) are a hand-traced mask in front.
Usage: <gpu python> setup/string_frame_test2.py <t> LEFTWORD RIGHTWORD [--size 310]  -> _derived/check/own/13/rt2_<t>.jpg"""
import importlib.util, json, math, subprocess, sys
import numpy as np, cv2, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; A = R + "/setup/layers/assets_13"; S = A + "/string2"; O = R + "/_derived/check/own/13/"; dev = "cuda"; W, H = 2560, 1440
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")
CW, CH, lin, unlin = m.CW, m.CH, m.lin, m.unlin; LAY = json.load(open(A + "/string_layout2.json")); BULBS = LAY["slots"]; POS = {int(k): v for k, v in LAY["pos"].items()}
ld = lambda n: torch.from_numpy(np.load(f"{S}/{n}.npy").astype(np.float32)).to(dev).permute(2, 0, 1)
ENV = {k: ld("env_" + k) for k in ("top", "room", "back")}; ALPHA = ENV["top"][3:4].clamp(0, 1); EMIT = {s: ld(f"emit_{s}").half() for s in BULBS}
WALL = {s: F.interpolate(ld(f"wall_{s}")[None], size=(CH, CW), mode="bilinear", align_corners=False)[0].half() for s in BULBS}
K_TOP, K_ROOM, K_BACK, G_E, G_W = 0.9, 0.25, 0.12, float(sys.argv[sys.argv.index("--ge") + 1]) if "--ge" in sys.argv else 0.32, 8.0
CURTAIN = float(sys.argv[sys.argv.index("--curtain") + 1]) if "--curtain" in sys.argv else 0.5
SWAG = float(sys.argv[sys.argv.index("--swag") + 1]) if "--swag" in sys.argv else 0.25
FLOOR = float(sys.argv[sys.argv.index("--floor") + 1]) if "--floor" in sys.argv else 0.07   # the letters' own base level (0 = lit by the bulbs and the room only)      # how much of the bulbs' light the cloth sends back
MIC = {"Nikon": [[(1755, 695), (1770, 700), (1795, 590), (1785, 575), (1765, 580), (1763, 620)], [(1769, 638), (1781, 626), (2003, 878), (1991, 890)], [(1926, 830), (1944, 830), (1946, 1100), (1928, 1100)]]}
def fold_through(cam, Hcan):
    """The curtain's pleats as a profile along the canvas, read from that camera's song-long median picture through the letters' plane."""
    med = cv2.imread(O + f"st/fit_curtain_{cam}_med.png"); gx0, gy0 = np.meshgrid(np.arange(CW) + 0.5, np.arange(CH) + 0.5); q0 = Hcan @ np.stack([gx0.ravel(), gy0.ravel(), np.ones(CW * CH)])
    can0 = cv2.remap(med, (q0[0] / q0[2]).reshape(CH, CW).astype(np.float32), (q0[1] / q0[2]).reshape(CH, CW).astype(np.float32), cv2.INTER_LINEAR)
    pr = np.median(cv2.cvtColor(can0, cv2.COLOR_BGR2GRAY).astype(np.float32)[430:820] / 255, 0); g_ = lambda x, s_: cv2.GaussianBlur(x.reshape(1, -1), (0, 0), s_).ravel()
    lp = np.log(pr + 0.02); z_ = g_(lp, 4.0) - g_(lp, 22.0); z_ = np.clip(z_ / (1.8 * np.sqrt(g_(z_ * z_, 70.0)) + 0.01), -1, 1); z_[pr > np.percentile(pr, 96)] *= 0.3
    z_ = g_(z_, 7.0); z_ = np.clip(z_ / (np.percentile(np.abs(z_), 97) + 1e-6), -1, 1); dz_ = np.gradient(z_); dz_ = np.clip(dz_ / (np.percentile(np.abs(dz_), 97) + 1e-6), -1, 1); return np.stack([z_, dz_]).astype(np.float32)


# --pitch <deg>: test only (band leader 12-02: the right word "looks pitched forward"). The Nikon plane is tilted about the string's own line
# (canvas y 300, so the bulbs stay under the truss lights): positive = tilted BACK = the letters' feet come toward the camera. The camera is
# metadata/cameras/nikon.json (focal 3456 px, centre 1920,1080; --focal overrides). The pleat profile is re-read through the tilted plane.
arg = lambda k, d: float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
PITCH, FOCAL, YH = arg("--pitch", 0.0), arg("--focal", 3456.0), 300.0; PITCHL = arg("--pitchl", PITCH)     # --pitchl: the letters' own tilt (default = the string's)
TAG = (f"_p{PITCH:+.0f}" + (f"_l{PITCHL:+.0f}" if "--pitchl" in sys.argv else "")) if ("--pitch" in sys.argv or "--pitchl" in sys.argv) else ""; HL = L.Hc["Nikon"]
if TAG:
    def tilt(G, deg):
        K = np.array([[FOCAL, 0, 1920.0], [0, FOCAL, 1080.0], [0, 0, 1.0]]); a_, b_, t_ = (np.linalg.inv(K) @ G).T; ah = a_ / np.linalg.norm(a_)
        c_ = np.cross(ah, b_); c_ = -c_ if c_[2] > 0 else c_; d_ = math.radians(deg); b2 = b_ * math.cos(d_) + c_ * math.sin(d_) + ah * (ah @ b_) * (1 - math.cos(d_))
        G2 = K @ np.stack([a_, b2, t_ + YH * (b_ - b2)], 1); return G2 / G2[2, 2]
    base_ = L.Hc["Nikon"]; L.Hc["Nikon"] = tilt(base_, PITCH); HL = tilt(base_, PITCHL)            # the string (bulbs, cable) and the letters (with the curtain's glow) each on their own tilt
    FP_OVR = fold_through("nikon", HL)
t = float(sys.argv[1]); WORDS = sys.argv[2:4]; SIZE = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 360; FONT = ImageFont.truetype(m.FONT, SIZE)


def gblur(x, s):
    if s < 0.3:
        return x
    k = int(s * 3) * 2 + 1; tt = torch.arange(k, device=dev) - k // 2; g = torch.exp(-tt ** 2 / (2 * s * s)); g /= g.sum(); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="replicate"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="replicate"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def bigblur(x, s):
    f = 1 if s < 8 else (4 if s < 50 else 8)
    if f == 1:
        return gblur(x, s)
    return F.interpolate(gblur(F.avg_pool2d(x[None], f)[0], s / f)[None], size=x.shape[1:], mode="bilinear", align_corners=False)[0]


soft = lambda x: torch.where(x <= 0.8, x, 0.8 + 0.2 * (1 - torch.exp(-(x - 0.8).clamp(min=0) / 0.2)))
# the words: painted under each string, centred on it
FULL = "--full" in sys.argv        # --full: GoPro1's whole picture straight from its media file (no cut framing, no colour match): to judge the planes
CAM = "GoPro1" if FULL else L.frames[int(round(t * 30)) - L.f0][0][0]; SAVED = "--saved" in sys.argv; HLN = HL
KB, KL = (sys.argv[sys.argv.index("--kinds") + 1].split(",") if "--kinds" in sys.argv else ["bulbs", "letters"])     # which saved plane carries the string / the letters
if SAVED:      # metadata/planes/13.json string13_<cam>_bulbs / _letters (setup/curtain_planes_13/string_planes.py): the string and the letters on their own planes, in every camera
    PLs = {p_["name"]: p_ for p_ in json.load(open(R + "/metadata/planes/13.json", encoding="utf-8"))["planes"]}; Sp_ = np.array([[1 / m.PXL, 0, -m.PADX / m.PXL], [0, 1 / m.SH, -m.PADY / m.SH], [0, 0, 1.0]])
    off = lambda c: np.array([[1, 0, m.CAM_OFF.get(c, (0.0, 0.0))[0]], [0, 1, m.CAM_OFF.get(c, (0.0, 0.0))[1]], [0, 0, 1.0]]); hc = lambda c, kind: off(c) @ np.float64(PLs[f"string13_{c.lower()}_{kind}"]["H"]) @ Sp_
    for c in ("Nikon", "GoPro1", "GoPro2"):
        L.Hc[c] = hc(c, KB)
    HLN = hc("Nikon", "letters"); HL = hc(CAM, KL); TAG = "_" + CAM.lower() + "_saved" + ("_full" if FULL else "") + ("" if (KB, KL) == ("bulbs", "letters") else f"_{KB}_{KL}"); FP_OVR = fold_through(CAM.lower(), np.linalg.inv(off(CAM)) @ HL)
letters = Image.new("L", (CW, CH), 0); dl = ImageDraw.Draw(letters); rnd = np.random.RandomState(5)
for word, ids in zip(WORDS, LAY["strings"]):
    xs = [POS[i][0] for i in ids]; ys = [POS[i][1] for i in ids]; adv = [FONT.getlength(c) + 0.09 * SIZE for c in word]; x = (min(xs) + max(xs)) / 2 - sum(adv) / 2
    if ids is LAY["strings"][1]:                           # the right word starts just right of the microphone (band leader 12-02), not centred
        x = float((np.linalg.inv(HLN) @ np.array([1812.0, 600.0, 1.0]))[0] / (np.linalg.inv(HLN) @ np.array([1812.0, 600.0, 1.0]))[2])    # measured in the Nikon; the same place on the canvas for every camera
    for c, a in zip(word, adv):
        line = ys[0] + (ys[-1] - ys[0]) * (x + a / 2 - xs[0]) / (xs[-1] - xs[0]); sw = float(np.interp(x + a / 2, xs, ys))    # a straight baseline along the string, with only a little of
        yb = line + SWAG * (sw - line) + 185 + 0.52 * SIZE + rnd.uniform(-6, 6)                         # the cable's swag (the full swag kicked the last letter up at the tie-off)
        dl.text((x + a / 2, yb), c, font=FONT, fill=255, anchor="mm"); x += a
LA = torch.from_numpy(np.asarray(letters, np.float32) / 255).to(dev)[None]
# the letters bend with the curtain's pleats (setup/fold_profile_13.py): sideways by the pleat's slope, up and down by its height; the string stays straight
AX = float(sys.argv[sys.argv.index("--ax") + 1]) if "--ax" in sys.argv else 12.0; AY = float(sys.argv[sys.argv.index("--ay") + 1]) if "--ay" in sys.argv else 8.0
FP = torch.from_numpy(FP_OVR if TAG else np.load(A + "/fold_profile_nikon.npy")).to(dev)
gy_, gx_ = torch.meshgrid(torch.linspace(-1, 1, CH, device=dev), torch.linspace(-1, 1, CW, device=dev), indexing="ij")
LA = F.grid_sample(LA[None], torch.stack([gx_ - 2 * AX * FP[1][None, :] / CW, gy_ - 2 * AY * FP[0][None, :] / CH], -1)[None], mode="bilinear", padding_mode="zeros", align_corners=True)[0]
with torch.inference_mode():
    n = int(round(t * 30)) - L.f0; e = L.frames[n][0]; cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", R + "/_derived/ReviewCine-nolyrics/13-Separate Ways.mp4", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if FULL:
        e = ["GoPro1", 0.0, 0.0, 3342.0, 1880.0, 0, 0, W, H, -1]; cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t + 0.2:.3f}", "-i", R + "/_derived/media/GoPro1/13-Separate Ways.mp4", "-frames:v", "1", "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    x = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(H, W, 3).to(dev).permute(2, 0, 1).float() / 255
    room, tops = L.lights(x, e); rs = np.random.RandomState(3); I = {s: float(0.92 + 0.12 * rs.rand()) for s in BULBS}
    warm = {s: torch.tensor([1.0, 0.62 + 0.38 * min(I[s], 1), 0.32 + 0.68 * min(I[s], 1)], device=dev).view(3, 1, 1) for s in BULBS}; gain = {s: G_E * min(I[s], 1.0) for s in BULBS}
    fx_ = [L.pos[s][0] for s in m.SLOTS]; dflt = (room / float(room.max()) * 0.6).flatten().cpu().numpy(); cols = np.array([(tops[s].flatten().cpu().numpy() if s in tops else dflt) for s in m.SLOTS])
    field = torch.tensor(np.stack([np.interp(np.arange(CW), fx_, cols[:, c]) for c in range(3)]), device=dev, dtype=torch.float32).view(3, 1, CW)
    emit = torch.zeros(3, CH, CW, device=dev); wl = torch.zeros(3, CH, CW, device=dev)
    for s in BULBS:
        emit += EMIT[s].float() * warm[s] * gain[s]; wl += WALL[s].float() * warm[s] * gain[s]
    string = ENV["top"][:3] * field * K_TOP + ENV["room"][:3] * room * K_ROOM + ENV["back"][:3] * field * K_BACK + emit
    # the bulbs' light on the curtain behind (band leader: "see how light reflects in curtain too"; without it a bulb has nothing tying it to the
    # wall and floats): the ray-traced light on the surface behind, spread wider because the curtain hangs further back than that surface,
    # faded out before the canvas' edges; in the picture it is multiplied by the cloth's own folds read from the frame.
    yy = torch.linspace(0, 1, CH, device=dev).view(1, CH, 1); xx = torch.linspace(0, 1, CW, device=dev).view(1, 1, CW)
    edge = ((yy / 0.10).clamp(0, 1) * ((1 - yy) / 0.14).clamp(0, 1) * (xx / 0.03).clamp(0, 1) * ((1 - xx) / 0.03).clamp(0, 1)) ** 1.5
    cl = F.interpolate(gblur(F.avg_pool2d(wl[None], 4)[0], 14.0)[None], size=(CH, CW), mode="bilinear", align_corners=False)[0] * edge
    tint = cl / (cl.amax(0, keepdim=True) + 1e-3)                                           # the colour of the bulbs nearest each spot
    lrgb = 0.86 * (room * 0.4 + tint * 0.16 + FLOOR + wl * (G_W * 1.5)) * LA               # the paint: the bulbs' ray-traced light, their colour, a little room light
    can = torch.cat([string, ALPHA, emit, cl, lrgb, LA])            # the string, its own light, the curtain's share, and the letters apart (they follow the cloth's folds)
    M = np.array([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h], [0, 0, 1.0]]) @ L.Hc[cam]
    cn = (M @ np.array([[0, 0, 1.0], [CW, 0, 1], [CW, CH, 1], [0, CH, 1]]).T).T; cn = cn[:, :2] / cn[:, 2:]
    bx0, by0 = max(int(ox), int(math.floor(cn[:, 0].min()))), max(int(oy), int(math.floor(cn[:, 1].min()))); bx1, by1 = min(int(ox + ow), int(math.ceil(cn[:, 0].max()))), min(int(oy + oh), int(math.ceil(cn[:, 1].max())))
    c0 = np.array([CW / 2, CH / 2, 1.0]); p0 = M @ c0; p1 = M @ (c0 + [1, 0, 0]); p2 = M @ (c0 + [0, 1, 0])
    sc = math.sqrt(abs(np.linalg.det(np.stack([p1[:2] / p1[2] - p0[:2] / p0[2], p2[:2] / p2[2] - p0[:2] / p0[2]])))); k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3)))))
    src = F.avg_pool2d(can[None], k)[0] if k > 1 else can; Mi = torch.tensor(np.linalg.inv(M @ np.diag([k, k, 1.0])), device=dev, dtype=torch.float64)
    gy, gx = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5, torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
    q = Mi @ torch.stack([gx.flatten(), gy.flatten(), torch.ones_like(gx).flatten()]); q = q[:2] / q[2:].clamp(min=1e-9); hh, ww = src.shape[1:]
    smp = F.grid_sample(src[None], torch.stack([q[0] / ww * 2 - 1, q[1] / hh * 2 - 1], -1).view(1, by1 - by0, bx1 - bx0, 2).float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0]
    if SAVED or (TAG and cam == "Nikon" and PITCHL != PITCH):           # the letters and the curtain's glow through their own plane
        Mi2 = torch.tensor(np.linalg.inv(M @ np.linalg.inv(L.Hc[cam]) @ HL @ np.diag([k, k, 1.0])), device=dev, dtype=torch.float64)
        q2 = Mi2 @ torch.stack([gx.flatten(), gy.flatten(), torch.ones_like(gx).flatten()]); q2 = q2[:2] / q2[2:].clamp(min=1e-9)
        smp2 = F.grid_sample(src[None], torch.stack([q2[0] / ww * 2 - 1, q2[1] / hh * 2 - 1], -1).view(1, by1 - by0, bx1 - bx0, 2).float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        smp = torch.cat([smp[:7], smp2[7:]])
    ppl = L.people(x); fx = L.fixed(e); occ = ppl if fx is None else torch.maximum(ppl, fx)
    if cam == "Nikon":                                       # the hanging PA speaker, cut out of the depth map (the hand-drawn shape missed its lower lip)
        pa = torch.from_numpy(np.maximum(cv2.imread(A + "/occluder_nikon_pa.png", 0), cv2.imread(A + "/occluder_nikon_mic.png", 0))).to(dev).float()[None, None] / 255   # speaker (depth) + mic and stand (SAM)
        pc = pa[:, :, max(0, int(y0)):int(y0 + h), max(0, int(x0)):int(x0 + w)]; pm = torch.zeros(1, H, W, device=dev)
        pm[:, int(oy):int(oy + oh), int(ox):int(ox + ow)] = F.interpolate(pc, size=(int(oh), int(ow)), mode="bilinear", align_corners=False)[0]
        occ = torch.maximum(occ, pm)
    keep = 1 - occ; rgba = gblur(smp[:4], 0.8); kb = keep[:, by0:by1, bx0:bx1]; fl = lin(x); out = fl.clone()
    lum = (fl * torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)).sum(0, keepdim=True); fold = (lum / (bigblur(lum, 40.0) + 4e-3)).clamp(0.35, 2.4)   # the cloth's folds
    out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] + smp[7:10] * CURTAIN * fold[:, by0:by1, bx0:bx1] * kb
    fl_ = fold[:, by0:by1, bx0:bx1].clamp(0.65, 1.35); la_ = gblur(smp[13:14], 0.8) * kb                       # paint on the cloth: darker in the troughs, brighter on the ridges
    out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] * (1 - la_) + gblur(smp[10:13], 0.8) * fl_ * kb
    out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] * (1 - rgba[3:4] * kb) + rgba[:3] * kb
    B = torch.zeros(3, H, W, device=dev); B[:, by0:by1, bx0:bx1] = smp[4:7] * kb; z = max(ow / w, 0.6)
    # a 5-7 W bulb under 100 W stage fixtures (outside review 12-02): a tight halo, very little haze glow, and the glow leans to warm white
    B = 0.8 * B + 0.2 * (B * torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)).sum(0, keepdim=True) * torch.tensor([1.0, 0.85, 0.65], device=dev).view(3, 1, 1)
    out = out + (0.50 * bigblur(B, 3 * z) + 0.15 * bigblur(B, 12 * z)) * keep + (0.03 * bigblur(B, 36 * z) + 0.012 * bigblur(B, 96 * z)) * (keep + 0.12 * (1 - keep))
    wgt = ((out - fl).amax(0, keepdim=True) / 0.02).clamp(0, 1); out = soft(out) * wgt + out * (1 - wgt)
    im = Image.fromarray((unlin(out.clamp(0, 1)).clamp(0, 1) * 255).byte().permute(1, 2, 0).cpu().numpy()); im.save(O + f"rt2_{t:.1f}{TAG}.jpg", quality=94)
    im.crop((0, 0, min(W, 2000), 620)).save(O + f"rt2_{t:.1f}{TAG}_crop.jpg", quality=92); print("ok", cam, (bx0, by0, bx1, by1), "pool", k)
