r"""Burn song 02's dartboard group into the GoPro1 clip, on the 3D plane the band leader placed (metadata/planes/02.json,
"dartboard_gopro1"), so the board sits in the room instead of floating flat over the picture (2026-11-27).

Output: _derived\burned\GoPro1\02-Hit Me With Your Best Shot.mp4 -- same size (2458x1382), frame count, frame times
(pts i * 2727 in 1/81719), duration and audio (stream copy) as _derived\corrected\GoPro1\<same name>; HEVC NVENC p7/hq,
CQ 16, tagged BT.709 limited (the renderer sets those params for gopro1 anyway). director_timeline.py points the
gopro1 clip of song 02 at it through show.json "burned"; render_cinematic crops it exactly like the corrected file
(same dims, same basename, so the people / blackout / activity sidecars still match).

Time: GoPro1 is the sync anchor of song 02 (timeline.json GoPro1/gopro1 "02": offset_in_song 0.0, start..end = 180 s),
so clip time = song time: source frame i is drawn at t_i = i * 2727 / 81719 s (CFR, every packet delta 2727 checked).

What is drawn (lyric_fx\lyric_fx_02.py, called directly, never draw()): the board group = draw_board (board layer with
the heart, crack, kisses, slam-in, flashes, explosion shake, drop shadow), _explosion (white heart, halo, 54 shards) and
dart_x (DART-X flight, hit, wobble, glint, drop). The lyrics, the 2:17 spotlight and the people masks stay in the overlay
(the head / picture masks of explosion() are in output pixels and do not apply here).

Geometry (all in pixels):
  board layer  L: LS x LS (LS = 493), board centre LC = LS / 2 = 246.5 (board_layer(t)); the plane's quad
               Q = (TL, TR, BR, BL) is the image of L's corners: H_L = getPerspectiveTransform([(0,0), (LS,0), (LS,LS),
               (0,LS)], Q), so a layer point (u, v) lands on screen at H_L (u, v, 1)^T (dehomogenised).
  margin       shards reach 2.1 R + 0.17 R from the centre, the explosion halo 1.6 R + its blur, and DART-X's flight
               starts 1.5 R left of the centre at 2.5x size with an air trail whose start lies ~884 px left of it.
               So the group is drawn on a larger square B: N x N, N = LS + 2 m, m = 700 -> N = 1893, board centre at
               (C, C), C = N / 2 = 946.5 = LC + m. A B pixel (X, Y) is the layer point (X - m, Y - m), hence
                   H_B = H_L . T(-m, -m),   T(a, b) = [[1, 0, a], [0, 1, b], [0, 0, 1]],
               i.e. the plane extended by m layer pixels on every side (the same wall, not a bigger board). Its corners
               are H_L (-m, -m), (LS + m, -m), (LS + m, LS + m), (-m, LS + m); the homogeneous w of all four must be
               > 0 (in front of the camera: no point of B crosses the plane's vanishing line); this is asserted.
  module state the module's placement globals are set to B: BCX = BCY = C, BOFF = (0, 0), SHARD_Y0 = C + 98 (main
               placement: shards and the dropped dart fade 98 px below the board centre, as on screen). The flat
               version's "never cut by the frame top" clamp on upward shards (r1 <= (BCY - 30) / -uy) is a screen-
               space rule; on B it no longer binds (C - 30 > 2.1 R): the room's own frame edge cuts them.
  warp         per frame only the content's bounding box b = (bx0, by0, bx1, by1) of B is warped, into the screen
               rectangle s = (x0, y0, x1, y1) that holds H_B(b's corners) (clipped to the frame, even-aligned for 4:2:0):
                   H = S . T(-x0, -y0) . H_B . T(bx0, by0),   S = [[k, 0, (k-1)/2], [0, k, (k-1)/2], [0, 0, 1]]
               with k = 2 (2x supersampled, then INTER_AREA down: the plane is foreshortened ~2.3x across); S maps
               a screen pixel centre x to the centre of its k x k block. Premultiplied RGBA is warped (no dark fringes).
  composite    in the source's own YUV (BT.709, limited): compositing is affine, so over-in-YUV == over-in-RGB.
               Y = a 16 + 219/255 (Kr R + Kg G + Kb B), Cb = a 128 + 224/255 (B - Yl) / 1.8556,
               Cr = a 128 + 224/255 (R - Yl) / 1.5748 (R, G, B premultiplied 0-255, Yl = Kr R + Kg G + Kb B);
               chroma and alpha averaged over each 2x2 block; out = overlay + source (1 - a). Pixels outside the
               board group are passed through untouched (no RGB round trip).

GPU: decode -hwaccel cuda (hwdownload nv12, no swscale), encode hevc_nvenc from nv12; CPU only for the PIL drawing and
the warp, in a process pool (the main process only composites the small ROI).

Usage: python burn_plane_02.py                 the whole clip
       python burn_plane_02.py --preview 66.6 151.24   stills (source frame + board) to _derived\check\board02\burn_preview
       python burn_plane_02.py --sheet          the check sheet from the BURNED clip -> _derived\check\board02\burn_sheet.jpg
"""
import json
import os
import subprocess
import sys
import time

