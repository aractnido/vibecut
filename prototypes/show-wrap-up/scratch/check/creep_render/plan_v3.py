"""Plan v3 = v2 + the QA fixes (2026-11-28): Nikon shots where the audience covers the subject move to cameras with a
clear view (Phone1's phone, GoPro1); framings on Phone1-02 are computed from the tracks at the shot's own time."""
import json, numpy as np
D = "$VIBECUT_SHOW_ROOT/_derived"
plan = json.load(open(D + "/check/director/15-plan.v2.json", encoding="utf-8"))
sh = {s["i"]: s for s in plan["shots"]}
OFF = 48.942
head = json.load(open(D + "/head/Phone1/15-Creep-02.json")); hfps = head["fps"]
z = np.load(D + "/people_full/Phone1/15-Creep-02.npz"); fi, ti, bx = z["frame_idx"], z["track_id"], z["box"]; pf = float(z["fps"])
W, H = 3840, 2160
def hd(t):
    f = int(round((t - OFF) * hfps)); ks = [k for k in (f, f - 1, f + 1, f - 2, f + 2, f - 5, f + 5) if str(k) in head["smooth"]]
    return np.array(head["smooth"][str(ks[0])]) if ks else None
def box_of(t, ids):
    f = int(round((t - OFF) * pf)); m = (abs(fi - f) <= 3) & np.isin(ti, ids)
    return np.median(bx[m], 0) if m.any() else None
def rect(cx, cy, w):
    w = max(w, 860.0)                                     # at most ~2.2x enlargement of the phone (1992 softness)
    h = w * 3 / 4; x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return [round(x0), round(y0), round(x0 + w), round(y0 + h)]
def bass(s, k_w0, k_w1, dy, framing):
    a, b = hd(s["start"]), hd(s["end"])
    assert a is not None and b is not None, s["i"]
    s.update(camera="Phone1-02", framing=framing, rect_start_px=rect(a[0], a[1] + dy * a[2], k_w0 * a[2]), rect_end_px=rect(b[0], b[1] + dy * b[2], k_w1 * b[2]))
def other(s, ids, fy, k0, k1, framing):
    a, b = box_of(s["start"], ids), box_of(s["end"], ids)
    assert a is not None and b is not None, s["i"]
    def r(q, k):
        hh = q[3] - q[1]; return rect((q[0] + q[2]) / 2, q[1] + fy * hh, k * hh)
    s.update(camera="Phone1-02", framing=framing, rect_start_px=r(a, k0), rect_end_px=r(b, k1))
note = " [v3 QA: moved off the Nikon, the audience covered the subject]"
# the band leader shots with audience limbs across him
for i, (k0, k1, dy, fr) in {24: (7.5, 6.0, 1.3, "BASS_MS"), 39: (5.2, 4.4, 0.7, "BASS_CU"), 49: (6.5, 5.6, 1.0, "BASS_MCU"),
                            58: (5.0, 4.4, 3.0, "BASS_BASS"), 79: (5.0, 4.4, 3.0, "BASS_BASS")}.items():
    bass(sh[i], k0, k1, dy, fr); sh[i]["why"] += note
# shot 17 (43.3, before Phone1-02 starts): Phone1-01, the framing of shot 10
sh[17].update(camera="Phone1-01", framing="BASS_MS", rect_start_px=list(sh[10]["rect_start_px"]), rect_end_px=list(sh[10]["rect_end_px"])); sh[17]["why"] += note
# the guitarist hands / guitar (Phone1-02 track 2) and Phone3 (track 49)
for i in (20, 82, 100):
    other(sh[i], [2], 0.48, 0.62, 0.52, "GUITAR_GUITAR"); sh[i]["why"] += note
