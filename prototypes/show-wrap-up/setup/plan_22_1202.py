"""22 Sweet Child O' Mine, band leader 2026-12-02: "last part of sweet child no bass; that's the guitarist's time to shine".
From the long solo (218.87, section D16) to the end, every bass-featured shot or panel becomes the guitarist (solo hands,
face; Nikon where sharp). Cut times unchanged. Backup 22-plan.pre-1202.json. Usage: py setup/plan_22_1202.py"""
import json
D = r"$VIBECUT_SHOW_ROOT\_derived\check\director"
P = json.load(open(D + r"\22-plan.pre-1202.json", encoding="utf-8"))
NOTE = " [2026-12-02 band leader: the last part is the guitarist's time to shine, no bass]"
SHOT = {77: ("GoPro1", "GUITAR_HANDS", [1580, 1000, 2380, 1450], [1610, 1017, 2350, 1433]),     # solo hands + face, GoPro1
        84: ("Nikon", "GUITAR_FACE_HANDS", [1450, 700, 2450, 1263], [1490, 722, 2410, 1240])}   # Nikon face + fretting hand, sharp
PANEL = {123: {"camera": "Nikon", "subject": "guitar", "rect": [1500, 640, 2388, 1640]},        # second angle of the guitarist
         127: {"camera": "Nikon", "subject": "guitar", "rect": [1700, 500, 2292, 1500]}}
for s in P["shots"]:
    if s["start"] < 218.87:
        continue
    if s["i"] in SHOT:
        assert "bass" in s["subject"], s["i"]
        cam, fr, r0, r1 = SHOT[s["i"]]
        s["was_1202"] = {k: s.get(k) for k in ("camera", "subject", "framing", "rect_start_px", "rect_end_px")}
        s.update(camera=cam, subject="guitar", roles_visible=["guitar"], framing=fr, rect_start_px=r0, rect_end_px=r1, why=(s.get("why") or "") + NOTE)
        print(s["i"], round(s["start"], 2), s["was_1202"]["camera"], s["was_1202"]["framing"], "->", cam, fr)
    elif s["i"] in PANEL:
        k = [j for j, p in enumerate(s["panels"]) if p.get("subject") == "bass"]; assert len(k) == 1, s["i"]
        s["was_1202"] = {"panels": json.loads(json.dumps(s["panels"]))}
        s["panels"][k[0]] = PANEL[s["i"]]; s["framing"] = s["framing"]; s["why"] = (s.get("why") or "") + NOTE
        print(s["i"], round(s["start"], 2), "panel", k[0], "bass -> Nikon guitar")
    elif "bass" in (s.get("subject") or "") or any(p.get("subject") == "bass" for p in (s.get("panels") or []) if isinstance(p, dict)):
        raise SystemExit(f"unhandled bass shot {s['i']}")
json.dump(P, open(D + r"\22-plan.json", "w", encoding="utf-8"), indent=1)
