"""Free space of the picture for each lyric line (the band leader: "you don't use the spaces, you just put it down as
closed caption"). Measured on the rendered no-lyrics video itself: for the time a line is on screen, frames at 6 fps are
decoded on the GPU (ffmpeg cuda), people are found with YOLO11x-pose (GPU), and the largest text block that touches no
person in any of those frames is chosen, preferring dark, calm areas (curtain, floor, pillarbox and blur bands) and, in
the same shot, the place the previous line used (so text does not jump for no reason).
Adds to each line of _derived/overnight/tilt_NN_lines.json: "box" [x0,y0,x1,y1] (2560x1440), "rows", "room" (how it was found).
Usage: <venv python> setup/tilt_room.py NN [--video path]"""
import os
import json, subprocess, sys
import numpy as np, torch
from PIL import ImageFont
from ultralytics import YOLO

R = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); n = sys.argv[1]
C = json.load(open(R + f"/_derived/overnight/cams_{n}.json", encoding="utf-8")); import os
title = os.path.basename(C["audio"])[3:].rsplit(".", 1)[0]
video = sys.argv[sys.argv.index("--video") + 1] if "--video" in sys.argv else R + f"/_derived/ReviewCine-nolyrics/{n}-{title}.mp4"
P = R + f"/_derived/overnight/lines_{n}.json"
if not os.path.exists(P):
    P = R + f"/_derived/overnight/tilt_{n}_lines.json"          # 05, the first song made this way
LN = json.load(open(P, encoding="utf-8"))
plan = json.load(open(R + f"/_derived/check/director/{n}-plan.json", encoding="utf-8")); cuts = [s["start"] for s in plan["shots"]]
shot_of = lambda t: max(i for i, c in enumerate(cuts) if c <= t + 1e-6)
OW, OH, SW, SH, G = 2560, 1440, 1280, 720, 20                 # analysis at half size; grid cells of 20 px (40 px in output)
GW, GH = SW // G, SH // G
FONT = os.environ.get("LYRIC_FONT", r"C:\Windows\Fonts\BOOKOSB.TTF")   # the song's lettering, for measuring
F100 = ImageFont.truetype(FONT, 100)
model = YOLO(R + "/yolo11x-pose.pt")
LOW_PEN = float(os.environ.get('ROOM_LOW_PEN', '0'))
MAXS, MINS, KEYK, GAP, PITCH = 150, 62, 1.18, 0.30, 1.08       # font px limits (output), key-word scale, word gap, row pitch


def frames(t0, t1, fps=6):
    nfr = max(2, int(round((t1 - t0) * fps)))
    p = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t0:.3f}", "-i", video, "-t", f"{t1 - t0:.3f}", "-vf", f"fps={fps},scale={SW}:{SH}",
                        "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    k = len(p) // (SW * SH * 3)
    return np.frombuffer(p[:k * SW * SH * 3], np.uint8).reshape(k, SH, SW, 3)


def rows_of(words, r):
    """Balanced split of the words in r rows: (rows, block width, block height) at font size 100."""
    wl = [F100.getlength(w["w"].upper()) * (KEYK if w["key"] else 1.0) for w in words]; gap = 100 * GAP
    m = len(words)
    if r > m:
        return None
    best = None
    def rec(i, left, acc):
        nonlocal best
        if left == 1:
            rows = acc + [list(range(i, m))]
            wd = max(sum(wl[j] for j in row) + gap * (len(row) - 1) for row in rows)
            if best is None or wd < best[1]:
                best = (rows, wd)
            return
        for j in range(i + 1, m - left + 2):
            rec(j, left - 1, acc + [list(range(i, j))])
    rec(0, r, [])
    return best[0], best[1], 100 * (1 + PITCH * (r - 1)) * 1.12


