"""One-off: port the band-zoom lights crop, end-anchored zoom and whole-shot margin from staging to vibecut."""
import ast

R = r"$VIBECUT_REPO"


def edit(p, pairs):
    p = R + "\\" + p
    s = open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in s else "\n"
    s = s.replace("\r\n", "\n")
    for a, b in pairs:
        assert a in s, (p, a[:70])
        s = s.replace(a, b, 1)
    open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))


LIGHTS = '''_LIGHTS = {}


def lights_row(clip, head_line):
    """Top of the row of stage lights nearest above the band (fraction of the height), or None. Light fixtures blow
    out to near-white: 1 frame/s on the GPU, rows above the band's head line holding blown-out spots, the lowest
    group of such rows = the truss nearest the band (the ceiling and higher trusses above it are cut away). Cached."""
    key = (clip, os.path.getmtime(clip), round(head_line, 3))
    if key in _LIGHTS:
        return _LIGHTS[key]
    W, H = 270, 480
    r = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", clip, "-vf", f"fps=1,scale={W}:{H}",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    n = len(r.stdout) // (W * H * 3)
    y = None
    if n:
        fr = torch.from_numpy(np.frombuffer(r.stdout[:n * W * H * 3], np.uint8).reshape(n, H, W, 3).copy()).cuda()
        rows = (fr.max(-1).values.float() > 0.97 * 255).float().mean(0).mean(1).cpu().numpy()
        cand = np.where(rows[:int(head_line * H)] > 0.004)[0]
        if len(cand):
            y = float(np.split(cand, np.where(np.diff(cand) > 6)[0] + 1)[-1][0]) / H
    _LIGHTS[key] = y
    return y


def band_limits(npz):'''

edit("scripts/portrait_zoom.py", [
    ("def band_limits(npz):", LIGHTS),
    ('''        if start_crop == "auto":                           # from the skeletons: START_ROOM above the band's head
            y0 = max(0.0, min(tp - START_ROOM * sh, sh - che))   # line (which already has HEADROOM) = the lights row''',
     '''        if start_crop == "auto":                           # just above the stage lights; else the skeleton rule:
            y0 = (lights - LIGHTS_ROOM) * sh if lights is not None else tp - START_ROOM * sh   # START_ROOM over heads
            y0 = max(0.0, min(y0, tp, sh - che))'''),
    ('''    t, top, bot = band_limits(npz)
    keys = []''', '''    t, top, bot = band_limits(npz)
    lights = lights_row(clip, float(np.median(top))) if start_crop == "auto" else None
    keys = []'''),
    ("START_ROOM = 0.06", 'LIGHTS_ROOM = 0.02  # top="auto": the shot opens this much above the stage-lights row\nSTART_ROOM = 0.06'),
    ('"top": top if top == "auto" else round(top, 3)',
     '"top": top if top == "auto" else round(top, 3), "lights": "v1", "margin": "whole-shot"'),
    ('''        c = WS.correction(WS.shake(clip, ra, rb), slow_s=stab[0], gain=stab[1])
        i0 = int(round((a - ra) * 30))
        idx = np.clip(np.arange(i0, i0 + n_frames), 0, len(c["t"]) - 1)
        c = {"t": np.arange(n_frames) / 30.0, "dx": c["dx"][idx], "dy": c["dy"][idx]}
        mx = max(1.0, float(np.ceil(np.percentile(np.abs(c["dx"]), 99.5))))   # narrow the width by the sway''',
     '''        c = WS.correction(WS.shake(clip, ra, rb), slow_s=stab[0], gain=stab[1])
        # the width margin comes from the WHOLE shot: per piece, a short dissolve handle got a smaller margin than
        # the body, so the pieces of one shot would each have had their own picture width
        mx = max(1.0, float(np.ceil(np.percentile(np.abs(c["dx"]), 99.5))))   # narrow the width by the sway
        i0 = int(round((a - ra) * 30))
        idx = np.clip(np.arange(i0, i0 + n_frames), 0, len(c["t"]) - 1)
        c = {"t": np.arange(n_frames) / 30.0, "dx": c["dx"][idx], "dy": c["dy"][idx]}'''),
    ('''   showing the ceiling first. top="auto" (the default to use) places the start from the skeletons: START_ROOM (6 %)
   above the band's head line, which already carries HEADROOM -- about 13 % above the highest head, the row of
   stage lights in a typical crowd-level phone shot. A number is a fixed fraction (never below the head limit).''',
     '''   showing the ceiling first. top="auto" (the default to use) starts LIGHTS_ROOM (2 %) above the row of stage
   lights nearest above the band (lights_row(): blown-out fixtures on GPU frames), so only the lights remain of the
   ceiling; with no lights found, START_ROOM (6 %) above the band's head line (skeletons). A number is a fixed
   fraction (never below the head limit).'''),
])

