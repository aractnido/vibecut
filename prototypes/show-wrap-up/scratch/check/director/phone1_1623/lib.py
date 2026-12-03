"""Helpers for the Phone1 / GoPro2-room recut (songs 16 17 19 20 21 23, room-only 13 18). Roles only, no names."""
import json, math, os, shutil, bisect
R = r"$VIBECUT_SHOW_ROOT"; D = R + r"\_derived\check\director"; FPS = 30
ROOM_W = [1400, 650, 3300, 1719]      # GoPro2 room: stage + BAND sign + dance floor + tables (zoom 1.35), right of the tripod
ROOM_T = [1500, 760, 3100, 1660]      # GoPro2 room, tighter end of a push (zoom 1.6): stage from the floor, dancers in front


def load(n):
    """Always the pre-phone1 backup (edit scripts are re-runnable from it)."""
    return json.load(open(rf"{D}\{n}-plan.pre-phone1.json", encoding="utf-8"))


def backup(n):
    b = rf"{D}\{n}-plan.pre-phone1.json"
    if not os.path.exists(b):
        shutil.copy2(rf"{D}\{n}-plan.json", b)
    return b


def dyn(n):
    return json.load(open(rf"{R}\metadata\dynamics\{n}.json", encoding="utf-8"))


def ctx(d, t):
    sec = [s["name"] for s in d["sections"] if s["t0"] <= t + 1e-3][-1]
    k = max(0, bisect.bisect_right(d["bars"], t + 1e-3) - 1)
    return sec, round(d["bar_intensity"][min(k, len(d["bar_intensity"]) - 1)], 2)


def snap_bar(d, t):
    return min(d["bars"], key=lambda b: abs(b - t))


def zoom(r, H=1440):
    return round(H / (r[3] - r[1]), 3)


def mk(n, d, cam, t0, t1, r0, r1, subject, roles, why, src_file, offset, **kw):
    sec, it = ctx(d, (t0 + t1) / 2)
    z0, z1 = zoom(r0), zoom(r1)
    s = dict(start=round(t0, 3), end=round(t1, 3), dur=round(t1 - t0, 3), start_frame=round(t0 * FPS), end_frame=round(t1 * FPS),
             camera=cam, subject=subject, roles_visible=roles, framing=kw.pop("framing", subject.upper()),
             rect_start_px=[int(v) for v in r0], rect_end_px=[int(v) for v in r1], zoom_start=z0, zoom_end=z1, panels=None,
             source_file=src_file, file_t_start=round(t0 - offset, 3), _off=offset, aspect=kw.pop("aspect", "16:9"), fill=kw.pop("fill", None),
             freeze=False, move=kw.pop("move", "held" if r0 == r1 else "slow push in"),
             rate_log_per_s=round(abs(math.log(z1 / z0)) / (t1 - t0), 4), cut="plain (hard)", special=kw.pop("special", []),
             needs=kw.pop("needs", []), thumb_t=round((t0 + t1) / 2, 2), section=sec, intensity=it, why=why)
    s.update(kw)
    return s


def phone1(n, d, t0, t1, r0, r1, subject, roles, why, fname, offset, **kw):
    return mk(n, d, "Phone1", t0, t1, r0, r1, subject, roles, why, "_derived/stabilized/Phone1/" + fname, offset,
              aspect=kw.pop("aspect", "9:16"), fill=kw.pop("fill", "blur"), stab="slow_sway_half", framing=kw.pop("framing", "PORTRAIT " + subject.upper()),
              special=kw.pop("special", ["portrait full height, blur fill (another show)"]), move=kw.pop("move", "slow push in (eased, constant log speed, from the bar line)"), **kw)


