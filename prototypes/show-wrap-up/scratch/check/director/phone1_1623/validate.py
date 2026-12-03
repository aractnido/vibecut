import json, sys
for n in sys.argv[1:]:
    P = json.load(open(rf"$VIBECUT_SHOW_ROOT\_derived\check\director\{n}-plan.json", encoding="utf-8")); S = P["shots"]; bad = []
    for a, b in zip(S, S[1:]):
        if abs(a["end"] - b["start"]) > 1e-3: bad.append(f"gap {a['i']}")
        if a["camera"] == b["camera"] and a["camera"] != "panels" and (a.get("aspect", "16:9") == "9:16") != (b.get("aspect", "16:9") == "9:16"):
            bad.append(f"V/H same camera {a['i']}->{b['i']} {a['camera']}")
        if a["camera"] == "Phone1" and b["camera"] == "Phone1": bad.append(f"Phone1->Phone1 {a['i']}")
        if a["camera"] == b["camera"] == "GoPro2": bad.append(f"GoPro2->GoPro2 {a['i']}")
    for s in S:
        if s["end"] - s["start"] < 0.75: bad.append(f"short {s['i']} {s['end']-s['start']:.2f}")
        if s["camera"] == "GoPro2" and s.get("subject") != "room": bad.append(f"GoPro2 non-room {s['i']}")
        for p in s.get("panels") or []:
            if p["camera"] == "GoPro2": bad.append(f"GoPro2 panel {s['i']}")
    print(n, "OK" if not bad else bad)
