"""Grain in OUR render, measured exactly like the reference's (ref_grain_shots.py): the picture scaled to the reference's
width, residual = Y - gblur(Y, 1.2) in flat areas (low gradient, luma 0.12-0.75), robust sigma in 8-bit code values, on
new frames only (held frames skipped).
Use it to decide grain per camera: render a stretch with REF_LOOK_GRAIN=0 (ref_look_render.py) to get each camera's own
noise after the grade, then with grain, and compare cameras and shot types against each other and against the user's
approved cut. Absolute values vs a compressed reference capture are not comparable; ratios are.
Usage: python grain_out.py file.mp4 t0 t1 [t0 t1 ...] [--picture X,W,H] [--width 1380]
       (times in the file; --picture = the 4:3 picture inside a pillarboxed frame, default 320,1920,1440)"""
import subprocess, sys
import numpy as np, torch, torch.nn.functional as F
dev = "cuda"


def gb(x, s):
    k = int(s * 3) * 2 + 1; t = torch.arange(k, device=dev) - k // 2; g = torch.exp(-t ** 2 / (2 * s * s)); g /= g.sum()
    x = F.conv2d(F.pad(x, (k // 2, k // 2, 0, 0), mode="reflect"), g.view(1, 1, 1, k))
    return F.conv2d(F.pad(x, (0, 0, k // 2, k // 2), mode="reflect"), g.view(1, 1, k, 1))


def measure(path, t0, t1, pic=(320, 1920, 1440), width=1380):
    px, pw, ph = pic; W = width; H = int(round(width * ph / pw / 2)) * 2
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-ss", str(t0), "-t", str(t1 - t0),
                        "-i", path, "-vf", f"crop={pw}:{ph}:{px}:0,scale_cuda=w={W}:h={H}:format=nv12,hwdownload,format=nv12",
                        "-f", "rawvideo", "-"], capture_output=True)
    buf = np.frombuffer(p.stdout, np.uint8); fsz = W * H * 3 // 2
    vals, prev = [], None
    for i in range(len(buf) // fsz):
        Y = torch.from_numpy(buf[i * fsz: i * fsz + W * H].reshape(H, W).copy()).to(dev).float()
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
    args = sys.argv[1:]; pic, width = (320, 1920, 1440), 1380
    if "--picture" in args:
        i = args.index("--picture"); pic = tuple(int(v) for v in args[i + 1].split(",")); del args[i:i + 2]
    if "--width" in args:
        i = args.index("--width"); width = int(args[i + 1]); del args[i:i + 2]
    f = args[0]; ts = [float(x) for x in args[1:]]
    for a, b in zip(ts[::2], ts[1::2]):
        g, n = measure(f, a, b, pic, width)
        print(f"{a:7.2f}-{b:7.2f}: grain {g if g is None else round(g, 2)}  ({n} new frames with a flat area)")