def place(free, cost, words, prev, stretch=False):
    """Largest font whose text block fits in the free mask; returns (score, box, rows, size)."""
    I = np.pad(free.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)       # free-cell count integral
    Cc = np.pad(cost, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    best = None
    for r in (1, 2, 3):
        ro = rows_of(words, r)
        if not ro:
            continue
        rows, bw, bh = ro
        for size in range(MAXS, MINS - 1, -8):
            w_px, h_px = bw * size / 100 + 60 + (0.4 * F100.getlength(words[-1]["w"].upper()) * size / 100 if stretch else 0), bh * size / 100 + 40                # output px incl. glow margin
            gw, gh = int(np.ceil(w_px / 2 / G)), int(np.ceil(h_px / 2 / G))
            if gw > GW - 2 or gh > GH - 2:
                continue
            a = I[gh:, gw:] - I[:-gh, gw:] - I[gh:, :-gw] + I[:-gh, :-gw]          # windows fully free
            ok = a == gw * gh
            ok[:1] = False; ok[-1:] = False; ok[:, :1] = False; ok[:, -1:] = False  # keep one cell off the frame edge
            if not ok.any():
                continue
            c = (Cc[gh:, gw:] - Cc[:-gh, gw:] - Cc[gh:, :-gw] + Cc[:-gh, :-gw]) / (gw * gh)
            sc = size * (1.0 - 0.55 * np.clip(c, 0, 1))
            yy, xx = np.mgrid[0:ok.shape[0], 0:ok.shape[1]]
            sc = sc - 6.0 * np.abs((yy + gh / 2) / GH - 0.5) - 3.0 * np.abs((xx + gw / 2) / GW - 0.5)   # mild pull to the middle
            sc = sc - LOW_PEN * ((yy + gh / 2) / GH > 0.74)                           # a line in the bottom band reads as a caption: avoid when there is room elsewhere
            if prev is not None:                                                    # stay near the previous line's place
                px, py = prev
                sc = sc - 14.0 * (np.hypot((xx + gw / 2) - px, (yy + gh / 2) - py) / GW)
            sc = np.where(ok, sc, -1e9); j = int(sc.argmax()); y, x = divmod(j, ok.shape[1])
            if best is None or sc[y, x] > best[0]:
                best = (float(sc[y, x]), [x * G * 2, y * G * 2, (x + gw) * G * 2, (y + gh) * G * 2], rows, size)
            break                                                                   # the largest size that fits for this r
    return best


UNTIL = float(sys.argv[sys.argv.index("--until") + 1]) if "--until" in sys.argv else 1e9
prev, prev_shot = None, None
for e in LN:
    if e["off"] > UNTIL:
        continue
    if "--missing" in sys.argv and e.get("box"):            # keep measured lines, measure only the new ones
        continue
    fr = frames(e["on"], max(e["off"], e["on"] + 0.4))
    res = model.predict(list(fr), verbose=False, device=0, conf=0.25, imgsz=1280)
    hard = np.zeros((GH, GW), bool); heads = np.zeros((GH, GW), bool)
    for rs in res:
        for b in rs.boxes.xyxy.cpu().numpy():
            x0, y0, x1, y1 = b; w, h = x1 - x0, y1 - y0
            if h < 40:
                continue
            px, py = 0.07 * w + 8, 0.05 * h + 8
            hard[int(max(0, (y0 - py)) // G):int(min(SH, y1 + py) // G) + 1, int(max(0, x0 - px) // G):int(min(SW, x1 + px) // G) + 1] = True
            hy1 = y0 + 0.42 * h; pxh = 0.25 * w + 14
            heads[int(max(0, y0 - 0.12 * h - 10) // G):int(min(SH, hy1) // G) + 1, int(max(0, x0 - pxh) // G):int(min(SW, x1 + pxh) // G) + 1] = True
    g = fr[::2].astype(np.float32).mean(3) / 255                                    # brightness and detail per cell
    lum = g.mean(0).reshape(GH, G, GW, G).mean((1, 3))
    det = (np.abs(np.diff(g, axis=2)).mean(0)[:, :SW - G].reshape(GH, G, GW - 1, G).mean((1, 3)))
    det = np.pad(det, ((0, 0), (0, 1)), mode="edge")
    cost = np.clip(0.9 * lum + 6.0 * det, 0, 1.5)
    sh = shot_of(e["t0"]); pv = prev if sh == prev_shot else None
    ST = e["words"][-1]["w"].lower() == "long"                  # the held last word of the hook stretches: keep room on its right
    b = place(~hard, cost, e["words"], pv, ST); how = "clear of people"
    b2 = place(~heads, cost, e["words"], pv, ST)                 # small text is worse than text over legs: take the bigger one
    if b2 is not None and (b is None or b[3] < float(os.environ.get('ROOM_PREFER_CLEAR', '0.8')) * b2[3]):   # 0.8 for 05; lower = more lines up in the clear space
        b = b2; how = "clear of heads (bodies may be under the text)"
    if b is None:
        gw, gh = GW - 8, 10; b = (0, [160, 1020, 2400, 1400], rows_of(e["words"], 1)[0], MINS); how = "fallback lower third"
    e["box"], e["rows"], e["size_max"], e["room"], e["shot"] = b[1], b[2], b[3], how, sh
    cuts_in = [c for c in cuts if e["on"] + 0.05 < c < e["off"] - 0.05]
    e["cuts_inside"] = [round(c, 2) for c in cuts_in]
    prev, prev_shot = ((b[1][0] + b[1][2]) / 4 / G, (b[1][1] + b[1][3]) / 4 / G), shot_of(e["off"])
    print(f"line {e['i']:2d} {e['on']:7.2f}-{e['off']:7.2f} shot {sh:2d} rows {len(b[2])} size<= {b[3]:3d} box {b[1]}  {how}" + (f"  CUT inside at {cuts_in}" if cuts_in else ""), flush=True)
json.dump(LN, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if UNTIL > 1e8 and n == "05":                                              # the band stop: where the big lamp word goes in the still shot
    fr = frames(212.75, 217.2); res = model.predict(list(fr), verbose=False, device=0, conf=0.25, imgsz=1280)
    hd = np.zeros((GH, GW), bool)
    for rs in res:
        for x0, y0, x1, y1 in rs.boxes.xyxy.cpu().numpy():
            w, h = x1 - x0, y1 - y0
            if h >= 40:
                hd[int(max(0, y0 - 0.12 * h - 10) // G):int(min(SH, y0 + 0.5 * h) // G) + 1, int(max(0, x0 - 0.25 * w - 14) // G):int(min(SW, x1 + 0.25 * w + 14) // G) + 1] = True
    best = None
    for gw, gh in ((36, 24), (32, 22), (28, 20), (24, 18)):   # a block of about 2 x the word, in cells of 40 px
        I = np.pad((~hd).astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        a = I[gh:, gw:] - I[:-gh, gw:] - I[gh:, :-gw] + I[:-gh, :-gw]; ok = a == gw * gh
        if ok.any():
            yy, xx = np.nonzero(ok); j = np.argmin(np.abs(yy + gh / 2 - GH * 0.45) + 0.5 * np.abs(xx + gw / 2 - GW / 2))
            best = dict(cx=int((xx[j] + gw / 2) * G * 2), cy=int((yy[j] + gh / 2) * G * 2), w=gw * G * 2, h=gh * G * 2); break
    json.dump(dict(tilt=best), open(R + f"/_derived/overnight/tilt_{n}_extra.json", "w"), indent=1); print("TILT block", best)
