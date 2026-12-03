"""Grain in OUR render, measured exactly like the official's (setup/ref_grain_shots.py): the 4:3 picture scaled to the
official's 1380 px width, residual = Y - gblur(Y, 1.2) in flat areas (low gradient, luma 0.12-0.75), robust sigma in
8-bit code values, on new frames only. Usage: py -3.12 grain_out.py file.mp4 t0 t1 [t0 t1 ...]  (times in the file)
GPU: NVDEC -> scale_cuda to 1380x1035 -> CUDA math."""
import subprocess, sys
import numpy as np, torch, torch.nn.functional as F
dev = "cuda"


def gb(x, s):
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    x = F.conv2d(F.pad(x, (k // 2, k // 2, 0, 0), mode="reflect"), g.view(1, 1, 1, k))
    return F.conv2d(F.pad(x, (0, 0, k // 2, k // 2), mode="reflect"), g.view(1, 1, k, 1))


def measure(path, t0, t1, W=1380, H=1035):
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-ss", str(t0), "-t", str(t1 - t0),
                        "-i", path, "-vf", "crop=1920:1440:320:0,scale_cuda=w=%d:h=%d:format=nv12,hwdownload,format=nv12" % (W, H),
                        "-f", "rawvideo", "-"], capture_output=True)
    buf = np.frombuffer(p.stdout, np.uint8)
    n = len(buf) // (W * H * 3 // 2)
    vals, prev = [], None
    for i in range(n):
        Y = torch.from_numpy(buf[i * W * H * 3 // 2: i * W * H * 3 // 2 + W * H].reshape(H, W).copy()).to(dev).float()
        if prev is not None and float((Y - prev).abs().mean()) < 0.3:     # held frame
            continue
        prev = Y
        Y = ((Y - 16) / 219).clamp(0, 1)[None, None][..., 8:-8, 8:-8]      # limited range -> 0..1
        r = Y - gb(Y, 1.2); sm = gb(Y, 3.0)
        gx = sm[..., :, 2:] - sm[..., :, :-2]; gy = sm[..., 2:, :] - sm[..., :-2, :]
        grad = torch.sqrt(F.pad(gx, (1, 1, 0, 0)) ** 2 + F.pad(gy, (0, 0, 1, 1)) ** 2)
        m = (grad < 0.012) & (sm > 0.12) & (sm < 0.75)
        if int(m.sum()) < 4000:
            continue
        v = r[m]; vals.append(1.4826 * float((v - v.median()).abs().median()) * 255)
    return (float(np.median(vals)) if vals else None), len(vals)


if __name__ == "__main__":
    f = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]
    for a, b in zip(ts[::2], ts[1::2]):
        g, n = measure(f, a, b)
        print(f"{a:7.2f}-{b:7.2f}: grain {g if g is None else round(g, 2)}  ({n} new frames with a flat area)")