other(sh[52], [49, 182, 265, 137, 95, 153], 0.5, 1.9, 1.6, "PHONE3"); sh[52]["why"] += note
# shot 2 (5.77-10.18, before Phone1-02): GoPro1's close view of the guitarist (the framing of shot 23)
sh[2].update(camera="GoPro1", framing="GUITAR", rect_start_px=list(sh[23]["rect_start_px"]), rect_end_px=[round(v) for v in (np.array(sh[23]["rect_start_px"]) * 0.9 + np.array([737 + 1456 * 0.5, 232 + 1092 * 0.5] * 2) * 0.1)]); sh[2]["why"] += note
# shot 116 (a black hole on the guitarist): the clean framing of shot 118
sh[116].update(rect_start_px=list(sh[118]["rect_start_px"]), rect_end_px=list(sh[118]["rect_end_px"]))
# the 10-frame flash at 124.99 -> 6 (the reference uses 2-6)
for s in plan["shots"]:
    if s["flash_frames"] > 6: s["flash_frames"] = 6
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1)
for i in (2, 17, 20, 24, 39, 49, 52, 58, 79, 82, 100, 116): print(i, sh[i]["start"], sh[i]["camera"], sh[i]["framing"], sh[i]["rect_start_px"], sh[i]["rect_end_px"])
# shot 17 on Phone1-01: frame the band leader from that clip's own tracks at 43.3-45.9 (her handheld framing moved since shot 10)
zz = np.load(D + "/people_full/Phone1/15-Creep-01 (the band leader).npz"); f1, b1 = zz["frame_idx"], zz["box"]; p1 = float(zz["fps"]); H1, W1 = 3840, 2160
def dbox(t):
    f = int(round((t - 1.656) * p1)); m = (abs(f1 - f) <= 4) & (b1[:, 3] < 0.82 * H1) & ((b1[:, 3] - b1[:, 1]) > 0.12 * H1)
    c = b1[m]; c = c[np.argmax((c[:, 3] - c[:, 1]) * (c[:, 0] + c[:, 2]))] if len(c) else None      # tall and to the right = the band leader
    return c
def r17(q, k):
    hh = q[3] - q[1]; w = min(W1, max(k * hh, 1100.0)); h = w * 3 / 4; cx = (q[0] + q[2]) / 2; y0 = q[1] - 0.12 * hh
    x0 = min(max(cx - w / 2, 0), W1 - w); y0 = min(max(y0, 0), H1 - h); return [round(x0), round(y0), round(x0 + w), round(y0 + h)]
qa, qb = dbox(sh[17]["start"]), dbox(sh[17]["end"]); print("phone1-01 boxes", qa, qb)
sh[17].update(rect_start_px=r17(qa, 1.45), rect_end_px=r17(qb, 1.3))
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1); print(17, sh[17]["rect_start_px"], sh[17]["rect_end_px"])
# Phone1-01 has the band leader half out of frame at 43 s: shot 17 goes to GoPro1 (fixed camera, he is at his mic: shot 9's framing)
sh[17].update(camera="GoPro1", framing="BASS", rect_start_px=list(sh[9]["rect_start_px"]), rect_end_px=list(sh[9]["rect_end_px"]))
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1); print(17, sh[17]["camera"], sh[17]["rect_start_px"])
# ---- QA round 2 (cut 4): the remaining Nikon the band leader shots with audience limbs across him go to Phone1's view too
K = {"BASS_CU": (5.0, 4.4, 0.7), "BASS_MCU": (6.5, 5.6, 1.0), "BASS_MS": (8.0, 7.0, 1.4)}
order = [s["i"] for s in plan["shots"]]
for i in (46, 56, 66, 73, 76, 94, 109):
    s = sh[i]; fr = s["framing"] if s["framing"] in K else "BASS_MCU"
    prev, nxt = sh.get(i - 1), sh.get(i + 1)
    for nb in (prev, nxt):                                   # not the same size as a neighbouring Phone1 shot of him
        if nb and nb["camera"] == "Phone1-02" and nb["framing"] == fr:
            fr = "BASS_MS" if fr != "BASS_MS" else "BASS_CU"
    k0, k1, dy = K[fr]; bass(s, k0, k1, dy, fr); s["why"] += note
    print(i, round(s["start"], 1), fr, "prev", prev["camera"], prev["framing"], "next", nxt["camera"], nxt["framing"])