import numpy as np

ROOT = r"$VIBECUT_SHOW_ROOT"
os.environ.setdefault("VIBECUT_SHOW_ROOT", ROOT)
SCRIPTS = r"$VIBECUT_STAGING\scripts"
for _p in (os.path.join(ROOT, "lyric_fx"), SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

NAME = "02-Hit Me With Your Best Shot.mp4"
SRC = os.path.join(ROOT, "_derived", "corrected", "GoPro1", NAME)
OUT = os.path.join(ROOT, "_derived", "burned", "GoPro1", NAME)
PLANES = os.path.join(ROOT, "metadata", "planes", "02.json")
PLANE = "dartboard_gopro1"
CHECK = os.path.join(ROOT, "_derived", "check", "board02")
SHEET_TIMES = [20.0, 46.8, 66.6, 137.2, 151.07, 151.24, 151.5, 153.3, 170.0]
MARGIN = 700                                              # m: layer pixels added on every side of the board layer
SS = 2                                                    # k: warp supersampling
SHARD_BELOW = 98                                          # main placement: GEOMS["main"] shard 320 - board y 222
WORKERS = 24
KR, KB = 0.2126, 0.0722
KG = 1 - KR - KB
CQ = "16"


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,time_base,nb_frames:format=duration", "-of", "json", p],
                       capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    s = d["streams"][0]
    num, den = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"w": int(s["width"]), "h": int(s["height"]), "rate": (num, den), "tb": s["time_base"],
            "n": int(s.get("nb_frames") or 0), "dur": float(d["format"]["duration"])}


def pts_list(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts", "-of",
                        "csv=p=0", p], capture_output=True, text=True, check=True)
    return sorted(int(l.split(",")[0]) for l in r.stdout.split() if l.strip())


# ---------------------------------------------------------------- geometry
def T(a, b):
    return np.array([[1, 0, a], [0, 1, b], [0, 0, 1]], np.float64)


def plane_h(ls):
    """(H_L, H_B, N, C): layer -> screen and big square -> screen homographies (see the docstring)."""
    import cv2
    pl = next(p for p in json.load(open(PLANES, encoding="utf-8"))["planes"] if p["name"] == PLANE)
    q = np.float32(pl["quad"])
    HL = cv2.getPerspectiveTransform(np.float32([[0, 0], [ls, 0], [ls, ls], [0, ls]]), q).astype(np.float64)
    m = MARGIN
    N = ls + 2 * m
    HB = HL @ T(-m, -m)
    for X, Y in ((0, 0), (N, 0), (N, N), (0, N)):
        w = (HB @ np.array([X, Y, 1.0]))[2]
        assert w > 0, f"big square corner ({X},{Y}) behind the camera (w={w:.4g}); lower MARGIN"
    return HL, HB, N, N / 2.0


# ---------------------------------------------------------------- worker
_W = {}


def _init(W, H, rate):
    import lyric_fx_02 as M
    HL, HB, N, C = plane_h(M.LS)
    _W.update(M=M, HB=HB, N=N, C=C, W=W, H=H, rate=rate)


def board_group(t):
    """The board group at song time t on the big square B (PIL RGBA N x N), or None."""
    from PIL import Image
    M, N, C = _W["M"], _W["N"], _W["C"]
    if not (M.BOARD_ON <= t < M.END + 0.5):
        return None
    M.set_geom("main")
    M.BCX, M.BCY = C, C                                    # the placement globals, moved onto B
    M.SHARD_Y0 = C + SHARD_BELOW
    M.BOFF = (0.0, 0.0)
    can = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    M.draw_board(can, t)
    if t >= M.EXPLODE:
        M._explosion(can, t)
    M.dart_x(can, t)
    return can