edit("scripts/portrait_zoom_band.py", [
    ('''    starts = [x - song_t for x in bars if x - song_t > 0.1]
    if not starts:
        return None
    n_phr = max(MIN_PHRASES, math.ceil(math.log(meta["max_zoom"]) / (ZOOM_SPEED * phrase)))
    n_fit = int((length - 0.5 - starts[0]) // phrase)
    if n_fit < 1:
        return None
    use = min(n_phr, n_fit)
    return {"m0": starts[0], "m1": starts[0] + use * phrase, "amount": min(1.0, use / n_phr), "phrases": use}''',
     '''    starts = [x - song_t for x in bars if x - song_t > 0.1]
    ends = [x for x in starts if x <= length - 0.5]
    if not starts or not ends:
        return None
    bar = phrase / 4
    n_phr = max(MIN_PHRASES, math.ceil(math.log(meta["max_zoom"]) / (ZOOM_SPEED * phrase)))
    n_bars = int(round((ends[-1] - starts[0]) / bar))
    if n_bars < 4:                       # less than one phrase
        return None
    # The zoom ENDS on the last bar line before the shot's end, as many whole bars as fit at the liked speed: a
    # short shot that zoomed only at its start cut out with big fills into a full-width camera ("the sides jump").
    use = min(4 * n_phr, n_bars)
    return {"m0": ends[-1] - use * bar, "m1": ends[-1], "amount": min(1.0, use / (4 * n_phr)), "phrases": use / 4}'''),
    ('''  zoom_plan(...)       -> the zoom for one shot: start on the first bar line after the shot starts, length from the
                          liked speed (~0.05 log-zoom/s, >= 2 phrases; bigger zooms get more), a partial trip at the
                          same speed when the shot is too short.''',
     '''  zoom_plan(...)       -> the zoom for one shot: it ENDS on the last bar line before the shot's end (thin fills at the
                          cut), length from the liked speed (~0.05 log-zoom/s, >= 2 phrases; bigger zooms get more),
                          in whole bars; a partial trip at the same speed when the shot is too short.'''),
    ('''f"zoom {zp['phrases']} phrases from {zp['m0']:.2f}s, amount {zp['amount']:.2f}"''',
     '''f"zoom {zp['phrases']:.2f} phrases {zp['m0']:.2f}-{zp['m1']:.2f}s, amount {zp['amount']:.2f}"'''),
])

edit("SKILL.md", [
    ('''(start on the first bar line after the shot starts, length from the liked speed, partial trip when the shot is
short), `render()` -> the cached fragment.''',
     '''(the zoom ends on the last bar line before the shot's end, in whole bars at the liked speed, a partial trip when
the shot is short), `render()` -> the cached fragment.'''),
    ('''- **Start below the ceiling** (`top="auto"`, the default). The first seconds of a vertical shot showed the room's
  ceiling; the user asked to cut it and start at the stage lights. "About 25 %" described that one shot, not a
  rule: the operator's distance changes it shot by shot. So the start comes from the skeletons: 6 % of the height
  above the band's head line (which already carries the 7 % headroom), about 13 % above the highest head, the row
  of stage lights. On three clips of one song that gave 25 %, 32 % and 45 %. A number forces a fixed fraction,
  still never below the head limit.''',
     '''- **Start below the ceiling, keep only the lights** (`top="auto"`, the default). The first seconds of a vertical
  shot showed the room's ceiling; the user asked to cut it and "just leave the lights". "About 25 %" described one
  shot, not a rule, and a skeleton-only margin above the heads still left a lot of ceiling on a shot filmed from
  further back. So the start is found in the picture: light fixtures blow out to near-white, and `lights_row()`
  takes the lowest row of blown-out spots above the band's head line (the truss nearest the band; higher trusses,
  a disco ball and the ceiling are cut away) on 1 frame/s of GPU frames; the shot opens 2 % above it. With no
  lights found (a dark venue), 6 % above the band's head line. Depth is not needed: depth models confuse the
  ceiling with the back curtain, while the lights mark exactly where the frame should start. A number forces a
  fixed fraction, still never below the head limit.
- **The zoom ends at the cut.** A 15 s shot zoomed only during its first phrase, then cut out with half-screen
  fills into a full-width camera ("we jump aggressively the sides"). The zoom now ends on the last bar line before
  the shot's end, as many whole bars as fit at the liked speed, so the fills are thinnest when the cut comes.
- **One picture width per shot.** A shot is rendered in pieces (body, dissolve handles); the sway margin that
  narrows the picture is measured over the whole shot, never per piece.'''),
])
for f in ("scripts/portrait_zoom.py", "scripts/portrait_zoom_band.py"):
    ast.parse(open(R + "\\" + f, encoding="utf-8").read())
print("ok")
