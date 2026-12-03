"""Director plan for 15 Creep (draft). Writes metadata/shot_overrides/15.director.json and _derived/check/director/15-plan.json."""
import json, math, os
from collections import Counter
import numpy as np
R = r"$VIBECUT_SHOW_ROOT"
FPS = 30000 / 1001
DYN = json.load(open(R + r"\metadata\dynamics\15.json"))
BARS, INT, SECS = DYN["bars"], DYN["bar_intensity"], DYN["sections"]
DIM = {"nikon": (3840, 2160), "gopro1": (2458, 1382), "gopro2": (2150, 1208), "c2": (3840, 2160), "c1": (2160, 3840), "g1s": (3840, 2160)}
FILE = {"nikon": "_derived/media/Nikon/15-Creep.mp4, file t = song - 1.106",
        "gopro1": "_derived/corrected/GoPro1/15-Creep.mp4, file t = song",
        "gopro2": "_derived/corrected/GoPro2/15-Creep.mp4, file t = song - 1.12",
        "c2": "_derived/stabilized/Phone1/15-Creep-02.MOV, file t = song - 48.942",
        "c1": "_derived/stabilized/Phone1/15-Creep-01 (the band leader).MOV (portrait 2160x3840), file t = song - 1.656",
        "g1s": "_derived/media/GoPro1src/15-Creep.mp4 (original 3840x2160, LEFT half = the crowd), file t = song"}
OFF = {"nikon": 1.106, "gopro1": 0.0, "gopro2": 1.12, "c2": 48.942}
HEADF = {"nikon": r"Nikon\15-Creep.json", "gopro1": r"GoPro1\15-Creep.json", "gopro2": r"GoPro2\15-Creep.json",
         "c2": r"Phone1\15-Creep-02.json"}
HEAD = {}
for c, f in HEADF.items():
    d = json.load(open(R + r"\_derived\head" + "\\" + f))
    HEAD[c] = (d["fps"], {int(k): v for k, v in d["smooth"].items() if v}, {int(k): v[4] for k, v in d["frames"].items() if v})

# per camera: min h, max h of a 4:3 crop (frame-height fractions), allowed area
LIM = {"nikon": (0.24, 0.90, (0.0, 0.10, 0.80, 1.0)), "gopro1": (0.69, 0.80, (0.30, 0.0, 1.0, 1.0)),
       "gopro2": (0.56, 0.72, (0.10, 0.0, 0.725, 0.90)), "c2": (0.26, 0.90, (0.0, 0.10, 1.0, 1.0)),
       "c1": (0.20, 0.42, (0.0, 0.0, 1.0, 1.0)), "g1s": (0.40, 0.55, (0.0, 0.45, 0.50, 1.0))}


def k43(c):
    W, H = DIM[c]
    return H / W * 4 / 3


# presets: (cx, cy, h, zoom anchor)
P = {
    ("nikon", "ROOM"): (0.4625, 0.55, 0.90, (0.56, 0.36)), ("nikon", "CROWD"): (0.48, 0.625, 0.75, (0.48, 0.70)),
    ("nikon", "GUITAR_MCU"): (0.40, 0.4665, 0.333, (0.409, 0.38)), ("nikon", "GUITAR_HANDS"): (0.43, 0.57, 0.30, (0.43, 0.56)),
    ("nikon", "BASS"): (0.785, 0.5665, 0.333, (0.75, 0.56)), ("nikon", "PHONE3"): (0.125, 0.4965, 0.333, (0.04, 0.43)),
    ("nikon", "FLARE"): (0.43, 0.2735, 0.347, (0.40, 0.20)), ("nikon", "FLARE_R"): (0.71, 0.30, 0.40, (0.74, 0.25)),
    ("gopro1", "WIDE"): (0.70, 0.60, 0.80, (0.876, 0.343)), ("gopro1", "GUITAR"): (0.5585, 0.545, 0.69, (0.54, 0.42)),
    ("gopro1", "FLARE"): (0.7415, 0.345, 0.69, (0.85, 0.15)),
    ("gopro2", "WIDE"): (0.37, 0.44, 0.72, (0.37, 0.30)), ("gopro2", "CROWD"): (0.365, 0.60, 0.60, (0.37, 0.60)),
    ("c2", "WIDE"): (0.5575, 0.55, 0.90, (0.60, 0.42)), ("c2", "GUITAR"): (0.3875, 0.55, 0.50, (0.38, 0.45)),
    ("c2", "GUITAR"): (0.345, 0.615, 0.33, (0.35, 0.60)),
    ("g1s", "CROWD"): (0.2175, 0.75, 0.50, (0.22, 0.72)),
    ("c1", "BASS_MS"): (0.68, 0.5675, 0.235, (0.66, 0.51)), ("c1", "DRUMS"): (0.249, 0.525, 0.21, (0.21, 0.51)),
}
HEADFRAME = {"MS": (6.0, 0.28), "MCU": (4.2, 0.30), "CU": (3.0, 0.38)}   # crop h = k * head size; head centre at frac from top


