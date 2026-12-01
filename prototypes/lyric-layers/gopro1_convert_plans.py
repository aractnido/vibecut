"""Convert every director plan's GoPro1 framings from the old picture to the corrected one (setup/gopro1_map.py).
Backup first: <plan>.pre-g1fix.json (once). A converted rect keeps its aspect; one that would leave the new picture is
shifted back inside (and shrunk only if it is larger than the picture); each such case is listed.
Usage: py setup/gopro1_convert_plans.py [NN ...]"""
import glob, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
import gopro1_map as G

NW, NH = G.X1 - G.X0, G.Y1 - G.Y0
NW, NH = NW // 2 * 2, NH // 2 * 2


def fit(r):
    x0, y0, x1, y1 = r; w, h = x1 - x0, y1 - y0; k = min(1.0, NW / w, NH / h)
    if k < 1:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w, h = w * k, h * k; x0, y0 = cx - w / 2, cy - h / 2
    x0 = min(max(x0, 0), NW - w); y0 = min(max(y0, 0), NH - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)], k < 1


nums = sys.argv[1:] or [os.path.basename(p)[:2] for p in sorted(glob.glob(os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"_derived\check\director\[0-9][0-9]-plan.json")))]
for n in nums:
    p = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), rf"_derived\check\director\{n}-plan.json"); bk = p.replace("-plan.json", "-plan.pre-g1fix.json")
    P = json.load(open(p, encoding="utf-8"))
    if P.get("gopro1_geometry") == "corrected-2026-11-30":
        print(n, "already converted"); continue
    if not os.path.exists(bk):
        shutil.copy2(p, bk)
    cnt, moved, shrunk = 0, [], []
    def conv(r, tag):
        global cnt
        new = G.rect_old_to_new(r); f, sh = fit(new); cnt += 1
        if f != new: (shrunk if sh else moved).append(tag)
        return f
    for s in P["shots"]:
        if s.get("camera") == "GoPro1":
            for k in ("rect_start_px", "rect_end_px"):
                if s.get(k): s[k] = conv(s[k], f"shot {s['i']} {k}")
        for j, q in enumerate(s.get("panels") or []):
            if q["camera"] == "GoPro1": q["rect"] = conv(q["rect"], f"shot {s['i']} panel {j}")
    P["gopro1_geometry"] = "corrected-2026-11-30"
    P["gopro1_note"] = f"GoPro1 rects converted to _derived/media/GoPro1 ({NW}x{NH}, band leader's calibration 2026-11-30) by setup/gopro1_convert_plans.py; old plan: {os.path.basename(bk)}"
    json.dump(P, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{n}: {cnt} GoPro1 rects converted; shifted inside: {len(moved)}; shrunk: {len(shrunk)}" + (f" -> {moved[:4] + shrunk[:4]}" if moved or shrunk else ""))