def overlay(i):
    """(i, x0, y0, Y (h,w), UV (h/2,w/2,2), a (h,w), a2 (h/2,w/2)) premultiplied, float16; or (i, None)."""
    import cv2
    num, den = _W["rate"]
    t = i * den / num
    can = board_group(t)
    if can is None:
        return i, None
    bb = can.getbbox()
    if not bb:
        return i, None
    W, H, HB = _W["W"], _W["H"], _W["HB"]
    bx0, by0, bx1, by1 = bb
    cs = np.array([[bx0, by0, 1], [bx1, by0, 1], [bx1, by1, 1], [bx0, by1, 1]], np.float64) @ HB.T
    xs, ys = cs[:, 0] / cs[:, 2], cs[:, 1] / cs[:, 2]
    x0 = max(0, int(np.floor(xs.min())) - 2) // 2 * 2
    y0 = max(0, int(np.floor(ys.min())) - 2) // 2 * 2
    x1 = min(W, (int(np.ceil(xs.max())) + 3) // 2 * 2)
    y1 = min(H, (int(np.ceil(ys.max())) + 3) // 2 * 2)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return i, None
    w, h = x1 - x0, y1 - y0
    k = SS
    S = np.array([[k, 0, (k - 1) / 2], [0, k, (k - 1) / 2], [0, 0, 1]], np.float64)
    Hc = S @ T(-x0, -y0) @ HB @ T(bx0, by0)
    a = np.asarray(can.crop(bb), np.float32) / 255.0
    a[..., :3] *= a[..., 3:4]                              # premultiply
    wp = cv2.warpPerspective(a, Hc, (w * k, h * k), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                             borderValue=(0, 0, 0, 0))
    d = cv2.resize(wp, (w, h), interpolation=cv2.INTER_AREA)
    al = np.clip(d[..., 3], 0, 1)
    if al.max() < 1 / 512:
        return i, None
    R, G, B = (d[..., c] * 255.0 for c in range(3))
    Yl = KR * R + KG * G + KB * B
    Y = al * 16 + (219 / 255) * Yl
    Cb = al * 128 + (224 / 255) * (B - Yl) / (2 * (1 - KB))
    Cr = al * 128 + (224 / 255) * (R - Yl) / (2 * (1 - KR))
    q = lambda x: x.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))  # noqa: E731
    UV = np.stack([q(Cb), q(Cr)], -1)
    return i, x0, y0, Y.astype(np.float16), UV.astype(np.float16), al.astype(np.float16), q(al).astype(np.float16)


def apply(fr, W, H, r):
    """Composite one overlay result onto an nv12 frame buffer (in place)."""
    _, x0, y0, Y, UV, a, a2 = r
    h, w = Y.shape
    Yp = fr[:H * W].reshape(H, W)
    UVp = fr[H * W:].reshape(H // 2, W // 2, 2)
    ys, xs = slice(y0, y0 + h), slice(x0, x0 + w)
    Yp[ys, xs] = np.clip(Y.astype(np.float32) + Yp[ys, xs] * (1 - a.astype(np.float32)) + 0.5, 0, 255).astype(np.uint8)
    cs, cx = slice(y0 // 2, y0 // 2 + h // 2), slice(x0 // 2, x0 // 2 + w // 2)
    UVp[cs, cx] = np.clip(UV.astype(np.float32) + UVp[cs, cx] * (1 - a2.astype(np.float32)[..., None]) + 0.5,
                          0, 255).astype(np.uint8)


# ---------------------------------------------------------------- the burn
def burn():
    from multiprocessing import Pool
    info = probe(SRC)
    W, H, (num, den) = info["w"], info["h"], info["rate"]
    pts = pts_list(SRC)
    assert set(b - a for a, b in zip(pts, pts[1:])) == {den} and pts[0] == 0, "source is not CFR from 0"
    assert info["tb"] == f"1/{num}", info["tb"]
    n = len(pts)
    print(f"source {W}x{H} {num}/{den} fps, {n} frames, {info['dur']:.3f} s", flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".part.mp4"
    fsz = W * H * 3 // 2
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", SRC,
                            "-map", "0:v:0", "-vf", "hwdownload,format=nv12", "-fps_mode", "passthrough",
                            "-f", "rawvideo", "-pix_fmt", "nv12", "-"], stdout=subprocess.PIPE, bufsize=fsz * 4)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "nv12", "-s", f"{W}x{H}",
                            "-framerate", f"{num}/{den}", "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a",
                            "-c:a", "copy", "-c:v", "hevc_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr",
                            "-cq", CQ, "-b:v", "0", "-spatial-aq", "1", "-profile:v", "main",
                            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                            "-color_range", "tv", "-video_track_timescale", str(num), "-tag:v", "hvc1",
                            "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
    t0 = time.time()
    drawn = 0
    with Pool(WORKERS, initializer=_init, initargs=(W, H, (num, den))) as pool:
        for k, r in enumerate(pool.imap(overlay, range(n), chunksize=2)):
            buf = dec.stdout.read(fsz)
            assert len(buf) == fsz, f"decoder ended at frame {k}"
            assert r[0] == k
            if r[1] is not None:
                fr = np.frombuffer(buf, np.uint8).copy()
                apply(fr, W, H, r)
                buf = fr.tobytes()
                drawn += 1
            enc.stdin.write(buf)
            if k % 150 == 0 or k == n - 1:
                el = time.time() - t0
                print(f"  frame {k + 1}/{n}  {(k + 1) / max(el, 1e-3):.1f} fps  eta {(n - k - 1) * el / (k + 1):.0f} s",
                      flush=True)
    assert not dec.stdout.read(1), "decoder has more frames than the packet count"
    dec.wait()
    enc.stdin.close()
    assert enc.wait() == 0, "encoder failed"
    os.replace(tmp, OUT)
    print(f"burned {drawn} of {n} frames in {time.time() - t0:.0f} s -> {OUT}", flush=True)
    verify()


def verify():
    a, b = probe(SRC), probe(OUT)
    pa, pb = pts_list(SRC), pts_list(OUT)
    ok = (a["w"], a["h"], a["rate"], a["tb"]) == (b["w"], b["h"], b["rate"], b["tb"]) and pa == pb
    print(f"verify: src {a}  out {b}  pts identical {pa == pb}  frames {len(pa)}/{len(pb)}  "
          f"duration diff {b['dur'] - a['dur']:+.4f} s -> {'OK' if ok and abs(b['dur'] - a['dur']) < 0.02 else 'MISMATCH'}",
          flush=True)
    return ok


# ---------------------------------------------------------------- checks
def grab(p, t, W, H):
    from PIL import Image
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-ss",
                          f"{t:.4f}", "-i", p, "-frames:v", "1", "-vf", "hwdownload,format=nv12", "-f", "rawvideo",
                          "-pix_fmt", "nv12", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).copy()


