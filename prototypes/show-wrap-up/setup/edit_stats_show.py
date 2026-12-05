"""Edit statistics for the venue (2026-10-10), both published versions, like another show's STATS (Production-Staging
scripts edit_stats_dump.py / edit_stats_html.py), plus band-member screen time per song ("so egos don't get destroyed").
Shot lists: director plans (_derived/check/director/NN-plan.json; 03 = plan v4 = published cut 9; 15 = 15-plan.json, the published 132 shots),
the old cine-3 sidecars for 01, 02, 09, 12 (the published cuts, matched by file size / length). Durations: frames of the
local copies of the published files (fullshow.json part lists). Nothing is read from The archive.
Roles only (guitar, keys, bass, drums) in code and output.
Writes _derived/stats/<Videos|Videos.WithLyrics>/{STATS.md,STATS.html,stats.csv}.
Usage: python setup/edit_stats_show.py"""
import csv, html as H, json, os, re, statistics as st

R = r"$VIBECUT_SHOW_ROOT"; D = os.path.join(R, "_derived"); DIR = os.path.join(D, "check", "director")
ROLES = ["guitar", "keys", "bass", "drums"]
CAMS = [("nikon", "Nikon"), ("gopro1", "GoPro1"), ("gopro2", "GoPro2"), ("phone1", "Phone1"), ("phone2", "Phone2"),
        ("phone3", "Phone3")]                       # camera folder names (phones are named after who held them)
SONGS = [f"{i:02d}" for i in range(1, 24)]
ALL4 = set(ROLES)

# ---- shot-list sources per song ---------------------------------------------------------------------------------
SRC = {n: ("plan", os.path.join(DIR, f"{n}-plan.json")) for n in SONGS}
SRC["03"] = ("plan", os.path.join(DIR, "03-plan.v7.json"))          # published 12-03 = plan v7 (v5 + the bass off GoPro1 at his mic)
SRC["13"] = ("plan", os.path.join(DIR, "13-plan.cut3c.json"))       # published 12-03: cut 3 (no-lyrics: same shots with camera moves on GoPro1; lyrics: GoPro1 locked off)
SRC["15"] = ("plan", os.path.join(DIR, "15-plan.json"))             # published = this plan (132 shots: v5b rebuilt 11-30 for the GoPro1 calibration); checked 12-04 against the published shot list
OLDNL = {"02": r"ReviewCine-nolyrics\old\02-Hit Me With Your Best Shot (20261126-204035).mp4.json",
         "09": r"ReviewCine\09-Sweet Caroline.mp4.json",
         "12": r"ReviewCine-nolyrics\12-Rock you like a Hurricane.mp4.json"}
OLDLY = {"02": r"ReviewCine\old\02-Hit Me With Your Best Shot (20261127-182214).mp4.json",
         "09": r"ReviewCine\09-Sweet Caroline.mp4.json",
         "12": r"ReviewCine\12-Rock you like a Hurricane.mp4.json"}
SRC_NOTE = {
    "02": "cine-3 sidecar of the render whose size equals the published 10-bit file (no lyrics); lyrics: last 11-27 revision",
    "09": "cine-3 sidecar of the Phone1-clips cut (11-27; the no-lyrics file has no sidecar of its own, same cut and length)",
    "12": "cine-3 sidecar next to the published render (old cut, title replaced by a plate); not the 108-shot director draft",
    "03": "director plan v5 (v4 + the GoPro2 tripod rule; the 12-02 redo)", "01": "plan of the 12-02 redo (setup/plan_01_redo.py)", "13": "cut 3, 12-03 (54 shots)", "15": "published plan (132 shots, 11-30)"}
# old cine-3 cuts carry no subjects: members per shot read off one frame of each phone/vertical/split shot
# (index: (featured, in frame)); every other shot is a fixed-camera wide of the stage = all four in frame.
OLD_ROLES = {
    "02": {1: (set(), {"keys", "bass", "drums"})},                       # phone from the floor, stage centre
    "09": {1: ({"guitar"}, {"guitar", "keys", "drums"}),                 # phone band zoom, clip 1
           3: (set(), {"keys"}),                                         # crowd sing-along through a gap
           5: (set(), {"guitar", "bass", "drums"}),                      # phone band zoom, clip 2
           8: (set(), ALL4),                                             # phone band zoom, clip 3 (band over the crowd)
           11: (set(), {"bass"})},                                       # crowd sing-along through a gap
    "12": {2: ({"keys"}, {"keys", "drums"}), 7: ({"guitar"}, {"guitar", "drums"}),
           9: ({"drums"}, {"drums", "guitar"}), 14: ({"drums", "keys"}, {"drums", "keys"})},   # 14: split drums|keys|drums
}
# what the plans / research say about who leads (roles only), for the member section
LEAD = {"03": "guitar + keys sing most; layered intro (drums, bass, keys, guitar)", "04": "lead vocal guitar",
        "05": "lead vocal keys", "06": "verses bass, hook/choruses keys; guitar sings one verse line",
        "07": "lead vocal keys", "08": "lead vocal guitar; guitar solo held on guitar (band leader)",
        "10": "verses bass, choruses guitar + bass; guitar solo on the soloist (band leader)",
        "12": "keys at the centre mic", "13": "guitar and keys sing the verses, the bass joins in the choruses (band leader 12-02); guitar solos", "14": "guitar and bass alternate, keys harmonies",
        "15": "lead vocal bass (the singer of the reference video)", "16": "lead vocal guitar",
        "19": "keys' favourite song: stay with keys on the piano (band leader)", "20": "lead vocal keys",
        "21": "lead vocal guitar; drums seen well only on GoPro1", "23": "chorus keys, verse 1 bass; Nikon blocked for guitar/drums"}