# Phone3 at 97.4 is hidden on both cameras: the room from behind instead (GoPro2 wide, shot 55's framing)
sh[52].update(camera="GoPro2", subject="WIDE_FROM_CROWD", framing="WIDE", rect_start_px=list(sh[55]["rect_start_px"]), rect_end_px=list(sh[55]["rect_end_px"]))
# Phone1 pans away from the guitarist guitar at 52 s: GoPro1's view of the guitarist
sh[20].update(camera="GoPro1", framing="GUITAR", rect_start_px=list(sh[23]["rect_start_px"]), rect_end_px=list(sh[2]["rect_end_px"]))
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1)
import collections; print(collections.Counter(s["camera"] for s in plan["shots"]))
# ---- QA round 3 (cut 5)
bass(sh[32], 6.5, 5.6, 1.0, "BASS_MCU"); sh[32]["why"] += note            # a pale arm flickered across him on the Nikon
for i in (66, 74):                                                            # jump cuts between two Phone1 shots of the same size:
    sh[i].update(camera="GoPro1", framing="BASS", rect_start_px=list(sh[9]["rect_start_px"]), rect_end_px=list(sh[9]["rect_end_px"]))   # GoPro1's angle
    sh[i]["why"] += " [v3 QA3: GoPro1's angle, no same-size cut against the neighbouring Phone1 shot]"
bass(sh[109], 6.5, 5.6, 1.0, "BASS_MCU")                                  # was the softest (2.6x): wider
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1)
for i in (32, 66, 74, 109): print(i, sh[i]["camera"], sh[i]["framing"], sh[i]["rect_start_px"], "| prev", sh[i-1]["camera"], sh[i-1]["framing"], "| next", sh[i+1]["camera"], sh[i+1]["framing"])
# the band leader 2026-11-28, Phone1-01 frames at 21.76-22.71 "bad / really bad": the phone goes soft there (she zooms) and the light
# turns deep blue, which the grade splits into a pale/dark face. Cut away two beats early (21.49) to the Nikon close-up.
sh[7]["end"] = 21.49; sh[8]["start"] = 21.49
sh[8]["why"] += " [v3: starts two beats early, Phone1-01 went soft at 21.7-22.8]"
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1); print(7, sh[7]["start"], sh[7]["end"], "|", 8, sh[8]["start"], sh[8]["end"], sh[8]["camera"])
# shot 8 (Nikon MCU, now 21.49-25.36): the director's rect put the band leader against the right edge (bass head cut off): re-centre
# on his head track, with room on the right for the bass neck
hn = json.load(open(D + "/head/Nikon/15-Creep.json")); hf = hn["fps"]
def nk(t):
    f = int(round((t - 1.106) * hf))
    for d_ in range(0, 30):
        for k in (f + d_, f - d_):
            if str(k) in hn["smooth"]: return hn["smooth"][str(k)]
s8 = sh[8]
for key, t in (("rect_start_px", s8["start"]), ("rect_end_px", s8["end"])):
    r = s8[key]; w = r[2] - r[0]; h = w * 3 / 4; hx, hy, hs = nk(t)
    cx = hx + 0.12 * w; cy = hy + 0.30 * h
    x0 = min(max(cx - w / 2, 0), 3840 - w); y0 = min(max(cy - h / 2, 0), 2160 - h)
    s8[key] = [round(x0), round(y0), round(x0 + w), round(y0 + h)]
json.dump(plan, open(D + "/check/director/15-plan.v3.json", "w", encoding="utf-8"), indent=1); print(8, s8["rect_start_px"], s8["rect_end_px"])
