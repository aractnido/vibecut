p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()

# ---- masks: performers are never masked (QA round 2: the band leader went black when an audience arm touched him)
a = s.index("def _frame_mask(c, f):"); b = s.index("_VIG = {}")
s = s[:a] + '''PERFORMER = {  # per camera: is this instance (box in mask-source px) someone on stage?
    "Nikon": lambda x0, y0, x1, y1, fh: y1 < 0.93 * fh and y0 < 0.47 * fh and (y1 - y0) > 0.22 * fh,
    "Phone1-01": lambda x0, y0, x1, y1, fh: y1 < 0.82 * fh and (y1 - y0) > 0.12 * fh,
}


def _frame_mask(c, f):
    """One frame's (audience, performers) masks (bool [mh, mw] on the GPU), cached.
    Audience = instances reaching the bottom of the frame + limbs/small detections touching them.
    Performers = people standing on stage, plus ANY instance that contains the band leader's tracked head (the detector
    sometimes merges him with an arm in front of him): they are subtracted last, so they can never go black."""
    if f in c["cache"]:
        return c["cache"][f]
    mh, mw, fh, fw = c["mh"], c["mw"], c["fh"], c["fw"]
    aud = torch.zeros(mh, mw, dtype=torch.bool, device=dev); perf = torch.zeros_like(aud); rest = []
    hp = head_xy(c["cam"], f / c["fps"]) if CAMS[c["cam"]][5] else None
    hpm = None
    if hp is not None:                                            # head point in mask px (the head track is in source px)
        W_, H_ = c["src_wh"]
        hpm = (int(min(max(hp[0] / W_ * mw, 0), mw - 1)), int(min(max(hp[1] / H_ * mh, 0), mh - 1)))
    if 0 <= f < len(c["st"]) - 1:
        for j in range(c["st"][f], c["st"][f + 1]):
            m = torch.from_numpy(np.unpackbits(c["mask"][j])[: mh * mw].astype(bool).reshape(mh, mw)).to(dev)
            x0, y0, x1, y1 = c["box"][j]
            if (hpm is not None and bool(m[hpm[1], hpm[0]])) or c["is_perf"](x0, y0, x1, y1, fh):
                perf |= m
            elif y1 >= 0.93 * fh:
                aud |= m
            else:
                rest.append((m, y1))
        near = F.max_pool2d(aud[None, None].float(), 9, 1, 4)[0, 0] > 0
        for m, y1 in rest:
            n = int(m.sum())
            if n and (int((m & near).sum()) >= 0.15 * n or y1 > 0.80 * fh):
                aud |= m
    if len(c["cache"]) > 40:
        c["cache"].pop(next(iter(c["cache"])))
    c["cache"][f] = (aud, perf)
    return aud, perf


def audience_mask(cam, t_file):
    """The WHOLE audience's silhouette at a file time (float [mh, mw]), or None: never one person, never a performer."""
    if cam not in SEG:
        return None
    if cam not in _SEG:
        z = np.load(SEG[cam])
        fi = z["frame_idx"]; o = np.argsort(fi, kind="stable")
        W_, H_, _ = probe(CAMS[cam][0])
        if CAMS[cam][4] in (-90, 90):
            W_, H_ = H_, W_
        c = dict(cam=cam, fps=float(z["fps"]), fi=fi[o], box=z["box"][o], mask=z["mask"][o], mw=int(z["mask_w"]), mh=int(z["mask_h"]),
                 fh=int(z["frame_h"]), fw=int(z["frame_w"]), src_wh=(W_, H_), cache={}, is_perf=PERFORMER[cam])
        c["st"] = np.searchsorted(c["fi"], np.arange(c["fi"].max() + 2))
        _SEG[cam] = c
    c = _SEG[cam]; f = int(round(t_file * c["fps"]))
    aud, perf = _frame_mask(c, f)
    for d in (-1, 1):                                             # +-1 frame: no flicker, without smearing a waving arm
        a2, p2 = _frame_mask(c, f + d)
        aud = aud | a2; perf = perf | p2
    aud = F.max_pool2d(aud[None, None].float(), 3, 1, 1)[0, 0]
    return aud * (1 - F.max_pool2d(perf[None, None].float(), 5, 1, 2)[0, 0])     # performers subtracted last


''' + s[b:]
old = "                        core = LK.gblur(core, 3.0)                            # the silhouettes themselves, film-soft"
assert old in s; s = s.replace(old, "                        core = LK.gblur(core, 6.0)                            # the silhouettes themselves, film-soft")

# ---- colour polish: softer chroma on the phone in quiet sections; no mint/green patches on the crowd camera and GoPro1
old = '''                    Y = LK.luma(x); Cc = LK.gblur(x - Y, 5.0)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)'''
new = '''                    Y = LK.luma(x); Cc = LK.gblur(x - Y, 8.0 if lcam == "phone1" else 5.0)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
                    if lcam in ("crowd", "gopro1"):                   # QA: hard mint / violet patches on the floor and a lens ghost
                        hh, ss_, vv = LK.rgb2hsv(x)
                        kk = 1 - 0.85 * LK.band(hh, 95, 290, 25)
                        Y = LK.luma(x); x = (Y + (x - Y) * kk[None]).clamp(0, 1)'''
assert old in s; s = s.replace(old, new)
open(p, "w", encoding="utf-8").write(s)
q = "$VIBECUT_SHOW_ROOT/setup/creep_look.py"; t = open(q, encoding="utf-8").read()
old = '"ending": dict(ev=-0.6, crush=0.06, pull=1.0, k=1.0, sat=0.3, delta=0, taupe=True)'
assert old in t; t = t.replace(old, '"ending": dict(ev=-0.6, crush=0.06, pull=1.0, k=1.0, sat=0.45, delta=0, taupe=True)')
open(q, "w", encoding="utf-8").write(t)
print("patched")