def cam_key(c):
    c = (c or "").lower()
    for k, _ in CAMS:
        if c.startswith(k):
            return k
    return c


def roles_in(t):
    t = (t or "").lower(); out = set()
    if re.search(r"guitar|guit|gtr", t): out.add("guitar")
    if re.search(r"keys|\bkey\b", t): out.add("keys")
    if re.search(r"bass", t): out.add("bass")
    if re.search(r"drum", t): out.add("drums")
    if t.strip() == "gd": out |= {"guitar", "drums"}
    return out


def creep_roles(subj, framing):
    """Creep plan subjects follow the reference video's names for its players."""
    s = (subj or "").upper(); f = (framing or "").upper()
    if s in ("SINGER", "BASSIST"): return {"bass"}
    if s == "GUITARIST": return {"guitar"}
    if s == "GUITARIST2": return {"keys"}
    if s == "DRUMMER": return {"drums"}
    if s == "GUITAR_INSERT": return {"bass"} if "BASS" in f else {"guitar"}
    return set()


WIDE = re.compile(r"band|wide|stage|room|four", re.I)
CROWD = re.compile(r"crowd|couple|danc|flare|flash|black|silhouette", re.I)
SLICE = ("9:16", "4:3")


def classify(s):
    """(featured, in frame, rule) for one plan shot. Rules in RULES_MD."""
    subj = str(s.get("subject") or ""); fr = str(s.get("framing") or "").split(">")[0]; asp = s.get("aspect")   # "A>B" move: its start
    rv = {r for r in (s.get("roles_visible") or []) if r in ALL4} | {r for r in (s.get("roles") or []) if r in ALL4}
    panels = [p for p in (s.get("panels") or []) if isinstance(p, dict)]
    if len(panels) >= 2 or asp == "panels":
        feat = set(); band = False
        for p in panels:
            t = f'{p.get("role") or ""} {p.get("subject") or ""}'
            feat |= roles_in(t); band |= bool(re.search(r"band", t, re.I))
        if not feat or any(not (p.get("role") or p.get("subject")) for p in panels):
            feat |= roles_in(subj)
        return feat, (ALL4 if band else feat | rv), "split"
    rs = creep_roles(subj, fr) or roles_in(subj)
    if not rs and not re.search(r"band|wide|room|crowd|couple|danc|flare|flash|black|stage", subj, re.I):
        rs = roles_in(fr)
    subj_wide = bool(re.search(r"band|wide|room|stage", subj, re.I)) or "WIDE" in fr.upper() and not rs
    subj_crowd = bool(CROWD.search(subj)) and not re.search(r"wide|room", subj, re.I)   # "wide from the crowd" = a wide
    if len(rs) == 1 and not subj_wide and not subj_crowd and (asp in SLICE or not WIDE.search(fr)):
        return rs, rs | (rv if rs <= rv else set()), "single"
    if subj_crowd:
        if re.search(r"band|stage", subj + " " + fr, re.I):
            return set(), ALL4, "room with the band"
        return set(), rv, "crowd"
    if subj_wide or WIDE.search(fr) or (not rs and not rv and "WIDE" in fr.upper()):
        return set(), ALL4, "wide"
    if len(rs) >= 2:
        return set(), rs | (rv if rs <= rv else set()), "group"
    if rs:                                   # single role but framed wide-ish in 16:9 (wide framing wins)
        return set(), ALL4, "wide"
    return set(), rv, "other"


# ---- per-song data ----------------------------------------------------------------------------------------------
def lengths(kind):
    J = json.load(open(os.path.join(D, "fullshow", "lyrics_creepnl" if kind == "lyrics" else kind, "fullshow.json"), encoding="utf-8"))     # 12-03: ONE lyrics show, and it carries Creep (15) without lyrics
    return {p["n"]: p["frames"] / 30.0 for p in J["parts"]}, J


def phrases(n, shift):
    f = os.path.join(R, "metadata", "song_map", f"{n}.json")
    if not os.path.exists(f): return []
    return [p["t0"] - shift for p in json.load(open(f, encoding="utf-8")).get("phrases", [])]