def head_at(c, t):
    fps, sm, _ = HEAD[c]
    i = int(round((t - OFF[c]) * fps))
    ks = [j for j in range(i - 3, i + 4) if j in sm] or [min(sm, key=lambda j: abs(j - i))]
    v = np.median(np.array([sm[j] for j in ks]), 0)
    W, H = DIM[c]
    return v[0] / W, v[1] / H, v[2] / H


def facing(c, t0, t1):
    if c not in HEAD:
        return None
    fps, _, fa = HEAD[c]
    v = [fa[j] for j in range(int((t0 - OFF[c]) * fps), int((t1 - OFF[c]) * fps) + 1) if j in fa]
    return {k: round(v.count(k) / max(len(v), 1), 2) for k in set(v)}


def rect(c, cx, cy, h):
    lo = LIM[c][2]
    h = min(h, lo[3] - lo[1], (lo[2] - lo[0]) / k43(c))
    w = h * k43(c)
    x0 = min(max(cx - w / 2, lo[0]), lo[2] - w)
    y0 = min(max(cy - h / 2, lo[1]), lo[3] - h)
    return [round(x0, 4), round(y0, 4), round(x0 + w, 4), round(y0 + h, 4)]


def bass_rect(c, t, size):
    hx, hy, hs = head_at(c, t)
    if c == "gopro1":                       # GoPro1 stays within 1.45x (the band leader's rule): h 0.69, head high in frame
        h = 0.69
        return rect(c, hx - 0.03, hy - 0.25 * h + h / 2, h)
    k, top = HEADFRAME[size]
    h = max(k * hs, LIM[c][0])
    return rect(c, hx, hy - top * h + h / 2, h)


def scale(c, r, f, anchor):
    h0 = r[3] - r[1]
    h = min(max(h0 * f, LIM[c][0]), LIM[c][1])
    fr = h / h0
    ax, ay = anchor
    return rect(c, ax + ((r[0] + r[2]) / 2 - ax) * fr, ay + ((r[1] + r[3]) / 2 - ay) * fr, h)


def base(c, fr, t):
    if fr.startswith("BASS") and c in HEAD:
        size = fr.split("_")[1] if "_" in fr else None
        hx, hy, _ = head_at(c, t)
        return bass_rect(c, t, size), (hx, hy)
    cx, cy, h, an = P[(c, fr)]
    return rect(c, cx, cy, h), an


def snap(t):
    return round(round(t * FPS) / FPS, 4)


S = []


def s(t, cam, fr, mv, rate, subj, why, **ex):
    S.append([t, cam, fr, mv, rate, subj, why, ex])


exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots15.py"), encoding="utf-8").read())
END = 241.0
CAMSRC = {"nikon": "nikon", "gopro1": "gopro1", "gopro2": "gopro2", "c2": "phone1", "c1": "phone1", "g1s": "anchor"}
CAMNAME = {"nikon": "Nikon", "gopro1": "GoPro1", "gopro2": "GoPro2", "c2": "Phone1-02", "c1": "Phone1-01", "g1s": "GoPro1src-left"}


