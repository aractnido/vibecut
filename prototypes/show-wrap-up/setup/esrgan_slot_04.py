"""1:08 slot of 04 (shots 20-21, 66.62-68.95, the guitarist face-on, GoPro2 vertical 9:16 at 3.16x): the same crop upscaled two
ways for comparison, on the GPU: bilinear (as rendered now) vs Real-ESRGAN x4plus (spandrel, fp16) on the lens-corrected crop
at its native resolution, then down to 810x1440. Writes a side-by-side clip with the song audio and a stills sheet.
Usage: python esrgan_slot_04.py"""
import glob, math, subprocess
import numpy as np, torch, torch.nn.functional as F, spandrel
from PIL import Image, ImageDraw, ImageFont
dev = "cuda"; R = r"$VIBECUT_SHOW_ROOT"; O = R + r"\_derived\check\concept04"
SRC = R + r"\_derived\media\GoPro2\04-When I Come Around.mp4"
AUDIO = glob.glob(r"$VIBECUT_ARCHIVE\Audio\04-*.flac")[0]
T0, T1, RECT = 66.62, 68.95, [1664, 905, 1920, 1361]
W, H, FPS, PW, PH = 3840, 2160, 30, 810, 1440
L = dict(k1=-0.210, k2=0.140, rot=0.26)


def fwd(qx, qy):
    cx, cy = W / 2.0, H / 2.0; th = math.radians(-L["rot"]); dx, dy = qx - cx, qy - cy; c, s = math.cos(th), math.sin(th)
    px, py_ = c * dx - s * dy + cx, s * dx + c * dy + cy; nx, ny = (px - cx) / cx, (py_ - cy) / cy; r2 = nx * nx + ny * ny
    f = 1 + L["k1"] * r2 + L["k2"] * r2 * r2
    return nx * f * cx + cx, ny * f * cy + cy


def inv(sx, sy):
    qx, qy = sx, sy
    for _ in range(30):
        fx, fy = fwd(qx, qy); qx, qy = qx + (sx - fx), qy + (sy - fy)
    return qx, qy


cy_ = (RECT[1] + RECT[3]) / 2
lx, _ = inv(RECT[0], cy_); rx, _ = inv(RECT[2], cy_); qx, qy = inv((RECT[0] + RECT[2]) / 2, cy_)
cw = rx - lx; ch = cw * (RECT[3] - RECT[1]) / (RECT[2] - RECT[0]); x0, y0 = qx - cw / 2, qy - ch / 2


def crop(img, ow, oh):
    gy, gx = torch.meshgrid(torch.linspace(y0, y0 + ch, oh, device=dev), torch.linspace(x0, x0 + cw, ow, device=dev), indexing="ij")
    sx, sy = fwd(gx, gy); g = torch.stack([sx / (W - 1) * 2 - 1, sy / (H - 1) * 2 - 1], -1)[None]
    return F.grid_sample(img[None], g, mode="bicubic", padding_mode="border", align_corners=True)[0].clamp(0, 1)


model = spandrel.ModelLoader().load_from_file(R + r"\_derived\models\RealESRGAN_x4plus.pth").model.to(dev).eval().half()
n = int(round((T1 - T0) * FPS))
raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{T0:.3f}", "-i", SRC, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True).stdout
nat_w, nat_h = int(round(cw)), int(round(ch))
print(f"crop {cw:.0f}x{ch:.0f} source px -> {PW}x{PH} ({PH / ch:.2f}x); {n} frames")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{2 * PW + 40}x{PH}", "-r", "30", "-i", "-",
                        "-ss", f"{T0:.3f}", "-t", f"{T1 - T0:.3f}", "-i", AUDIO, "-map", "0:v", "-map", "1:a", "-c:v", "hevc_nvenc", "-cq", "18",
                        "-c:a", "aac", "-shortest", O + r"\esrgan_0108_compare.mp4"], stdin=subprocess.PIPE)
stills = []
with torch.no_grad():
    for k in range(n):
        img = torch.frombuffer(bytearray(raw[k * W * H * 3:(k + 1) * W * H * 3]), dtype=torch.uint8).to(dev).view(H, W, 3).permute(2, 0, 1).float() / 255
        a = crop(img, PW, PH)                                                     # as rendered: straight upscale
        nat = crop(img, nat_w, nat_h)                                             # native-resolution crop
        sr = model(nat[None].half()).float()[0].clamp(0, 1)                       # x4
        b = F.interpolate(sr[None], size=(PH, PW), mode="area")[0]
        fr = torch.zeros(3, PH, 2 * PW + 40, device=dev); fr[:, :, :PW] = a; fr[:, :, PW + 40:] = b
        buf = (fr * 255 + 0.5).byte().permute(1, 2, 0).contiguous().cpu().numpy(); enc.stdin.write(buf.tobytes())
        if k in (5, n // 2):
            stills.append(Image.fromarray(buf))
enc.stdin.close(); enc.wait()
S = Image.new("RGB", (stills[0].width, stills[0].height * 2 + 20), (16, 16, 16))
for i, im in enumerate(stills):
    S.paste(im, (0, i * (im.height + 20)))
d = ImageDraw.Draw(S); f = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 48)
for i in range(2):
    d.text((20, i * (PH + 20) + 20), "now (straight upscale)", font=f, fill=(255, 230, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((PW + 60, i * (PH + 20) + 20), "Real-ESRGAN x4plus", font=f, fill=(255, 230, 0), stroke_width=3, stroke_fill=(0, 0, 0))
S.save(O + r"\esrgan_0108_compare.jpg", quality=92); print("ok")
