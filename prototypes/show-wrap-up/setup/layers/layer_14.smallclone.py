"""14 Come As You Are: "Small Clone" (own layer, 2026-12-01).
The riff's watery sound is a chorus pedal: a box that plays the signal against a slightly late, slightly off copy of
itself. Here the pedal is DRAWN (a photocopied zine cut-out: bone paper, ink line, one blue panel, a lime lamp) and
everything it touches comes out as itself plus its copy:
  the pedal      stomped ON in the intro (lamp lights on the beat), back in the solo with its RATE knob cranked, stomped
                 OFF at the end: the lamp dies and the line goes flat
  a short wave   only while the pedal is on screen: the guitar's own level (the "other" stem) runs out of the jack, the
                 bone line is the signal and the blue line its delayed copy (the delay swings once a bar). The
                 free-running traces of the first version were removed (feedback: the animated wave distracts).
  a toggle       flips on every word of row 8          a RATE dial     whipped to full on row 9's last word, wound down
  mud            row 16's last word is stained from below and drips    to zero through row 10 (its words stop moving)
  the copies     every shown word lands with its blue copy slipping under it (a misregistered photocopy); the friend
                 rows get a copy standing beside the word (row 11, in step) that walks away red (row 20); row 18's last
                 word is replaced by its copy; row 25's oath piles up copies. The title (row 0) is single.
Words: only confirmed rows of metadata/timing/14.json (source "machine"; the 10 confirmed rows were checked against the
sections, the vocal stem's phrase onsets and a fresh transcription), read by row and word index; lyric text is never
written in this file. Row 26 is confirmed and deliberately not shown (research: keep that line off or understated).
API: L = Layer("14"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, os, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440
sys.path.insert(0, R + "/setup")
FONT = r"C:\Windows\Fonts\BOD_PSTC.TTF"
BONE, INK, BLUE, RED, VIOLET, VENUE, MUD = (238, 233, 218), (20, 18, 24), (84, 184, 226), (226, 48, 120), (160, 124, 232), (134, 188, 77), (168, 116, 58)
ASSETS = R + "/setup/layers/assets_14"
ENV_HZ, V, LAM = 120, 430.0, 210.0          # level samples per second; the wave runs at V px/s, one ripple every LAM px

# ---- the shown rows: [(word indexes, (centre x, centre y), size)], the shot they live in is found from the plan
KEY, SMALL, OBJ = 136, 82, 0.6            # key words: caps 100 px high; the other words: caps 60 px; the switch and the dial at 0.6
TEXT = {                                 # row: parts [(word indexes, (centre x, centre y of the key caps), key word indexes)]
    0:  dict(parts=[([0, 1, 2, 3], (1290, 300), (0, 1, 2, 3))], act="single"),
    8:  dict(parts=[([0, 1, 2], (1380, 300), (0, 2))], act="toggle"),
    9:  dict(parts=[([0, 1, 2], (560, 430), (2,))], act="late"),
    10: dict(parts=[([0, 1, 2], (560, 430), (2,))], act="rest"),
    11: dict(parts=[([0, 1, 2], (560, 430), (2,))], act="friend"),     # 1202b: in the guitar shot of rows 9-10, same place (was over his head)
    16: dict(parts=[([0, 1, 2, 3], (1290, 290), (1, 3))], act="mud"),
    18: dict(parts=[([0, 1, 2, 3, 4, 5], (1400, 320), (2, 5))], act="be"),
    20: dict(parts=[([0, 1, 2], (600, 210), (2,))], act="friend2"),
    25: dict(parts=[([0, 1], (436, 600), ()), ([2], (2110, 560), (2,)), ([3, 4], (2110, 690), ())], act="swear"),
}
NOSHOW = {26}
PREFER = {32: (1850, 330), 33: (420, 330), 5: (700, 220), 12: (1950, 200), 24: (1950, 200), 28: (650, 220), 34: (1950, 200), 35: (1950, 200), 38: (1950, 200)}   # off the BAND sign  # row -> preferred centre for an auto-placed row (set by eye on the frames, 1202b)
MAXW = {32: 700, 33: 700}
FIXED = {32: (1500, 330), 35: (1965, 175)}                  # row -> centre of the auto box set by eye (row 32: the smoke between keys and the right edge)                  # row -> widest the auto box may be (wider = two lines), for the narrow free side of a tight shot                              # row 26: confirmed, deliberately not shown (research: keep that line off or understated)
# ---- traces: sections where the wave is drawn in every shot that has room; kind decides how it behaves
SECTIONS = []                                # 2026-12-01: the free-running traces were removed (feedback: the animated wave distracts);
                                             # the wave now exists only where the pedal is on screen. The code path is kept.
SKIP_SHOTS = set()                           # shot start times where the automatic box was bad on the frame (checked by eye)
BOX = {}                                     # shot start -> (x0, y0, x1, y1, side) chosen by eye
# ---- the pedal: (t0, t1, centre x, centre y, scale, trace side, trace far end x)
PEDAL = [dict(t0=5.25, t1=7.88, c=(2190, 400), s=0.8, side="R", far=1250, on=5.98),
         dict(t0=124.77, t1=128.54, c=(400, 280), s=0.75, side="L", far=1500, crank=True),
         dict(t0=205.91, t1=207.74, c=(400, 280), s=0.75, side="L", far=1300),
         dict(t0=207.74, t1=211.38, c=(330, 240), s=0.7, side="L", far=820, off=209.56)]


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def to_t(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).to(dev).permute(2, 0, 1)
    return a[:3].contiguous(), a[3:4].contiguous()


def grain(img, seed, k=0.5):
    """photocopy wear: small specks eaten out of the ink (alpha), so nothing looks vector-clean"""
    rng = np.random.default_rng(seed); a = np.asarray(img, np.float32).copy(); h, w = a.shape[:2]
    n = rng.random((h // 3 + 1, w // 3 + 1)); n = np.kron(n, np.ones((3, 3)))[:h, :w]
    n2 = rng.random((h, w))
    a[..., 3] *= 1 - k * ((n > 0.93) * 0.8 + (n2 > 0.90) * 0.35)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def seat(mask, blur, k):
    sh = Image.new("RGBA", mask.size, (0, 0, 0, 0)); sh.putalpha(mask.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * k)))); return sh


def word_img(text, size, col, with_seat=True, seed=0):
    f = ImageFont.truetype(FONT, size); tw = int(f.getlength(text)) + 2; P = 44; cap = int(size * 0.735)
    m = Image.new("L", (tw + 2 * P, cap + 2 * P), 0); ImageDraw.Draw(m).text((P, P + cap), text, font=f, fill=255, anchor="ls")
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if with_seat:
        out.alpha_composite(seat(m, size * 0.07, 1.7)); out.alpha_composite(seat(m, 3, 2.2))
    fl = Image.new("RGBA", m.size, col + (0,)); fl.putalpha(m); out.alpha_composite(grain(fl, seed + size, 0.34 if with_seat else 0.5))
    return out


# ------------------------------------------------------------------ drawn objects (PIL, 3x supersampled)
SS = 3


def _canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def _down(img, seed, k=0.4, shadow=True):
    img = img.resize((img.size[0] // SS, img.size[1] // SS), Image.LANCZOS)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    if shadow:
        a = img.getchannel("A"); sh = seat(a, 14, 0.75); out.alpha_composite(sh, (5, 9))
    out.alpha_composite(grain(img, seed, k)); return out


def pedal_img(s):
    """the stompbox body (no knob cap, lamp off): 300 x 440 design units in a 420 x 560 canvas, centre = body centre"""
    cw, ch = int(420 * s), int(560 * s); im = _canvas(cw, ch); d = ImageDraw.Draw(im); k = s * SS
    def P(x, y): return ((x + 60) * k, (y + 60) * k)
    def box(x0, y0, x1, y1, r=0, fill=None, out=INK, w=7): d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * k, fill=fill + (255,) if fill else None, outline=out + (255,) if out else None, width=int(w * k))
    for jx0, jx1 in ((-24, 6), (294, 324)):                                    # the two jacks
        box(jx0, 232, jx1, 280, 5, (176, 176, 170))
    box(0, 0, 300, 440, 28, BONE, w=8)
    box(22, 22, 278, 236, 12, BLUE, w=6)                                       # the blue panel
    for i in range(11):                                                        # scale ticks round the knob
        a = math.radians(-225 + i * 27); x0, y0 = 150 + 82 * math.cos(a), 122 + 82 * math.sin(a); x1, y1 = 150 + 96 * math.cos(a), 122 + 96 * math.sin(a)
        d.line([P(x0, y0), P(x1, y1)], fill=INK + (255,), width=int(5 * k))
    f = ImageFont.truetype(FONT, int(54 * k)); d.text(P(150, 290), "RATE", font=f, fill=INK + (255,), anchor="ms")
    d.ellipse([P(226, 184), P(268, 226)], fill=(26, 30, 28, 255), outline=INK + (255,), width=int(5 * k))        # lamp, off
    for x0, x1 in ((26, 96), (204, 274)):                                      # ink rules either side of the label
        d.line([P(x0, 272), P(x1, 272)], fill=INK + (255,), width=int(4 * k))
    pts = [P(150 + 56 * math.cos(math.radians(a)), 356 + 56 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    d.polygon(pts, fill=(150, 150, 146, 255), outline=INK + (255,)); d.line(pts + [pts[0]], fill=INK + (255,), width=int(6 * k))
    return _down(im, 14)


def knob_img(r, pointer=True):
    """a knob cap seen from above, pointer up; centre of the canvas = its axis"""
    c = r + 14; im = _canvas(2 * c, 2 * c); d = ImageDraw.Draw(im); k = SS
    d.ellipse([(c - r) * k, (c - r) * k, (c + r) * k, (c + r) * k], fill=(28, 26, 32, 255), outline=INK + (255,), width=int(4 * k))
    for i in range(18):                                                        # knurled edge
        a = math.radians(i * 20); d.line([(c + r * 0.80 * math.cos(a)) * k, (c + r * 0.80 * math.sin(a)) * k, (c + r * 0.97 * math.cos(a)) * k, (c + r * 0.97 * math.sin(a)) * k], fill=(92, 92, 100, 255), width=int(max(2, r * 0.05) * k))
    d.ellipse([(c - r * 0.66) * k, (c - r * 0.66) * k, (c + r * 0.66) * k, (c + r * 0.66) * k], fill=(54, 52, 60, 255), outline=(96, 96, 104, 255), width=int(3 * k))
    d.line([c * k, (c - r * 0.18) * k, c * k, (c - r * 0.95) * k], fill=BONE + (255,), width=int(max(5, r * 0.13) * k))
    return _down(im, 15, 0.25, shadow=False)


def lamp_img(r):
    c = int(r * 4); im = Image.new("RGBA", (2 * c, 2 * c), (0, 0, 0, 0))
    g = Image.new("L", im.size, 0); ImageDraw.Draw(g).ellipse([c - r * 1.5, c - r * 1.5, c + r * 1.5, c + r * 1.5], fill=255)
    gl = Image.new("RGBA", im.size, VENUE + (0,)); gl.putalpha(g.filter(ImageFilter.GaussianBlur(r * 0.9)).point(lambda v: int(v * 0.8))); im.alpha_composite(gl)
    d = ImageDraw.Draw(im); d.ellipse([c - r, c - r, c + r, c + r], fill=VENUE + (255,)); d.ellipse([c - r * 0.5, c - r * 0.6, c - r * 0.05, c - r * 0.15], fill=(235, 255, 210, 255))
    return im


def foot_img(r):
    c = r + 10; im = _canvas(2 * c, 2 * c); d = ImageDraw.Draw(im); k = SS
    d.ellipse([(c - r) * k, (c - r) * k, (c + r) * k, (c + r) * k], fill=(214, 214, 208, 255), outline=INK + (255,), width=int(5 * k))
    d.arc([(c - r * 0.62) * k, (c - r * 0.62) * k, (c + r * 0.62) * k, (c + r * 0.62) * k], 200, 300, fill=(255, 255, 255, 255), width=int(4 * k))
    d.arc([(c - r * 0.62) * k, (c - r * 0.62) * k, (c + r * 0.62) * k, (c + r * 0.62) * k], 20, 120, fill=(120, 120, 116, 255), width=int(4 * k))
    return _down(im, 16, 0.2, shadow=False)


def dial_img():
    """the RATE dial on its own plate (rows 9 and 10): 320 x 380, knob axis at (160, 160)"""
    im = _canvas(380, 440); d = ImageDraw.Draw(im); k = SS
    def P(x, y): return ((x + 30) * k, (y + 30) * k)
    d.rounded_rectangle([P(0, 0), P(320, 380)], radius=22 * k, fill=BONE + (255,), outline=INK + (255,), width=int(8 * k))
    d.rounded_rectangle([P(18, 18), P(302, 296)], radius=10 * k, fill=BLUE + (255,), outline=INK + (255,), width=int(6 * k))
    for i in range(11):
        a = math.radians(-225 + i * 27); L = 132 if i in (0, 5, 10) else 124
        d.line([P(160 + 104 * math.cos(a), 160 + 104 * math.sin(a)), P(160 + L * math.cos(a), 160 + L * math.sin(a))], fill=INK + (255,), width=int((8 if i in (0, 5, 10) else 5) * k))
    f = ImageFont.truetype(FONT, int(86 * k)); d.text(P(160, 368), "RATE", font=f, fill=INK + (255,), anchor="ms")
    return _down(im, 17)


def toggle_plate():
    """a toggle switch plate (row 8): 240 x 330, lever pivot at (120, 190)"""
    im = _canvas(300, 390); d = ImageDraw.Draw(im); k = SS
    def P(x, y): return ((x + 30) * k, (y + 30) * k)
    d.rounded_rectangle([P(0, 0), P(240, 330)], radius=22 * k, fill=BONE + (255,), outline=INK + (255,), width=int(8 * k))
    for sx in (34, 206):                                                       # the two ends it can fall to
        d.ellipse([P(sx - 13, 50 - 13), P(sx + 13, 50 + 13)], fill=INK + (255,))
    for sy in (26, 304):
        for sx in (26, 214):
            d.ellipse([P(sx - 8, sy - 8), P(sx + 8, sy + 8)], outline=INK + (255,), width=int(4 * k)); d.line([P(sx - 5, sy - 5), P(sx + 5, sy + 5)], fill=INK + (255,), width=int(3 * k))
    pts = [P(120 + 52 * math.cos(math.radians(a)), 190 + 52 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    d.polygon(pts, fill=(170, 170, 164, 255)); d.line(pts + [pts[0]], fill=INK + (255,), width=int(7 * k))
    d.ellipse([P(120 - 30, 190 - 30), P(120 + 30, 190 + 30)], fill=(60, 58, 66, 255), outline=INK + (255,), width=int(5 * k))
    return _down(im, 18)


def lever_img():
    """the toggle's lever, pointing up from the canvas centre (the pivot)"""
    c = 170; im = _canvas(2 * c, 2 * c); d = ImageDraw.Draw(im); k = SS
    d.polygon([((c - 15) * k, c * k), ((c + 15) * k, c * k), ((c + 24) * k, (c - 118) * k), ((c - 24) * k, (c - 118) * k)], fill=(222, 222, 216, 255))
    d.line([((c - 15) * k, c * k), ((c - 24) * k, (c - 118) * k)], fill=INK + (255,), width=int(6 * k)); d.line([((c + 15) * k, c * k), ((c + 24) * k, (c - 118) * k)], fill=INK + (255,), width=int(6 * k))
    d.ellipse([(c - 27) * k, (c - 150) * k, (c + 27) * k, (c - 96) * k], fill=(240, 240, 234, 255), outline=INK + (255,), width=int(6 * k))
    d.line([(c - 4) * k, (c - 20) * k, (c - 9) * k, (c - 100) * k], fill=(255, 255, 255, 255), width=int(4 * k))
    return _down(im, 19, 0.2, shadow=False)


