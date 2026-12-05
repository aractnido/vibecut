"""Supercut for Instagram: one vertical reel (1080x1920, 30 fps, H.264 + AAC) cut from the camera sources, a medley of hooks with
their own synced sound. Every clip starts on a bar line (or the sung pickup just before it) and ends before the next one; shots
inside a clip change on bar lines. Windows are 9:16 pieces of the SOURCE frames (not of the published 16:9 videos):
  r = [cx, top, h] as fractions of the displayed source frame (w = h * 9/16 of the frame height); "r1" = where a slow push ends.
  phones with a display rotation are rotated; GoPro2 goes through its lens correction; "stab": true = the phone window follows
  the slow sway at half strength (needs h < 1 for room).
cut json: {"title": {...}, "fade_out_s": 1.2, "clips": [{"song": "10", "t0": .., "t1": .., "gain_db": 0, "shots": [{"cam": "Nikon", "t0": .., "r": [..], "r1": [..]}]}]}
Usage: python setup/supercut_ig.py cut.json out.mp4 [--proof sheet.jpg]   (GPU decode, GPU sampling, NVENC)"""
import argparse, json, math, os, subprocess, sys, time
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [r"$VIBECUT_REPO\scripts"]
import stage_text as STX
import ref_look_render as RL
from PIL import Image, ImageDraw, ImageFont, ImageFilter

dev = "cuda"; ROOT = "$VIBECUT_SHOW_ROOT"; FPS, OW, OH = 30, 1080, 1920; RL.FPS = FPS; SR = 48000
ap = argparse.ArgumentParser(); ap.add_argument("cut"); ap.add_argument("out"); ap.add_argument("--proof", default=None); ap.add_argument("--only", default="", help="clip indexes for the proof, e.g. 0,3")
a = ap.parse_args()
CUT = json.load(open(a.cut, encoding="utf-8")); CLIPS = CUT["clips"]
LENS = {"GoPro2": dict(k1=-0.210, k2=0.140, rot=0.26)}      # calib/gopro2_calibrator.log, as render_song.py
_T = None; _D = {}; _ROT = {}


def _lens_fwd(L, W, H, qx, qy):
    cx, cy = W / 2.0, H / 2.0; th = math.radians(-L["rot"])
    dx, dy = qx - cx, qy - cy; c_, s_ = math.cos(th), math.sin(th)
    px, py_ = c_ * dx - s_ * dy + cx, s_ * dx + c_ * dy + cy
    nx, ny = (px - cx) / cx, (py_ - cy) / cy; r2 = nx * nx + ny * ny
    f = 1.0 + L["k1"] * r2 + L["k2"] * r2 * r2
    return nx * f * cx + cx, ny * f * cy + cy


