"""GoPro1 lens + roll correction for every song of the venue, all on the GPU (band leader, 2026-11-30: "correct gopro1
for all songs and put it in the folder where the encoder expects the gopro1 videos").
Source: the ORIGINAL GoPro1 files (_derived/media/GoPro1src = the show's source GoPro1 folder).
Calibration: the band leader's, saved in the calibrator on 2026-11-30 13:06 (calib/gopro1_08_ORIGINAL_frame_k1-0.200_...png):
k1 -0.200, k2 0.060, rotation -2.17 deg, crop T/R/B/L 0.100/0.030/0.030/0.000 (aspect locked), brightness +0.08, blacks -0.23.
Same math as vibecut/scripts/lens_calibrator.py (build_remap, the rotation, crop_box, apply_tone on the LAB L channel), so
the result matches what he approved in the GUI; decode NVDEC (ffmpeg cuda, native frame rate), transform with torch on the
GPU, encode NVENC HEVC, audio copied from the original. Output: _derived/media/GoPro1/<same name>.mp4 (3342x1880).
Usage: py setup/gopro1_correct.py [name filter ...]   (no filter = every file)"""
import glob, json, math, os, queue, subprocess, sys, threading, time
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"D:\tmp\vibecut\scripts"]
import cv2                                                     # only for the calibrator's own matrix helpers, no decoding
import lens_calibrator as LC
import stage_text as STX

dev = "cuda"
SRC, OUT = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"_derived\media\GoPro1src"), os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"_derived\media\GoPro1")
CAL = dict(k1=-0.200, k2=0.060, angle=-2.17, crop=(0.100, 0.030, 0.030, 0.000), shadow=0.0, brightness=0.08, blacks=-0.23)
os.makedirs(OUT, exist_ok=True)


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_frames,color_range:format=duration", "-of", "json", p],
                       capture_output=True, text=True)
    j = json.loads(r.stdout); s = j["streams"][0]; a, b = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), s["r_frame_rate"], float(a) / float(b), float(j["format"]["duration"]), s.get("color_range") in ("pc", "full")


def grids(w, h):
    mx, my = LC.build_remap(w, h, CAL["k1"], CAL["k2"])
    g1 = torch.from_numpy(np.stack([mx / (w - 1) * 2 - 1, my / (h - 1) * 2 - 1], -1).astype(np.float32))[None].to(dev)
    M = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), -CAL["angle"], 1.0); Mi = cv2.invertAffineTransform(M)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    sx = Mi[0, 0] * xs + Mi[0, 1] * ys + Mi[0, 2]; sy = Mi[1, 0] * xs + Mi[1, 1] * ys + Mi[1, 2]
    g2 = torch.from_numpy(np.stack([sx / (w - 1) * 2 - 1, sy / (h - 1) * 2 - 1], -1).astype(np.float32))[None].to(dev)
    return g1, g2


# --- the calibrator's apply_tone (cv2 LAB, 8-bit L 0..255) on the GPU
_M = torch.tensor([[0.412453, 0.357580, 0.180423], [0.212671, 0.715160, 0.072169], [0.019334, 0.119193, 0.950227]], device=dev)
_Mi = torch.linalg.inv(_M); _WP = torch.tensor([0.950456, 1.0, 1.088754], device=dev).view(3, 1, 1)


def _lin(c):
    return torch.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _gam(c):
    c = c.clamp(0, 1); return torch.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def _f(t):
    return torch.where(t > 0.008856, t.clamp(min=1e-9) ** (1 / 3), 7.787 * t + 16 / 116)


def _finv(t):
    return torch.where(t > 0.206893, t ** 3, (t - 16 / 116) / 7.787)