def drip_img(length, wd=26):
    """one run of mud: a stem that hangs from the letter and ends in a heavier drop"""
    w, h = wd * 3, length + wd * 2 + 12; im = _canvas(w, h); d = ImageDraw.Draw(im); k = SS; c = w / 2
    r = wd * 0.72                                                             # a run that is wide where it leaves the letter and thins to a neck
    d.polygon([((c - wd * 0.62) * k, 0), ((c + wd * 0.62) * k, 0), ((c + wd * 0.20) * k, min(length, 28) * k), ((c + wd * 0.16) * k, (length + 4) * k),
               ((c - wd * 0.16) * k, (length + 4) * k), ((c - wd * 0.20) * k, min(length, 28) * k)], fill=MUD + (255,))
    d.polygon([(c * k, (length - r * 1.3) * k), ((c + r * 0.8) * k, (length + r * 0.5) * k), ((c - r * 0.8) * k, (length + r * 0.5) * k)], fill=MUD + (255,))
    d.ellipse([(c - r) * k, (length - r * 0.2) * k, (c + r) * k, (length + r * 1.8) * k], fill=MUD + (255,))
    d.ellipse([(c - r * 0.5) * k, (length + r * 0.2) * k, (c - r * 0.1) * k, (length + r * 0.9) * k], fill=(214, 168, 110, 255))
    out = _down(im, 20 + length, 0.3, shadow=False)
    full = Image.new("RGBA", out.size, (0, 0, 0, 0)); full.alpha_composite(seat(out.getchannel("A"), 5, 1.4)); full.alpha_composite(out); return full


