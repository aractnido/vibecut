"""One-time patch of setup/render_song.py for song 13 (2026-12-02): per-shot sway, the per-frame geometry file, cameras
matched per stage light. Backup: setup/render_song.pre-13lights.py. Every replacement must match exactly once."""
import io
p = r"$VIBECUT_SHOW_ROOT/setup/render_song.py"; s = io.open(p, encoding="utf-8").read(); n0 = len(s)


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep('ap.add_argument("--no-cache", action="store_true")\n',
    'ap.add_argument("--no-cache", action="store_true")\nap.add_argument("--geo-only", action="store_true", help="write the per-frame geometry file and stop")\n')
rep('def sway(t, w):\n    if SWAY <= 0:\n        return 0.0, 0.0, 1.0\n    amp = SWAY * (0.0025',
    'def sway(t, w, amt=None):\n    amt = SWAY if amt is None else float(amt)          # a shot may carry its own "sway" (song 13: only the side camera moves)\n'
    '    if amt <= 0:\n        return 0.0, 0.0, 1.0\n    amp = amt * (0.0025')
rep('def framed(cam, img, r0, r1, u, t, PW, PH, sr=None):', 'def framed(cam, img, r0, r1, u, t, PW, PH, sr=None, sw=None):')
rep('    dx, dy, br = sway(t, w)\n', '    dx, dy, br = sway(t, w, sw)\n')
NEW = io.open(r"$VIBECUT_SHOW_ROOT/_derived/check/own/13/patch_render_block.py", encoding="utf-8").read()
rep('\nimport hashlib\n', "\n" + NEW + "\nimport hashlib\n")
rep('f_lo = int(round(max(a.t0, S0) * FPS)); f_hi = int(round(t_end * FPS))\n',
    'f_lo = int(round(max(a.t0, S0) * FPS)); f_hi = int(round(t_end * FPS))\n'
    '_geo = dict(fps=FPS, first_frame=f_lo, size=[OW, OH], note="frames[i] = output frame first_frame + i: [[camera, x0, y0, w, h, out_x, out_y, out_w, out_h, shot], ...]; '
    'source window in camera pixels (GoPro2: lens-corrected 4K space)", frames=geo_all(f_lo, f_hi))\n'
    'for _gp in (a.out + ".geo.json", ROOT + f"/_derived/check/director/{N_}-geo.json"):\n'
    '    json.dump(_geo, open(_gp, "w", encoding="utf-8"))\n'
    'print("geometry:", len(_geo["frames"]), "frames ->", a.out + ".geo.json", flush=True)\n'
    'if a.geo_only:\n    sys.exit(0)\n'
    'MATCH_SIG = [("match", hashlib.sha1(open(MATCH["file"], "rb").read()).hexdigest()[:12], MATCH.get("strength", 1.0), MATCH.get("outside", 0.35))] if MATCH else []\n')
rep('([("soften", sorted(SOFTEN.items()))] if SOFTEN and (s.get("camera") in SOFTEN or any(p_["camera"] in SOFTEN for p_ in (s.get("panels") or []))) else [])',
    '([("soften", sorted(SOFTEN.items()))] if SOFTEN and (s.get("camera") in SOFTEN or any(p_["camera"] in SOFTEN for p_ in (s.get("panels") or []))) else [])'
    ' + (MATCH_SIG if MATCH and (s.get("camera") in MATCH_CAMS or any(p_["camera"] in MATCH_CAMS for p_ in (s.get("panels") or []))) else [])')
rep('                x, _ = framed(pnl["camera"], img, r, r, u, t + 0.37 * j, pw, OH, sr=pst[j])\n',
    '                x, _ = framed(pnl["camera"], img, r, r, u, t + 0.37 * j, pw, OH, sr=pst[j], sw=pnl.get("sway", s.get("sway")))\n'
    '                if MATCH:\n'
    '                    x = cam_match(pnl["camera"], x, t, W, H, window(W, H, r, r, u, t + 0.37 * j, pw, OH, pnl.get("sway", s.get("sway")), pnl["camera"] == "GoPro2"))\n')
rep('            x, geo = framed(s["camera"], img, r0, r1, u, t, PW, PH, sr=srst); cx, cy, h = geo[:3]\n',
    '            x, geo = framed(s["camera"], img, r0, r1, u, t, PW, PH, sr=srst, sw=s.get("sway")); cx, cy, h = geo[:3]\n'
    '            win_ = window(W, H, r0, r1, u, t, PW, PH, s.get("sway"), srst is not None)\n'
    '            if geo[3] is not None:                                       # the geometry file must say exactly what was drawn\n'
    '                assert max(abs(win_[0] - geo[3]), abs(win_[1] - geo[4]), abs(win_[2] - geo[5])) < 1e-3, ("window() differs from framed()", s["i"], k, win_, geo)\n'
    '            x = cam_match(s["camera"], x, t, W, H, win_)\n')
io.open(p, "w", encoding="utf-8").write(s); print("patched", n0, "->", len(s))