def crop_any(cam, img, x0, y0, w, h):
    """The window as a 1080x1920 picture; rects of a lens-corrected camera are given in its corrected space."""
    L = LENS.get(cam)
    if not L:
        return RL.crop(img, x0, y0, w, h, OW, OH)
    _, H, W = img.shape
    gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, OH, device=dev), torch.linspace(x0, x0 + w, OW, device=dev), indexing="ij")
    sx, sy = _lens_fwd(L, W, H, gx, gy)
    g = torch.stack([sx / (W - 1) * 2 - 1, sy / (H - 1) * 2 - 1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def dur(p):
    if p not in _D:
        _D[p] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip() or 0)
    return _D[p]


def rotation(p):
    if p not in _ROT:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream_side_data=rotation", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip()
        try:
            _ROT[p] = int(float(r.splitlines()[0])) if r else 0
        except ValueError:
            _ROT[p] = 0
    return _ROT[p]


def song_table(N):
    """(audio file, {camera: [(file, off, t0, t1)]}): the song's camera table, or built from timeline.json (older songs)."""
    p = f"{ROOT}/_derived/overnight/cams_{N}.json"
    if os.path.exists(p):
        C = json.load(open(p, encoding="utf-8")); return C["audio"], {k: [tuple(x) for x in v] for k, v in C["cams"].items()}
    global _T
    _T = _T or json.load(open(ROOT + "/timeline.json", encoding="utf-8"))["cameras"]; out = {}
    for cam in ("GoPro1", "GoPro2", "Nikon", "Phone1", "Phone2"):
        for e in _T.get(cam, []):
            if e.get("song_num") == N and os.path.exists(e["file"]):
                o = float(e.get("offset_in_song", 0.0)); out.setdefault(cam, []).append((e["file"], o, max(0.0, o), o + dur(e["file"])))
    import glob
    au = glob.glob(json.load(open(ROOT + "/show.json", encoding="utf-8"))["places"]["archive"] + f"/Audio/{N}-*.flac")
    return au[0], out


def cam_file(C, cam, t):
    for p, off, t0, t1 in C[cam]:
        if t0 <= t < t1:
            return p, off
    raise SystemExit(f"{cam} does not cover song time {t:.2f}")


def stab_offsets(p, a0, n):
    os.environ.setdefault("VIBECUT_SHAKE_CACHE", ROOT + r"\_derived\cache\shake")
    import window_stabilize as WS
    c = WS.correction(WS.shake(p, a0, a0 + n / FPS), slow_s=0.15, gain=0.5)
    dx = np.zeros(n); dy = np.zeros(n); m = min(n, len(c["dx"])); dx[:m], dy[:m] = c["dx"][:m], c["dy"][:m]
    return dx, dy


def title_sprites():
    T = CUT.get("title")
    if not T:
        return None
    im = Image.new("L", (OW, OH), 0); ac = Image.new("L", (OW, OH), 0); d = ImageDraw.Draw(im); d2 = ImageDraw.Draw(ac)
    y = int(T.get("y", 0.60) * OH)
    for ln in T["lines"]:
        f = ImageFont.truetype(ln["font"], int(ln["size"])); tw = d.textlength(ln["text"], font=f); tr = int(ln.get("tracking", 0))
        tw += tr * (len(ln["text"]) - 1); x = (OW - tw) / 2
        for ch in ln["text"]:
            (d2 if ln.get("accent") else d).text((x, y), ch, font=f, fill=255); x += d.textlength(ch, font=f) + tr
        y += int(ln["size"] * float(ln.get("lead", 1.12)))
    g = lambda q: torch.from_numpy(np.asarray(q, dtype=np.float32) / 255).to(dev)[None]
    both = Image.fromarray(np.maximum(np.asarray(im), np.asarray(ac)))
    return g(im), g(ac), g(both.filter(ImageFilter.GaussianBlur(14))), T


TTL = title_sprites()
ACC = torch.tensor(CUT.get("title", {}).get("accent_color", [0.655, 0.796, 0.267]), device=dev).view(3, 1, 1)
WHT = torch.tensor(CUT.get("title", {}).get("color", [0.97, 0.95, 0.90]), device=dev).view(3, 1, 1)

# ---- frame plan: clips -> shots -> output frames (a clip's length is rounded to frames; sound uses the same numbers)
PLAN = []; f_out = 0
for ci, c in enumerate(CLIPS):
    n_clip = int(round((c["t1"] - c["t0"]) * FPS)); sh = c["shots"]; au, C = song_table(c["song"])
    for si, s in enumerate(sh):
        fa = int(round((s.get("t0", c["t0"]) - c["t0"]) * FPS)) if si else 0
        fb = int(round((sh[si + 1]["t0"] - c["t0"]) * FPS)) if si + 1 < len(sh) else n_clip
        PLAN.append(dict(ci=ci, si=si, song=c["song"], cam=s["cam"], t=c["t0"] + fa / FPS, n=fb - fa, f0=f_out + fa, s=s, C=C))
    c["_n"] = n_clip; c["_audio"] = au; f_out += n_clip
TOTAL = f_out; FADE = int(round(float(CUT.get("fade_out_s", 1.2)) * FPS))
print(f"{len(CLIPS)} clips, {len(PLAN)} shots, {TOTAL} frames = {TOTAL / FPS:.2f} s", flush=True)

proof = []
if not a.proof:
    tags = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]      # input side (see STX.NV12Writer)
    vtmp = a.out + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "nv12", "-s", f"{OW}x{OH}", "-r", str(FPS), *tags, "-i", "-",
                            "-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-cq", "18", "-b:v", "0", "-maxrate", "24M", "-bufsize", "48M",
                            "-profile:v", "high", "-g", "60", "-bf", "2", "-pix_fmt", "yuv420p", vtmp], stdin=subprocess.PIPE, bufsize=0)