def load_song(n, L, lyrics):
    """list of shots: dict(t0, t1, cams, kind, feat, inf, rule) on the video timeline, plus meta."""
    shots = []
    if n in OLDNL:
        f = os.path.join(D, (OLDLY if lyrics else OLDNL)[n]); d = json.load(open(f, encoding="utf-8"))
        ann = OLD_ROLES.get(n, {})
        for i, s in enumerate(d["shots"]):
            fe, inf = ann.get(i, (set(), ALL4))
            kind = {"vertical": "9:16", "split_screen": "split", "zoom": "zoom"}.get(s["mode"], "16:9")
            shots.append(dict(t0=s["render_time_start"], t1=s["render_time_end"], cams=[cam_key(s["source"])], kind=kind,
                              feat=set(fe), inf=set(inf) | set(fe), rule="old cut"))
        pb = d.get("phrase_boundaries", []); src = os.path.relpath(f, R); title = d["title"]
    else:
        f = SRC[n][1]; P = json.load(open(f, encoding="utf-8")); sa = float(P.get("start_at") or 0)
        for s in P["shots"]:
            t0, t1 = s["start"] - sa, s["end"] - sa
            if t1 <= 0: continue
            panels = [p for p in (s.get("panels") or []) if isinstance(p, dict) and p.get("camera")]
            cams = [cam_key(p["camera"]) for p in panels] if len(panels) >= 2 else [cam_key(s["camera"])]
            fe, inf, rule = classify(s)
            kind = "split" if (len(s.get("panels") or []) >= 2 or s.get("aspect") == "panels") else (s.get("aspect") or "16:9")
            shots.append(dict(t0=max(0.0, t0), t1=t1, cams=cams, kind=kind, feat=fe, inf=inf | fe, rule=rule))
        pb = phrases(n, sa); src = os.path.relpath(f, R); title = P["title"]
    shots.sort(key=lambda x: x["t0"])
    shots = [s for s in shots if s["t0"] < L - 1e-3]
    tail = L - shots[-1]["t1"]
    shots[-1]["t1"] = L                                   # last shot runs to the end of the file (fade / chord-ring tail)
    for s in shots: s["t1"] = min(s["t1"], L)
    return title, shots, pb, src, tail


def song_row(n, title, shots, pb, L):
    lens = [s["t1"] - s["t0"] for s in shots]; cuts = [s["t0"] for s in shots[1:]]
    on = sum(1 for c in cuts if pb and min(abs(c - b) for b in pb) <= 0.15)
    share = {k: 0.0 for k, _ in CAMS}
    for s, l in zip(shots, lens):
        for c in s["cams"]: share[c] = share.get(c, 0) + l / len(s["cams"])
    longest = max(zip(lens, shots), key=lambda x: x[0])
    r = dict(song=n, title=title, length_s=round(L, 1), shots=len(shots), cuts=len(cuts),
             cuts_per_min=round(len(cuts) / (L / 60), 2), shot_median_s=round(st.median(lens), 1), shot_mean_s=round(st.mean(lens), 1),
             shot_min_s=round(min(lens), 1), shot_max_s=round(longest[0], 1),
             longest_on=dict(CAMS).get(longest[1]["cams"][0], longest[1]["cams"][0]),
             cuts_on_phrase_pct=round(on / len(cuts) * 100) if cuts and pb else "",
             vert_9x16=sum(1 for s in shots if s["kind"] == "9:16"), slice_4x3=sum(1 for s in shots if s["kind"] == "4:3"),
             splits=sum(1 for s in shots if s["kind"] == "split"), phone_zooms=sum(1 for s in shots if s["kind"] == "zoom"),
             camera_changes=sum(1 for a, b in zip(shots, shots[1:]) if a["cams"] != b["cams"]))
    for k, _ in CAMS:
        r[k + "_pct"] = round(share.get(k, 0) / L * 100, 1)
    for ro in ROLES:
        fs = sum(l for s, l in zip(shots, lens) if ro in s["feat"]); fi = sum(l for s, l in zip(shots, lens) if ro in s["inf"])
        r[ro + "_feat_s"] = round(fs, 1); r[ro + "_feat_pct"] = round(fs / L * 100, 1)
        r[ro + "_inframe_s"] = round(fi, 1); r[ro + "_inframe_pct"] = round(fi / L * 100, 1)
    r["nobody_featured_pct"] = round(sum(l for s, l in zip(shots, lens) if not s["feat"]) / L * 100, 1)
    r["feat_leader"] = max(ROLES, key=lambda ro: r[ro + "_feat_s"]) if any(r[ro + "_feat_s"] > 0 for ro in ROLES) else ""
    return r


# ---- lyrics ------------------------------------------------------------------------------------------------------
LOG = open(os.path.join(D, "check", "night", "delivered.log"), encoding="utf-8").read().splitlines()
ENGINE = {"01": "lyric_fx (staging library design)", "02": "lyric_fx (staging library design)", "03": "setup/render_03.py --lyrics",
          "05": "setup/tilt_room.py (Tilt layer)", "09": "lyric_fx (staging library design)",
          "15": "setup/render_creep.py --lyrics (subtitles in the look)"}


