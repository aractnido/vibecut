"""Band-zoom metadata for vertical phone clips (staging vertical_zoom_metadata.py, the venue's layout): stabilized
clips and pose data live under _derived (stabilized\\<Cam>, people\\<Cam> = extract_people_circle output, vertical shape
kept). Same measurements (band limits, effective detail -> max zoom, shake), GPU. Pose path stored absolute.
Out: metadata\\vertical_zoom\\<clip> (<Cam>).json. Usage: vertical_zoom_show.py NN [NN ...]"""
import glob, json, os, subprocess, sys, time
import numpy as np

ROOT = r"$VIBECUT_SHOW_ROOT"
os.environ["VIBECUT_SHOW_ROOT"] = ROOT
sys.path.insert(0, r"$VIBECUT_STAGING\scripts\lib")
import portrait_zoom as PZ  # noqa: E402
import window_stabilize as WS  # noqa: E402

D = os.path.join(ROOT, "_derived")
OUT = os.path.join(ROOT, "metadata", "vertical_zoom")
os.makedirs(OUT, exist_ok=True)
OUT_H = 1440
nums = sys.argv[1:]
for cam in ("Phone1", "Phone2"):
    for c in sorted(glob.glob(os.path.join(D, "stabilized", cam, "*"))):
        base = os.path.basename(c).rsplit(".", 1)[0]
        if nums and base[:2] not in nums:
            continue
        w, h = WS._dims(c)
        if h <= w:
            continue
        npz = os.path.join(D, "people", cam, base + ".npz")
        rec = {"camera": cam, "clip": c, "pose": npz if os.path.exists(npz) else None}
        t0 = time.time()
        try:
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", c],
                                       capture_output=True, text=True).stdout)
            sw, sh = w, h
            f_eff = PZ.effective_detail(c, 0.0, dur)
            min_h = OUT_H * PZ.REAL_MIN / f_eff
            rec.update(duration=round(dur, 2), size=[sw, sh], f_eff=f_eff, min_window_h=round(min_h),
                       max_zoom=round(sh / min_h, 2))
            if rec["pose"]:
                t, top, bot = PZ.band_limits(npz)
                rec["band"] = {"fps": round(1 / (t[1] - t[0]), 3), "top": np.round(top, 4).tolist(),
                               "bottom": np.round(bot, 4).tolist()}
                bh = (bot - top) * sh
                rec["band_summary"] = {"top_min": round(float(top.min()), 3), "bottom_max": round(float(bot.max()), 3),
                                       "band_h_px_median": round(float(np.median(bh))),
                                       "limited_by_quality_share": round(float(np.mean(bh < min_h)), 3)}
            sk = WS.shake(c, 0.0, dur)
            cor = WS.correction(sk)
            rec["shake"] = {"raw_p95_px": [round(float(np.percentile(np.abs(sk[k]), 95)), 1) for k in ("dx", "dy")],
                            "correction_p95_px": [round(float(np.percentile(np.abs(cor[k]), 95)), 1) for k in ("dx", "dy")],
                            "width_margin_px": round(float(np.ceil(np.percentile(np.abs(cor["dx"]), 99.5))))}
            rec["status"] = "ok"
        except Exception as e:
            rec["status"] = f"error: {e}"[:300]
        json.dump(rec, open(os.path.join(OUT, base + f" ({cam}).json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(f"{cam} {base}: {rec['status']} f_eff={rec.get('f_eff')} max_zoom={rec.get('max_zoom')} "
              f"shake p95={rec.get('shake', {}).get('raw_p95_px')} pose={'yes' if rec['pose'] else 'NO'} "
              f"({time.time() - t0:.0f}s)", flush=True)
