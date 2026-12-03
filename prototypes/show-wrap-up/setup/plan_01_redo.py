"""01 Summer Of 69: a director plan for the CURRENT renderer (setup/render_song.py), redo 2026-12-02.
The published 01 was cut by the older cine pipeline: GoPro1 medium-wide long takes (the band, guitar left to bass right),
the second phone's front view for the first verse, the dance-floor reveal 172.31-186.09, last chord rings to 219.0.
Notes (band leader's wife): the chalkboard went over the guitarist's head and was "boring to have it there all the time";
"summer concept is good, just make it less boring by zooming; upscale if needed, lyrics on the sides, avoid the guitarist's
head hitting the board". This plan keeps the wide home shots and the reveal, and adds push-ins, 9:16 slices (the board
sits big in their side bands) and tight 4:3 shots with the Real-ESRGAN path ("sr") only where no lyric line is on the board.
Cuts snap to the song map's bar lines. 12-02b (band leader: the board's writing was cut): cuts moved off every line's
writing window (start - 0.15 s .. writing done + 0.6 s, _derived/check/own/01/redo2/place_cuts.py), to the nearest bar, half bar or beat. Usage: py setup/plan_01_redo.py  -> _derived/check/director/01-plan.json"""
import json
import numpy as np

R = "$VIBECUT_SHOW_ROOT"
BARS = np.array(json.load(open(R + "/metadata/song_map/01.json", encoding="utf-8"))["bars"])
snap = lambda t: float(BARS[np.argmin(abs(BARS - t))]) if 6.0 < t < 215 and min(abs(BARS - t)) < 0.06 else t   # 12-02b: off-bar cuts (half bars, beats) are kept as given
G1, G2, AL = "GoPro1", "GoPro2", "Phone2"
F = {   # name: (camera, aspect, rect start, rect end, subject, sr)
    "W0":   (G1, "16:9", [760, 428, 3342, 1880], [900, 520, 3242, 1837], "band", False),
    "WB":   (G1, "16:9", [1000, 560, 3342, 1877], [1100, 620, 3242, 1824], "band", False),
    "WBo":  (G1, "16:9", [1100, 620, 3242, 1824], [880, 495, 3342, 1880], "band", False),
    "GK916": (G1, "9:16", [1490, 720, 2070, 1751], [1500, 760, 2060, 1756], "guitar+keys", False),
    "GK916L": (G1, "9:16", [1320, 640, 1972, 1800], [1330, 670, 1960, 1790], "guitar+keys", False),   # 12-02b QA: the guitarist stands further left at 186-190
    "G43":  (G1, "4:3", [1250, 700, 2350, 1525], [1300, 740, 2300, 1490], "guitar", True),
    "GP":   (G1, "16:9", [1150, 660, 2550, 1448], [1300, 760, 2400, 1379], "guitar+keys", True),
    "B169": (G1, "16:9", [2150, 700, 3342, 1370], [2200, 730, 3300, 1349], "bass", True),
    "DANCE": (G1, "16:9", [150, 640, 2350, 1877], [760, 428, 3342, 1880], "dance floor -> band", False),
    "ROOM": (G2, "16:9", [1300, 640, 3400, 1821], [1420, 700, 3260, 1735], "room", False),
    "D43":  (G2, "4:3", [1560, 945, 2160, 1395], [1600, 975, 2120, 1365], "drums", True),
    "KG43": (G2, "4:3", [1250, 990, 1850, 1440], [1250, 1010, 1810, 1430], "keys+guitar", True),
    "AW":   (AL, "16:9", [0, 0, 3840, 2160], [192, 108, 3648, 2052], "band", False),
    "AWo":  (AL, "16:9", [300, 170, 3540, 1993], [0, 0, 3840, 2160], "band", False),
    "AG916": (AL, "9:16", [940, 200, 1804, 1736], [1000, 290, 1780, 1677], "guitar", False),
    "AKG":  (AL, "16:9", [300, 560, 2100, 1573], [420, 630, 1960, 1496], "keys+guitar", False),
    "AB916": (AL, "9:16", [2996, 560, 3840, 2060], [3030, 620, 3840, 2060], "bass", False),
    "AD916": (AL, "9:16", [1800, 500, 2633, 1980], [1830, 560, 2610, 1947], "drums", False),
}
CUTS = [   # (start, framing, why)
    (0.00, "W0", "song start: the published opening, GoPro1 wide, slow push; title over it"),
    (6.34, "AW", "first downbeat: the second phone's front view (as published), the board arrives"),
    (13.47, "AG916", "verse: push to the guitar-singer, 9:16 slice, the board big in the side band"),
    (16.55, "AKG", "keys + guitar two-shot, slow push"),  # 12-02b: was 16.99
    (21.36, "AWo", "front wide, pulling out"),  # 12-02b: was 20.50
    (26.20, "AB916", "bass, 9:16 slice from the front (no belly: the phone is at stage height)"),  # 12-02b: was 27.38
    (31.68, "AD916", "drums, 9:16 slice (roll call on the board)"),  # 12-02b: was 30.82
    (33.84, "WB", "chorus: GoPro1 band (the published home shot), slow push"),  # 12-02b: was 34.27
    (39.48, "GK916", "guitar + keys slice, board in the side band"),  # 12-02b: was 41.22
    (44.66, "ROOM", "the room and the dance floor"),
    (47.25, "AW", "front wide with the dancers (the summer)"),  # 12-02b: was 48.11
    (55.01, "G43", "solo 1: tight on the guitar, upscaled (no line on the board)"),
    (58.44, "D43", "drums tight, upscaled"),
    (60.16, "W0", "verse 2: GoPro1 wide, push"),
    (67.50, "B169", "bass chest-up push (upscaled)"),  # 12-02b: was 68.80
    (71.82, "GK916", "guitar + keys slice"),  # 12-02b: was 72.25
    (75.27, "WB", "band, push"),  # 12-02b: was 75.70
    (82.19, "ROOM", "room"),  # 12-02b: was 82.62
    (86.07, "GP", "push on guitar + keys (the 'now' shake lands here)"),
    (89.08, "WBo", "band, pulling out"),  # 12-02b: was 89.51
    (96.41, "GK916", "guitar + keys slice (title line on the board, big)"),
    (99.85, "B169", "bass chest-up"),
    (103.28, "ROOM", "bridge: the room"),
    (110.63, "WB", "band push"),  # 12-02b: was 110.20
    (116.24, "GK916", "slice"),  # 12-02b: was 117.10
    (118.83, "G43", "solo 2: guitar tight, upscaled"),
    (122.31, "D43", "drums (+ guitar) tight from the room camera, upscaled (clear of the tripod)"),
    (125.77, "GP", "push on guitar + keys, upscaled"),
    (129.16, "W0", "last verse: wide push"),
    (137.36, "GK916", "slice"),  # 12-02b: was 137.79
    (139.51, "ROOM", "room"),  # 12-02b QA: was 141.24 (the slice sat 2 s with no board between the lines; band leader note 2:19)
    (144.25, "WB", "band push"),  # 12-02b: was 144.68
    (153.35, "GK916", "slice"),  # 12-02b: was 151.63
    (155.10, "B169", "bass chest-up"),
    (158.52, "WBo", "band, pulling out"),
    (165.42, "ROOM", "room"),
    (168.87, "GK916", "slice (crowd count starts)"),
    (172.31, "DANCE", "the published dance-floor reveal: from the two dancers up onto the band"),
    (186.09, "GK916L", "slice"),  # 12-02b QA: framing moved left (the guitarist was half out of the slice)
    (189.53, "D43", "drums tight, upscaled"),
    (192.98, "ROOM", "room"),
    (199.90, "WB", "band push"),
    (205.04, "D43", "solo 3: drums + guitar tight from the room camera, upscaled"),
    (208.48, "G43", "solo 3: guitar tight, upscaled (the room camera's keys shot is blocked by dancers here)"),
    (211.99, "WBo", "finale on the board's last slash: band wide, last chord rings, fade 216.4-219.0"),
]
END = 219.0
shots = []
st = [snap(c[0]) for c in CUTS] + [END]
for i, ((t, fr, why), a, b) in enumerate(zip(CUTS, st, st[1:])):
    cam, asp, r0, r1, subj, sr = F[fr]
    s = dict(i=i, start=round(a, 3), end=round(b, 3), dur=round(b - a, 3), start_frame=round(a * 30), end_frame=round(b * 30), camera=cam,
             framing=fr, aspect=asp, fill="blur" if asp == "9:16" else None, rect_start_px=r0, rect_end_px=r1, panels=None, freeze=False,
             subject=subj, why=why)
    if sr:
        s["sr"] = True
    if cam == AL:
        s["stab"] = "slow_sway_half"
    shots.append(s)