t_start = time.time(); only = [int(x) for x in a.only.split(",") if x != ""]
for q in PLAN:
    if a.proof and only and q["ci"] not in only:
        continue
    s, cam, n = q["s"], q["cam"], q["n"]; p, off = cam_file(q["C"], cam, q["t"]); W, H, full = RL.probe(p); rot = rotation(p)
    rd = iter(RL.Reader(p, q["t"] - off, n, W, H)); DW, DH = (H, W) if abs(rot) == 90 else (W, H)
    r0 = s["r"]; r1 = s.get("r1", r0); stab = stab_offsets(p, q["t"] - off, n) if s.get("stab") else None
    keep = {0, n // 2, n - 1} if a.proof else ()
    last = None
    for k in range(n):
        try:
            nv = next(rd)
        except StopIteration:
            nv = None
        if nv is None:
            print("  !! short read", q["song"], cam, k, n, flush=True)
            if not a.proof and last is not None:
                enc.stdin.write(last)
            continue
        if a.proof and k not in keep:
            continue
        img = STX.nv12_to_rgb(nv, W, H, full)
        if rot == -90:
            img = torch.rot90(img, -1, dims=(1, 2))
        elif rot == 90:
            img = torch.rot90(img, 1, dims=(1, 2))
        u = k / max(1, n - 1); e = u * u * (3 - 2 * u)
        h = math.exp(math.log(r0[2]) + (math.log(r1[2]) - math.log(r0[2])) * u) * DH; w = h * OW / OH
        cx = (r0[0] + (r1[0] - r0[0]) * e) * DW; top = (r0[1] + (r1[1] - r0[1]) * e) * DH
        if stab is not None:
            cx += stab[0][k]; top += stab[1][k]
        x0 = min(max(cx - w / 2, 0), DW - w); y0 = min(max(top, 0), DH - h)
        x = crop_any(cam, img, x0, y0, w, h)
        f = q["f0"] + k
        if TTL is not None:
            T = TTL[3]; tt = f / FPS; t_in, t_out = T.get("in", 0.25), T.get("out", 3.5)
            al = min(max((tt - t_in) / 0.35, 0.0), 1.0) * min(max((t_out - tt) / 0.5, 0.0), 1.0)
            if al > 0:
                x = x * (1 - 0.62 * al * TTL[2]); x = x + al * TTL[0] * (WHT - x); x = x + al * TTL[1] * (ACC - x)
        if f >= TOTAL - FADE:
            x = x * (max(0.0, (TOTAL - 1 - f) / FADE)) ** 1.6
        if f < 4:
            x = x * ((f + 1) / 5)
        x = x.clamp(0, 1)
        if a.proof:
            proof.append((q, k, (x * 255).byte().permute(1, 2, 0).cpu().numpy()))
        else:
            last = STX.rgb_to_nv12(x).cpu().numpy().tobytes(); enc.stdin.write(last)
    if not a.proof:
        print(f"  clip {q['ci']} shot {q['si']} {q['song']} {cam} {n} fr  {(q['f0'] + n) / (time.time() - t_start):.1f} fps", flush=True)

if a.proof:
    TW, TH = 216, 384; per = 5; shots = sorted({(q["ci"], q["si"]) for q, _, _ in proof}); f1 = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 22); f2 = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 14)
    cols = 2; cw = 3 * (TW + 3) + 14; rows = math.ceil(len(shots) / cols)
    for s0 in range(0, rows, per):
        im = Image.new("RGB", (cols * cw, min(per, rows - s0) * (TH + 30)), (16, 16, 16)); d = ImageDraw.Draw(im)
        for idx, key in enumerate(shots):
            rr, cc = divmod(idx, cols)
            if not (s0 <= rr < s0 + per):
                continue
            fr = [(q, k, x) for q, k, x in proof if (q["ci"], q["si"]) == key]; q = fr[0][0]; x_ = cc * cw; y_ = (rr - s0) * (TH + 30)
            d.text((x_ + 4, y_ + 2), f"{idx + 1}", font=f1, fill=(255, 220, 90))
            d.text((x_ + 44, y_ + 7), f"clip {q['ci'] + 1}  song {q['song']}  {q['cam']}  {q['t']:.2f}s  {q['n'] / FPS:.2f}s", font=f2, fill=(220, 220, 220))
            for j, (_, k, x) in enumerate(fr[:3]):
                im.paste(Image.fromarray(x).resize((TW, TH), Image.LANCZOS), (x_ + j * (TW + 3), y_ + 28))
        o = a.proof.replace(".jpg", f"_{s0 // per + 1}.jpg"); im.save(o, quality=90); print(o, im.size)
    sys.exit(0)
enc.stdin.close(); enc.wait()

# ---- sound: each clip from its song's mix at the same song time, levelled, 8 ms in / 20 ms out, the last one faded with the picture
import soundfile as sf
segs = []; lv = []
for c in CLIPS:
    info = sf.info(c["_audio"]); assert info.samplerate == SR, (c["_audio"], info.samplerate)
    n = c["_n"] * SR // FPS; x, _ = sf.read(c["_audio"], start=int(round(c["t0"] * SR)), frames=n, dtype="float32", always_2d=True)
    if len(x) < n:
        x = np.pad(x, ((0, n - len(x)), (0, 0)))
    x = x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, 1)
    segs.append(x); lv.append(20 * math.log10(max(1e-6, float(np.sqrt(np.mean(x ** 2))))))
tgt = float(np.median(lv)); out = []
for c, x, l in zip(CLIPS, segs, lv):
    g = min(3.0, max(-3.0, tgt - l)) * float(CUT.get("level_match", 0.6)) + float(c.get("gain_db", 0.0))
    x = x * 10 ** (g / 20); ni, no = int(0.008 * SR), int(0.020 * SR)
    x[:ni] *= np.linspace(0, 1, ni)[:, None]; x[-no:] *= np.linspace(1, 0, no)[:, None]; out.append(x)
    print(f"  sound {c['song']} {c['t0']:.2f}-{c['t1']:.2f}  rms {l:.1f} dB  gain {g:+.1f} dB", flush=True)
y = np.concatenate(out); nf = FADE * SR // FPS; y[-nf:] *= (np.linspace(1, 0, nf) ** 1.6)[:, None]
wav = a.out + ".wav"; sf.write(wav, y, SR, subtype="PCM_24")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", vtmp, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "alimiter=limit=0.89:level=false",
                "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-movflags", "+faststart", a.out], check=True)
os.remove(vtmp); os.remove(wav)
print("done", a.out, f"{TOTAL / FPS:.2f} s", flush=True)
