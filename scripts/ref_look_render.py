"""Render one song in a reference video's analog look from a director's shot plan, all on the GPU.

Input (per song, look.json; see examples/look.example.json; paths relative to the show root):
  plan      the director's shot plan: per shot camera, 4:3 crop in source px at start/end (constant log zoom between),
            flash_frames, special ([black, whiteout, haze, silhouette, fade_in, fade_out]), subject, framing, intensity,
            optional gain_cap and meter ("highlights")
  cameras   per plan camera: source file, song->file offset, look id, display rotation, lead head track, person masks...
  look      the colorist's numbers for ref_look.py (per-camera floor/gains/diffusion, gamma, knee, section looks)
  audio     the final mix (song time = its time)
Per output frame: NVDEC decode -> RGB on CUDA -> the shot's crop (constant log zoom, cut mid-move; lead shots follow the
smoothed head track; a little handheld drift on tripod cameras) -> per-shot black/exposure match -> audience silhouettes
(person masks: the WHOLE audience sinks to black and bleeds into a lens vignette) -> grade -> soft analog chroma ->
one colour-cast rule -> flash / white-out / haze as film overexposure -> tape edge line -> fades -> title -> lyrics as
burned-in film subtitles -> grain per shot type -> old-video cadence (~16 new frames/s, held frames) -> 4:3 picture
pillarboxed -> NVENC (AV1).
Calibration (see SKILL.md "calibration by layers"): look.json "match" = per-stage-light source match of each camera to the
reference camera (calib_per_light.py output + light_states.py output; cameras.<cam>.match = its calibration key), then ONE
look for all ("look_mult" on crush/pull/k/sat, "lift" = milky black); cameras.<cam>.mag_tame = {lights, amount} for light
only that camera sees; "purple_tamer": true = per-frame purple-violet tamer; "cast_rule": "classic" | "green".
Test switches: REF_LOOK_GRAIN=0 renders without the added grain (to measure each camera's own noise with grain_out.py);
REF_LOOK_OVR='{"look": {...}, "cameras": {"Cam": {...}}}' patches look.json for one run (colour option sheets).
Usage: python ref_look_render.py look.json [--t0 S --t1 S] [--out file.mp4] [--lyrics] [--plain] [--smooth] [--plan p.json]"""
import argparse, json, math, os, subprocess, sys, time, queue, threading
import numpy as np, torch, torch.nn.functional as F
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import stage_text as STX
import ref_look as LK

dev = "cuda"
ROOT = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd())
P = lambda p: p if (p is None or os.path.isabs(p)) else os.path.join(ROOT, p)
CFG, CAMS = {}, {}
CALIB, LIGHT = {}, {}
FPS, NEW_FPS, PW, PH, OW, OH = 30, 16, 1920, 1440, 2560, 1440


def deep_update(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            deep_update(a[k], v)
        else:
            a[k] = v


def load_config(path):
    global FPS, NEW_FPS, PW, PH, OW, OH
    CFG.update(json.load(open(path, encoding="utf-8")))
    if os.environ.get("REF_LOOK_OVR"):
        deep_update(CFG, json.loads(os.environ["REF_LOOK_OVR"]))
    FPS, NEW_FPS = int(CFG.get("fps", 30)), float(CFG.get("new_fps", 16))
    PW, PH = CFG.get("picture", [1920, 1440]); OW, OH = CFG.get("frame", [2560, 1440])
    LK.configure(CFG.get("look", {}))
    for name, c in CFG["cameras"].items():
        CAMS[name] = dict(c, path=P(c["path"]), head_track=P(c.get("head_track")), seg=P(c.get("seg")))
    M = CFG.get("match")
    if M:
        CALIB.update(json.load(open(P(M["calib"]), encoding="utf-8")))
        LIGHT.update({s_["t"]: s_["dominant"] for s_ in json.load(open(P(M["light_states"]), encoding="utf-8"))["per_second"]})
        ref = M.get("reference_look", "main")
        for name, c in CAMS.items():                 # after the match a camera normalizes like the reference, keeps own softness
            if c.get("match"):
                lc = c["look"]; k = LK.CAM[lc]; LK.CAM["m_" + lc] = (LK.CAM[ref][0], k[1], (1.0, 1.0, 1.0), k[3], 1.0)
                if lc in LK.KNEE: LK.KNEE["m_" + lc] = LK.KNEE[lc]


def match_light(x, key, light):
    """Per-light source match to the reference camera: black floor, linear gains, contrast gamma, saturation factor."""
    p = (CALIB[light] if light in CALIB and key in CALIB[light] else CALIB["all"])[key]
    y = ((x - p["floor"]) / (1 - p["floor"])).clamp(0, 1)
    l = torch.where(y <= 0.04045, y / 12.92, ((y + 0.055) / 1.055) ** 2.4) * torch.tensor(p["gains"], device=dev).view(3, 1, 1)
    l = (0.08 ** (1 - p["gamma"])) * l.clamp(min=0) ** p["gamma"]
    y = torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=0) ** (1 / 2.4) - 0.055).clamp(0, 1)
    Y = LK.luma(y); return (Y + (y - Y) * CALIB["sat"][key]).clamp(0, 1)


