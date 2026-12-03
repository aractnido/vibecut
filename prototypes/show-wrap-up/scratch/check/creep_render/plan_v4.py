"""Plan v4 = v3 + the band leader's 2026-11-28 band moments (FEEDBACK_ROUND items 5-7). the band leader stays the lead: inserts go only where he
is not singing a key moment; every cut stays on the beat grid. Phone3 times are the band leader's picks from phone3_watch.mp4, whose
clock ran 1.12 s behind the song (verified): song time = displayed + 1.12.
the band leader 2026-11-28: Phone3 is a bandmate and his friend's wife: NEVER on a love line ("angel", "special"...); treat her
like one of the guys. So no Phone3 at 0:34 (right after "You're just like an angel").
Run: py -3.12 plan_v4.py  ->  _derived/check/director/15-plan.v4.json"""
import json, copy
D = r"$VIBECUT_SHOW_ROOT/_derived"
plan = json.load(open(D + "/check/director/15-plan.v3.json", encoding="utf-8"))
S = plan["shots"]
byi = {s["i"]: s for s in S}

PHONE3_R0, PHONE3_R1 = [0, 678, 1114, 1514], [0, 713, 960, 1432]         # Nikon, her keyboard spot (shot 4's slow push)
DRUMS_R0, DRUMS_R1 = [1640, 780, 2400, 1350], [1680, 810, 2360, 1320]     # Phone1-02 4K, behind the kit
GUITAR_R0, GUITAR_R1 = [970, 490, 1690, 1030], [1010, 520, 1650, 1000]  # GoPro1, the guitarist guitar and picking hand


def insert(base, t0, t1, **kw):
    """Copy of `base` covering t0-t1 with the given changes (no flash, plain cut, slow push)."""
    s = copy.deepcopy(base)
    s.update(start=t0, end=t1, dur=round(t1 - t0, 4), flash_frames=0, special=[], cut="plain (hard)",
             move="servo zoom in", rate_log_per_s=0.06, bass_facing=None, thumb_t=round((t0 + t1) / 2, 3))
    s.update(kw)
    return s


def phone3(base, t0, t1, why):
    return insert(base, t0, t1, camera="Nikon", subject="GUITARIST2", framing="PHONE3",
                  rect_start_px=list(PHONE3_R0), rect_end_px=list(PHONE3_R1), why=why)


def drums(base, t0, t1, why, dx=0):
    sh = lambda r: [r[0] + dx, r[1], r[2] + dx, r[3]]
    return insert(base, t0, t1, camera="Phone1-02", subject="DRUMMER", framing="DRUMS", gain_cap=0.85, meter="highlights",   # his face blew out
                  rect_start_px=sh(DRUMS_R0), rect_end_px=sh(DRUMS_R1), why=why)


new = []
for s in S:
    i = s["i"]
    if False:
        pass
    elif i == 37:    # Phone3 2: was a Nikon flare; the band leader's 1:11.3 pick (= 72.4; she smiles 72.4-74.3)
        new.append(phone3(s, s["start"], s["end"], "[v4] Phone3 smiling (the band leader's pick 1:11.3 = 72.4)"))
    elif i == 62:    # Phone3 3: last beat of the GoPro1 wide of the band leader (verse gap); the band leader's 1:54.8 pick (= 115.9)
        a = copy.deepcopy(s); a.update(end=115.84, dur=round(115.84 - s["start"], 4)); new.append(a)
        new.append(phone3(s, 115.84, s["end"], "[v4] Phone3 smiling (the band leader's pick 1:54.8 = 115.9)"))
    # (Phone3 4 at 2:57.6 dropped: head half down + a crowd hand; the band leader: Phone3 brief like the crowd shots, don't obsess)
    elif i == 73:    # the drummer 1: the band leader sings 11 % of this slow push
        new.append(drums(s, s["start"], 132.21, "[v4] the drummer, focused (the band leader: 'drums is fine'); ends before a spotlight whites out his face at 132.2", dx=-260))
    elif i == 74:    # GoPro1 the band leader takes over a beat early (the drummer 1 ends at 132.21)
        a = copy.deepcopy(s); a.update(start=132.21, dur=round(s["end"] - 132.21, 4)); new.append(a)
    elif i == 126:   # the drummer 2: the vocal gap between 'creep' and 'weirdo'
        a = copy.deepcopy(s); a.update(end=213.76, dur=round(213.76 - s["start"], 4)); new.append(a)
        new.append(drums(s, 213.76, 215.07, "[v4] the drummer in the vocal gap 213.9-215.05"))
        b = copy.deepcopy(s); b.update(start=215.07, dur=round(s["end"] - 215.07, 4)); new.append(b)
    elif i == 96:    # the guitarist: stay on his pick effort (guitar stem bright/noisy 158.2-160.1) from a second camera
        new.append(insert(s, s["start"], 160.37, camera="GoPro1", subject="GUITAR_INSERT", framing="GUITAR_HANDS",
                          rect_start_px=list(GUITAR_R0), rect_end_px=list(GUITAR_R1),
                          why="[v4] the guitarist guitar craziness from GoPro1 (the band leader: extend it), no flash"))
    elif i == 97:
        a = copy.deepcopy(s); a.update(start=160.37, dur=round(s["end"] - 160.37, 4)); new.append(a)
    else:
        new.append(s)
for k, s in enumerate(new):
    s["v3_i"] = s["i"]; s["i"] = k
for a, b in zip(new, new[1:]):
    assert abs(a["end"] - b["start"]) < 1e-6, (a["v3_i"], a["end"], b["start"])
plan["shots"] = new; plan["n_shots"] = len(new)
json.dump(plan, open(D + "/check/director/15-plan.v4.json", "w", encoding="utf-8"), indent=1)
for s in new:
    if "[v4]" in s["why"] or s["v3_i"] in (13, 62, 97, 126):
        print(f'{s["i"]:3d} (v3 #{s["v3_i"]}) {s["start"]:7.2f}-{s["end"]:7.2f} {s["camera"]:10s} {s["framing"]:12s} {s["why"][:70]}')
print(len(new), "shots")