def splice(P, new):
    """Insert new shots; existing shots overlapping them are trimmed or dropped. Returns the list of replaced old indices."""
    out, gone = [], []
    B = sorted({x for s in P["shots"] for x in (s["start"], s["end"])})
    for q in new:                                   # snap new edges to existing cut points within 0.03 s
        for k in ("start", "end"):
            b = min(B, key=lambda x: abs(x - q[k]))
            if abs(b - q[k]) < 0.03: q[k] = b
        q["dur"] = round(q["end"] - q["start"], 3)
        if q.get("file_t_start") is not None and q.get("_off") is not None: q["file_t_start"] = round(q["start"] - q.pop("_off"), 3)
    for s in P["shots"]:
        segs = [(s["start"], s["end"])]
        for q in new:
            nxt = []
            for a, b in segs:
                if b <= q["start"] + 1e-6 or a >= q["end"] - 1e-6:
                    nxt.append((a, b))
                else:
                    if a < q["start"] - 1e-6: nxt.append((a, q["start"]))
                    if b > q["end"] + 1e-6: nxt.append((q["end"], b))
            segs = nxt
        if segs != [(s["start"], s["end"])]:
            gone.append(s["i"])
        for a, b in segs:
            if b - a < 0.4:
                print(f"  WARNING sliver {a:.2f}-{b:.2f} of old shot {s['i']} dropped (neighbour extended)"); continue
            c = dict(s); c["start"], c["end"] = round(a, 3), round(b, 3)
            if (a, b) != (s["start"], s["end"]):
                c["why"] = s["why"] + f" [trimmed to {a:.2f}-{b:.2f} around a Phone1/room shot]"
            out.append(c)
    out += new
    out.sort(key=lambda s: s["start"])
    # close gaps left by dropped slivers: extend the previous shot
    for k in range(1, len(out)):
        if out[k]["start"] - out[k - 1]["end"] > 1e-3:
            out[k - 1]["end"] = out[k]["start"]
    P["shots"] = out
    return gone


def finalize(P, fps=None):
    fps = fps or P.get("fps", FPS)
    for k, s in enumerate(P["shots"]):
        s["i"] = k; s["dur"] = round(s["end"] - s["start"], 3)
        s["start_frame"], s["end_frame"] = round(s["start"] * fps), round(s["end"] * fps)
        if "thumb_t" in s: s["thumb_t"] = round((s["start"] + s["end"]) / 2, 2)
        if s.get("file_t_start") is not None and s.get("_off") is not None: pass
    sh = P["shots"]; P["n_shots"] = len(sh)
    ds = sorted(s["end"] - s["start"] for s in sh)
    if "median_shot_s" in P: P["median_shot_s"] = round(ds[len(ds) // 2], 2)
    if "mean_shot_s" in P: P["mean_shot_s"] = round(sum(ds) / len(ds), 2)
    for a, b in zip(sh, sh[1:]):
        assert abs(a["end"] - b["start"]) < 1e-3, (a["i"], a["end"], b["start"])


def save(n, P):
    json.dump(P, open(rf"{D}\{n}-plan.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def register(n, fname, offset, t_from, t_to):
    p = rf"{R}\_derived\overnight\cams_{n}.json"; b = rf"{D}\phone1_1623\cams_{n}.pre-phone1.json"
    if not os.path.exists(b): shutil.copy2(p, b)
    C = json.load(open(p, encoding="utf-8")); full = rf"{R}\_derived\stabilized\Phone1\{fname}"
    L = [x for x in C["cams"].get("Phone1", []) if os.path.basename(x[0]) != fname]
    L.append([full, offset, t_from, t_to]); L.sort(key=lambda x: x[2]); C["cams"]["Phone1"] = L
    json.dump(C, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def share(P):
    tot = {}
    for s in P["shots"]: tot[s["camera"]] = tot.get(s["camera"], 0) + s["end"] - s["start"]
    T = sum(tot.values()); return {k: f"{v:.1f}s {100 * v / T:.1f}%" for k, v in sorted(tot.items())}


def cam_src(n, cam):
    C = json.load(open(rf"{R}\_derived\overnight\cams_{n}.json", encoding="utf-8"))["cams"][cam][0]
    return "_derived/media/" + cam + "/" + os.path.basename(C[0]), C[1]


def room(n, d, t0, t1, mode, why):
    f, off = cam_src(n, "GoPro2")
    r0, r1 = {"push": (ROOM_W, ROOM_T), "pull": (ROOM_T, ROOM_W), "held": (ROOM_W, ROOM_W)}[mode]
    return mk(n, d, "GoPro2", t0, t1, r0, r1, "room", ["crowd", "keys", "guitar", "drums", "bass"],
              why + " [GoPro2 = the room (band leader 2026-12-01): stage, BAND sign and dance floor from the back, right of the tripod]",
              f, off, framing="ROOM (stage + BAND sign + dance floor)", move={"push": "slow push in", "pull": "slow pull out", "held": "held"}[mode])


def band(n, d, cam, t0, t1, r0, r1, subject, roles, why, **kw):
    f, off = cam_src(n, cam)
    return mk(n, d, cam, t0, t1, r0, r1, subject, roles, why, f, off, **kw)