def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,color_range",
                        "-of", "default=nw=1", p], capture_output=True, text=True).stdout
    d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
    return int(d["width"]), int(d["height"]), d.get("color_range") in ("pc", "full")


class Reader(STX.NV12Reader):
    """n frames from file time t at exactly the output rate (fps filter on the GPU frames), NV12 in pinned memory."""

    def __init__(self, path, t, n, W, H):
        self.W, self.H, self.n, self.size = W, H, n, W * H * 3 // 2
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-noautorotate",
                                   "-ss", f"{max(0.0, t):.4f}", "-i", path, "-frames:v", str(n),
                                   "-vf", f"fps={FPS},scale_cuda=format=nv12,hwdownload,format=nv12", "-f", "rawvideo", "-"],
                                  stdout=subprocess.PIPE, bufsize=0)
        self.free, self.full = queue.Queue(), queue.Queue(4)
        for _ in range(5):
            self.free.put(torch.empty(self.size, dtype=torch.uint8).pin_memory())
        self.th = threading.Thread(target=self._run, daemon=True); self.th.start()


def sec_at(t):
    name = CFG["sections_at"][0][1]
    for t0, nm in CFG["sections_at"]:
        if t >= t0:
            name = nm
    return name


_HEAD = {}
def head_xy(cam, t_file):
    """The lead performer's head centre (heavily smoothed, head_track.py output) at file time, or None."""
    hp = CAMS[cam].get("head_track")
    if not hp or not os.path.exists(hp):
        return None
    if cam not in _HEAD:
        d = json.load(open(hp)); fr = sorted(int(k) for k in d["smooth"])
        fa = np.array(fr); Pp = np.array([d["smooth"][str(k)][:2] for k in fr], float)
        full = np.arange(fa[0], fa[-1] + 1)
        Pp = np.stack([np.interp(full, fa, Pp[:, 0]), np.interp(full, fa, Pp[:, 1])], 1)
        k = int(d["fps"] * 0.9) | 1; g = np.exp(-0.5 * ((np.arange(k) - k // 2) / (k / 5)) ** 2); g /= g.sum()
        Pp = np.stack([np.convolve(np.pad(Pp[:, i], k // 2, mode="edge"), g, mode="valid") for i in (0, 1)], 1)
        _HEAD[cam] = (d["fps"], full[0], Pp)
    fps, f0, Pp = _HEAD[cam]
    i = t_file * fps - f0
    if i < 0 or i > len(Pp) - 1:
        return None
    a = int(i); b = min(a + 1, len(Pp) - 1); w = i - a
    return Pp[a] * (1 - w) + Pp[b] * w


def performer_rule(r):
    """look.json cameras.<cam>.performer = {y0_max, y1_max, h_min} (fractions of the mask source height): an instance is
    someone on stage when every given bound holds. Measure it per camera: where the band's boxes start vs the audience's."""
    return lambda x0, y0, x1, y1, fh: ((y0 < r["y0_max"] * fh) if "y0_max" in r else True) and \
        ((y1 < r["y1_max"] * fh) if "y1_max" in r else True) and (((y1 - y0) > r["h_min"] * fh) if "h_min" in r else True)


_SEG = {}
def _frame_mask(c, f):
    """One frame's (audience, performers) masks (bool [mh, mw] on the GPU), cached.
    Audience = instances reaching the bottom of the frame + limbs/small detections touching them.
    Performers = people standing on stage, plus ANY instance that contains the lead's tracked head (the detector
    sometimes merges the lead with an arm in front): they are subtracted last, so they can never go black."""
    if f in c["cache"]:
        return c["cache"][f]
    mh, mw, fh = c["mh"], c["mw"], c["fh"]
    aud = torch.zeros(mh, mw, dtype=torch.bool, device=dev); perf = torch.zeros_like(aud); rest = []
    hp = head_xy(c["cam"], f / c["fps"])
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
            if n and (int((m & near).sum()) >= 0.05 * n or y1 > c["join_y"] * fh):
                aud |= m
    if len(c["cache"]) > 40:
        c["cache"].pop(next(iter(c["cache"])))
    c["cache"][f] = (aud, perf)
    return aud, perf


def audience_mask(cam, t_file):
    """The WHOLE audience's silhouette at a file time (float [mh, mw]), or None: never one person, never a performer."""
    cc = CAMS[cam]
    if not cc.get("seg"):
        return None
    if cam not in _SEG:
        z = np.load(cc["seg"])
        fi = z["frame_idx"]; o = np.argsort(fi, kind="stable")
        W_, H_, _ = probe(cc["path"])
        if cc.get("rotation", 0) in (-90, 90):
            W_, H_ = H_, W_
        c = dict(cam=cam, fps=float(z["fps"]), fi=fi[o], box=z["box"][o], mask=z["mask"][o], mw=int(z["mask_w"]), mh=int(z["mask_h"]),
                 fh=int(z["frame_h"]), src_wh=(W_, H_), cache={}, is_perf=performer_rule(cc.get("performer", {})),
                 join_y=float(cc.get("join_y", 0.80)))
        c["st"] = np.searchsorted(c["fi"], np.arange(c["fi"].max() + 2))
        _SEG[cam] = c
    c = _SEG[cam]; f = int(round(t_file * c["fps"]))
    aud, perf = _frame_mask(c, f)
    for d in (-1, 1):                                             # +-1 frame: no flicker, without smearing a waving arm
        a2, p2 = _frame_mask(c, f + d)
        aud = aud | a2; perf = perf | p2
    aud = F.max_pool2d(aud[None, None].float(), 3, 1, 1)[0, 0]
    return aud * (1 - F.max_pool2d(perf[None, None].float(), 5, 1, 2)[0, 0])     # performers subtracted last


_VIG = {}
def vignette():
    """Lens vignette for the 4:3 picture: 1 in the middle, falling toward the corners and a little more at the bottom."""
    if "v" not in _VIG:
        ys, xs = torch.meshgrid(torch.linspace(-1, 1, PH, device=dev), torch.linspace(-1, 1, PW, device=dev), indexing="ij")
        r = torch.sqrt(xs ** 2 + (ys * 0.92 + 0.06) ** 2)
        _VIG["v"] = (1 - 0.45 * ((r - 0.55) / 0.85).clamp(0, 1) ** 1.7)[None]
    return _VIG["v"]


_EDGE = {}
EDGE_W = 64                                 # px of the 4:3 picture the left-edge line touches
def edge_line(x, f, t):
    """The hot vertical line down the LEFT edge of an analog-tape picture (measured on a reference capture, single frames,
    1380 px wide): on black a RED-MAGENTA band ~6 px wide (R +0.40 at col 0 -> +0.18 at col 5, G/B about half), a hard
    inner edge at col 6, gone by col 9; on bright pictures the outer 2-3 columns go dark (x0.3, 0.5, 0.78, 0.93) and the
    band hides in the picture; a mild glow to col ~24; nothing on the right edge. Why: each scan line starts right after
    sync and the colour burst; the electronics ring while they settle, and the low-bandwidth tape chroma rings into a
    false hue. Driven PER SCAN LINE (a uniform band reads as fake): each tape line (~486 active lines) rings by what it
    carries at its start (bright / coloured -> strong, flat black -> faint), and tape colour noise smears over 2-4 lines:
    per-line strength and width (4-9 px of 1380), new every frame. x1.3 on the band: NV12 4:2:0 halves the colour of so
    narrow a line."""
    if "g" not in _EDGE:
        sc = PW / 1380; q = np.arange(EDGE_W * 4) / 4.0
        c1 = np.array([0, 1, 2, 3, 4, 5, 5.6, 6.4, 7, 8, 9, 60.]) * sc
        fr = np.interp(q, c1, [0.40, 0.33, 0.28, 0.24, 0.20, 0.18, 0.15, 0.08, 0.05, 0.02, 0.0, 0.0])
        fg = np.interp(q, c1, [0.18, 0.12, 0.09, 0.06, 0.05, 0.03, 0.03, 0.03, 0.02, 0.01, 0.0, 0.0])
        fb = np.interp(q, c1, [0.19, 0.13, 0.10, 0.07, 0.06, 0.04, 0.04, 0.03, 0.02, 0.01, 0.0, 0.0])
        c2 = np.array([0, 1, 2, 3, 4, 60.]) * sc
        g = np.interp(q, c2, [0.30, 0.50, 0.78, 0.93, 1.0, 1.0])
        c3 = np.array([0, 4, 8, 12, 16, 20, 24, 28, 60.]) * sc
        o = np.interp(q, c3, [0.0, 0.05, 0.04, 0.03, 0.02, 0.012, 0.006, 0.0, 0.0])
        T = lambda v: torch.tensor(v, device=dev, dtype=torch.float32)
        _EDGE.update(fr=T(np.stack([fr, fg, fb])), g=T(g), o=T(o), xs=torch.arange(EDGE_W, device=dev, dtype=torch.float32)[None])
    E = _EDGE
    NL = 486
    gen = torch.Generator(device=dev); gen.manual_seed(int(f) * 7919 + 13)
    def line_noise(sm):
        n = torch.rand(NL, generator=gen, device=dev)[None, None]
        n = F.avg_pool1d(n, sm, 1, sm // 2, count_include_pad=False)
        return F.interpolate(n, size=PH, mode="nearest")[0, 0][:, None]             # [PH, 1], blocky per tape line
    blot = F.interpolate(torch.rand(NL // 24 + 2, generator=gen, device=dev)[None, None], size=PH, mode="linear", align_corners=False)[0, 0][:, None]
    n_k = (0.55 * line_noise(3) + 0.45 * blot) ** 1.6                              # streaks + slower blotches
    w = 4 + 5 * line_noise(5)                                                      # band width per line, px of 1380
    jx = 0.5 * math.sin(f * 12.9898) * math.sin(f * 4.1414)
    idx = ((E["xs"] - jx) * (6 / w) * 4).round().clamp(0, EDGE_W * 4 - 1).long()   # [PH, EDGE_W]
    s = x[:, :, :EDGE_W]
    lead = s[:, :, 2:40]                                                           # what each line carries at its start
    Yr = LK.luma(lead).mean(-1)[0]; Cr = (lead.max(0).values - lead.min(0).values).mean(-1)
    Yr = F.avg_pool1d(Yr[None, None], 5, 1, 2, count_include_pad=False)[0, 0][:, None]
    Cr = F.avg_pool1d(Cr[None, None], 5, 1, 2, count_include_pad=False)[0, 0][:, None]
    k = ((0.30 + 1.4 * Yr + 2.5 * Cr) * (0.25 + 1.5 * n_k)).clamp(0, 1.8)
    hide = 1 - 0.7 * LK.ss(0.15, 0.6, Yr)                                          # bright line: the band hides in it
    g = 1 - (1 - E["g"][idx]) * LK.ss(0.08, 0.35, Yr)                              # bright line: outer columns go dark
    s = s * g + 1.3 * E["fr"][:, idx] * (k * hide) + E["o"][idx] * (0.5 + 0.8 * n_k)
    x = x.clone(); x[:, :, :EDGE_W] = s.clamp(0, 1.2)
    return x


def crop(img, x0, y0, w, h, out_w=None, out_h=None):
    out_w, out_h = out_w or PW, out_h or PH
    _, H, W = img.shape
    if w > out_w * 1.15 and img.shape[0] == 3:                    # minifying: sample at 2x, then average
        gy = torch.linspace(y0, y0 + h, out_h * 2, device=dev) / (H - 1) * 2 - 1
        gx = torch.linspace(x0, x0 + w, out_w * 2, device=dev) / (W - 1) * 2 - 1
        g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
        return F.avg_pool2d(F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True), 2)[0]
    gy = torch.linspace(y0, y0 + h, out_h, device=dev) / (H - 1) * 2 - 1
    gx = torch.linspace(x0, x0 + w, out_w, device=dev) / (W - 1) * 2 - 1
    g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
    return F.grid_sample(img[None], g, mode="bilinear", padding_mode="border", align_corners=True)[0]


def font(kind, size):
    from PIL import ImageFont
    return ImageFont.truetype(CFG.get("fonts", {}).get(kind, r"C:\Windows\Fonts\georgiai.ttf"), size)


def title_sprite():
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("L", (PW, PH), 0)
    text = (CFG.get("title") or {}).get("text")
    if text:
        ImageDraw.Draw(im).text((70, PH - 130), text, font=font("italic", 58), fill=255)   # a film-title serif italic, no box
        im = im.filter(ImageFilter.GaussianBlur(1.3))
    return torch.from_numpy(np.asarray(im)).to(dev).float() / 255


def load_lyrics():
    """Lines to show from the lyricist's picks with the aligned word times (look.json lyrics: picks, aligned, fix).
    Picks may carry hand-checked "times" (one per shown word, checked on the vocal stem: forced alignment stretches a
    word across a silence), "end", "display" (word -> shown text) and "small".
    -> [{"t0", "t1", "words": [(text, start, is_key)], "small"}]; a word pops on at its sung time, the line clears at the next."""
    import re, unicodedata
    def nrm(x):
        x = unicodedata.normalize("NFKD", x.lower()); return re.sub(r"[^a-z0-9]", "", x)
    L = CFG["lyrics"]
    picks = json.load(open(P(L["picks"]), encoding="utf-8"))
    src = [l for b in json.load(open(P(L["aligned"]), encoding="utf-8"))["blocks"] for l in b["lines"]]
    fx = P(L.get("fix"))
    fix = json.load(open(fx, encoding="utf-8"))["lines"] if fx and os.path.exists(fx) else []
    out = []
    for pk in picks:
        if pk.get("show", "none") == "none":
            continue
        cand = [l for l in fix if abs(l["start"] - pk["t"]) < 1.5 and nrm(l["text"])[:8] == nrm(pk["text"])[:8]] or \
               [l for l in src if abs(l["start"] - pk["t"]) < 1.5]
        if not cand:
            print("  lyrics: no source line for", pk["t"]); continue
        ln = min(cand, key=lambda l: abs(l["start"] - pk["t"]))
        want = None if pk["show"] == "line" else [nrm(w) for w in pk.get("words", [])]
        keys = {nrm(w) for w in str(pk.get("key", "")).split()}
        ws, j = [], 0
        for w in ln["words"]:
            if want is None or (j < len(want) and nrm(w["w"]) == want[j]):
                ws.append((pk.get("display", {}).get(w["w"], w["w"]), float(w["start"]), nrm(w["w"]) in keys))
                j += 1
        if ws and pk.get("times"):
            assert len(pk["times"]) == len(ws), pk["t"]
            ws = [(w, float(tt), k) for (w, _, k), tt in zip(ws, pk["times"])]
        if ws:
            out.append({"t0": ws[0][1], "t1": float(pk["end"]) if pk.get("end") else float(ln["end"]) + 0.8, "words": ws,
                        "small": bool(pk.get("small"))})
    out.sort(key=lambda l: l["t0"])
    for a_, b_ in zip(out, out[1:]):
        a_["t1"] = min(a_["t1"], b_["t0"] - 0.03)
    return out


_TXT = {}
def lyric_alpha(line, t):
    """Alpha sprite [PH, PW] of the line's words sung so far (layout fixed from the whole line, bottom centre)."""
    n = sum(1 for _, st, _ in line["words"] if st <= t)
    if n == 0:
        return None
    key = (line["t0"], n)
    if key not in _TXT:
        from PIL import Image, ImageDraw, ImageFilter
        sz = 50 if line["small"] else 66
        f_n, f_k = font("italic", sz), font("bold_italic", int(sz * 1.28))
        im = Image.new("L", (PW, PH), 0); d = ImageDraw.Draw(im)
        gap = sz * 0.30
        widths = [d.textlength(w, font=f_k if k else f_n) for w, _, k in line["words"]]
        x = (PW - (sum(widths) + gap * (len(widths) - 1))) / 2
        base = PH - 150
        for i, ((w, st, k), wd) in enumerate(zip(line["words"], widths)):
            if i < n:
                d.text((x, base), w, font=f_k if k else f_n, fill=255, anchor="ls")
            x += wd + gap
        im = im.filter(ImageFilter.GaussianBlur(1.2))
        if len(_TXT) > 64:
            _TXT.pop(next(iter(_TXT)))
        _TXT[key] = torch.from_numpy(np.asarray(im)).to(dev).float() / 255
    return _TXT[key]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--t0", type=float, default=0.0); ap.add_argument("--t1", type=float, default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--plain", action="store_true", help="no look (crop only), for comparison")
    ap.add_argument("--lyrics", action="store_true", help="burn the lyric layer in (film-subtitle look)")
    ap.add_argument("--smooth", action="store_true", help="every frame new, instead of the old video's cadence")
    ap.add_argument("--cq", default=None)
    ap.add_argument("--plan", default=None, help="override look.json plan")
    a = ap.parse_args()
    load_config(a.config)
    out = a.out or P(CFG["out_lyrics"] if a.lyrics else CFG["out"])
    plan = json.load(open(a.plan or P(CFG["plan"]), encoding="utf-8"))
    shots = plan["shots"]
    lead_prefix = CFG.get("lead_framing_prefix", "LEAD")
    gcfg = CFG.get("grain", {})
    t_end = a.t1 if a.t1 is not None else shots[-1]["end"]
    f_lo, f_hi = int(round(a.t0 * FPS)), int(round(t_end * FPS))
    tmp = out + ".video.mp4"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wr = STX.NV12Writer(tmp, OW, OH, FPS, codec="av1_nvenc", cq=a.cq or str(CFG.get("cq", 24)))
    ttl = title_sprite()
    T_HOLD, T_FADE = float((CFG.get("title") or {}).get("hold", 4.0)), float((CFG.get("title") or {}).get("fade", 0.5))
    LYR = load_lyrics() if a.lyrics else []
    warm = torch.tensor([1.0, 0.93, 0.80], device=dev).view(3, 1, 1)
    rng = np.random.default_rng(int(CFG.get("seed", 15)))
    fade_in = float(CFG.get("fade_in_s", 2.6)); fo0, fo1 = CFG.get("fade_out", [t_end - 3.0, t_end])
    t_start = time.time(); done = 0
    flash = {}                                                    # flashes spill over the cut: frame -> overexposure amount
    for s in shots:
        n = int(s.get("flash_frames") or 0)
        f0 = int(round(s["start"] * FPS))
        for k in range(n + 3 if n else 0):
            amt = 1.0 if k < n else (0.55, 0.28, 0.12)[k - n]
            flash[f0 + k] = max(flash.get(f0 + k, 0), amt)
    frame = torch.zeros(3, OH, OW, device=dev)
    with torch.inference_mode():
        for s in shots:
            fa, fb = max(int(round(s["start"] * FPS)), f_lo), min(int(round(s["end"] * FPS)), f_hi)
            if fb <= fa:
                continue
            n = fb - fa
            cam = s["camera"]; cc = CAMS[cam]; path, off, lcam, rot = cc["path"], float(cc["offset"]), cc["look"], int(cc.get("rotation", 0))
            sp = s.get("special") or []
            sec = dict(LK.SEC[sec_at(s["start"])])
            if cc.get("ev_offset"):                                # e.g. a crowd camera filming the dark floor, not the stage
                sec["ev"] += float(cc["ev_offset"])
            for _k, _m in (cc.get("palette") or {}).items():       # per-camera palette strength (k, pull, sat, crush)
                sec[_k] = sec[_k] * _m
            gcam, mkey, light = lcam, None, LIGHT.get(int(s["start"]), "all")
            for _k, _m in (CFG.get("look_mult") or {}).items():    # ONE look for every camera after the match
                sec[_k] = sec[_k] * _m
            if CFG.get("lift"):
                sec["lift"] = float(CFG["lift"])
            if CALIB and cc.get("match"):
                mkey, gcam = cc["match"], "m_" + lcam
            mt = cc.get("mag_tame")
            if mt and light in mt.get("lights", []):
                sec["mag_tame"] = float(mt.get("amount", 0.5))
            pal = LK.palette(CFG.get("palette_role", "gold"), sec)
            if "black" in sp:
                blk = torch.zeros((OH * 3 // 2, OW), dtype=torch.uint8, device=dev); blk[:OH] = 16; blk[OH:] = 128
                for _ in range(n):
                    wr.write(blk)
                done += n
                continue
            W, H, full = probe(path)
            r0, r1 = np.array(s["rect_start_px"], float), np.array(s["rect_end_px"], float)
            dur = max(1e-6, s["end"] - s["start"])
            follow = bool(cc.get("head_track")) and str(s.get("framing", "")).startswith(lead_prefix)
            h0 = head_xy(cam, s["start"] - off) if follow else None
            h1 = head_xy(cam, s["end"] - off) if follow else None
            amp = (0.0015 + 0.004 * float(s.get("intensity") or 0.3)) if cc.get("tripod") else 0.0   # handheld drift
            ph = rng.uniform(0, 6.28, 4); fr_ = rng.uniform(0.35, 1.3, 4)
            rd = Reader(path, s["start"] + (fa - round(s["start"] * FPS)) / FPS - off, n, W, H)
            k = -1
            last_out = None
            shot_fix = None
            pk_s = None
            for k, nv in enumerate(rd):
                f = fa + k; t = f / FPS
                held = k != math.ceil(math.floor(k * NEW_FPS / FPS) * FPS / NEW_FPS)
                if not a.smooth and last_out is not None and held and not flash.get(f) and not flash.get(f - 1):
                    wr.write(last_out)                               # held frame (grain held too, like a printed frame)
                    continue
                img = STX.nv12_to_rgb(nv, W, H, full)
                if rot in (-90, 90, 180, -180):
                    img = torch.rot90(img, {-90: -1, 90: 1}.get(rot, 2), dims=(1, 2))
                _, SH, SW = img.shape
                u = min(1.0, max(0.0, (t - s["start"]) / dur))
                w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
                w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u)           # constant log zoom
                e = (math.log(w) - math.log(w0)) / (math.log(w1) - math.log(w0)) if abs(w1 - w0) > 1e-6 else u
                cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
                cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
                if follow and h0 is not None and h1 is not None:
                    hh = head_xy(cam, t - off)
                    if hh is not None:
                        cx += hh[0] - (h0[0] + (h1[0] - h0[0]) * u); cy += hh[1] - (h0[1] + (h1[1] - h0[1]) * u)
                if amp:
                    cx += w * amp * (math.sin(ph[0] + 6.28 * fr_[0] * t) + 0.6 * math.sin(ph[1] + 6.28 * fr_[1] * 2.1 * t))
                    cy += w * amp * (math.sin(ph[2] + 6.28 * fr_[2] * t) + 0.6 * math.sin(ph[3] + 6.28 * fr_[3] * 1.7 * t))
                h = w * PH / PW
                x0 = min(max(cx - w / 2, 0), SW - w); y0 = min(max(cy - h / 2, 0), SH - h)
                x = crop(img, x0, y0, w, h)
                if mkey and not a.plain:
                    x = match_light(x, mkey, light)                  # this camera matched to the reference for this light
                if not a.plain and shot_fix is None:
                    # per-shot black level and exposure from the shot's first frame (constant for the shot: no pumping);
                    # a phone's auto-exposure moves during a song, so matching camera by camera is not enough
                    Ys = LK.luma(x)[0].flatten()[::7]
                    cf = LK.CAM[gcam][0]
                    fl_s = float(min(max(torch.quantile(Ys, 0.005) - 0.004, cf * 0.5), cf + 0.12))
                    lit = ((Ys - fl_s) / (1 - fl_s)).clamp(0, 1); lit = lit[lit > 0.10]
                    med = float(lit.median()) if lit.numel() > 2000 else 0.30
                    g_s = min(max((0.30 / max(med, 0.05)) ** 0.7, 0.60), 1.9)       # 70 % of the way to a common level
                    if "haze" in sp:
                        g_s = min(g_s, 0.8)
                    g_s = min(g_s, float(s.get("gain_cap", 9)))
                    if cc.get("meter") == "highlights" or s.get("meter") == "highlights":
                        # meter on the HIGHLIGHTS, not the median: a dark crowd/wide shot gets pushed up and its stage
                        # lights and haze go to flat blobs. The brightest 3 % may reach ~0.80 after the section's EV.
                        v97 = float(torch.quantile(((Ys - fl_s) / (1 - fl_s)).clamp(0, 1), 0.97))
                        g_s = min(g_s, max(0.5, (0.80 / max(v97 * 2 ** sec["ev"], 1e-3)) ** 2.2))
                    shot_fix = dict(floor=fl_s, gain=g_s)
                    sec = dict(sec, **shot_fix)
                if not a.plain:
                    v = vignette()                                    # a vignette that is silhouette-aware
                    m = audience_mask(cam, t - off)
                    if m is not None:
                        mh_, mw_ = m.shape
                        mm = crop(LK.gblur(m[None], 1.3), x0 / SW * mw_, y0 / SH * mh_, w / SW * mw_, h / SH * mh_)
                        e = ((mm - 0.30) / 0.40).clamp(0, 1); core = e * e * (3 - 2 * e)   # smooth edge from the low-res mask
                        core = LK.gblur(core, 6.0)                            # the silhouettes themselves, film-soft
                        halo = LK.gblur(mm, 60)                               # their darkness bleeding outward
                        k_s = 0.95 if "silhouette" in sp else float(cc.get("silhouette_k", 0.80))
                        v = v * (1 - k_s * core) * (1 - 0.30 * halo)
                    x = x * v
                    sec_f = sec
                    if CFG.get("purple_tamer"):                       # follows the purple within the shot, measured on a small copy
                        xs_ = F.interpolate(x[None], size=(240, 320), mode="area")[0]
                        ps = LK.purple_share(LK.grade(xs_, gcam, pal, dict(sec, purple_k=0)))
                        pk_s = ps if pk_s is None else 0.7 * pk_s + 0.3 * ps            # ~0.2 s smoothing: no flicker
                        sec_f = dict(sec, purple_k=min(max((pk_s - 0.15) / 0.40, 0.0), 1.0))
                    x = LK.grade(x, gcam, pal, sec_f)
                    # analog colour: chroma is soft (no hard-edged hue patches) and fades in the highlights
                    Y = LK.luma(x); Cc = LK.gblur(x - Y, float(cc.get("chroma_blur", 5.0)))
                    Cc = Cc * LK.ss(0.06, float(cc.get("shadow_chroma", 0.18)), Y)   # no colour in the deep shadows (lifted noise)
                    x = (Y + Cc * (1 - 0.6 * LK.ss(0.62, 0.92, Y))).clamp(0, 1)
                    # one cast rule for every camera: green/yellow-green goes almost neutral; blue-violet only in the darker half
                    hh_, _, _ = LK.rgb2hsv(x)
                    if CFG.get("cast_rule", "classic") == "green":    # with blue stage light kept, only tame greens
                        kk = 1 - float(CFG.get("green_tamer", 0.40)) * LK.band(hh_, 80, 160, 20)
                    else:                                             # classic: for a look that pulls everything warm
                        Yg = LK.luma(x)[0]
                        kk = 1 - 0.85 * torch.maximum(LK.band(hh_, 80, 200, 25), LK.band(hh_, 200, 290, 20) * (1 - LK.ss(0.30, 0.45, Yg)))
                    Y = LK.luma(x); x = (Y + (x - Y) * kk[None]).clamp(0, 1)
                    fl = flash.get(f, 0.0)
                    if "whiteout" in sp:
                        fl = max(fl, 0.75 + 0.25 * u)
                    if "haze" in sp:                                  # white haze: a warm bloom from the lights, no flat lift
                        veil = LK.gblur(LK.luma(x), 60)
                        x = (0.6 * x + 0.4 * LK.gblur(x, 5)) * 1.1 + (0.36 - 0.13 * u) * veil * 1.6 * warm
                    if fl:      # film overexposure: the light gains, loses colour, and BLOOMS into the dark around it
                        Y = LK.luma(x); x = Y + (x - Y) * (1 - 0.8 * fl)
                        g = (x * (1 + 3.5 * fl)).clamp(0, 3)
                        b1 = LK.gblur(g, 22); b2 = LK.gblur(F.avg_pool2d(g[None], 4)[0], 20)
                        b2 = F.interpolate(b2[None], size=g.shape[1:], mode="bilinear", align_corners=False)[0]
                        x = g + fl * (0.8 * b1 + 1.1 * b2) * warm
                        x = (1 - torch.exp(-x * 1.3)) / (1 - math.exp(-1.3 * 2.2))
                    if CFG.get("edge_line", True):
                        x = edge_line(x, f, t)                        # the tape's hot left edge (before the fades)
                    if "fade_in" in sp:
                        x = x * min(1.0, t / fade_in) ** 1.6
                    if "fade_out" in sp:
                        x = x * (1 - min(1.0, max(0.0, (t - fo0) / (fo1 - fo0)))) ** 1.6
                    if t < T_HOLD + T_FADE:
                        al = (1.0 if t < T_HOLD else 1 - (t - T_HOLD) / T_FADE) * min(1.0, t / 1.2)
                        x = x + ttl[None] * al * 0.78 * warm * (1 - x)
                    for ln in LYR:                                    # lyrics: optical-title look, a little gate weave
                        if ln["t0"] <= t < ln["t1"]:
                            al = lyric_alpha(ln, t)
                            if al is not None:
                                jx, jy = int(round(math.sin(f * 1.7) * 1.2)), int(round(math.cos(f * 2.3) * 1.0))
                                al = torch.roll(al, (jy, jx), (0, 1))
                                x = x * (1 - 0.85 * (1 - min(1.0, fl)) * (LK.gblur(al[None], 7.0) * 1.6).clamp(0, 1))
                                x = x + al[None] * (0.80 + 0.04 * math.sin(f * 0.9)) * warm * (1 - x)
                    # grain per shot type (measure the reference with ref_grain_shots.py): most shots light and even, far
                    # long-lens views grainier, white-outs almost none; per camera scale (a soft, low-res source reads
                    # grainier under the same amount)
                    g_amt = float(gcfg.get("by_subject", {}).get(s.get("subject"), gcfg.get("default", 0.016)))
                    if fl > 0.5 or "whiteout" in sp:
                        g_amt *= float(gcfg.get("flash_scale", 0.4))
                    g_amt *= float(cc.get("grain_scale", 1.0)) * float(os.environ.get("REF_LOOK_GRAIN", "1"))
                    x = LK.grain(x.clamp(0, 1), f, amt=g_amt)
                frame = torch.zeros(3, OH, OW, device=dev)
                frame[:, :, (OW - PW) // 2:(OW + PW) // 2] = x.clamp(0, 1)
                last_out = STX.rgb_to_nv12(frame)
                wr.write(last_out)
            got = k + 1
            if got < n:                                               # source ran out: hold the last frame
                for _ in range(n - got):
                    wr.write(STX.rgb_to_nv12(frame))
                print(f"  shot {s['i']} {cam}: {n - got} frames held (source ended)", flush=True)
            done += n
            if s["i"] % 10 == 0:
                print(f"  shot {s['i']}/{len(shots)}  {done} frames  {done / (time.time() - t_start):.1f} fps", flush=True)
    wr.close()
    vdur = done / FPS
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-ss", f"{f_lo / FPS:.4f}", "-t", f"{vdur:.4f}", "-i", P(CFG["audio"]),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"afade=t=out:st={max(0, vdur - 3.0):.3f}:d=3.0:curve=qsin" if a.t1 is None else "anull",
                    "-c:a", "aac", "-b:a", "320k", "-aspect", f"{OW}:{OH}", "-shortest", out], check=True)
    os.remove(tmp)
    json.dump({"song_num": CFG.get("song"), "look": "reference analog", "fps": FPS, "frames": done,
               "shots": [{"index": s["i"], "render_time_start": s["start"], "render_time_end": s["end"], "source": s["camera"],
                          "subject": s.get("subject"), "framing": s.get("framing"), "special": s.get("special")} for s in shots]},
              open(out + ".json", "w", encoding="utf-8"), indent=1)
    print(f"{done} frames in {time.time() - t_start:.0f} s ({done / (time.time() - t_start):.1f} fps) -> {out}")


if __name__ == "__main__":
    main()
