"""01 Summer Of 69, redo 2026-12-02b: put every chalkboard line on its SUNG time.
Band leader 12-02: "around 2:28 it says [the porch line] but the animation comes later ... cut on time, leave the animation
to finish". The board's lines (lyric_fx/lyric_fx_01.py, annotation metadata/lyric_annotations/01.json) carried 11-26 MMS-FA
word times, up to ~4 s off in the last verse. This maps each board line (annotation cfg id) to its karaoke row in
metadata/timing/01.json and writes metadata/timing/01.board-retime.json:
  lines[id] = {row, status, pairs: [[design t, sung t], ...] (one per shown word, matched by spelling in order),
               start (sung), exit (sung), how}
Exit: the design's exit moved with the line's last word (never before the design's own exit), then kept clear of the next line exactly as the design had it
(same gap / overlap to the next line's sung start), and never sooner than 0.9 s after the last shown word.
A row that is not "confirmed" in the timing file: the line keeps its design time and is reported ("unconfirmed").
Usage: py setup/board_01_retime.py   (prints a table: id, row, status, design start -> sung start, exit)"""
import json, os, re, sys

R = r"$VIBECUT_SHOW_ROOT"
sys.path[:0] = [R + r"\lyric_fx", r"$VIBECUT_STAGING\scripts",
                r"$VIBECUT_STAGING\library\designs\Summer Of 69"]
os.chdir(R)
OUT = R + r"\metadata\timing\01.board-retime.json"
if os.path.exists(OUT):
    os.replace(OUT, OUT + ".prev")                       # the design's own times while reading the events
import lyric_fx_01 as L

ROW = dict(SIX=0, DIME=1, BLED=2, TITLE1=3, STICK=4, GARAGE=5, ROLL=6, PUNCH=7, REWIND=8, FOREVER1=9, CHOICE=10, AMBERX=11,
           BEST1=12, SHRUG=13, JOB=14, MARQUEE=15, HEART=16, PORCH=17, FOREVER2=18, HAND=19, NOW=20, BEST2=21, TITLE2=23,
           CLOCK=25, RESTLESS=26, UNWIND=27, FOREVER3=28, NO=29, CHANGIN=31, GONE=32, SIX2=33, WRONG=34, PORCH2=35,
           FOREVER4=36, HAND2=37, NOW2=38, BEST3=39, CHANT1=41, CHANT2=43)
TOGETHER = {("ROLL", "PUNCH")}                           # designed to share the board (roll call + punchline)
nz = lambda w: re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'").replace("sixtynine", "69"))

T = json.load(open(R + r"\metadata\timing\01.json", encoding="utf-8"))
byrow = {l["row"]: l for l in T["lines"]}
ev = [e for e in L.all_events() if (e.get("cfg") or {}).get("id") in ROW]
out = {}
for e in ev:
    i = e["cfg"]["id"]; r = byrow.get(ROW[i])
    if not r or r["status"] != "confirmed":
        out[i] = dict(row=ROW[i], status=(r or {}).get("status", "missing"), pairs=None, how="not confirmed: design time kept")
        continue
    tw = r["words"]; j = 0; pairs = []
    for w, to in e["words"]:
        k = next((q for q in range(j, len(tw)) if nz(tw[q]["w"]) == nz(w) or (nz(w) == "69" and nz(tw[q]["w"]) in ("69", "sixtynine"))), None)
        if k is None:
            continue
        tnw = tw[k]["start"]; j = k + 1
        if pairs and (to <= pairs[-1][0] + 0.02 or tnw <= pairs[-1][1] + 0.02):
            continue
        pairs.append([round(to, 3), round(tnw, 3)])
    if not pairs:                                         # no shown word matched: the line moves as a whole
        pairs = [[round(e["start"], 3), round(tw[0]["start"], 3)]]
    out[i] = dict(row=ROW[i], status="confirmed", pairs=pairs, how=r.get("how", ""))
json.dump(dict(song="01", lines={k: v for k, v in out.items() if v["pairs"]}), open(OUT, "w", encoding="utf-8"))
L._E.pop("rt", None)
ev_sorted = sorted(ev, key=lambda e: L.ns(e))
for k, e in enumerate(ev_sorted):                         # exits: as designed relative to the next line
    i = e["cfg"]["id"]
    if not out[i]["pairs"]:
        continue
    x = max(L.tn(e, L.ev_exit(e)), L.ev_exit(e)); last = L.tn(e, e["words"][-1][1])
    nxt = next((o for o in ev_sorted[k + 1:] if (i, o["cfg"]["id"]) not in TOGETHER), None)
    if nxt is not None:
        gap = min(0.6, max(-0.3, nxt["start"] - L.ev_exit(e)))   # the design's gap (negative = overlap), within -0.3..0.6 s
        x = min(x, L.ns(nxt) - gap)
    nrow = min([l["start"] for l in T["lines"] if l["row"] > ROW[i] and l["status"] == "confirmed" and l["start"] > last + 0.3] or [1e9])
    x = x if i == "ROLL" else min(x, nrow + 0.9)          # QA 12-02b (the roll call shares the board with the punchline by design): never held long into the next sung row (the "forever" row sat 4 s)
    out[i]["exit"] = round(max(x, last + 0.9), 3)
json.dump(dict(song="01", note="setup/board_01_retime.py: design time -> sung time per board line (lyric_fx/lyric_fx_01.py)",
               lines={k: v for k, v in out.items() if v["pairs"]}), open(OUT, "w", encoding="utf-8"), indent=1)
L._E.pop("rt", None)
for e in sorted(ev, key=lambda e: e["start"]):
    i = e["cfg"]["id"]; o = out[i]
    print(f"{i:9s} row {o['row']:2d} {o['status']:11s} design {e['start']:7.2f}-{L.ev_exit(e):7.2f}  sung {L.ns(e):7.2f}-{L.nx(e):7.2f}"
          f"  d={L.ns(e) - e['start']:+.2f}")
