
def window(W, H, r0, r1, u, t, PW, PH, amt=None, tight_ok=False):
    """The source window framed() shows, without touching pixels: the same numbers (checked against framed() while rendering).
    tight_ok = the shot may take the upscale path (GoPro2, or "sr")."""
    w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
    w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
    cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
    cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
    dx, dy, br = sway(t, w, amt)
    if tight_ok and w * PH / PW < PH / 1.8:
        wm = min(w * 1.12, W, H * PW / PH); hm = wm * PH / PW
        bx0 = min(max(cx - wm / 2, 0), W - wm); by0 = min(max(cy - hm / 2, 0), H - hm); ww = w * br; hh = ww * PH / PW
        return min(max(cx + dx - ww / 2, bx0), bx0 + wm - ww), min(max(cy + dy - hh / 2, by0), by0 + hm - hh), ww, hh
    cx += dx; cy += dy; w *= br
    w = min(w, W, H * PW / PH); h = w * PH / PW
    return min(max(cx - w / 2, 0), W - w), min(max(cy - h / 2, 0), H - h), w, h


_DIM = {}


def cam_wh(cam, t):
    p_, _ = cam_file(cam, t)
    if p_ not in _DIM:
        W_, H_, _f = RL.probe(p_); _DIM[p_] = (H_, W_) if abs(rotation(p_)) == 90 else (W_, H_)
    return _DIM[p_]


def geo_all(f_lo, f_hi):
    """For every output frame: [[camera, x0, y0, w, h, out_x, out_y, out_w, out_h, shot], ...] (one entry, or one per panel): the
    source window (camera pixels; GoPro2 = its lens-corrected 4K space) and where it sits in the picture. Layers that draw on
    the stage (song 13: the lights under the truss) read this instead of repeating the framing maths."""
    out = []
    for s in shots:
        fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
        if fb <= fa:
            continue
        n = fb - fa; dur = max(1e-6, s["end"] - s["start"]); t_first = fa / FPS; panels = s.get("panels") or []
        PW, PH = SIZE.get(s.get("aspect", "16:9"), SIZE["16:9"]); stab = None if panels else stab_offsets(s, s["camera"], n, t_first)
        for k in range(n):
            t = (fa + k) / FPS; u = min(1.0, max(0.0, (t - s["start"]) / dur))
            if s.get("freeze") and k:
                out.append(out[-1]); continue
            if panels:
                N = len(panels); pw = (OW - 2 * (N - 1)) // N; row = []
                for j, pnl in enumerate(panels):
                    W, H = cam_wh(pnl["camera"], t_first); r = corrected(pnl["camera"], pnl["rect"], W, H, pnl.get("rect_space"))
                    wn = window(W, H, r, r, u, t + 0.37 * j, pw, OH, pnl.get("sway", s.get("sway")), pnl["camera"] == "GoPro2")
                    row.append([pnl["camera"]] + [round(float(v), 2) for v in wn] + [j * (pw + 2), 0, pw, OH, s["i"]])
                out.append(row)
            else:
                W, H = cam_wh(s["camera"], t_first)
                r0 = corrected(s["camera"], s["rect_start_px"], W, H, s.get("rect_space")); r1 = corrected(s["camera"], s["rect_end_px"], W, H, s.get("rect_space"))
                if stab is not None:
                    o = np.array([stab[0][k], stab[1][k], stab[0][k], stab[1][k]]); r0, r1 = r0 + o, r1 + o
                wn = window(W, H, r0, r1, u, t, PW, PH, s.get("sway"), s["camera"] == "GoPro2" or bool(s.get("sr")))
                out.append([[s["camera"]] + [round(float(v), 2) for v in wn] + [(OW - PW) // 2, 0, PW, PH, s["i"]]])
    return out


# ---- cameras matched to the reference camera per stage light (song 13; band leader 12-02: "the lights of the place mess everything ...
# build an index to understand what the lights are showing so you can over or undercompensate"). plan "match": {"file": the numbers of
# tone_lights.py, "strength": 0..1, "outside": share of the colour gains outside the stage region}. The light of a second comes from
# _derived/check/calib/light_states_NN.json (setup/light_index.py); numbers are blended over the second around each second boundary.
MATCH = plan.get("match")
MATCH_CAMS = []
if MATCH:
    _MJ = json.load(open(MATCH["file"], encoding="utf-8")); _MST = float(MATCH.get("strength", 1.0)); _MOUT = float(MATCH.get("outside", 0.35))
    _LSEC = {int(q["t"]): q["dominant"] for q in json.load(open(ROOT + f"/_derived/check/calib/light_states_{N_}.json", encoding="utf-8"))["per_second"]}
    _MP = {}; _MMASK = {}
    for _k, _d in _MJ["match"].items():
        for _c, _q in _d.items():
            _MP[(_k, _c)] = (torch.tensor(_q["gains"], device=dev, dtype=torch.float32), torch.tensor(_q["curve"], device=dev, dtype=torch.float32), float(_q["sat"]))
    MATCH_CAMS = sorted({c for _, c in _MP})
    _LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev).view(3, 1, 1)


def _match_at(cam, t):
    tt = t - 0.5; i = math.floor(tt); f = tt - i; a_ = _MP.get((_LSEC.get(i), cam)) or _MP[("all", cam)]; b_ = _MP.get((_LSEC.get(i + 1), cam)) or _MP[("all", cam)]
    return a_[0] + f * (b_[0] - a_[0]), a_[1] + f * (b_[1] - a_[1]), a_[2] + f * (b_[2] - a_[2])


def _stage_weight(cam, W, H, win, PW, PH):
    """1 inside the stage region the numbers were measured on, MATCH["outside"] elsewhere (soft edge), over the shot's window."""
    if cam not in _MMASK:
        import cv2
        m = np.zeros((H // 8, W // 8), np.float32); cv2.fillPoly(m, [np.int32(np.array(_MJ["stage_poly"][cam]) / 8)], 1.0)
        _MMASK[cam] = torch.from_numpy(cv2.GaussianBlur(m, (0, 0), 6)).to(dev)[None, None]
    x0, y0, w, h = win; gy, gx = torch.meshgrid(torch.linspace(y0, y0 + h, max(2, PH // 8), device=dev), torch.linspace(x0, x0 + w, max(2, PW // 8), device=dev), indexing="ij")
    g = torch.stack([gx / W * 2 - 1, gy / H * 2 - 1], -1)[None].float()
    m = F.grid_sample(_MMASK[cam], g, mode="bilinear", padding_mode="zeros", align_corners=False)
    return _MOUT + (1 - _MOUT) * F.interpolate(m, size=(PH, PW), mode="bilinear", align_corners=False)[0]


def cam_match(cam, x, t, W, H, win):
    if not MATCH or cam not in MATCH_CAMS:
        return x
    g, lut, sat = _match_at(cam, t); PH, PW = x.shape[1:]
    gw = 1 + _stage_weight(cam, W, H, win, PW, PH) * _MST * (g.view(3, 1, 1) - 1)
    l = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) * gw
    y = torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=1e-8) ** (1 / 2.4) - 0.055).clamp(0, 1)
    Y = (y * _LW).sum(0, keepdim=True); q = Y.clamp(0, 1) * (len(lut) - 1); i0 = q.floor().long().clamp(max=len(lut) - 2)
    Yn = Y + _MST * (lut[i0] + (lut[i0 + 1] - lut[i0]) * (q - i0) - Y)
    return (Yn + (y - Y) * (Yn / Y.clamp(min=1e-4)) * sat ** _MST).clamp(0, 1)

