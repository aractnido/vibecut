# Native noise / sharpness of each camera at the 1440p output scale (4:3 centre crop 1920x1440).
# GPU decode + scale_cuda; numpy for stats.
import subprocess, json, numpy as np
from scipy import ndimage as ndi
R = r'$VIBECUT_SHOW_ROOT\_derived'
CAMS = {'Nikon': (R + r'\media\Nikon\15-Creep.mp4', 1.106, 0), 'GoPro1': (R + r'\corrected\GoPro1\15-Creep.mp4', 0.0, 0),
        'GoPro2': (R + r'\corrected\GoPro2\15-Creep.mp4', 1.12, 0), 'Phone102': (R + r'\stabilized\Phone1\15-Creep-02.MOV', 48.942, 0)}
TIMES = [60, 90, 120, 160, 200, 225]


def grab(path, ts, n=2):
    W, H = 2560, 1440
    cmd = ['ffmpeg', '-v', 'error', '-hwaccel', 'cuda', '-hwaccel_output_format', 'cuda', '-ss', str(ts), '-i', path, '-frames:v', str(n),
           '-vf', f'scale_cuda={W}:{H}:format=nv12,hwdownload,format=nv12', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    b = subprocess.run(cmd, capture_output=True).stdout
    a = np.frombuffer(b, np.uint8).reshape(-1, H, W, 3)
    return a[:, :, 320:2240].astype(np.float32) / 255


L = lambda a: a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
BINS = [(0.04, 0.1), (0.1, 0.25), (0.25, 0.45), (0.45, 0.7)]
out = {}
for cam, (p, off, _) in CAMS.items():
    acc = {s: {b: [] for b in BINS} for s in (1, 2, 4)}
    tn = {b: [] for b in BINS}; chroma = []; g99 = []; blk = []
    for ts in TIMES:
        ft = ts - off
        if ft < 0:
            continue
        fr = grab(p, ft)
        if len(fr) < 2:
            continue
        Y = L(fr[0]); Y2 = L(fr[1])
        gb = ndi.gaussian_filter(Y, 6); g = np.hypot(*np.gradient(gb)); flat = g < np.percentile(g, 30)
        for s in (1, 2, 4):
            r = Y - ndi.gaussian_filter(Y, s)
            for b in BINS:
                m = flat & (gb >= b[0]) & (gb < b[1])
                if m.sum() > 2000:
                    acc[s][b].append(float(r[m].std() * 255))
        d = (Y - Y2) / np.sqrt(2)
        for b in BINS:
            m = flat & (gb >= b[0]) & (gb < b[1])
            if m.sum() > 2000:
                tn[b].append(float(d[m].std() * 255))
        Cb = (fr[0][..., 2] - Y) / 1.8556
        rc = Cb - ndi.gaussian_filter(Cb, 2); rY = Y - ndi.gaussian_filter(Y, 2)
        m = flat & (gb > 0.1)
        chroma.append(float(rc[m].std() / max(rY[m].std(), 1e-6)))
        gy, gx = np.gradient(ndi.gaussian_filter(Y, 0.7)); g99.append(float(np.percentile(np.hypot(gx, gy), 99) * 255))
        blk.append([float(np.percentile(Y, q) * 255) for q in (0.5, 1, 5)])
    out[cam] = dict(spatial={f'hp{s}': {f'{b[0]}-{b[1]}': (round(float(np.median(v)), 2) if v else None) for b, v in acc[s].items()} for s in acc},
                    temporal_frame_diff={f'{b[0]}-{b[1]}': (round(float(np.median(v)), 2) if v else None) for b, v in tn.items()},
                    chroma_to_luma_noise=round(float(np.median(chroma)), 3), grad_p99=round(float(np.median(g99)), 2),
                    black_pcts_0p5_1_5=np.round(np.median(blk, 0), 1).tolist())
    print(cam, json.dumps(out[cam]), flush=True)
json.dump(out, open(R + r'\check\creep_light\cam_noise_1440.json', 'w'), indent=1)
