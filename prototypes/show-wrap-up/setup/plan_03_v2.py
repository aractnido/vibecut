"""03 plan v2: the director's plan with the band director's zoom notes (2026-11-29), generalised. SAME cuts; only
framing/zoom/aspect change. Rules (from his notes):
  1. Zoom ceiling = the keys shot at 0:22 ("ideal, no more"): source crop height 480 px = 3.0x into 1440. A shot over
     3.05x that lasts >= 2.0 s goes 4:3 and zooms out to 2.6x (crop height 554) -- 0:19 bass, 0:29 guitar+drums, 0:34
     guitar ("4:3 so more of his guitar is shown"), 1:51 bass head-only close-up. Zooming out keeps the head where it
     was (the frame grows mostly downward), so more instrument comes in.
  2. Brief shots (< 2.0 s) keep their framing even if soft ("the drummer in 31 is fine ... just a few frames").
  3. The opening starts on the full band and zooms into drums+bass, ending on the current first framing.
  4. The bassist dancing at 2:41: "excellent ... slightly zoom out": kept 16:9, crop 1.25x wider.
  5. Everything else 16:9 (no 4:3 unless a rule says so), rects widened around their centre to 16:9 at the same height.
Writes _derived/check/director/03-plan.v2.json and 03-plan.v2-changes.md."""
import json, math
D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
P = json.load(open(D + r"\03-plan.json", encoding="utf-8"))
W, H = 3840, 2160
CEIL, TARGET, BRIEF = 3.05, 2.6, 2.0
OPEN_FROM = [1680, 640, 3440, 1960]           # the band wide of shot 4 (15.21), the full band on GoPro1
DANCE_I = 48
KEEP = {6}                                   # the keys shot at 0:22 itself: 'ideal, no more' -> exactly as he saw it


def fit(r, aspect, h=None, top_keep=0.0):
    """Rect with the given aspect and height (default: same height), centred like r (top_keep: share of the extra
    height that goes below instead of around the centre), clamped inside the frame."""
    x0, y0, x1, y1 = r; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; h0 = y1 - y0
    h = h or h0; h = min(h, H, W / aspect); w = h * aspect
    cy = cy + (h - h0) / 2 * top_keep
    x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)]


rows = []
for s in P["shots"]:
    r0, r1 = s["rect_start_px"], s["rect_end_px"]
    up = max(1440 / (r0[3] - r0[1]), 1440 / (r1[3] - r1[1])); dur = s["end"] - s["start"]
    was = s.get("aspect", "4:3"); note = ""
    if s["i"] == 0:
        r0 = fit(OPEN_FROM, 16 / 9); r1 = fit(r1, 16 / 9); s["aspect"] = "16:9"
        s["move"] = "servo zoom in: full band -> drums+bass"; note = "rule 3: opens on the full band, zooms in to drums+bass"
    elif s["i"] == DANCE_I:
        k = 1.25; r0 = fit(r0, 16 / 9, (r0[3] - r0[1]) * k); r1 = fit(r1, 16 / 9, (r1[3] - r1[1]) * k); s["aspect"] = "16:9"
        note = "rule 4: dancing kept, crop 1.25x wider"
    elif s["i"] in KEEP:
        r0 = fit(r0, 16 / 9); r1 = fit(r1, 16 / 9); s["aspect"] = "16:9"; note = "the reference shot ('ideal, no more'): unchanged"
    elif up > CEIL and dur >= BRIEF:
        hh = 1440 / TARGET
        r0 = fit(r0, 4 / 3, max(hh, r0[3] - r0[1]), top_keep=0.7); r1 = fit(r1, 4 / 3, max(hh, r1[3] - r1[1]), top_keep=0.7)
        s["aspect"] = "4:3"; note = f"rule 1: {up:.1f}x -> 4:3 at {TARGET}x"
    else:
        r0 = fit(r0, 16 / 9); r1 = fit(r1, 16 / 9); s["aspect"] = "16:9"
        if up > CEIL:
            note = f"rule 2: brief ({dur:.1f} s) at {up:.1f}x, kept"
    s["rect_start_px"], s["rect_end_px"] = r0, r1
    w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
    s["rate_log_per_s"] = round(math.log(w1 / w0) / max(dur, 1e-3), 4)
    s["upscale_v2"] = round(max(1440 / (r0[3] - r0[1]), 1440 / (r1[3] - r1[1])), 2)
    if note:
        rows.append(f"| {s['i']} | {int(s['start'] // 60)}:{s['start'] % 60:05.2f} | {dur:.1f} | {s['camera']} | {s['subject']} | {was} -> {s['aspect']} | {up:.1f}x -> {s['upscale_v2']}x | {note} |")
P["version"] = "v2 (2026-11-29): band director's zoom notes generalised; same cuts"
json.dump(P, open(D + r"\03-plan.v2.json", "w", encoding="utf-8"), indent=1)
md = ["# 03 plan v2: what changed (same cuts; zoom / aspect only)", "",
      "Rules: zoom ceiling = the keys shot at 0:22 (3.0x). Longer shots over it go 4:3 at 2.6x, keeping the head and showing more instrument. Shots under 2 s stay. The opening goes from the full band into drums+bass. The dancing at 2:41 gets a slight zoom-out. Everything else stays 16:9. GoPro2 is lens-corrected at 4K (in the renderer).", "",
      "| # | Start | Len | Camera | Subject | Aspect | Zoom | Why |", "|---|---|---|---|---|---|---|---|"] + rows
open(D + r"\03-plan.v2-changes.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print(len(rows), "shots changed"); print("\n".join(rows))