plan = dict(song="01", title="Summer Of 69", version="redo 2026-12-02 for render_song.py (zoom, slices, upscaled tight shots; board in side bands)",
            fps=30, n_shots=len(shots), end=END, fade_out=[216.4, 219.0],
            sources={"GoPro1": "_derived/media/GoPro1 (3342x1880, corrected): file t = song", "GoPro2": "_derived/media/GoPro2 raw 3840x2160: file t = song - 2.25 (lens corrected by the renderer)",
                     "Phone2": "_derived/stabilized/Phone2/01-Summer Of 69-01.mp4 (landscape 3840x2160): file t = song - 4.598, covers 4.6-64.9"},
            rect_format="source pixels [x0,y0,x1,y1] in the raw files; 9:16 = vertical slice with blurred fill; 4:3 pillarbox",
            title_style={"font": r"C:\Windows\Fonts\seguisb.ttf", "size": 62, "color": [1.0, 1.0, 1.0], "box": [0.09, 0.06, 0.2, 0.72], "no_year": True,
                         "pos": [56, 1330], "why": "the published 01 title: Segoe UI Semibold, white, on a dark translucent box, bottom left, no year"},
            note="see setup/plan_01_redo.py", shots=shots)
json.dump(plan, open(R + "/_derived/check/director/01-plan.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for s in shots:
    print(s["i"], s["start"], s["end"], s["camera"], s["aspect"], s["framing"], "sr" if s.get("sr") else "")
