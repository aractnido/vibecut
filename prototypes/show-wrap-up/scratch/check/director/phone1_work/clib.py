import json, os, shutil, math, statistics, copy
ROOT = r"$VIBECUT_SHOW_ROOT"
STAB = ROOT + r"\_derived\stabilized\Phone1"
SYNC = {d["file"]: d for d in json.load(open(ROOT + r"\_derived\check\sync\phones_Phone1.json", encoding="utf-8"))}

def load(n):
    return json.load(open(ROOT + rf"\_derived\check\director\{n}-plan.json", encoding="utf-8"))

def dyn(n):
    d = json.load(open(ROOT + f"/metadata/dynamics/{n}.json", encoding="utf-8")); return d

def intensity(d, t):
    b = d["bars"]; bi = d["bar_intensity"]; k = max(i for i in range(len(b)) if b[i] <= t + 1e-6) if t >= b[0] else 0
    return round(bi[k], 3)

def rect_aspect(cx, cy, h, aspect, W=2160, H=3840):
    a = {"9:16": 810 / 1440, "4:3": 4 / 3, "16:9": 16 / 9}[aspect]
    w = h * a
    if w > W: w = W; h = w / a
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)]

def phone1(file, start, end, r0, r1, aspect, subject, roles, framing, section, inten, why, offset=None, W=2160, H=3840, fill="blur"):
    off = SYNC[file]["start"] if offset is None else offset
    PH = 1440
    z0, z1 = PH / (r0[3] - r0[1]), PH / (r1[3] - r1[1])
    rate = abs(math.log((r0[3] - r0[1]) / (r1[3] - r1[1]))) / (end - start)
    s = dict(start=round(start, 2), end=round(end, 2), dur=round(end - start, 2), camera="Phone1", subject=subject, roles_visible=roles,
             framing=framing, rect_start_px=r0, rect_end_px=r1, zoom_start=round(z0, 3), zoom_end=round(z1, 3), panels=None,
             source_file=f"_derived/stabilized/Phone1/{file}", file_t_start=round(start - off, 3), aspect=aspect,
             fill=(fill if aspect == "9:16" else None), freeze=False,
             move=("slow push in (eased, constant log speed, from the bar line)" if r1[3] - r1[1] < r0[3] - r0[1] - 1 else "held"),
             rate_log_per_s=round(rate, 4), cut="plain (hard)",
             special=(["portrait full height, blur fill (another show)"] if aspect == "9:16" else ["4:3 crop of the portrait phone (the band spread across it)"]),
             needs=[], stab="slow_sway_half", thumb_t=round((start + end) / 2, 2), section=section, intensity=inten, why=why)
    return s

def trim(s, start=None, end=None):
    s = copy.deepcopy(s)
    if start is not None:
        if s.get("file_t_start") is not None: s["file_t_start"] = round(s["file_t_start"] + start - s["start"], 3)
        s["start"] = round(start, 2)
    if end is not None: s["end"] = round(end, 2)
    s["dur"] = round(s["end"] - s["start"], 2); s["thumb_t"] = round((s["start"] + s["end"]) / 2, 2)
    return s

def save(n, plan, shots, note):
    p = ROOT + rf"\_derived\check\director\{n}-plan.json"; b = ROOT + rf"\_derived\check\director\{n}-plan.pre-phone1.json"
    if not os.path.exists(b): shutil.copy2(p, b)
    shots = sorted(shots, key=lambda s: s["start"])
    for a, c in zip(shots, shots[1:]):
        assert abs(a["end"] - c["start"]) < 0.011, (a["start"], a["end"], c["start"])
    fps = plan.get("fps", 30)
    for i, s in enumerate(shots):
        s["i"] = i
        if "start_frame" in s: s["start_frame"] = round(s["start"] * fps); s["end_frame"] = round(s["end"] * fps)
    plan["shots"] = shots
    if "n_shots" in plan: plan["n_shots"] = len(shots)
    d = [s["end"] - s["start"] for s in shots]
    if "median_shot_s" in plan: plan["median_shot_s"] = round(statistics.median(d), 2)
    if "mean_shot_s" in plan: plan["mean_shot_s"] = round(statistics.mean(d), 2)
    if "version" in plan: plan["version"] = str(plan["version"]) + " | phone1 recut 2026-12-01: " + note
    json.dump(plan, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    tot = shots[-1]["end"] - shots[0]["start"]; cl = sum(x for s, x in zip(shots, d) if s["camera"] == "Phone1")
    print(f"saved {p}: {len(shots)} shots, Phone1 {cl:.2f} s of {tot:.1f} s = {100*cl/tot:.1f} %")
    return shots

def register(n, files):
    """files: [(file, from, to)] -> cams_NN.json Phone1 entry (backup first)."""
    p = ROOT + rf"\_derived\overnight\cams_{n}.json"; b = p.replace(".json", ".pre-phone1.json")
    if not os.path.exists(b): shutil.copy2(p, b)
    c = json.load(open(p, encoding="utf-8"))
    c["cams"]["Phone1"] = [[os.path.join(STAB, f), SYNC[f]["start"] if off is None else off, a, z] for f, a, z, off in files]
    json.dump(c, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("registered", p, c["cams"]["Phone1"])

def to43(s, cy, h0=1590, h1=1440, cx=1080, dy=-30, why_add=""):
    s["rect_start_px"] = rect_aspect(cx, cy, h0, "4:3"); s["rect_end_px"] = rect_aspect(cx, cy + dy, h1, "4:3")
    s["aspect"] = "4:3"; s["fill"] = None; s["framing"] = "4:3 FACE-ON (from the portrait)"
    s["special"] = ["4:3 crop of the portrait phone (band leader 2026-12-01: 4:3 is fine; her full-height portrait is mostly ceiling and floor)"]
    r0, r1 = s["rect_start_px"], s["rect_end_px"]
    s["zoom_start"] = round(1440 / (r0[3] - r0[1]), 3); s["zoom_end"] = round(1440 / (r1[3] - r1[1]), 3)
    s["rate_log_per_s"] = round(abs(math.log((r0[3] - r0[1]) / (r1[3] - r1[1]))) / (s["end"] - s["start"]), 4)
    s["move"] = "slow push in (eased, constant log speed, from the bar line)" if r1[3] - r1[1] < r0[3] - r0[1] - 1 else "held"
    if why_add: s["why"] += " " + why_add
    return s
