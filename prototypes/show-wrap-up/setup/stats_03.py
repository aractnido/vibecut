"""Edit statistics for one song's plan (style of another show's STATS.html): tiles, pacing over time (rolling cuts per
minute + shot lengths), screen time per role and camera, per-section table, shot table.
Usage: python stats_03.py plan.json out.html"""
import json, sys, statistics as st, html
P = json.load(open(sys.argv[1], encoding="utf-8")); S = P["shots"]; OUT = sys.argv[2]
END = S[-1]["end"]
SEC = [("intro", 0, 52.8), ("verse 1", 52.8, 77.0), ("riff break", 77.0, 104.2), ("verse 2", 104.2, 129.75),
       ("chorus", 129.75, 150.5), ("instrumental", 150.5, 171.36), ("verse 3", 171.36, 198.5), ("last chorus", 198.5, END)]
COL = {"guitar": "var(--s0)", "keys": "var(--s1)", "bass": "var(--s2)", "drums": "var(--s3)", "band": "var(--s4)"}


def f(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


lens = [s["end"] - s["start"] for s in S]
cuts = [s["start"] for s in S[1:]]


def rate(t, win=20.0):
    return sum(1 for c in cuts if t - win / 2 <= c < t + win / 2) * 60.0 / win


ts = [i * 0.5 for i in range(int(END * 2) + 1)]
fast, run = [], None
for t in ts:
    if rate(t) >= 20:
        run = t if run is None else run
    elif run is not None:
        fast.append((run, t)); run = None
if run is not None:
    fast.append((run, END))
fast = [(a, b) for a, b in fast if b - a >= 15]


def role_of(s):
    p = [x for x in s.get("subject", "").split("+") if x]
    return p[0] if len(p) == 1 and p[0] in COL else "band"


role_t = {r: 0.0 for r in COL}
for s in S:
    parts = [p for p in s.get("subject", "").split("+") if p in COL and p != "band"] or ["band"]
    for p in parts:
        role_t[p] += (s["end"] - s["start"]) / len(parts)
cam_t = {}
for s in S:
    cam_t[s["camera"]] = cam_t.get(s["camera"], 0) + s["end"] - s["start"]
a43 = sum(s["end"] - s["start"] for s in S if s.get("aspect") == "4:3")
W, H = 1100, 170


def X(t):
    return 40 + (W - 60) * t / END


def axis():
    return "".join(f'<text x="{X(t):.1f}" y="{H - 6}" font-size="10" fill="var(--ink2)" text-anchor="middle">{int(t // 60)}:{int(t % 60):02d}</text>'
                   for t in range(0, int(END) + 1, 30))


svg1 = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="shot length per shot over time">']
for name, a, b in SEC:
    svg1.append(f'<rect x="{X(a):.1f}" y="0" width="{X(b) - X(a):.1f}" height="{H - 22}" fill="var(--card)" stroke="var(--line)"/>'
                f'<text x="{X(a) + 4:.1f}" y="12" font-size="10" fill="var(--ink2)">{name}</text>')
mx = max(lens)
for s, L in zip(S, lens):
    h = (H - 40) * L / mx
    tipt = f'#{s["i"]} {f(s["start"])} · {L:.1f} s · {s["camera"]} · {s.get("subject", "")} · {s.get("aspect", "")}'
    svg1.append(f'<rect class="hit" x="{X(s["start"]) + 1:.1f}" y="{H - 22 - h:.1f}" width="{max(1.5, X(s["end"]) - X(s["start"]) - 2):.1f}" '
                f'height="{h:.1f}" rx="2" fill="{COL[role_of(s)]}" data-tip="{html.escape(tipt)}"/>')
svg1.append(axis() + "</svg>")
pts = " ".join(f"{X(t):.1f},{(H - 22) - (H - 40) * min(rate(t), 40) / 40:.1f}" for t in ts)
svg2 = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="rolling cuts per minute over time">']
for name, a, b in SEC:
    svg2.append(f'<line x1="{X(a):.1f}" x2="{X(a):.1f}" y1="0" y2="{H - 22}" stroke="var(--line)"/>'
                f'<text x="{X(a) + 4:.1f}" y="12" font-size="10" fill="var(--ink2)">{name}</text>')
for a, b in fast:
    svg2.append(f'<rect x="{X(a):.1f}" y="16" width="{X(b) - X(a):.1f}" height="{H - 38}" fill="var(--s1)" opacity="0.14"/>')
for v in (10, 20, 30, 40):
    y = (H - 22) - (H - 40) * v / 40
    svg2.append(f'<line x1="40" x2="{W - 20}" y1="{y:.1f}" y2="{y:.1f}" stroke="var(--line)" stroke-dasharray="2 3"/>'
                f'<text x="34" y="{y + 3:.1f}" font-size="10" fill="var(--ink2)" text-anchor="end">{v}</text>')
svg2.append(f'<polyline points="{pts}" fill="none" stroke="var(--s0)" stroke-width="2"/>' + axis() + "</svg>")


def bars(d, tot):
    return "".join(f'<div class="row"><div class="lab">{k}</div><div class="bar"><div class="seg" style="width:{100 * v / tot:.1f}%;'
                   f'background:{COL.get(k, "var(--s0)")}"></div></div><div class="num">{v:.0f} s <small>{100 * v / tot:.0f} %</small></div></div>'
                   for k, v in sorted(d.items(), key=lambda x: -x[1]) if v > 0)


sec_rows, sec_txt = [], []
for name, a, b in SEC:
    ss = [s for s in S if a <= s["start"] < b]; L = [s["end"] - s["start"] for s in ss]
    sec_rows.append(f"<tr><td>{f(a)}</td><td>{name}</td><td>{len(ss)}</td><td>{st.median(L) if L else 0:.1f}</td>"
                    f"<td>{min(L) if L else 0:.1f}</td><td>{len(ss) * 60 / (b - a):.1f}</td></tr>")
    sec_txt.append(f"{name:13s} {f(a)} shots {len(ss):2d} median {st.median(L) if L else 0:.1f}s cuts/min {len(ss) * 60 / (b - a):.1f}")
shot_rows = "".join(f"<tr><td>{s['i']}</td><td>{html.escape(s.get('subject', ''))} · {html.escape(s.get('framing', ''))}</td><td>{f(s['start'])}</td>"
                    f"<td>{s['end'] - s['start']:.1f}</td><td>{s['camera']}</td><td>{s.get('aspect', '')}</td><td>{s.get('upscale_v2', '')}</td></tr>" for s in S)
fast_txt = "; ".join(f"{f(a)}-{f(b)} ({b - a:.0f} s)" for a, b in fast) or "none"
CSS = """:root{--bg:#fcfcfb;--ink:#1d1d1b;--ink2:#5c5b55;--line:#e4e3de;--card:#f4f3ef;--s0:#2a78d6;--s1:#eb6834;--s2:#1baf7a;--s3:#eda100;--s4:#8a8a84}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--line:#34332f;--card:#242422;--s0:#3987e5;--s1:#d95926;--s2:#199e70;--s3:#c98500;--s4:#77776f}}
:root[data-theme=dark]{--bg:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--line:#34332f;--card:#242422;--s0:#3987e5;--s1:#d95926;--s2:#199e70;--s3:#c98500;--s4:#77776f}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,"Segoe UI",sans-serif} main{max-width:1180px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:22px;margin:0 0 4px} h2{font-size:16px;margin:32px 0 10px} .sub{color:var(--ink2);margin:0 0 18px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px} .tile{background:var(--card);border-radius:10px;padding:12px 14px}
.tile .v{font-size:24px;font-weight:650;font-variant-numeric:tabular-nums} .tile .k{color:var(--ink2);font-size:12px}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--ink2);margin:0 0 8px} .lg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.row{display:grid;grid-template-columns:minmax(120px,260px) 1fr 96px;gap:10px;align-items:center;margin:3px 0} .lab{color:var(--ink2)}
.num{text-align:right;font-variant-numeric:tabular-nums} .num small{color:var(--ink2)} .bar{display:flex;height:14px} .seg{border-radius:4px;min-width:2px}
.wrap{overflow-x:auto;border:1px solid var(--line);border-radius:10px} table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:6px 9px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap} th{background:var(--card);font-weight:600}
td:nth-child(2),th:nth-child(2){text-align:left} tr:hover td{background:var(--card)} .note{color:var(--ink2);font-size:12px;margin-top:10px}
#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--bg);padding:5px 8px;border-radius:6px;font-size:12px;display:none}
.hit:hover{opacity:.75} @media (max-width:640px){.row{grid-template-columns:110px 1fr 70px}}"""
tiles = [(f"{END:.0f} s", "Length"), (str(len(S)), "Shots"), (f"{len(cuts) * 60 / END:.1f}", "Cuts per minute (average)"),
         (f"{st.median(lens):.1f} s", "Median shot"), (f"{min(lens):.1f} / {max(lens):.1f} s", "Shortest / longest"), (f"{100 * a43 / END:.0f} %", "Time in 4:3")]
legend = "".join(f'<span class="lg"><i style="background:{c}"></i>{k}</span>' for k, c in COL.items())
page = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>Edit Stats 03</title><style>{CSS}</style></head><body><main><h1>Edit statistics: 03 Just Like Heaven</h1>'
        f'<p class="sub">the band, the venue 2026-10-10 · {html.escape(P.get("version", "plan"))}</p><div class="tiles">'
        + "".join(f'<div class="tile"><div class="v">{v}</div><div class="k">{k}</div></div>' for v, k in tiles) + "</div>"
        f'<h2>Pacing: cuts per minute (rolling 20 s)</h2><p class="note" style="margin-top:0">Shaded: 15 s or more at 20+ cuts per minute: {fast_txt}.</p>'
        + "".join(svg2) + f'<h2>Shot lengths over time (bar height = shot length, colour = subject)</h2><div class="legend">{legend}</div>' + "".join(svg1)
        + f'<h2>Screen time as subject</h2>{bars(role_t, END)}<p class="note">Two-shots count half for each role; "band" = wides and groups.</p>'
        f'<h2>Camera time</h2>{bars(cam_t, END)}<h2>Per section</h2><div class="wrap"><table><tr><th>Start</th><th>Section</th><th>Shots</th>'
        f'<th>Median s</th><th>Shortest s</th><th>Cuts/min</th></tr>{"".join(sec_rows)}</table></div>'
        f'<h2>Every shot</h2><div class="wrap"><table><tr><th>#</th><th>Subject · framing</th><th>Start</th><th>Len s</th><th>Camera</th>'
        f'<th>Aspect</th><th>Zoom</th></tr>{shot_rows}</table></div><div id="tip"></div></main><script>'
        "const tip=document.getElementById('tip');document.querySelectorAll('[data-tip]').forEach(e=>{e.addEventListener('mousemove',v=>{"
        "tip.style.display='block';tip.textContent=e.dataset.tip;tip.style.left=(v.clientX+12)+'px';tip.style.top=(v.clientY+12)+'px'});"
        "e.addEventListener('mouseleave',()=>tip.style.display='none')});</script></body></html>")
open(OUT, "w", encoding="utf-8").write(page)
print("ok", OUT); print("fast stretches:", fast_txt); print("\n".join(sec_txt)); print({k: round(v) for k, v in role_t.items()})