def lyric_info(n):
    out = {}
    for name in (f"{n}-own.md", f"{n}-concept.md", f"{n}.md"):
        p = os.path.join(R, "metadata", "specs", name)
        if os.path.exists(p):
            first = open(p, encoding="utf-8").readline().lstrip("# ").strip()
            m = re.search(r'"([^"]+)"', first)
            out["concept"] = m.group(1) if m else re.sub(r"^\d\d [^:]+:\s*", "", first).split("(")[0].strip()
            out["spec"] = "metadata/specs/" + name; break
    if n == "15": out["concept"] = "Subtitles in the 1992 official-video look"
    if n == "13" and out.get("concept", "").startswith("Departures"): out["concept"] = "Departures"
    out["concept"] = re.sub(r"^own layer\s*", "", out.get("concept", "")).strip(' "')
    tp = os.path.join(R, "metadata", "timing", f"{n}.json")
    if os.path.exists(tp):
        T = json.load(open(tp, encoding="utf-8")); c = T["counts"]
        out.update(timing_source=T["source"], lyric_lines=c["lines"], lines_confirmed=c["confirmed"])
    ap = os.path.join(R, "metadata", "lyric_annotations", f"{n}.json")
    if n in ("01", "02", "09") and os.path.exists(ap):
        k = len(json.load(open(ap, encoding="utf-8"))["lines"])
        out.update(timing_source="annotations (anchor + FA)", lyric_lines=k, lines_confirmed=k)
    lp = os.path.join(R, "setup", "layers", f"layer_{n}.py")
    out["engine"] = ENGINE.get(n) or ("setup/layers/layer_%s.py" % n if os.path.exists(lp) else "")
    shown = None
    last = [l for l in LOG if re.match(rf"^\S+ \S+ {n} lyrics ->", l)]      # the latest lyrics delivery only
    if last:
        m = re.search(r"(\d+) lines shown|confirmed timing: (\d+) of|(\d+) lines on|taps \((\d+) lines\)", last[-1])
        if m: shown = int(next(g for g in m.groups() if g))
    if shown: out["lines_shown_note"] = shown
    return out


