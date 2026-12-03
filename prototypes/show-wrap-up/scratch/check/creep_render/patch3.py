p = r"$VIBECUT_SHOW_ROOT\setup\render_creep.py"; s = open(p, encoding="utf-8").read()
# 1. audience masks per camera
a = s.index("_SEG = {}"); b = s.index("def crop(img")
s = s[:a] + '''SEG = {"Nikon": D + "/people_seg/Nikon/15-Creep.npz", "Phone1-01": D + "/people_seg/Phone1/15-Creep-01 (the band leader).npz"}
_SEG = {}
def audience_mask(cam, t_file):
    """Union of the WHOLE audience's person masks (instances whose box reaches the bottom of the frame), or None."""
    if cam not in SEG:
        return None
    if cam not in _SEG:
        z = np.load(SEG[cam])
        fi = z["frame_idx"]; o = np.argsort(fi, kind="stable")
        c = dict(fps=float(z["fps"]), fi=fi[o], box=z["box"][o], mask=z["mask"][o], mw=int(z["mask_w"]), mh=int(z["mask_h"]), fh=int(z["frame_h"]))
        c["st"] = np.searchsorted(c["fi"], np.arange(c["fi"].max() + 2))
        _SEG[cam] = c
    c = _SEG[cam]; f = int(round(t_file * c["fps"]))
    if f < 0 or f >= len(c["st"]) - 1:
        return None
    m = np.zeros(c["mh"] * c["mw"], bool)
    for j in range(c["st"][f], c["st"][f + 1]):
        if c["box"][j][3] >= 0.93 * c["fh"]:
            m |= np.unpackbits(c["mask"][j])[: c["mh"] * c["mw"]].astype(bool)
    return torch.from_numpy(m.reshape(c["mh"], c["mw"])).to(dev).float()


_VIG = {}
def vignette():
    """Lens vignette for the 4:3 picture: 1 in the middle, falling toward the corners and a little more at the bottom."""
    if "v" not in _VIG:
        ys, xs = torch.meshgrid(torch.linspace(-1, 1, PH, device=dev), torch.linspace(-1, 1, PW, device=dev), indexing="ij")
        r = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2)
        _VIG["v"] = (1 - 0.62 * ((r - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    return _VIG["v"]


''' + s[b:]
# 2. silhouette-aware vignette on every shot (replaces the silhouette-only block)
a = s.index('                    if "silhouette" in sp and cam == "Nikon":'); b = s.index("                    x = LK.grade(x, lcam, pal, sec)")
s = s[:a] + '''                    # the band leader 2026-11-28: "one kind of vignette effect but silhouette aware": the audience sinks to black and
                    # that black bleeds into a lens vignette, so there is no cut-out edge. Whole audience, never one person.
                    v = vignette()
                    m = audience_mask(cam, t - off)
                    if m is not None:
                        mh_, mw_ = m.shape
                        mm = crop(m[None], x0 / SW * mw_, y0 / SH * mh_, w / SW * mw_, h / SH * mh_)
                        core = LK.gblur(mm, 2.5)                              # the silhouettes themselves
                        halo = LK.gblur(mm, 60)                               # their darkness bleeding outward
                        k_s = 0.95 if "silhouette" in sp else 0.80
                        v = v * (1 - k_s * core) * (1 - 0.45 * halo)
                    x = x * v
''' + s[b:]
# 3. cadence: ~16 new frames/s (the band leader: "Yes!!!"), restarted at every cut so a cut always lands on a new frame
old = '''            for k, nv in enumerate(rd):
                f = fa + k; t = f / FPS
'''
new = '''            last_out = None
            for k, nv in enumerate(rd):
                f = fa + k; t = f / FPS
                held = k != math.ceil(math.floor(k * NEW_FPS / FPS) * FPS / NEW_FPS)
                if not a.smooth and last_out is not None and held and not flash.get(f) and not flash.get(f - 1):
                    wr.write(last_out)                               # held frame (grain held too, like a printed frame)
                    continue
'''
assert old in s; s = s.replace(old, new)
old = '''                wr.write(STX.rgb_to_nv12(frame))
            got = k + 1'''
new = '''                last_out = STX.rgb_to_nv12(frame)
                wr.write(last_out)
            got = k + 1'''
assert old in s; s = s.replace(old, new)
s = s.replace('''    ap.add_argument("--plain", action="store_true")''', '''    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--smooth", action="store_true", help="30 new frames/s instead of the old video's ~16")''')
s = s.replace('''TITLE = "Creep (1992)"''', '''NEW_FPS = 16                             # new frames per second (the 1992 file's cadence); the rest are held frames
TITLE = "Creep (1992)"''')
open(p, "w", encoding="utf-8").write(s); print("patched")