def tone(rgb):
    if not (CAL["shadow"] or CAL["brightness"] or CAL["blacks"]):
        return rgb
    xyz = torch.einsum("ij,jhw->ihw", _M, _lin(rgb)) / _WP
    fx, fy, fz = _f(xyz[0]), _f(xyz[1]), _f(xyz[2])
    L = (116 * fy - 16) * 2.55; a = 500 * (fx - fy); b = 200 * (fy - fz)
    bl, br, sh = CAL["blacks"], CAL["brightness"], CAL["shadow"]
    if bl > 0:
        bp = bl * 60.0; L = bp + L * (255.0 - bp) / 255.0
    elif bl < 0:
        L = 255.0 * (L / 255.0).clamp(min=0) ** (1.0 + (-bl) * 1.5)
    L = (L + br * 100.0).clamp(0, 255)
    if sh > 0:
        L = (L + sh * 90.0 * ((255.0 - L) / 255.0) ** 2).clamp(0, 255)
    fy = (L / 2.55 + 16) / 116; fx = fy + a / 500; fz = fy - b / 200
    xyz = torch.stack([_finv(fx), _finv(fy), _finv(fz)]) * _WP
    return _gam(torch.einsum("ij,jhw->ihw", _Mi, xyz))


class Reader:
    """Native-rate NVDEC decode -> NV12 into pinned buffers on a thread (no frame-rate conversion)."""
    def __init__(self, path, W, H):
        self.size = W * H * 3 // 2
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-noautorotate", "-i", path,
                                   "-vf", "scale_cuda=format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=0)
        self.free, self.full = queue.Queue(), queue.Queue(4)
        for _ in range(6):
            self.free.put(torch.empty(self.size, dtype=torch.uint8).pin_memory())
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            b = self.free.get(); mv = memoryview(b.numpy()); got = 0
            while got < self.size:
                k = self.p.stdout.readinto(mv[got:])
                if not k:
                    break
                got += k
            if got < self.size:
                self.full.put(None); return
            self.full.put(b)

    def __iter__(self):
        while True:
            b = self.full.get()
            if b is None:
                return
            g = b.to(dev, non_blocking=True); torch.cuda.current_stream().synchronize(); self.free.put(b)
            yield g


def one(src):
    name = os.path.basename(src); out = os.path.join(OUT, name); tmp = out + ".video.mkv"
    if os.path.exists(out):
        print(f"skip {name} (exists)"); return
    W, H, rfr, fps, dur, full = probe(src)
    x0, y0, x1, y1 = LC.crop_box(W, H, *CAL["crop"], W / H, True)
    ow, oh = (x1 - x0) // 2 * 2, (y1 - y0) // 2 * 2
    g1, g2 = grids(W, H)
    wr = STX.NV12Writer(tmp, ow, oh, rfr, codec="hevc_nvenc", cq=19)
    n = 0; t0 = time.time(); total = int(dur * fps)
    with torch.no_grad():
        for nv in Reader(src, W, H):
            rgb = STX.nv12_to_rgb(nv.view(H * 3 // 2, W), W, H, full)
            rgb = tone(rgb)
            x = F.grid_sample(rgb[None], g1, mode="bilinear", padding_mode="zeros", align_corners=True)
            x = F.grid_sample(x, g2, mode="bilinear", padding_mode="zeros", align_corners=True)[0]
            wr.write(STX.rgb_to_nv12(x[:, y0:y0 + oh, x0:x0 + ow].clamp(0, 1).contiguous()))
            n += 1
            if n % 1500 == 0:
                print(f"  {name}: {n}/{total} frames, {n / (time.time() - t0):.1f} fps", flush=True)
    wr.close()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", src, "-map", "0:v", "-map", "1:a?", "-c", "copy", out], check=True)
    os.remove(tmp)
    print(f"ok {name}: {n} frames {ow}x{oh}, {time.time() - t0:.0f} s ({n / max(1e-6, time.time() - t0):.1f} fps)", flush=True)


if __name__ == "__main__":
    fs = sorted(glob.glob(os.path.join(SRC, "*.mp4")))
    if sys.argv[1:]:
        fs = [f for f in fs if any(k.lower() in os.path.basename(f).lower() for k in sys.argv[1:])]
    for f in fs:
        one(f)
