"""Song 13: how far the PICTURE of a camera has moved, frame by frame, against the frame its light-string plane was calibrated on
(band leader 12-03: the side camera hangs and the PA shakes it, so a string locked to a fixed plane "floats"). GPU.
For every output frame that shows the camera (renderer's geometry file), tiles of the finished no-lyrics video are brought back to SOURCE
pixels through that frame's window and compared with the same tiles of the calibration frame: edges only (normalised by the local level, so
the stage lights changing colour do not count), phase correlation per tile on the GPU, then a vote: the median of the confident tiles and
the mean of those that agree with it (moving heads, players and smoke fall out). Out: a json {frame: [dx, dy, tiles agreeing]} in SOURCE
pixels = how much the scene sits right / down of where it was at calibration. The layer adds it to the plane (L13_SHAKE).
Usage: <gpu python> setup/cam_shake_13.py [--cam GoPro1] [--src no-lyrics video] [--geo geometry json] [--out json] [--t0 s --t1 s]"""
import argparse, json, subprocess
import numpy as np, torch, torch.nn.functional as F
ap = argparse.ArgumentParser(); ap.add_argument("--cam", default="GoPro1"); ap.add_argument("--src"); ap.add_argument("--geo"); ap.add_argument("--out"); ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=1e9); a = ap.parse_args()
R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440; TS, STEP = 128, 150
src = a.src or R + "/_derived/ReviewCine-nolyrics/13-Separate Ways.mp4"; G = json.load(open(a.geo or R + "/_derived/check/director/13-geo.json")); f0 = G["first_frame"]
CAL = {"GoPro1": (R + "/_derived/media/GoPro1/13-Separate Ways.mp4", 100.0, 3342, 1880)}[a.cam]            # the plane's calibration frame (file time)
raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{CAL[1]:.3f}", "-i", CAL[0], "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
cal = torch.frombuffer(bytearray(raw), dtype=torch.uint8).view(1, 1, CAL[3], CAL[2]).to(dev).float() / 255
win = torch.hann_window(TS, device=dev); win = win[:, None] * win[None, :]; kx = torch.tensor([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]], device=dev, dtype=torch.float32).view(1, 1, 3, 3) / 8
g1 = torch.arange(TS, device=dev, dtype=torch.float32) - TS / 2 + 0.5


def edges(t):                                            # t [N, 1, TS, TS] -> edge strength over its local level
    t = F.avg_pool2d(F.pad(t, (1, 1, 1, 1), mode="replicate"), 3, 1); gx = F.conv2d(F.pad(t, (1, 1, 1, 1), mode="replicate"), kx); gy = F.conv2d(F.pad(t, (1, 1, 1, 1), mode="replicate"), kx.transpose(2, 3))
    e = torch.sqrt(gx * gx + gy * gy); return (e / (F.avg_pool2d(F.pad(e, (12, 12, 12, 12), mode="replicate"), 25, 1) + 0.004))[:, 0] * win


def tiles(img, cx, cy, Mx, size):                        # tiles of TS x TS SOURCE pixels around (cx, cy), read from img through the affine Mx (source -> img pixels)
    xs = cx[:, None, None] + g1[None, None, :]; ys = cy[:, None, None] + g1[None, :, None]; X = Mx[0, 0] * xs + Mx[0, 2]; Y = Mx[1, 1] * ys + Mx[1, 2]
    grid = torch.stack([(X / size[0] * 2 - 1).expand(-1, TS, TS), (Y / size[1] * 2 - 1).expand(-1, TS, TS)], -1)
    return F.grid_sample(img.expand(len(cx), -1, -1, -1), grid, mode="bilinear", padding_mode="border", align_corners=False)