def sec_of(t):
    for x in SECS:
        if x["t0"] <= t < x["t1"]:
            return x["name"]
    return SECS[-1]["name"]


def inten(t0, t1):
    v = [INT[i] for i, b in enumerate(BARS) if i < len(INT) and b < t1 and (i + 1 == len(BARS) or BARS[i + 1] > t0)]
    if t0 < BARS[0]:
        v.append(INT[0])
    return round(max(v), 3) if v else None


shots, plan = [], []
for i, (t, cam, fr, mv, rate, subj, why, ex) in enumerate(S):
    t0 = snap(t)
    t1 = snap(S[i + 1][0]) if i + 1 < len(S) else END
    d = t1 - t0
    if mv == "pull":
        a, b = fr.split(">")
        rfrom, _ = base(cam, a, t0 + 0.05)
        rto, _ = base(cam, b, t1)
    else:
        r, an = base(cam, fr, t0 + 0.05)
        if mv == "static" or rate == 0:
            rfrom = rto = r
        else:
            f = math.exp(rate * d)
            wide, tight = scale(cam, r, f, an), scale(cam, r, 1 / f, an)
            hw, hr = wide[3] - wide[1], r[3] - r[1]
            if mv == "in":
                rfrom, rto = (wide, r) if hw > hr * 1.001 else (r, tight)
            else:
                rfrom, rto = (r, wide) if hw > hr * 1.001 else (tight, r)
        if fr.startswith("BASS") and cam in HEAD and d > 0.5:   # follow the head: the end rect sits on his head at the shot end
            hx0, hy0, _ = head_at(cam, t0 + 0.05)
            hx1, hy1, _ = head_at(cam, t1 - 0.05)
            hh = rto[3] - rto[1]
            rto = rect(cam, (rto[0] + rto[2]) / 2 + (hx1 - hx0), (rto[1] + rto[3]) / 2 + (hy1 - hy0), hh)
    act = round(math.log((rfrom[3] - rfrom[1]) / (rto[3] - rto[1])) / d, 3) if d > 0 else 0
    needs = ["aspect_4_3"]
    if abs(act) > 1e-3:
        needs.append("continuous_zoom")
    if cam in ("c1", "c2"):
        needs.append("phone_crop_move")
    if cam == "g1s":
        needs.append("source_gopro1src (timeline camera 'anchor' = GoPro1 original 4K; needs a camera folder/keep rect for 'move')")
    if fr.startswith("BASS"):
        needs.append("head_track_follow" if cam != "c1" else "head_track (Phone1-01 has none)")
    for k, n in (("flash", "flash_frames"), ("whiteout", "whiteout"), ("haze", "white_haze"), ("silhouette", "silhouette_audience"),
                 ("fade_in", "fade_from_black"), ("fade_out", "fade_to_black"), ("black", "black_frame")):
        if ex.get(k):
            needs.append(n)
    if cam == "c2" and fr.endswith("_CU"):
        needs.append("face_zoom")
    W, H = DIM[cam]
    o = {"start": t0, "end": round(t1, 4), "source": CAMSRC[cam], "cut": "plain"}
    if cam in ("nikon", "gopro1", "gopro2", "g1s"):
        o["mode"] = "land"
    if cam in ("c1", "c2"):
        o["clip"] = "15-Creep-01 (the band leader).MOV" if cam == "c1" else "15-Creep-02.MOV"
    o["move"] = {"from": rfrom, "to": rto, "ease": [0.0, 1.0],
                 "profile": "linear_log" if abs(act) > 1e-3 else "static", "rate_log_per_s": act}
    o["subject"] = subj
    o["framing"] = fr
    if fr.startswith("BASS"):
        o["track"] = "the band leader"
    for k in ("flash", "whiteout", "haze", "silhouette", "fade_in", "fade_out", "black"):
        if k in ex:
            o[{"flash": "flash_frames", "silhouette": "silhouette_audience"}.get(k, k)] = ex[k]
    o["why"] = f"{why} [{sec_of(t0)}, bar intensity {inten(t0, t1)}]"
    o["needs"] = needs
    shots.append(o)
    plan.append({"i": i + 1, "start": t0, "end": round(t1, 4), "dur": round(d, 3), "camera": CAMNAME[cam],
                 "subject": subj, "framing": fr,
                 "rect_start_px": [round(v * q) for v, q in zip(rfrom, (W, H, W, H))],
                 "rect_end_px": [round(v * q) for v, q in zip(rto, (W, H, W, H))],
                 "zoom_x": round((rfrom[3] - rfrom[1]) / (rto[3] - rto[1]), 3),
                 "upscale_at_1440_end": round(1440 / ((rto[3] - rto[1]) * H), 2),
                 "move": "static" if abs(act) < 1e-3 else ("servo zoom in" if act > 0 else "servo zoom out"),
                 "rate_log_per_s": act, "cut": "plain (hard)", "flash_frames": ex.get("flash", 0),
                 "special": [k for k in ("whiteout", "haze", "silhouette", "fade_in", "fade_out", "black") if ex.get(k)],
                 "thumb_t": round((t0 + t1) / 2, 3), "section": sec_of(t0), "intensity": inten(t0, t1),
                 "bass_facing": facing(cam, t0, t1) if fr.startswith("BASS") else None, "why": why})

