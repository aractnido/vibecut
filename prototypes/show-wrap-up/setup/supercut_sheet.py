"""Contact sheets for the supercut pick: one row per (song, time), one frame per camera that covers it (GPU decode).
rows json: [{"label": "...", "song": "10", "t": 66.0}, ...]   Usage: python setup/supercut_sheet.py rows.json out_prefix [--rows 9] [--w 400]"""
import argparse, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"
ap = argparse.ArgumentParser(); ap.add_argument("rows"); ap.add_argument("out"); ap.add_argument("--per", type=int, default=9); ap.add_argument("--w", type=int, default=400)
ap.add_argument("--cams", default="Nikon,GoPro2,GoPro1,Phone1,Phone2"); a = ap.parse_args()
ROWS = json.load(open(a.rows, encoding="utf-8")); CAMS = a.cams.split(","); TMP = R + "/_derived/check/supercut/tmp"; os.makedirs(TMP, exist_ok=True)
_T = None; _D = {}


def dur(p):
    if p not in _D:
        _D[p] = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip() or 0)
    return _D[p]


def cams_of(N):
    """{camera: [(file, off, t0, t1)]}: the song's table, or built from timeline.json for songs rendered by the older tool."""
    p = f"{R}/_derived/overnight/cams_{N}.json"
    if os.path.exists(p):
        return {k: [tuple(x) for x in v] for k, v in json.load(open(p, encoding="utf-8"))["cams"].items()}
    global _T
    _T = _T or json.load(open(R + "/timeline.json", encoding="utf-8"))["cameras"]; out = {}
    for cam in ("GoPro1", "GoPro2", "Nikon", "Phone1", "Phone2"):
        for e in _T.get(cam, []):
            if e.get("song_num") == N and os.path.exists(e["file"]):
                o = float(e.get("offset_in_song", 0.0)); out.setdefault(cam, []).append((e["file"], o, max(0.0, o), o + dur(e["file"])))
    return out


def grab(job):
    i, cam, p, ft = job; o = f"{TMP}/{i:03d}_{cam}.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-hwaccel", "cuda", "-ss", f"{max(0, ft):.3f}", "-i", p, "-frames:v", "1", "-vf", f"scale={a.w}:-2", "-q:v", "3", o], capture_output=True, text=True)
    return (i, cam, o if os.path.exists(o) and r.returncode == 0 else None)


jobs = []
for i, r in enumerate(ROWS):
    C = cams_of(r["song"])
    for cam in CAMS:
        for p, off, t0, t1 in C.get(cam, []):
            if t0 <= r["t"] < t1:
                jobs.append((i, cam, p, r["t"] - off)); break
with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(grab, jobs))
got = {(i, cam): o for i, cam, o in res if o}
f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20); fs = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
H = a.w * 9 // 16; VW = H * 9 // 16; LW = 190; colw = [a.w if c in ("Nikon", "GoPro2", "GoPro1") else VW + 60 for c in CAMS]
for s in range(0, len(ROWS), a.per):
    part = ROWS[s:s + a.per]; im = Image.new("RGB", (LW + sum(colw) + 6 * len(CAMS), (H + 6) * len(part) + 24), (18, 18, 18)); d = ImageDraw.Draw(im)
    x = LW
    for c, w in zip(CAMS, colw):
        d.text((x + 4, 2), c, font=fs, fill=(160, 160, 160)); x += w + 6
    for k, r in enumerate(part):
        y = 24 + k * (H + 6); i = s + k
        d.text((6, y + 4), str(i + 1), font=f, fill=(255, 220, 90)); d.text((6, y + 32), f"{r['song']} @ {r['t']:.1f}", font=fs, fill=(230, 230, 230))
        for j, ln in enumerate(str(r.get("label", "")).split("|")):
            d.text((6, y + 54 + 18 * j), ln[:24], font=fs, fill=(170, 170, 170))
        x = LW
        for c, w in zip(CAMS, colw):
            o = got.get((i, c))
            if o:
                t = Image.open(o).convert("RGB")
                if t.size[0] < t.size[1] or c in ("Phone1", "Phone2") and t.size[0] <= t.size[1]:
                    t = t.resize((VW, H))
                else:
                    t = t.resize((min(w, int(H * t.size[0] / t.size[1])), H))
                im.paste(t, (x, y))
            x += w + 6
    o = f"{a.out}_{s // a.per + 1}.jpg"; im.save(o, quality=88); print(o, im.size)
