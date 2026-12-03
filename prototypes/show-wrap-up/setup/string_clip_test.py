"""Song 13: a 5 s moving test of the new string on the Nikon (band leader 2026-12-02: "generate 5 seconds where the camera move a little
bit, to see how real looks like"). The picture is the Nikon's own 4K frames through a window that pushes in slowly with a small handheld
drift; the string (19 ray-traced bulbs, cable, the words) is composited per frame exactly as in string_frame_test2.py, so if it is
locked to the stage it stays put while the window moves. The bulbs of each string wake when its word is sung; the word shows in their light.
Usage: <gpu python> setup/string_clip_test.py [t0=36.6] [seconds=5]  -> _derived/check/own/13/rt_clip.mp4"""
import importlib.util, json, math, subprocess, sys
import numpy as np, cv2, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; A = R + "/setup/layers/assets_13"; S = A + "/string2"; O = R + "/_derived/check/own/13/"; dev = "cuda"; W, H, FPS = 2560, 1440, 30
T0 = float(sys.argv[1]) if len(sys.argv) > 1 else 36.6; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0; NF = int(DUR * FPS)
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13")
CW, CH, lin, unlin = m.CW, m.CH, m.lin, m.unlin; LAY = json.load(open(A + "/string_layout2.json")); BULBS = LAY["slots"]; POS = {int(k): v for k, v in LAY["pos"].items()}
ld = lambda n: torch.from_numpy(np.load(f"{S}/{n}.npy").astype(np.float32)).to(dev).permute(2, 0, 1)
ENV = {k: ld("env_" + k) for k in ("top", "room", "back")}; ALPHA = ENV["top"][3:4].clamp(0, 1); EMIT = {s: ld(f"emit_{s}").half() for s in BULBS}
WALL = {s: F.interpolate(ld(f"wall_{s}")[None], size=(CH, CW), mode="bilinear", align_corners=False)[0].half() for s in BULBS}
K_TOP, K_ROOM, K_BACK, G_E, G_W, CURTAIN, FLOOR, SIZE = 0.9, 0.25, 0.12, 0.32, 8.0, 0.5, 0.24, 360
FONT = ImageFont.truetype(m.FONT, SIZE); LWv = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)
PA = torch.from_numpy(np.maximum(cv2.imread(A + "/occluder_nikon_pa.png", 0), cv2.imread(A + "/occluder_nikon_mic.png", 0))).to(dev).float()[None, None] / 255
row = L.rows[1]["words"]; WT = [float(row[0]["start"]), float(row[1]["start"])]; WORDS = ["WORLDS", "APART"]          # row 1: its first two words, one per string