def shifts(ref, cur):                                    # per tile: how far cur's content sits right / down of ref's, and the peak's strength
    A = torch.fft.rfft2(ref); B = torch.fft.rfft2(cur); C = torch.conj(A) * B; c = torch.fft.irfft2(C / (C.abs() + 1e-6), s=(TS, TS)); n = c.shape[0]
    idx = c.view(n, -1).argmax(1); py, px = idx // TS, idx % TS; pk = c.view(n, -1).gather(1, idx[:, None])[:, 0]

    def sub(axis, p):
        ar = torch.arange(n, device=dev); lo = c[ar, (py - 1) % TS, px] if axis == 0 else c[ar, py, (px - 1) % TS]; hi = c[ar, (py + 1) % TS, px] if axis == 0 else c[ar, py, (px + 1) % TS]
        return p.float() + 0.5 * (lo - hi) / (lo - 2 * pk + hi - 1e-9)
    dy = sub(0, py); dx = sub(1, px); dy = torch.where(dy > TS / 2, dy - TS, dy); dx = torch.where(dx > TS / 2, dx - TS, dx); return dx, dy, pk


n_lo, n_hi = max(0, int(a.t0 * 30) - f0), min(len(G["frames"]), int(a.t1 * 30) - f0); runs = []; i = n_lo
while i < n_hi:                                          # runs of consecutive frames that show the camera
    if G["frames"][i][0][0] == a.cam:
        j = i
        while j + 1 < n_hi and G["frames"][j + 1][0][0] == a.cam:
            j += 1
        runs.append((i, j)); i = j + 1
    else:
        i += 1
out = {}
with torch.inference_mode():
    for i0, i1 in runs:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{(i0 + f0) / 30:.4f}", "-i", src, "-frames:v", str(i1 - i0 + 1), "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
        for n in range(i0, i1 + 1):
            b = p.stdout.read(W * H)
            if len(b) < W * H:
                break
            fr = torch.frombuffer(bytearray(b), dtype=torch.uint8).view(1, 1, H, W).to(dev).float() / 255; c_, x0, y0, w, h, ox, oy, ow, oh = G["frames"][n][0][:9]
            cx, cy = torch.meshgrid(torch.arange(x0 + TS, x0 + w - TS, STEP, device=dev), torch.arange(y0 + TS, y0 + h - TS, STEP, device=dev), indexing="xy"); cx, cy = cx.flatten().float(), cy.flatten().float()
            Mo = torch.tensor([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h]], device=dev); Mi = torch.tensor([[1.0, 0, 0], [0, 1.0, 0]], device=dev)
            dx, dy, pk = shifts(edges(tiles(cal, cx, cy, Mi, (CAL[2], CAL[3]))), edges(tiles(fr, cx, cy, Mo, (W, H)))); ok = (pk > 0.12) & (dx.abs() < 12) & (dy.abs() < 12)
            if int(ok.sum()) >= 4:
                mx, my = dx[ok].median(), dy[ok].median(); inl = ok & ((dx - mx).abs() < 0.7) & ((dy - my).abs() < 0.7); wgt = pk[inl]
                out[str(n + f0)] = [round(float((dx[inl] * wgt).sum() / wgt.sum()), 3), round(float((dy[inl] * wgt).sum() / wgt.sum()), 3), int(inl.sum())]
        p.kill(); v = np.array([out[str(n + f0)] for n in range(i0, i1 + 1) if str(n + f0) in out])
        if len(v):
            print(f"shot at {(i0 + f0) / 30:7.2f}-{(i1 + f0 + 1) / 30:7.2f} s: {len(v)}/{i1 - i0 + 1} frames | dx {v[:, 0].min():+.2f}..{v[:, 0].max():+.2f} (mean {v[:, 0].mean():+.2f})  dy {v[:, 1].min():+.2f}..{v[:, 1].max():+.2f} (mean {v[:, 1].mean():+.2f})  tiles agreeing {v[:, 2].mean():.0f}", flush=True)
        else:
            print(f"shot at {(i0 + f0) / 30:7.2f} s: no confident frames", flush=True)
json.dump(dict(camera=a.cam, units="source pixels; the scene sits (dx, dy) right / down of where it was on the plane's calibration frame", frames=out), open(a.out or R + "/_derived/check/director/13-shake.json", "w"))
print("ok", len(out), "frames")