# ---- output --------------------------------------------------------------------------------------------------------
def table(rows, cols, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows: out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


RULES = [
    "Featured = the shot is on that member: a single-role subject in a 9:16 or 4:3 slice, or a single-role close/medium "
    "16:9 shot, and each member's own panel in a split screen (a split with three panels on two members counts both "
    "for the whole shot).",
    "In frame = featured, plus band/wide/stage shots (all four count, even when someone is small or partly hidden), "
    "two- and three-shots (each role named), and the plan's roles_visible when it agrees with the subject.",
    "When a shot's framing says band/wide but its subject names one member, the wide framing wins (nobody featured, "
    "all four in frame); a 9:16 or 4:3 slice with one subject is always featured.",
    "When the subject was changed by the band leader's notes and the old roles_visible no longer contains it, "
    "the subject wins and roles_visible is ignored for that shot.",
    "A stage wide shot from behind the audience is a wide. Room and crowd shots count the band only when the subject/framing says the band or stage is in it (or the plan "
    "lists roles visible); flares, flashes and black count nobody.",
    "Creep (15) uses the reference video's role names: singer = bass, guitarist = guitar, second guitarist = keys, "
    "drummer = drums; a guitar insert is guitar unless the framing says bass.",
    "01, 02, 09 and 12 come from the older cine-3 pipeline, whose shot lists have no subjects: fixed-camera shots "
    "(full or cropped stage) count all four in frame and nobody featured; the phone, vertical and split shots were "
    "read off one frame each (09: two phone band zooms and two crowd sing-alongs, 12: three verticals and the "
    "drums|keys|drums split, 02: one phone shot).",
    "Times: the video timeline (plan time minus start_at for 14, 18, 19); the last shot runs to the end of the file. "
    "Seconds are summed per member, so a two-shot adds to both; percentages are of the song's length.",
]


def main():
    for sub, kind in (("Videos", "nolyrics"), ("Videos.WithLyrics", "lyrics")):
        lyrics = kind == "lyrics"
        L, FS = lengths(kind)
        rows, all_shots, notes = [], {}, []
        for n in SONGS:
            title, shots, pb, src, tail = load_song(n, L[n], lyrics)
            title = next(p["title"] for p in FS["parts"] if p["n"] == n)      # the published file's title
            r = song_row(n, title, shots, pb, L[n]); r["shot_source"] = src
            if n in SRC_NOTE: r["source_note"] = SRC_NOTE[n]
            if abs(tail) > 0.5: notes.append(f"{n}: last shot extended {tail:+.1f} s to the file's end ({L[n]:.1f} s)")
            if lyrics: r.update(lyric_info(n))
            r["lead"] = LEAD.get(n, "")
            rows.append(r); all_shots[n] = shots
        out = os.path.join(D, "stats", sub); os.makedirs(out, exist_ok=True)
        T = sum(r["length_s"] for r in rows); cuts = sum(r["cuts"] for r in rows); nshots = sum(r["shots"] for r in rows)
        cam = {k: sum(r[k + "_pct"] * r["length_s"] for r in rows) / T for k, _ in CAMS}
        feat = {ro: sum(r[ro + "_feat_s"] for r in rows) for ro in ROLES}
        infr = {ro: sum(r[ro + "_inframe_s"] for r in rows) for ro in ROLES}
        lead_count = {ro: sum(1 for r in rows if r["feat_leader"] == ro and r[ro + "_feat_s"] > 0) for ro in ROLES}
        phr = [r for r in rows if r["cuts_on_phrase_pct"] != ""]
        phrase_pct = sum(r["cuts_on_phrase_pct"] * r["cuts"] for r in phr) / max(1, sum(r["cuts"] for r in phr))
        fulls = [("00-Full Show.mp4", FS)]
        full_rows = []
        for name, J in fulls:
            fr = sum(p["frames"] for p in J["parts"]); fl = fr / 30.0
            fsh = nshots + 2; fcuts = fsh - 1                      # songs' shots + opening and closing cards
            full_rows.append(dict(song="00", title=name[3:-4], length_s=round(fl, 1), shots=fsh, cuts=fcuts,
                                  cuts_per_min=round(fcuts / (fl / 60), 2), parts=len(J["parts"]),
                                  shot_source="_derived/fullshow/%s/fullshow.json" % ("lyrics_creepnl" if lyrics else kind),
                                  note="23 songs + 2.7 s opening card + 6 s closing card" + ("; Creep (15) is in it WITHOUT lyrics (band leader 12-03: never lyrics for Creep in a full show)" if lyrics else "")))
        # far-below flags: a member featured under a third of the song's leader and under 10 % of the song
        low = []
        for r in rows:
            top = max(r[ro + "_feat_pct"] for ro in ROLES)
            for ro in ROLES:
                if r[ro + "_feat_pct"] < 5 and top >= 15 and r["nobody_featured_pct"] < 70:
                    low.append((r["song"], r["title"], ro, r[ro + "_feat_pct"], r[ro + "_inframe_pct"]))
        # CSV
        keys = list(dict.fromkeys(k for r in rows + full_rows for k in r))
        with open(os.path.join(out, "stats.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(full_rows + rows)
        # MD
        ver = "with lyrics" if lyrics else "no lyrics"
        md = [f"# Edit statistics: the venue, {ver}", "", "the band, live at the venue (City), 2026-10-10. "
              "Published files in this folder's parent; shot lists from the local plans and sidecars (see `shot_source` "
              "in stats.csv).", "", "## Whole show", "",
              f"- **Songs:** {len(rows)}, {T / 60:.1f} min",
              f"- **Shots:** {nshots}, {cuts} cuts ({cuts / (T / 60):.2f} per minute)",
              f"- **Median shot:** {st.median([r['shot_median_s'] for r in rows]):.1f} s (median of song medians)",
              "- **Camera time:** " + ", ".join(f"{lab} {cam[k]:.1f} %" for k, lab in CAMS),
              f"- **Verticals (9:16):** {sum(r['vert_9x16'] for r in rows)}; **4:3 slices:** {sum(r['slice_4x3'] for r in rows)}; "
              f"**splits:** {sum(r['splits'] for r in rows)}; **phone band zooms:** {sum(r['phone_zooms'] for r in rows)}",
              f"- **Cuts on a phrase line:** {phrase_pct:.0f} % (within 0.15 s of a 4-bar phrase start)"]
        for fr in full_rows:
            md.append(f"- **{fr['title']}:** {fr['length_s'] / 60:.1f} min ({fr['length_s']:.1f} s incl. the 2.7 s opening "
                      f"and 6 s closing cards), {fr['parts']} parts, {fr['shots']} shots, {fr['cuts_per_min']:.2f} cuts/min")
        if lyrics:
            md.append(f"- **Lyric lines:** {sum(r.get('lyric_lines', 0) for r in rows)} timed, "
                      f"{sum(r.get('lines_confirmed', 0) for r in rows)} confirmed (03 and 15 have no timing file)")
        md += ["", "## Per song", "",
               table(rows, ["song", "title", "length_s", "shots", "cuts_per_min", "shot_median_s", "shot_min_s", "shot_max_s",
                            "longest_on", "cuts_on_phrase_pct", "vert_9x16", "slice_4x3", "splits"],
                     ["#", "Song", "Length s", "Shots", "Cuts/min", "Median s", "Min s", "Max s", "Longest on",
                      "Cuts on phrase %", "9:16", "4:3", "Splits"]),
               "", "## Cameras", "",
               table(rows, ["song"] + [k + "_pct" for k, _ in CAMS], ["#"] + [lab + " %" for _, lab in CAMS]),
               "", "Split screens share their time between the panels' cameras."]
        md += ["", "## Band members on screen", "",
               "Who the camera is on, per song. **Featured** = the shot (or a split-screen panel) is on that member; "
               "**in frame** = featured plus wides, two-shots and room shots that include them. The song's most-featured "
               "member is marked with a dot.", "",
               "| Role | Featured, show | Featured % | In frame % | Songs led |", "|---|---|---|---|---|"]
        for ro in ROLES:
            md.append(f"| {ro} | {feat[ro] / 60:.1f} min | {feat[ro] / T * 100:.1f} | {infr[ro] / T * 100:.1f} | {lead_count[ro]} |")
        md += ["", f"Nobody featured (wides, room, crowd): {sum(r['nobody_featured_pct'] * r['length_s'] for r in rows) / T:.1f} % of the show.", ""]
        mrows = []
        for r in rows:
            m = {"song": r["song"], "title": r["title"], "lead": r["lead"]}
            for ro in ROLES:
                m[ro] = f"{r[ro + '_feat_pct']:.0f}{' •' if r['feat_leader'] == ro and r[ro + '_feat_s'] > 0 else ''}"
                m[ro + "_i"] = f"{r[ro + '_inframe_pct']:.0f}"
            mrows.append(m)
        md.append(table(mrows, ["song", "title"] + ROLES + [ro + "_i" for ro in ROLES],
                        ["#", "Song"] + [f"{ro} feat %" for ro in ROLES] + [f"{ro} in frame %" for ro in ROLES]))
        md += ["",                                             # "Why the balance looks like this" removed (band leader 12-04)
               ]                                           # "Rules used" removed too (band leader 12-04: "we are just sharing stats")
        if lyrics:
            md += ["", "## Lyrics", "",
                   table(rows, ["song", "title", "concept", "timing_source", "lyric_lines", "lines_confirmed", "engine"],
                         ["#", "Song", "Concept", "Timing", "Lines", "Confirmed", "Engine"]),
                   "", "'Timing' is the source of metadata/timing/NN.json (taps = the band leader's taps, machine = forced "
                   "alignment, confirmed lines only are drawn); 01, 02, 09 count their design's annotation lines."]
        # removed 12-04 (band leader: sources are not stats)  #         md += ["", "## Sources and notes", ""] + [f"- {r['song']}: {r.get('source_note', r['shot_source'])}" for r in rows if r.get("source_note")]
        # removed 12-04 (band leader: sources are not stats)  #         md += [f"- {x}" for x in notes]
        # removed 12-04 (band leader: sources are not stats)  #         md += ["- Durations are the frame counts of the local copies of the published files (30 fps).",
        # removed 12-04 (band leader: sources are not stats)  #                "- Every field is in `stats.csv` (first rows: the full show)."]
        md = [re.sub(r" \((within|median of|03 and|\d+\.\d s incl)[^)]*\)", "", l) for l in "\n".join(md).split("\n") if l.startswith(("#", "|", "- **")) or not l.strip()]      # stats only (band leader 12-04): headings, tables, whole-show numbers; no prose
        open(os.path.join(out, "STATS.md"), "w", encoding="utf-8").write(re.sub(r"\n{3,}", "\n\n", "\n".join(md)) + "\n")
        write_html(out, sub, rows, full_rows, T, cuts, nshots, cam, feat, infr, lead_count, phrase_pct, low, lyrics)
        print(sub, f"{T / 60:.1f} min", nshots, "shots", f"{cuts / (T / 60):.2f}/min",
              {k: round(v, 1) for k, v in cam.items()}, {ro: (round(feat[ro] / T * 100, 1), round(infr[ro] / T * 100, 1)) for ro in ROLES})
        for x in low: print("  low:", x)
        for x in notes: print("  note:", x)


def balance_note(rows, feat, infr, T, low):
    order = sorted(ROLES, key=lambda r: -feat[r])
    s = (f"Across the show the featured time is {', '.join(f'{r} {feat[r] / T * 100:.0f} %' for r in order)}; in frame "
         f"{', '.join(f'{r} {infr[r] / T * 100:.0f} %' for r in order)}. Everyone shares the wides, so the in-frame numbers "
         "stay close; the featured numbers follow the voice and the solos. Keys leads the songs it sings (05, 07, 20, the "
         "choruses of 23) and Home Sweet Home (19), the keys player's favourite, where the band leader asked to stay on "
         "the piano. Guitar leads where it sings (04, 16, 21), in the solos the band leader asked to stay on (08 Fallen "
         "Angel, 10) and in the riff songs (22 Sweet Child O' Mine); it is also the easiest member to frame from both "
         "GoPros. Bass leads the songs it sings: 10's verses, 13 Separate Ways and 15 Creep, cut after the reference "
         "video, which lives on the singer and the guitarist. The drummer is the hardest to see from every camera "
         "(behind the kit and the guitarist, often hidden on the Nikon), so drums seldom get the single shot but sit "
         "in about half of the show's frames. The older-pipeline songs (01, 02, 09, 12) are mostly fixed wides: "
         "nobody is featured there and everyone is in frame almost all the time.")
    if low:
        s += (" Songs where one member is featured much less than the others (under 5 % while the song's most-featured "
              "member has 15 % or more; the mostly-wide older songs left out): "
              + "; ".join(f"{n} {t}: {ro} {fp:.0f} % (in frame {ip:.0f} %)" for n, t, ro, fp, ip in low) + ".")
    return s


CSS = """
:root{--bg:#fcfcfb;--ink:#1d1d1b;--ink2:#5c5b55;--line:#e4e3de;--card:#f4f3ef;--s0:#257de0;--s1:#f47230;--s2:#00b894;--s3:#f2a600;--s4:#ee7fac;--s5:#008a17}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--line:#34332f;--card:#242422;--s0:#338ced;--s1:#e76624;--s2:#00a888;--s3:#d28e05;--s4:#e24d8b;--s5:#0aac23}}
:root[data-theme=dark]{--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--line:#34332f;--card:#242422;--s0:#338ced;--s1:#e76624;--s2:#00a888;--s3:#d28e05;--s4:#e24d8b;--s5:#0aac23}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:22px;margin:0 0 4px} h2{font-size:17px;margin:34px 0 10px} h3{font-size:14px;margin:20px 0 6px}
.sub{color:var(--ink2);margin:0 0 18px} p{max-width:860px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.tile{background:var(--card);border-radius:10px;padding:12px 14px}
.tile .v{font-size:22px;font-weight:650;font-variant-numeric:tabular-nums} .tile .k{color:var(--ink2);font-size:12px}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--ink2);margin:0 0 8px}
.lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.row{display:grid;grid-template-columns:minmax(120px,260px) 1fr 96px;gap:10px;align-items:center;margin:3px 0}
.lab{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink2)}
.num{text-align:right;font-variant-numeric:tabular-nums} .num small{color:var(--ink2)}
.bar{display:flex;gap:2px;height:14px}
.seg{border-radius:2px;min-width:2px} .seg:first-child{border-radius:4px 2px 2px 4px} .seg:last-child{border-radius:2px 4px 4px 2px}
.seg:only-child{border-radius:4px}
.s0{background:var(--s0)} .s1{background:var(--s1)} .s2{background:var(--s2)} .s3{background:var(--s3)} .s4{background:var(--s4)} .s5{background:var(--s5)}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:6px 9px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{position:sticky;top:0;background:var(--card);cursor:pointer;font-weight:600}
td:nth-child(2),th:nth-child(2){text-align:left} tr:hover td{background:var(--card)}
td.l{text-align:left;white-space:normal;min-width:220px;color:var(--ink2);font-size:12px}
tr.grp th{text-align:center;cursor:default;border-bottom:none;padding-bottom:0;color:var(--ink2);font-weight:500}
.mini{width:44px!important}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);padding:5px 8px;border-radius:6px;font-size:12px;display:none}
.note{color:var(--ink2);font-size:12px;margin-top:10px}
.mem{display:grid;grid-template-columns:70px 1fr 120px;gap:10px;align-items:center;margin:6px 0}
.track{position:relative;height:16px;background:var(--card);border-radius:4px}
.track .in{position:absolute;left:0;top:0;bottom:0;border-radius:4px;opacity:.28}
.track .ft{position:absolute;left:0;top:3px;bottom:3px;border-radius:3px}
.cell{display:flex;align-items:center;gap:6px;justify-content:flex-end}
.mini{display:inline-block;width:60px;height:8px;background:var(--card);border-radius:3px;position:relative;overflow:hidden}
.mini b{position:absolute;left:0;top:0;bottom:0;border-radius:3px}
.lead{font-weight:650} .lead::after{content:" \\2022";color:var(--ink2)}
ul.rules li{margin:4px 0;color:var(--ink2);max-width:900px}
@media (max-width:640px){.row{grid-template-columns:110px 1fr 70px}.mem{grid-template-columns:56px 1fr 92px}}
"""

JS = """
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(s=>{
  s.addEventListener('mousemove',e=>{tip.textContent=s.dataset.tip;tip.style.display='block';
    tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px'});
  s.addEventListener('mouseleave',()=>tip.style.display='none')});
document.querySelectorAll('table.sort thead tr:last-child th').forEach(th=>th.addEventListener('click',()=>{const i=th.cellIndex;
  const tb=th.closest('table').tBodies[0], rs=[...tb.rows], d=th.dataset.dir==='a'?-1:1;
  th.dataset.dir=d>0?'a':'d';
  rs.sort((a,b)=>{const x=a.cells[i].textContent,y=b.cells[i].textContent,nx=parseFloat(x),ny=parseFloat(y);
    return (isNaN(nx)||isNaN(ny)?x.localeCompare(y):nx-ny)*d});
  rs.forEach(r=>tb.appendChild(r))}));
"""


def htable(rows, cols, cls="sort"):
    th = "".join(f"<th>{H.escape(v)}</th>" for _, v in cols)
    tb = "".join("<tr>" + "".join(f"<td>{H.escape(str(r.get(k, '')))}</td>" for k, _ in cols) + "</tr>" for r in rows)
    return f'<div class="wrap"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'


def write_html(out, sub, rows, full_rows, T, cuts, nshots, cam, feat, infr, lead_count, phrase_pct, low, lyrics):
    E = H.escape; ver = "with lyrics" if lyrics else "no lyrics"
    tiles = [(f"{len(rows)} songs", f"{T / 60:.1f} min"), ("Cuts per minute", f"{cuts / (T / 60):.2f}"),
             ("Shots", f"{nshots}"), ("Median shot", f"{st.median([r['shot_median_s'] for r in rows]):.1f} s"),
             ("Cuts on a phrase line", f"{phrase_pct:.0f} %")]
    for fr in full_rows:
        tiles.append((fr["title"], f"{fr['length_s'] / 60:.1f} min"))
    if lyrics:
        tiles.append(("Lyric lines confirmed", f"{sum(r.get('lines_confirmed', 0) for r in rows)} / {sum(r.get('lyric_lines', 0) for r in rows)}"))
    tiles_h = "".join(f'<div class="tile"><div class="v">{E(v)}</div><div class="k">{E(k)}</div></div>' for k, v in tiles)
    # camera bars
    leg = "".join(f'<span class="lg"><i class="s{i}"></i>{lab} {cam[k]:.1f} %</span>' for i, (k, lab) in enumerate(CAMS))
    bars = []
    for r in rows:
        segs = "".join(f'<span class="seg s{i}" style="flex:{r[k + "_pct"]}" data-tip="{E(r["title"])} · {lab} {r[k + "_pct"]:.1f} %"></span>'
                       for i, (k, lab) in enumerate(CAMS) if r[k + "_pct"] > 0)
        bars.append(f'<div class="row"><div class="lab">{r["song"]} {E(r["title"])}</div><div class="bar">{segs}</div>'
                    f'<div class="num">{r["cuts_per_min"]:.1f}<small> cuts/min</small></div></div>')
    # members, whole show
    mx = max(infr[ro] / T * 100 for ro in ROLES)
    mem = []
    for i, ro in enumerate(ROLES):
        fp, ip = feat[ro] / T * 100, infr[ro] / T * 100
        mem.append(f'<div class="mem"><div class="lab">{ro}</div><div class="track" data-tip="{ro}: featured {fp:.1f} % ({feat[ro] / 60:.1f} min), in frame {ip:.1f} %">'
                   f'<span class="in s{i}" style="width:{ip:.1f}%"></span><span class="ft s{i}" style="width:{fp:.1f}%"></span></div>'
                   f'<div class="num">{fp:.0f} %<small> · in frame {ip:.0f} %</small></div></div>')
    # members per song
    th = ('<tr class="grp"><th></th><th></th><th colspan="4">Featured %</th><th colspan="4">In frame %</th></tr><tr>'
          "<th>#</th><th>Song</th>" + "".join(f"<th>{ro}</th>" for ro in ROLES) +
          "".join(f"<th>{ro}</th>" for ro in ROLES) + "</tr>")
    tb = []
    for r in rows:
        cells = []
        for i, ro in enumerate(ROLES):
            v = r[ro + "_feat_pct"]; c = "lead" if r["feat_leader"] == ro and v > 0 else ""
            cells.append(f'<td><span class="cell"><span class="{c}">{v:.0f}</span><span class="mini" data-tip="{E(r["title"])} · {ro} featured {v:.1f} % ({r[ro + "_feat_s"]:.0f} s)">'
                         f'<b class="s{i}" style="width:{min(100, v):.0f}%"></b></span></span></td>')
        cells += [f"<td>{r[ro + '_inframe_pct']:.0f}</td>" for ro in ROLES]
        tb.append(f"<tr><td>{r['song']}</td><td>{E(r['title'])}</td>{''.join(cells)}</tr>")
    member_table = f'<div class="wrap"><table class="sort"><thead>{th}</thead><tbody>{"".join(tb)}</tbody></table></div>'
    cols = [("song", "#"), ("title", "Song"), ("length_s", "Length s"), ("shots", "Shots"), ("cuts_per_min", "Cuts/min"),
            ("shot_median_s", "Median shot s"), ("shot_min_s", "Min s"), ("shot_max_s", "Max s"), ("longest_on", "Longest on"),
            ("cuts_on_phrase_pct", "Cuts on phrase %")] + [(k + "_pct", lab + " %") for k, lab in CAMS] + \
           [("vert_9x16", "9:16"), ("slice_4x3", "4:3"), ("splits", "Splits"), ("phone_zooms", "Phone zooms")]
    lyr = ""
    if lyrics:
        lyr = ("<h2>Lyrics</h2>" + htable(rows, [("song", "#"), ("title", "Song"), ("concept", "Concept"), ("timing_source", "Timing"),
                                                  ("lyric_lines", "Lines"), ("lines_confirmed", "Confirmed"), ("engine", "Engine")]) +
               '<p class="note">Timing: taps = the band leader\'s taps; machine = forced alignment, only confirmed lines are drawn; '
               '01, 02, 09 count their design\'s annotation lines; 03 and 15 have no timing file.</p>')
    full = htable(full_rows, [("title", "File"), ("length_s", "Length s"), ("parts", "Parts"), ("shots", "Shots"),
                              ("cuts_per_min", "Cuts/min"), ("note", "Note")], cls="")
    full = full.replace("<td>", "<td>", 1)
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>the venue Edit Stats</title><style>{CSS}</style></head><body><main>'
           f'<h1>Edit statistics: the venue, {ver}</h1><p class="sub">the band, live at the venue (City), 2026-10-10 · '
           f'{len(rows)} songs · {E(sub)}</p><div class="tiles">{tiles_h}</div>'
           f'<h2>Band members on screen</h2>'
           '<p>How much of the video is on each member. <b>Featured</b> (solid bar): the shot, or a split-screen panel, is on them. '
           '<b>In frame</b> (light bar): featured plus wides, two-shots and room shots that include them. Everyone shares the wides, '
           'so in-frame numbers are high for all four.</p>'
           f'{"".join(mem)}<p class="note">Songs where each member is the most featured: '
           + ", ".join(f"{ro} {lead_count[ro]}" for ro in ROLES) +
           f'</p><h3>Per song</h3>{member_table}<p class="note">The dot marks the song\'s most-featured member. Click a column to sort.</p>'
           ""                                            # "Why the balance looks like this" removed (band leader 12-04)
           ""                                            # "Rules used" removed (band leader 12-04)
           f'<h2>Camera time per song</h2><div class="legend">{leg}</div>{"".join(bars)}'
           f'<h2>Per song</h2>{htable(rows, cols)}{lyr}<h2>Full show</h2>{full}'
           '<p class="note">Cuts on phrase: within 0.15 s of a 4-bar phrase start (song map). 9:16 = vertical slices, 4:3 = '
           'single-player slices, splits = split screens (their time is shared between the panels\' cameras), phone zooms = the '
           'older pipeline\'s band zoom on a phone clip. Every field is also in stats.csv.</p>'
           f'</main><div id="tip"></div><script>{JS}</script></body></html>')
    doc = re.sub(r'<p(?! class="sub")[^>]*>(?!Songs where each member is the most featured).*?</p>', "", doc, flags=re.S)      # stats only (band leader 12-04): no prose paragraphs
    open(os.path.join(out, "STATS.html"), "w", encoding="utf-8").write(doc)


if __name__ == "__main__":
    main()