class Layer:
    def __init__(self, song="14"):
        import people_map as PM
        tm = json.load(open(R + "/metadata/timing/14.json", encoding="utf-8")); self.rows = {r["row"]: r for r in tm["lines"]}
        dy = json.load(open(R + "/metadata/dynamics/14.json", encoding="utf-8")); self.beats = np.array(dy["beats"]); self.bars = np.array(dy["bars"]); self.bar_s = dy["bar_s"]
        _pl = json.load(open(R + "/_derived/check/director/14-plan.json", encoding="utf-8"))["shots"]
        self.shots = [(s["start"], s["end"]) for s in _pl]; self.aspect = {round(s["start"], 2): s.get("aspect", "16:9") for s in _pl}
        self.pm = PM.load("14"); self.cache = {}
        self.vend = self.voice_ends()
        self.env = torch.from_numpy(self.level()).to(dev)
        rng = np.random.default_rng(14); n = np.convolve(rng.standard_normal(6000), np.ones(9) / 9, "same") * 3
        self.rough = torch.from_numpy(n.astype(np.float32)).to(dev).clamp(-1, 1)
        self.lines = [self.prep(i, sp) for i, sp in TEXT.items() if self.rows[i]["status"] == "confirmed"]
        by = {e["i"]: e for e in self.lines}
        by[9]["off"] = min(by[9]["off"], by[10]["on"] - 0.04); self.dial_shot = by[9]["shot"]; self.dial_end = by[10]["off"]     # same place on screen: one leaves before the next
        # 2026-12-02 ("needs more lyrics"): rows confirmed later by setup/anchor_confirm.py (transcript near match + MMS-FA on
        # both stems) are shown too, plainly (each word lands with its blue copy), placed in the free space of their shot
        # found on the people map (video time = song time - start_at), clear of bodies if possible, else of heads.
        self.S0 = float(json.load(open(R + "/_derived/check/director/14-plan.json", encoding="utf-8")).get("start_at", 0.0))
        for i in sorted(self.rows):
            if i in TEXT or i in NOSHOW or self.rows[i]["status"] != "confirmed":
                continue
            sp = self.auto(i)
            if sp:
                self.lines.append(self.prep(i, sp))
        self.lines.sort(key=lambda e: e["on"])
        for e, n_ in zip(self.lines, self.lines[1:]):                       # never two rows on screen at once
            if n_["i"] != e["i"]:
                e["off"] = min(e["off"], n_["on"] - 0.04)
        self.tr = self.find_traces()
        self.yy = torch.arange(H, device=dev, dtype=torch.float32)[:, None]

    # ---- the guitar's level over time (the "other" stem), 0..1, fast attack and a short release
    def level(self):
        p = ASSETS + "/guitar_level.npy"
        if os.path.exists(p):
            return np.load(p)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", R + "/_derived/scratch/stems/14/other.flac", "-ac", "1", "-ar", "12000", "-f", "s16le", "-"], stdout=subprocess.PIPE).stdout
        y = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; hop = 12000 // ENV_HZ; n = len(y) // hop
        r = np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1)); r = np.clip(r / np.percentile(r, 97), 0, 1) ** 0.7
        e = np.zeros_like(r); v = 0.0
        for i, a in enumerate(r):
            v = v + (a - v) * 0.45 if a > v else v * 0.94 + a * 0.06; e[i] = v
        e = np.clip((e - 0.42) / 0.55, 0, 1) ** 1.4                       # the stem is steady: open up its upper half so picked notes show
        os.makedirs(ASSETS, exist_ok=True); np.save(p, e.astype(np.float32)); return e.astype(np.float32)

    def auto(self, i):
        """parts for a later-confirmed row: the longest word is the key word; one line, or two if it is too wide"""
        r = self.rows[i]; ws = r["words"]; a, b = self.shot_of((ws[0]["start"] + ws[-1]["end"]) / 2)   # the shot holding the middle of the row
        if self.aspect.get(round(a, 2)) == "4:3":
            return dict(parts=[], act="plain", shot=(a, b))                   # prep stacks it in the side band
        ve = self.vend.get(i, ws[-1]["end"]); a2, b2 = self.span_shots(ws[0]["start"], ve + 0.8)
        if b2 > b and b < ve + 0.3:                                            # carried over a cut: free in both shots
            b = b2
        txt = [w["w"].upper().strip(",.!?") for w in ws]; key = max(range(len(ws)), key=lambda j: len(txt[j]))
        sz = [KEY if j == key else SMALL for j in range(len(ws))]; gap = 26
        wl = [ImageFont.truetype(FONT, z).getlength(q) for q, z in zip(txt, sz)]
        lines = [list(range(len(ws)))]
        if sum(wl) + gap * (len(ws) - 1) > MAXW.get(i, 1500) and len(ws) > 2:
            h_ = len(ws) // 2; lines = [list(range(h_)), list(range(h_, len(ws)))]
        width = max(sum(wl[j] for j in L_) + gap * (len(L_) - 1) for L_ in lines); pitch = KEY * 0.735 + 46
        bw, bh = int(width + 90), int(pitch * len(lines) + 60)
        p = (int(FIXED[i][0] - bw / 2), int(FIXED[i][1] - bh / 2)) if i in FIXED else None
        for avoid in (() if p else ("people", "heads")):
            p = self.pm.free_box(a - self.S0 + 0.2, b - self.S0 - 0.2, bw, bh, prefer=PREFER.get(i, (1280, 300)), avoid=avoid, margin=60)
            if p:
                break
        if not p:
            return None
        cx = p[0] + bw / 2; y0 = p[1] + 30 + KEY * 0.735 / 2
        return dict(parts=[(L_, (cx, y0 + k * pitch), (key,) if key in L_ else ()) for k, L_ in enumerate(lines)], act="plain", shot=(a, b), box=(p[0], p[1], p[0] + bw, p[1] + bh))

    def shot_of(self, t):
        return next(((a, b) for a, b in self.shots if a - 1e-3 <= t < b), self.shots[-1])

    # ---- text layout
    def band(self, i, sp, side="L"):
        """2026-12-02b (standing note: lyrics on narrow shots go in the side bands, never over the players): a row sung in a 4:3
        (pillarboxed) shot is stacked in the 320 px black band, the key words kept, everything scaled to fit 270 px"""
        ws = self.rows[i]["words"]; keys = set(k for _, _, kk in sp["parts"] for k in kk) or {max(range(len(ws)), key=lambda j: len(ws[j]["w"]))}
        txt = [w["w"].upper().strip(",.!?") for w in ws]; wl = [ImageFont.truetype(FONT, KEY if j in keys else SMALL).getlength(q) for j, q in enumerate(txt)]
        sc = min(1.0, 270 / max(wl)); gap = 26 * sc; lines = [[]]; cur = 0
        for j in range(len(ws)):
            if lines[-1] and (cur + gap + wl[j] * sc > 270 or j in keys or (lines[-1][-1] in keys)):
                lines.append([]); cur = 0
            cur += (gap if lines[-1] else 0) + wl[j] * sc; lines[-1].append(j)
        hs = [max((KEY if j in keys else SMALL) for j in L_) * 0.735 * sc for L_ in lines]; tot = sum(hs) + 44 * sc * (len(lines) - 1)
        y = 720 - tot / 2; parts = []; cx = 160 if side == "L" else 2400
        for L_, h_ in zip(lines, hs):
            parts.append((L_, (cx, y + h_ / 2), tuple(j for j in L_ if j in keys))); y += h_ + 44 * sc
        return dict(sp, parts=parts, scale=sc)

    def prep(self, i, sp):
        r = self.rows[i]; ws = r["words"]; a, b = sp.get("shot") or self.shot_of(ws[min(1, len(ws) - 1)]["start"])     # the shot where most of it is sung
        if self.aspect.get(round(a, 2)) == "4:3" and not sp.get("scale"):
            sp = self.band(i, sp)
        words = []; k_ = sp.get("scale", 1.0)
        for idx, (cx, cy), keys in sp["parts"]:
            txt = [ws[j]["w"].upper().strip(",.!?") for j in idx]; sz = [int(round((KEY if j in keys else SMALL) * k_)) for j in idx]; gap = 26 * k_
            wl = [ImageFont.truetype(FONT, z).getlength(q) for q, z in zip(txt, sz)]; x = cx - (sum(wl) + gap * (len(idx) - 1)) / 2
            base = cy + max(sz) * 0.735 / 2                                   # all words of a part stand on one baseline
            for j, q, l, z in zip(idx, txt, wl, sz):
                words.append(dict(j=j, txt=q, size=z, cx=x + l / 2, cy=base - z * 0.735 / 2, w=l, on=max(ws[j]["start"], a + 0.02), end=ws[j]["end"]))
                x += l + gap
        words.sort(key=lambda w: w["j"])
        # 2026-12-02b (band leader: cuts never interrupt a line or its animation; time to read): the line stays until its held
        # voice ends + 0.8 s (the next row still takes over earlier); it leaves at the shot's cut only when that cut comes after
        # the voice. A cut inside the line (none in the 1202b plan) is carried over: same place, no re-animation.
        ve = self.vend.get(i, ws[-1]["end"]); off = ve + 0.8
        if b < off and b >= ve + 0.3:
            off = b - 0.02
        return dict(i=i, act=sp["act"], words=words, on=words[0]["on"], off=off, shot=(a, b))

    def voice_ends(self):
        """per row: where the held voice really stops after the last word (vocal stem energy, as setup/qa_cuts_vs_lines.py)"""
        import soundfile as sf
        a, sr = sf.read(R + "/_derived/scratch/stems/14/vocals_roformer.flac"); a = a.mean(1) if a.ndim > 1 else a; h = sr // 50
        env = np.sqrt(np.convolve(a[: len(a) // h * h] ** 2, np.ones(h) / h, "same")[::h]); fl = max(0.004, 0.08 * np.percentile(env, 98))
        L = sorted([r for r in self.rows.values() if r.get("words")], key=lambda r: r["words"][0]["start"]); out = {}
        for k, r in enumerate(L):
            e = r["words"][-1]["end"]; nxt = L[k + 1]["words"][0]["start"] if k + 1 < len(L) else e + 3; j = int(e * 50)
            while j < min(len(env), int(min(nxt, e + 2.5) * 50)) and env[j] > fl:
                j += 1
            out[r["row"]] = max(e, j / 50)
        return out

    def span_shots(self, t0, t1):
        """the shots a line is on screen in: (first shot start, last shot end)"""
        a = self.shot_of(t0)[0]; b = self.shot_of(max(t0, t1 - 0.03))[1]; return a, b

    # ---- where the wave can run in each shot of a trace section: the widest strip clear of every person, high in the frame
    def find_traces(self):
        out = []
        for a, b, kind, trail in SECTIONS:
            for s0, s1 in self.shots:
                if s0 < a - 0.01 or s0 >= b - 0.01 or round(s0, 2) in SKIP_SHOTS or any(p["t0"] <= s0 < p["t1"] for p in PEDAL):
                    continue
                k = round(s0, 2)
                if k in BOX:
                    x0, y0, x1, y1, side = BOX[k]
                else:
                    box = None
                    for w in (1800, 1500, 1200, 950):
                        p = self.pm.free_box(s0, s1, w, 330, prefer=(1280, 300), avoid="people", margin=60)
                        if p:
                            box = (p[0], p[1], p[0] + w, p[1] + 330); break
                    if not box:
                        continue
                    x0, y0, x1, y1 = box; side = "L" if (x0 + x1) / 2 <= 1280 else "R"
                out.append(dict(t0=s0, t1=min(s1, b), box=(x0, y0, x1, y1), side=side, kind=kind, trail=trail, sec=(a, b),
                                n=3 + sum(1 for q in out if q["kind"] == "denial")))
        return out

    # ---- sprites
    def spr(self, key, fn):
        if key not in self.cache:
            self.cache[key] = to_t(fn())
        return self.cache[key]

    def wspr(self, txt, size, col, with_seat=True):
        return self.spr(("w", txt, size, col, with_seat), lambda: word_img(txt, size, col, with_seat, seed=sum(map(ord, txt))))

    def paste(self, x, sp, cx, cy, alpha=1.0, scale=1.0, rot=0.0, blur=0.0):
        if alpha <= 0.004:
            return x
        rgb, a = sp
        if scale != 1.0 or rot != 0.0 or blur > 0:
            src = torch.cat([rgb, a], 0)[None]; _, _, h, w = src.shape
            if blur > 0:
                kk = int(blur) * 2 + 1
                for _ in range(2):
                    src = F.avg_pool2d(F.pad(src, [kk // 2] * 4, mode="replicate"), kk, 1)
            if scale != 1.0 or rot != 0.0:
                m = max(1.0, scale) * (1.45 if rot else 1.0); nw, nh = int(max(w, h) * m) + 2 if rot else int(w * m) + 2, int(max(w, h) * m) + 2 if rot else int(h * m) + 2
                pw, ph = (nw - w) // 2, (nh - h) // 2
                src = F.pad(src, [pw, nw - w - pw, ph, nh - h - ph]); _, _, h2, w2 = src.shape
                c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
                th = torch.tensor([[c / scale, -s * h2 / w2 / scale, 0.0], [s * w2 / h2 / scale, c / scale, 0.0]], device=dev)
                src = F.grid_sample(src, F.affine_grid(th[None], src.shape, align_corners=False), mode="bilinear", padding_mode="zeros", align_corners=False)
            rgb, a = src[0, :3], src[0, 3:4]
        _, h, w = a.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        xs, ys, xe, ye = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xe <= xs or ye <= ys:
            return x
        sa = (a[:, ys - y0:ye - y0, xs - x0:xe - x0] * alpha).clamp(0, 1)
        x[:, ys:ye, xs:xe] = x[:, ys:ye, xs:xe] * (1 - sa) + rgb[:, ys - y0:ye - y0, xs - x0:xe - x0] * sa
        return x

    # ---- the chorus: how late the copy is right now (seconds). Swings once a bar, like the pedal's LFO.
    def lfo(self, t):
        return math.sin(2 * math.pi * t / self.bar_s)

    def beat_pulse(self, t):
        i = int(np.searchsorted(self.beats, t)) - 1
        return math.exp(-(t - self.beats[i]) * 7) if i >= 0 else 0.0

    # ---- the traces
    def trace(self, x, box, t, side, lines, amp=1.0, alpha=1.0, grow=1.0):
        """lines: [(delay s, colour, thickness px, alpha)], drawn in order (last on top). grow: 0..1 how far the wave has run."""
        x0, y0, x1, y1 = [int(v) for v in box]; w = x1 - x0; cy = (y0 + y1) / 2; hh = (y1 - y0) / 2 - 14
        d = torch.arange(w, device=dev, dtype=torch.float32)
        if side == "R":
            d = d.flip(0)
        yy = self.yy[y0:y1]
        reach = w * grow
        win = ((d / 30).clamp(0, 1) * ((reach - d) / 200).clamp(0, 1))[None] * alpha
        reg = x[:, y0:y1, x0:x1]; fields = []
        for tau, col, th, a in lines:
            tt = t - tau - d / V
            e = self.env[(tt * ENV_HZ).long().clamp(0, len(self.env) - 1)]
            e = F.avg_pool1d(F.pad(e[None, None], (12, 12), mode="replicate"), 25, 1)[0, 0]
            A = (0.10 + 0.90 * e) * hh * amp * (d / 110).clamp(0, 1) * (0.6 + 0.4 * (d / w))
            y = cy + A * torch.sin(2 * math.pi * (d / LAM - (V / LAM) * (t - tau)))
            sl = torch.zeros_like(y); sl[1:-1] = (y[2:] - y[:-2]) / 2
            dist = (yy - y[None]).abs() / torch.sqrt(1 + sl * sl)[None]
            thick = th * (1 + 0.28 * self.rough[(d.long() + int(tau * 9000)) % 6000])[None]
            fields.append((dist, thick, col, a))
        for dist, thick, col, a in fields:                                     # one soft dark seat under all of them
            reg = reg * (1 - torch.exp(-(dist / (thick * 1.3 + 7)) ** 2) * 0.42 * win * min(1.0, a * 1.5))
        for dist, thick, col, a in fields:
            m = (thick / 2 + 0.8 - dist).clamp(0, 1) * win * a
            c = torch.tensor(col, device=dev, dtype=torch.float32).view(3, 1, 1) / 255
            reg = reg * (1 - m) + c * m
        x[:, y0:y1, x0:x1] = reg
        return x

    def copy_delay(self, t, depth=1.0):
        return 0.045 + 0.034 * depth * self.lfo(t)

    def draw_section_trace(self, x, e, t):
        kind = e["kind"]; a, b = e["sec"]
        if kind == "memory":                                                   # the line remembers where it was
            L = [(0.11 * k, VIOLET if k % 2 else BLUE, 6, 0.62 * (1 - k / (e["trail"] + 1))) for k in range(e["trail"], 0, -1)]
            L.append((0.0, BONE, 9, 1.0)); amp = 0.85
        elif kind == "solo":
            L = [(self.copy_delay(t, 1.3), BLUE, 8, 0.95), (0.0, BONE, 10, 1.0)]; amp = 1.0
        else:                                                                  # the denial: one more copy every two bars
            n = min(5, e["n"]); cols = [BLUE, RED, VIOLET, RED]
            L = [(self.copy_delay(t, 1.0 + 0.5 * k) * k * 0.9, cols[k - 1], 7, 0.92 - 0.1 * k) for k in range(n - 1, 0, -1)]
            L.append((0.0, BONE, 10, 1.0)); amp = 0.95
        return self.trace(x, e["box"], t, e["side"], L, amp=amp)

    # ---- the pedal
    def draw_pedal(self, x, p, t):
        s = p["s"]; cx, cy = p["c"]; on_t, off_t = p.get("on"), p.get("off")
        lit = (on_t is None or t >= on_t) and (off_t is None or t < off_t)
        stomp = next((q for q in (on_t, off_t) if q is not None and 0 <= t - q < 0.22), None)
        drop = (1 - ss(p["t0"], p["t0"] + 0.18, t)) if p.get("on") else 0.0     # it is put down on the picture
        dy = -46 * drop + (7 * math.sin(math.pi * (t - stomp) / 0.22) if stomp is not None else 0.0)
        # the wave out of the jack (drawn first, the pedal sits on top of its end)
        jx = cx + (150 + 20) * s * (1 if p["side"] == "L" else -1); jy = cy + 36 * s
        if p["side"] == "L":
            box = (jx - 6, jy - 105, p["far"], jy + 105)
        else:
            box = (p["far"], jy - 105, jx + 6, jy + 105)
        if on_t is not None:
            grow = min(1.0, max(0.0, (t - on_t) * V / (box[2] - box[0]))) if t >= on_t else 0.0; amp = 1.0; flat = 0.0
        elif off_t is not None:
            grow = 1.0; flat = ss(off_t, off_t + 0.5, t); amp = 1 - flat
        else:
            grow, amp, flat = 1.0, 1.0, 0.0
        depth = 1.0 + (1.6 * ss(p["t0"] + 0.4, p["t1"] - 0.6, t) if p.get("crank") else 0.0)
        if grow > 0:
            L = [(self.copy_delay(t * (1.0 if not p.get("crank") else 1.0), depth), BLUE, 6, 0.95 * (1 - flat)), (0.0, BONE, 7, 1.0)]
            x = self.trace(x, box, t, p["side"], L, amp=max(amp, 0.0), grow=grow, alpha=1 - 0.0)
        body = self.spr(("pedal", s), lambda: pedal_img(s))
        x = self.paste(x, body, cx, cy + dy)
        ang = -70 + 50 * self.lfo(t) if not p.get("crank") else -70 + 190 * ss(p["t0"] + 0.4, p["t1"] - 0.6, t) + 6 * math.sin(2 * math.pi * 6 * t) * ss(p["t0"] + 0.4, p["t1"] - 0.6, t)
        if not lit:
            ang = -70
        kn = self.spr(("knob", int(62 * s)), lambda: knob_img(int(62 * s)))
        x = self.paste(x, kn, cx, cy + dy + (122 - 220) * s, rot=-ang)
        ft = self.spr(("foot", int(38 * s)), lambda: foot_img(int(38 * s)))
        x = self.paste(x, ft, cx, cy + dy + (356 - 220) * s, scale=0.86 if stomp is not None else 1.0)
        if lit:
            lp = self.spr(("lamp", int(15 * s)), lambda: lamp_img(int(15 * s)))
            x = self.paste(x, lp, cx + (247 - 150) * s, cy + dy + (205 - 220) * s, alpha=0.72 + 0.28 * self.beat_pulse(t))
        return x

    # ---- the words
    def draw_line(self, x, e, t):
        act = e["act"]; ws = e["words"]; a_line = 1 - ss(e["off"] - 0.22, e["off"], t); lf = self.lfo(t)
        if act == "toggle":                                                    # row 8: the switch flips on every word
            pl = self.spr(("tplate",), toggle_plate); lv = self.spr(("lever",), lever_img)
            px, py = ws[0]["cx"] - ws[0]["w"] / 2 - 120, ws[0]["cy"] - 6; a_obj = ss(e["on"] - 0.25, e["on"] - 0.1, t) * a_line
            ang = -30.0
            for k, w in enumerate(ws):
                tgt = 30.0 if k % 2 == 0 else -30.0
                if t >= w["on"]:
                    u = (t - w["on"]) / 0.09; ang = tgt if u >= 1 else ang + (tgt - ang) * u
                    if 1 <= u < 2.2:
                        ang += (4 if tgt > 0 else -4) * math.sin(math.pi * (u - 1) / 1.2)
            x = self.paste(x, pl, px, py, a_obj, scale=OBJ); x = self.paste(x, lv, px, py + 25 * OBJ, a_obj, scale=OBJ, rot=-ang)
        for k, w in enumerate(ws):
            d = t - w["on"]
            if d < 0:
                continue
            last = k == len(ws) - 1; cx, cy, al, sc, rot, blur = w["cx"], w["cy"], 1.0, 1.0, 0.0, 0.0
            sc *= 1 + 0.07 * (1 - ss(0, 0.14, d))
            # the copy: lands wide, slips under the word, then breathes with the pedal
            off = 4 + 17 * (1 - ss(0, 0.30, d)) + 2 * lf; ccol, cal = BLUE, 0.9; cdx, cdy = off, -off * 0.32
            if act == "single":                                                # row 0: said once, so it has no copy until it leaves
                cal = 0.0
                if t > e["off"] - 0.75:
                    u = ss(e["off"] - 0.75, e["off"], t); cal = 0.9 * math.sin(math.pi * min(1.0, u * 1.15)); cdx, cdy = 40 * u, -7 * u
            if act == "late" and last:                                         # the copy of the last word is late, then cannot keep still
                cal = 0.9 * ss(0.22, 0.30, d); cdx = -42 * (1 - ss(0.22, 0.42, d)) + 6 + 4 * math.sin(2 * math.pi * 9 * t); cdy = -3
            if act == "rest":                                                  # everything settles: the copy comes home and stops
                st = ss(ws[-1]["on"], ws[-1]["on"] + 0.7, t); cdx *= (1 - st); cdy *= (1 - st); cal *= (1 - 0.6 * st)
                if last:
                    cy += 5 * st
            if act == "be":
                if w["j"] == 2:                                                # the wanting word: its copy is the red one and it pulls away while held
                    ccol = RED; pull = 22 * ss(0.1, max(0.4, w["end"] - w["on"]), d) * (1 - ss(w["end"] - w["on"], w["end"] - w["on"] + 0.3, d)); cdx += pull; cdy -= pull * 0.3
                if last:                                                       # the word gives way to its copy
                    ccol = RED; al = 1 - 0.92 * ss(0.25, 0.6, d); cal = 1.0; cdx, cdy = 7 + 2 * lf, -3
            if act == "swear" and w["j"] == 2:                                 # the oath: a new copy on every repeat of itself
                hold = max(0.9, w["end"] - w["on"])
                for q in range(4, 0, -1):
                    tq = 0.12 + (q - 1) * hold / 4.4
                    if d >= tq:
                        u = ss(tq, tq + 0.12, d); jx = 2.5 * math.sin(2 * math.pi * 7 * t + q * 1.7); c2 = (BLUE, RED, VIOLET, RED)[q - 1]
                        x = self.paste(x, self.wspr(w["txt"], w["size"], c2, False), cx + (10 * q + jx * 0.6) * u, cy - (6 * q) * u, a_line * (0.92 - 0.13 * q) * u, sc)
                cal = 0.0
            if act == "mud" and last:
                cy += 7 * ss(0.15, 1.0, d)
            if cal > 0.004:
                x = self.paste(x, self.wspr(w["txt"], w["size"], ccol, False), cx + cdx, cy + cdy, a_line * cal, sc)
            if act in ("friend", "friend2") and last:                          # the copy stands beside the word (below it)
                u = ss(0.16, 0.34, d); fx, fy, fal, fcol, fbl = cx, cy + w["size"] * 0.86 * u, u, BLUE, 0.0
                if act == "friend":
                    fx += 2 * lf
                else:                                                          # second time: it walks away and turns red
                    g = ss(0.45, 1.5, d); fx += 90 * g + 2 * lf; fy += 16 * g; fal *= 1 - 0.55 * g; fbl = 3 * g
                    x = self.paste(x, self.wspr(w["txt"], w["size"], RED, True), fx, fy, a_line * fal * g, 1.0, blur=fbl)
                    fal *= (1 - g)
                x = self.paste(x, self.wspr(w["txt"], w["size"], fcol, True), fx, fy, a_line * fal, 1.0, blur=fbl)
            x = self.paste(x, self.wspr(w["txt"], w["size"], BONE, True), cx, cy, a_line * al, sc, rot, blur)
            if act == "mud" and last and d > 0.05:                             # stained from below, and it runs
                lv = min(9, int(10 * ss(0.05, 0.9, d)))
                if lv:
                    x = self.paste(x, self.spr(("mudw", w["txt"], w["size"], lv), lambda: self.mud_word(w["txt"], w["size"], lv)), cx, cy, a_line, sc)
                base = cy + w["size"] * 0.735 / 2 - 4
                for q, (fxr, L, dl) in enumerate(((0.14, 84, 0.22), (0.49, 48, 0.5), (0.83, 114, 0.34))):
                    ln = int(L * ss(dl, dl + 1.5, d) / 4) * 4
                    if ln >= 12:
                        sp = self.spr(("drip", ln), lambda: drip_img(ln, 16))
                        x = self.paste(x, sp, cx - w["w"] / 2 + fxr * w["w"], base + sp[1].shape[1] / 2 - 4, a_line)
        return x

    def mud_word(self, txt, size, lv):
        img = word_img(txt, size, MUD, False, seed=7); a = np.asarray(img, np.float32).copy(); h, wd = a.shape[:2]; P = 44; cap = size * 0.735
        edge = P + cap * (1 - lv / 10 * 0.9) + 7 * np.sin(np.arange(wd) / 13.0) + 5 * np.sin(np.arange(wd) / 5.0 + 1)
        a[..., 3] *= (np.arange(h)[:, None] > edge[None]); return Image.fromarray(a.astype(np.uint8), "RGBA")

    def dial(self, x, t):
        e9 = next(e for e in self.lines if e["i"] == 9); e10 = next(e for e in self.lines if e["i"] == 10)
        a, b = e9["shot"]; b = min(b, e10["off"]); al = ss(a, a + 0.1, t) * (1 - ss(b - 0.22, b, t))
        late = e9["words"][-1]["on"]; take = e10["words"][0]["on"]; rest_end = e10["words"][-1]["end"]
        ang = -35 + 6 * self.lfo(t)
        if t >= late:
            u = (t - late) / 0.16; ang = -35 + 170 * min(1.0, u) + (12 * math.sin(math.pi * min(1.0, (u - 1) / 1.5)) if u > 1 else 0) + 4 * math.sin(2 * math.pi * 9 * t)
        if t >= take:
            ang = 135 - 270 * ss(take, rest_end, t) + 4 * math.sin(2 * math.pi * 9 * t) * (1 - ss(take, take + 0.5, t))
        cx, cy = 210, 440
        x = self.paste(x, self.spr(("dial",), dial_img), cx, cy, al, scale=OBJ)
        return self.paste(x, self.spr(("knob", 96), lambda: knob_img(96)), cx, cy - 30 * OBJ, al, scale=OBJ, rot=-ang)

    # ---- per frame
    def apply(self, x, t):
        for e in self.tr:
            if e["t0"] <= t < e["t1"]:
                x = self.draw_section_trace(x, e, t)
        for p in PEDAL:
            if p["t0"] <= t < p["t1"]:
                x = self.draw_pedal(x, p, t)
        if self.dial_shot[0] <= t < self.dial_end:                         # rows 9 and 10 share the RATE dial, all through their shot
            x = self.dial(x, t)
        for e in self.lines:
            if e["on"] - (0.3 if e["act"] == "toggle" else 0.0) <= t < e["off"]:
                x = self.draw_line(x, e, t)
        return x
