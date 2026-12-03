"""5 s demo (the band leader 2026-11-27): the final HERE I AM on the Nikon stage plane (his angle, raised above the heads),
words slamming in on Phone3's timing, held through the freeze, from the with-lyrics render's timeline (song 251.5-256.5)."""
import sys, json, subprocess, numpy as np, cv2
sys.path[:0] = [r"$VIBECUT_STAGING\scripts", r"$VIBECUT_STAGING\scripts\lib", r"$VIBECUT_SHOW_ROOT\lyric_fx"]
import torch  # noqa: F401  (cuDNN path for the band-zoom lights row)
from PIL import Image, ImageEnhance
import lyric_fx_12 as M, stage_plane as SP, cinematic_test as C
OFF, A, B, FPS = 37.434, 251.5, 256.5, 30
CUT = 252.567                                        # split -> final Nikon shot
LAND = {"HERE": 252.567, "I": 252.97, "AM": 253.11}
OUT_T = 254.26                                       # line's hard cut
pl = [p for p in json.load(open(r"$VIBECUT_SHOW_ROOT\metadata\planes\12.json"))["planes"] if p["name"] == "here_i_am"][0]
W, H = pl["size"]
full = M.compose(M.sprite("HERE I AM", "chrome", 300))[0]
p = dict(pl["params"]); p.update(x=2380.0, y=660.0, width=1220.0, aspect=full.height / full.width)
q, _ = SP.project(p, W, H)
Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [full.width, 0], [full.width, full.height], [0, full.height]]), np.float32(q))
# word column spans in the sprite (left-aligned layout of "HERE I AM")
fw = full.width
xs = [0, int(fw * M.text_w("HERE ", "chrome", 300) / M.text_w("HERE I AM", "chrome", 300)),
      int(fw * M.text_w("HERE I ", "chrome", 300) / M.text_w("HERE I AM", "chrome", 300)), fw]
seg = {"source": "nikon", "clip_file": pl["camera_file"], "local_start": CUT - OFF, "local_end": 256.4 - OFF}
x0, y0, cw = C.band_wide(seg, W, H); ch = cw * 9 / 16
n = int((B - A) * FPS)
pre = r"$VIBECUT_SHOW_ROOT\_derived\ReviewCine\12-Rock you like a Hurricane.mp4"
dec_pre = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{A:.3f}", "-i", pre, "-frames:v", str(n),
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
dec_nk = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{CUT - OFF:.3f}", "-i", pl["camera_file"],
                           "-frames:v", str(int((B - CUT) * FPS) + 2), "-vf", "fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
out = r"$VIBECUT_SHOW_ROOT\_derived\check\qa12\here_i_am_plane_5s.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "2560x1440", "-r", "30", "-i", "-",
                        "-ss", f"{A:.3f}", "-t", f"{B - A:.3f}", "-i", r"$VIBECUT_SHOW_ROOT\_derived\soundtrack\12.wav",
                        "-map", "0:v", "-map", "1:a", "-c:v", "hevc_nvenc", "-preset", "p6", "-cq", "18", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "256k", out], stdin=subprocess.PIPE)
for k in range(n):
    t = A + k / FPS
    fr = np.frombuffer(dec_pre.stdout.read(2560 * 1440 * 3), np.uint8).reshape(1440, 2560, 3)
    if t >= CUT:
        nk = Image.frombytes("RGB", (W, H), dec_nk.stdout.read(W * H * 3)).convert("RGBA")
        if t < OUT_T:
            spr = Image.new("RGBA", full.size, (0, 0, 0, 0))
            for (w, tl), a, b in zip(LAND.items(), xs, xs[1:]):
                if t < tl:
                    continue
                f = int((t - tl) * FPS)
                piece = full.crop((a, 0, b, full.height))
                if f < 3:                                    # slam: scale 1.25 -> 0.94 -> 1.0, white flash
                    sc = (1.25, 0.94, 1.0)[f]
                    pw, ph = int(piece.width * sc), int(piece.height * sc)
                    big = piece.resize((pw, ph), Image.LANCZOS)
                    big = Image.blend(big, Image.new("RGBA", big.size, (255, 255, 255, 0)), 0) if False else big
                    rgb = ImageEnhance.Brightness(big).enhance(1 + (0.6, 0.4, 0.2)[f])
                    spr.alpha_composite(rgb, (a + (piece.width - pw) // 2, (piece.height - ph) // 2)) if pw <= full.width else None
                else:
                    spr.alpha_composite(piece, (a, 0))
            warped = cv2.warpPerspective(np.array(spr), Hm, (W, H), flags=cv2.INTER_LINEAR)
            nk.alpha_composite(Image.fromarray(warped))
        crop = nk.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).convert("RGB").resize((2560, 1440), Image.LANCZOS)
        fade = min(1.0, max(0.0, (256.4 - t) / 2.4))            # the song's end fade
        fr = (np.array(crop) * fade).astype(np.uint8)
    enc.stdin.write(fr.tobytes())
enc.stdin.close(); enc.wait()
print(out)