# ---- checks ----
adj = []
for a, b in zip(plan, plan[1:]):
    if a["camera"][:6] == b["camera"][:6]:
        ov = not (a["rect_end_px"][2] < b["rect_start_px"][0] or b["rect_start_px"][2] < a["rect_end_px"][0])
        adj.append((a["i"], b["i"], a["camera"], a["framing"], b["framing"], "OVERLAP" if ov else "disjoint"))
print("shots", len(plan), "median", np.median([p["dur"] for p in plan]), "min", min(p["dur"] for p in plan))
print("same-camera adjacent:", adj)
for p in plan:
    if p["upscale_at_1440_end"] > 2.7 or p["dur"] < 0.25:
        print("CHECK", p["i"], p["start"], p["camera"], p["framing"], p["upscale_at_1440_end"], p["dur"])
    if p["bass_facing"] and p["bass_facing"].get("back", 0) > 0:
        print("BACK", p["i"], p["start"], p["camera"], p["bass_facing"])
tot, cams = Counter(), Counter()
for p in plan:
    tot[p["subject"]] += p["dur"]
    cams[p["camera"]] += p["dur"]
print("subjects %", {k: round(v / END * 100, 1) for k, v in tot.most_common()})
print("cameras %", {k: round(v / END * 100, 1) for k, v in cams.most_common()})
for sname in [x["name"] for x in SECS]:
    ps = [p for p in plan if p["section"] == sname]
    if ps:
        print(sname, len(ps), "median %.2f" % np.median([p["dur"] for p in ps]),
              "flash", sum(1 for p in ps if p["flash_frames"]), "rate med %.3f" % np.median([abs(p["rate_log_per_s"]) for p in ps]))

out = {"why": TOP_WHY, "draft": True, "song": "15", "fps": round(FPS, 5), "global_needs": GLOBAL_NEEDS, "shots": shots}
json.dump(out, open(R + r"\metadata\shot_overrides\15.director.json", "w", encoding="utf-8"), indent=1)
os.makedirs(R + r"\_derived\check\director", exist_ok=True)
json.dump({"song": "15", "title": "Creep", "fps": round(FPS, 5), "n_shots": len(plan),
           "median_shot_s": float(np.median([p["dur"] for p in plan])), "sources": {CAMNAME[k]: v for k, v in FILE.items()},
           "rect_format": "source pixels [x0, y0, x1, y1] of a 4:3 crop; Phone1-01 in display (portrait) pixels",
           "shots": plan}, open(R + r"\_derived\check\director\15-plan.json", "w", encoding="utf-8"), indent=1)
print("written")