def nv12_rgb(fr, W, H):
    """BT.709 limited nv12 -> RGB (numpy; for the check images only)."""
    from PIL import Image
    Y = fr[:W * H].reshape(H, W).astype(np.float32)
    UV = fr[W * H:].reshape(H // 2, W // 2, 2).astype(np.float32).repeat(2, 0).repeat(2, 1)
    y = (Y - 16) * 255 / 219
    cb, cr = (UV[..., 0] - 128) * 255 / 224, (UV[..., 1] - 128) * 255 / 224
    R = y + 2 * (1 - KR) * cr
    B = y + 2 * (1 - KB) * cb
    G = (y - KR * R - KB * B) / KG
    return Image.fromarray(np.clip(np.dstack([R, G, B]) + 0.5, 0, 255).astype(np.uint8))


def frame_index(t, rate):
    num, den = rate
    return int(round(t * num / den))


def preview(times):
    """Source frame + the board group (the burn's own compositing), no encode."""
    info = probe(SRC)
    W, H, rate = info["w"], info["h"], info["rate"]
    _init(W, H, rate)
    out = os.path.join(CHECK, "burn_preview")
    os.makedirs(out, exist_ok=True)
    num, den = rate
    for t in times:
        i = frame_index(t, rate)
        fr = grab(SRC, i * den / num, W, H)
        r = overlay(i)
        if r[1] is not None:
            apply(fr, W, H, r)
        p = os.path.join(out, f"{t:07.3f}.jpg")
        nv12_rgb(fr, W, H).save(p, quality=92)
        print(p, flush=True)


CROP = (900, 0, 2140, 760)                                 # the board's wall + the dart's flight + the shards


def sheet():
    from PIL import Image, ImageDraw, ImageFont
    info = probe(OUT)
    W, H, rate = info["w"], info["h"], info["rate"]
    num, den = rate
    os.makedirs(CHECK, exist_ok=True)
    tw = 620
    th = tw * (CROP[3] - CROP[1]) // (CROP[2] - CROP[0])
    cols = 3
    rows = (len(SHEET_TIMES) + cols - 1) // cols
    full_w = cols * tw + (cols - 1) * 8
    full_h = full_w * H // W
    sh = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * (th + 8) + 8 + full_h + 8), (18, 18, 18))
    f = ImageFont.truetype("bahnschrift.ttf", 22)
    for k, t in enumerate(SHEET_TIMES):
        i = frame_index(t, rate)
        im = nv12_rgb(grab(OUT, i * den / num, W, H), W, H)
        if k == 2:                                         # one whole frame for context (the 66.6 plane frame)
            sh.paste(im.resize((full_w, full_h), Image.LANCZOS), (8, 8 + rows * (th + 8)))
        im = im.crop(CROP).resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle([0, th - 30, 250, th], fill=(0, 0, 0))
        d.text((6, th - 28), f"{t:.3f}s  src f{i}", font=f, fill=(255, 230, 0))
        sh.paste(im, (8 + (k % cols) * (tw + 8), 8 + (k // cols) * (th + 8)))
    p = os.path.join(CHECK, "burn_sheet.jpg")
    sh.save(p, quality=90)
    print("sheet", p, flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--preview":
        preview([float(x) for x in sys.argv[2:]] or SHEET_TIMES)
    elif len(sys.argv) > 1 and sys.argv[1] == "--sheet":
        sheet()
    elif len(sys.argv) > 1 and sys.argv[1] == "--verify":
        verify()
    else:
        burn()
