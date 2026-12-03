p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
s = s.replace('"15-plan.v2.json"', '"15-plan.v3.json"')

# ---- 1. audience masks: connected limbs join, performers are subtracted, held over +-3 frames, slightly dilated
a = s.index("def audience_mask(cam, t_file):"); b = s.index("_VIG = {}")
s = s[:a] + '''def _frame_mask(c, f):
    """One frame's audience mask (bool [mh, mw] on the GPU), cached. QA 2026-11-28: raised arms detected as their own
    instance escaped the mask (flickering colour), and one audience mask spilled onto a performer."""
    if f in c["cache"]:
        return c["cache"][f]
    mh, mw, fh = c["mh"], c["mw"], c["fh"]
    aud = torch.zeros(mh, mw, dtype=torch.bool, device=dev); perf = torch.zeros_like(aud); rest = []
    if 0 <= f < len(c["st"]) - 1:
        for j in range(c["st"][f], c["st"][f + 1]):
            m = torch.from_numpy(np.unpackbits(c["mask"][j])[: mh * mw].astype(bool).reshape(mh, mw)).to(dev)
            x0, y0, x1, y1 = c["box"][j]
            if y1 >= 0.93 * fh:
                aud |= m                                          # reaches the bottom of the frame: audience
            elif y0 < 0.47 * fh and (y1 - y0) > 0.22 * fh:
                perf |= m                                         # standing on stage: a performer, never masked
            else:
                rest.append((m, y1))
        near = F.max_pool2d(aud[None, None].float(), 9, 1, 4)[0, 0] > 0
        for m, y1 in rest:                                        # a limb / small detection touching the audience
            n = int(m.sum())
            if n and (int((m & near).sum()) >= 0.15 * n or y1 > 0.80 * fh):
                aud |= m
        aud &= ~(F.max_pool2d(perf[None, None].float(), 5, 1, 2)[0, 0] > 0)
    if len(c["cache"]) > 40:
        c["cache"].pop(next(iter(c["cache"])))
    c["cache"][f] = aud
    return aud


def audience_mask(cam, t_file):
    """The WHOLE audience's silhouette at a file time (float [mh, mw]), or None: never one person, never a performer."""
    if cam not in SEG:
        return None
    if cam not in _SEG:
        z = np.load(SEG[cam])
        fi = z["frame_idx"]; o = np.argsort(fi, kind="stable")
        c = dict(fps=float(z["fps"]), fi=fi[o], box=z["box"][o], mask=z["mask"][o], mw=int(z["mask_w"]), mh=int(z["mask_h"]),
                 fh=int(z["frame_h"]), cache={})
        c["st"] = np.searchsorted(c["fi"], np.arange(c["fi"].max() + 2))
        _SEG[cam] = c
    c = _SEG[cam]; f = int(round(t_file * c["fps"]))
    m = _frame_mask(c, f)
    for d in (-3, -2, -1, 1, 2, 3):                               # temporal max: no flicker when a detection drops out
        m = m | _frame_mask(c, f + d)
    return F.max_pool2d(m[None, None].float(), 3, 1, 1)[0, 0]


''' + s[b:]

# ---- 2. crop: prefilter when the crop is larger than the output (QA: stair-stepped lamps on the wide shots)
old = '''    g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def title_sprite():'''
new = '''    if w > out_w * 1.15 and img.shape[0] == 3:                    # minifying: sample at 2x, then average
        gy = torch.linspace(y0, y0 + h, out_h * 2, device=dev) / (H - 1) * 2 - 1
        gx = torch.linspace(x0, x0 + w, out_w * 2, device=dev) / (W - 1) * 2 - 1
        g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
        return F.avg_pool2d(F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True), 2)[0]
    g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def title_sprite():'''
assert old in s; s = s.replace(old, new)

# ---- 3. per-camera exposure in the look
old = '''            if lcam == "phone1" and sec["ev"] < 0:            # her phone exposes darker: the quiet sections went near black
                sec = dict(sec, ev=sec["ev"] + 0.4)'''
new = '''            if lcam == "phone1" and sec["ev"] < 0:            # her phone exposes darker: the quiet sections went near black
                sec = dict(sec, ev=min(sec["ev"] + 0.6, 0.15))
            elif lcam == "crowd":                              # QA: the crowd inserts were unreadable (mean luma 22/255)
                sec = dict(sec, ev=sec["ev"] + 0.6, sat=sec["sat"] * 0.7)
            elif lcam == "gopro2":
                sec = dict(sec, ev=sec["ev"] + 0.3)'''
assert old in s; s = s.replace(old, new)

# ---- 4. analog chroma (soft colour edges, highlights lose colour), haze and flashes as film overexposure
a = s.index("                    x = LK.grade(x, lcam, pal, sec)"); b = s.index('                    if "fade_in" in sp:')
s = s[:a] + '''                    x = LK.grade(x, lcam, pal, sec)
                    # analog colour: chroma is soft (no hard-edged hue patches) and fades in the highlights
                    Y = LK.luma(x); Cc = LK.gblur(x - Y, 5.0)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
                    fl = flash.get(f, 0.0)
                    if "whiteout" in sp:
                        fl = max(fl, 0.75 + 0.25 * u)
                    if "haze" in sp:                                  # white haze: a warm bloom from the lights, no flat lift
                        veil = LK.gblur(LK.luma(x), 60)
                        x = (0.6 * x + 0.4 * LK.gblur(x, 5)) * 1.2 + (0.55 - 0.2 * u) * veil * 1.6 * warm
                    if fl:                                            # film overexposure: gain, bloom, colour washing out,
                        Y = LK.luma(x); x = Y + (x - Y) * (1 - 0.8 * fl)   # and a veil that follows the light (no flat sheet)
                        g = x * (1 + 5 * fl)
                        x = (g + fl * 0.6 * LK.gblur(g.clamp(0, 2), 18)).clamp(0, 4)
                        veil = LK.gblur(LK.luma(x).clamp(0, 1), 60)
                        x = (1 - torch.exp(-x * 1.4)) / (1 - math.exp(-1.4)) + 0.9 * fl * veil * warm
''' + s[b:]
open(p, "w", encoding="utf-8").write(s)
q = "$VIBECUT_SHOW_ROOT/setup/creep_look.py"; t = open(q, encoding="utf-8").read()
old = '"ending": dict(ev=-0.6, crush=0.06, pull=1.0, k=0.80, sat=0.2, delta=0, taupe=True)'
assert old in t; t = t.replace(old, '"ending": dict(ev=-0.6, crush=0.06, pull=1.0, k=1.0, sat=0.3, delta=0, taupe=True)')
open(q, "w", encoding="utf-8").write(t)
print("patched")