def gblur(x, s):
    if s < 0.3:
        return x
    k = int(s * 3) * 2 + 1; tt = torch.arange(k, device=dev) - k // 2; g = torch.exp(-tt ** 2 / (2 * s * s)); g /= g.sum(); C = x.shape[0]
    y = F.conv2d(F.pad(x[None], (k // 2, k // 2, 0, 0), mode="replicate"), g.view(1, 1, 1, k).repeat(C, 1, 1, 1), groups=C)
    return F.conv2d(F.pad(y, (0, 0, k // 2, k // 2), mode="replicate"), g.view(1, 1, k, 1).repeat(C, 1, 1, 1), groups=C)[0]


def bigblur(x, s):
    f = 1 if s < 8 else (4 if s < 50 else 8)
    return gblur(x, s) if f == 1 else F.interpolate(gblur(F.avg_pool2d(x[None], f)[0], s / f)[None], size=x.shape[1:], mode="bilinear", align_corners=False)[0]


soft = lambda x: torch.where(x <= 0.8, x, 0.8 + 0.2 * (1 - torch.exp(-(x - 0.8).clamp(min=0) / 0.2)))
LETT = []; rnd = np.random.RandomState(5); Hi = np.linalg.inv(L.Hc["Nikon"]); mic = Hi @ np.array([1812.0, 600.0, 1.0])
for wi, (word, ids) in enumerate(zip(WORDS, LAY["strings"])):
    im = Image.new("L", (CW, CH), 0); dl = ImageDraw.Draw(im); xs = [POS[i][0] for i in ids]; ys = [POS[i][1] for i in ids]; adv = [FONT.getlength(c) + 0.09 * SIZE for c in word]
    x = (min(xs) + max(xs)) / 2 - sum(adv) / 2 if wi == 0 else float(mic[0] / mic[2])
    for c, a in zip(word, adv):
        dl.text((x + a / 2, float(np.interp(x + a / 2, xs, ys)) + 160 + 0.52 * SIZE + rnd.uniform(-10, 10)), c, font=FONT, fill=255, anchor="mm"); x += a
    LETT.append(torch.from_numpy(np.asarray(im, np.float32) / 255).to(dev)[None])
yy = torch.linspace(0, 1, CH, device=dev).view(1, CH, 1); xx = torch.linspace(0, 1, CW, device=dev).view(1, 1, CW)
EDGE = ((yy / 0.10).clamp(0, 1) * ((1 - yy) / 0.14).clamp(0, 1) * (xx / 0.03).clamp(0, 1) * ((1 - xx) / 0.03).clamp(0, 1)) ** 1.5
NOISE = np.random.RandomState(13).rand(len(BULBS), 400); from ultralytics import YOLO
SEG = YOLO(m.SEGW)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{T0 + 4.617:.3f}", "-i", R + "/_derived/media/Nikon/13-Separate Ways.mp4", "-frames:v", str(NF), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, bufsize=3840 * 2160 * 3)
C = json.load(open(R + "/_derived/overnight/cams_13.json", encoding="utf-8"))
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-ss", f"{T0:.3f}", "-t", f"{DUR:.3f}", "-i", C["audio"],
                        "-map", "0:v", "-map", "1:a", "-c:v", "h264_nvenc", "-preset", "p6", "-cq", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", O + "rt_clip.mp4"], stdin=subprocess.PIPE)
with torch.inference_mode():
    for n in range(NF):
        buf = dec.stdout.read(3840 * 2160 * 3)
        if len(buf) < 3840 * 2160 * 3:
            break
        t = T0 + n / FPS; u = n / max(NF - 1, 1); e_ = u * u * (3 - 2 * u); src4k = torch.frombuffer(bytearray(buf), dtype=torch.uint8).view(2160, 3840, 3).to(dev).permute(2, 0, 1).float() / 255
        w = math.exp(math.log(3333) + (math.log(2750) - math.log(3333)) * e_); h = w * H / W                    # a slow push in ...
        cx = 1666 + (1480 - 1666) * e_ + 14 * math.sin(6.283 * 0.31 * t) + 7 * math.sin(6.283 * 0.83 * t + 1.0)  # ... with a small handheld drift
        cy = 1037 + (905 - 1037) * e_ + 10 * math.sin(6.283 * 0.27 * t + 2.0) + 5 * math.sin(6.283 * 0.71 * t + 0.4)
        x0 = min(max(cx - w / 2, 0), 3840 - w); y0 = min(max(cy - h / 2, 0), 2160 - h)
        gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, H, device=dev), torch.linspace(x0, x0 + w, W, device=dev), indexing="ij")
        x = F.grid_sample(src4k[None], torch.stack([gx / 3839 * 2 - 1, gy / 2159 * 2 - 1], -1)[None], mode="bilinear", padding_mode="border", align_corners=True)[0]
        e = ["Nikon", x0, y0, w, h, 0, 0, W, H, 0]; room, tops = L.lights(x, e)
        act = [max(0.0, min(1.0, (t - WT[k]) / 0.18)) * (1.0 if (t - WT[k]) > 0.14 or int((t - WT[k]) * 40) % 2 == 0 else 0.35) for k in range(2)]   # each word wakes with a flicker
        I = {}
        for si, ids in enumerate(LAY["strings"]):
            for j, s in enumerate(ids):
                nz = 0.90 + 0.10 * float(np.interp((t * 11) % 399, np.arange(400), NOISE[s])); on = max(0.0, min(1.0, (t - WT[si] - 0.035 * j) / 0.10))
                I[s] = (0.10 + 0.90 * on) * nz
        warm = {s: torch.tensor([1.0, 0.62 + 0.38 * min(I[s], 1), 0.32 + 0.68 * min(I[s], 1)], device=dev).view(3, 1, 1) for s in BULBS}
        fx_ = [L.pos[s][0] for s in m.SLOTS]; dflt = (room / float(room.max()) * 0.6).flatten().cpu().numpy(); cols = np.array([(tops[s].flatten().cpu().numpy() if s in tops else dflt) for s in m.SLOTS])
        field = torch.tensor(np.stack([np.interp(np.arange(CW), fx_, cols[:, c]) for c in range(3)]), device=dev, dtype=torch.float32).view(3, 1, CW)
        emit = torch.zeros(3, CH, CW, device=dev); wl = torch.zeros(3, CH, CW, device=dev)
        for s in BULBS:
            g_ = G_E * min(I[s], 1.0); emit += EMIT[s].float() * warm[s] * g_; wl += WALL[s].float() * warm[s] * g_
        string = ENV["top"][:3] * field * K_TOP + ENV["room"][:3] * room * K_ROOM + ENV["back"][:3] * field * K_BACK + emit
        cl = F.interpolate(gblur(F.avg_pool2d(wl[None], 4)[0], 14.0)[None], size=(CH, CW), mode="bilinear", align_corners=False)[0] * EDGE; tint = cl / (cl.amax(0, keepdim=True) + 1e-3)
        LA = LETT[0] * act[0] + LETT[1] * act[1]; fl0 = (LETT[0] * act[0] + LETT[1] * act[1]) * FLOOR
        lrgb = 0.86 * ((room * 0.4 + tint * 0.16 + wl * (G_W * 1.5)) * LA + fl0); can = torch.cat([string, ALPHA, emit, cl, lrgb, LA])
        M = np.array([[W / w, 0, -x0 * W / w], [0, H / h, -y0 * H / h], [0, 0, 1.0]]) @ L.Hc["Nikon"]
        cn = (M @ np.array([[0, 0, 1.0], [CW, 0, 1], [CW, CH, 1], [0, CH, 1]]).T).T; cn = cn[:, :2] / cn[:, 2:]
        bx0, by0 = max(0, int(math.floor(cn[:, 0].min()))), max(0, int(math.floor(cn[:, 1].min()))); bx1, by1 = min(W, int(math.ceil(cn[:, 0].max()))), min(H, int(math.ceil(cn[:, 1].max())))
        c0 = np.array([CW / 2, CH / 2, 1.0]); p0 = M @ c0; p1 = M @ (c0 + [1, 0, 0]); p2 = M @ (c0 + [0, 1, 0])
        sc = math.sqrt(abs(np.linalg.det(np.stack([p1[:2] / p1[2] - p0[:2] / p0[2], p2[:2] / p2[2] - p0[:2] / p0[2]])))); k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3)))))
        srcc = F.avg_pool2d(can[None], k)[0] if k > 1 else can; Mi = torch.tensor(np.linalg.inv(M @ np.diag([k, k, 1.0])), device=dev, dtype=torch.float64)
        gy2, gx2 = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5, torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
        q = Mi @ torch.stack([gx2.flatten(), gy2.flatten(), torch.ones_like(gx2).flatten()]); q = q[:2] / q[2:].clamp(min=1e-9); hh, ww = srcc.shape[1:]
        smp = F.grid_sample(srcc[None], torch.stack([q[0] / ww * 2 - 1, q[1] / hh * 2 - 1], -1).view(1, by1 - by0, bx1 - bx0, 2).float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        sm = F.interpolate(x[None], size=(720, 1280), mode="area")[0]; r = SEG((sm.clamp(0, 1) * 255).byte().permute(1, 2, 0).flip(2).cpu().numpy(), classes=[0], imgsz=1280, device=0, verbose=False, retina_masks=True)[0]
        occ = torch.zeros(1, H, W, device=dev) if r.masks is None else gblur(F.interpolate(r.masks.data.float().max(0, keepdim=True)[0][None], size=(H, W), mode="bilinear", align_corners=False)[0], 2.0).clamp(0, 1)
        g2 = torch.stack([gx / 3839 * 2 - 1, gy / 2159 * 2 - 1], -1)[None]; occ = torch.maximum(occ, F.grid_sample(PA, g2, mode="bilinear", padding_mode="zeros", align_corners=True)[0])   # the speaker and the mic, through the same window
        keep = 1 - occ; rgba = gblur(smp[:4], 0.8); kb = keep[:, by0:by1, bx0:bx1]; fl = lin(x); out = fl.clone()
        lum = (fl * LWv).sum(0, keepdim=True); fold = (lum / (bigblur(lum, 40.0) + 4e-3)).clamp(0.35, 2.4)
        out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] + smp[7:10] * CURTAIN * fold[:, by0:by1, bx0:bx1] * kb
        la_ = gblur(smp[13:14], 0.8) * kb; out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] * (1 - la_) + gblur(smp[10:13], 0.8) * fold[:, by0:by1, bx0:bx1].clamp(0.65, 1.35) * kb
        out[:, by0:by1, bx0:bx1] = out[:, by0:by1, bx0:bx1] * (1 - rgba[3:4] * kb) + rgba[:3] * kb
        B = torch.zeros(3, H, W, device=dev); B[:, by0:by1, bx0:bx1] = smp[4:7] * kb; z = max(W / w, 0.6)
        B = 0.8 * B + 0.2 * (B * LWv).sum(0, keepdim=True) * torch.tensor([1.0, 0.85, 0.65], device=dev).view(3, 1, 1)
        out = out + (0.50 * bigblur(B, 3 * z) + 0.15 * bigblur(B, 12 * z)) * keep + (0.03 * bigblur(B, 36 * z) + 0.012 * bigblur(B, 96 * z)) * (keep + 0.12 * (1 - keep))
        wgt = ((out - fl).amax(0, keepdim=True) / 0.02).clamp(0, 1); out = soft(out) * wgt + out * (1 - wgt)
        enc.stdin.write((unlin(out.clamp(0, 1)).clamp(0, 1) * 255).byte().permute(1, 2, 0).contiguous().cpu().numpy().tobytes())
        if n % 30 == 0:
            print("frame", n, "of", NF, flush=True)
enc.stdin.close(); enc.wait(); dec.kill(); print("ok", O + "rt_clip.mp4")
