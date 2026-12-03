"""23 Enter Sandman (Metallica, 1991): "Exit Light" (own layer, 2026-12-01, v2 with the band leader's tapped lyrics).
Idea: the hook names the room's own light. In a bar, once the band plays, the one light that stays on, by law, is the
red EXIT sign over the door; this is the band's last song of the night. So the hook is acted by that object: on every
chorus a real exit sign on the stage wall switches on with the sung word (the first half of the hook) and the second
half is set in black stencil letters seen only by a cold halo while the room's light goes down (the Black Album's black
on black: research.md identity). On the verse line that asks to shut the light, the sign is switched off on that word.
The bedtime prayer (keys leads, the band answers: research "the prayer exchange, call and echo") is set as a call with
a dim smaller echo under it, while the room's light drops for the hush (music_video.md borrow: "a hush and dim light for
the prayer"). One picture jolt on the verse's "war" word (the 05 shake idea, once). The song ends with the sign lit over
the stage while the room dims: the way out, the end of the night.
Words: timing/23.json is "taps" (all rows confirmed). 28 of 48 rows are shown (see ROWS); rows with "words_spread"
(8, 34, 47) appear whole. Lettering: Saira Stencil One caps, key words about 100 px tall, the rest about 60 px; steel
white with a soft dark bed; three word colours only (night = black with a steel-blue halo, fire = ember, white).
Never on a face: each card is placed per shot in the free, darkest space (people map heads/people, checked on frames).
Lyric text is never written in this file: rows and word indexes only.
API: L = Layer("23"); frame = L.apply(frame, t)   (frame: float RGB [3, 1440, 2560] on cuda, 0..1)."""
import json, math, sys
import numpy as np, torch, torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont, ImageFilter

R = "$VIBECUT_SHOW_ROOT"; dev = "cuda"; W, H = 2560, 1440; M = 40
sys.path.insert(0, R + "/setup")
import people_map as PM
RED = (1.0, 0.13, 0.08)
KEY, SMALL, CALL, ECHO = 145, 87, 94, 68          # font sizes: cap height about 100 / 60 / 66 / 51 px
CLS = {  # top, bottom, glow colour, glow strength
    "base": ((242, 244, 247), (176, 182, 194), (150, 170, 220), 0.0),
    "night": ((30, 32, 42), (8, 9, 14), (124, 146, 214), 1.0),
    "fire": ((255, 214, 150), (255, 104, 30), (255, 80, 20), 0.55),
    "whisper": ((214, 217, 224), (156, 160, 172), (120, 130, 160), 0.0),
    "echo": ((172, 176, 188), (124, 128, 140), (90, 100, 130), 0.0),
    "exit": ((255, 110, 90), (228, 26, 16), (255, 36, 22), 0.8),
    "dead": ((70, 66, 70), (40, 38, 42), (40, 20, 20), 0.0),
}
# cards: rows shown together. lines = word indexes per line; key = big words; cls = word classes; echo = a row shown
# under the card smaller and dimmer (the band's answer in the prayer); whole = show all at row start (words_spread).
CARDS = [
    dict(row=0, lines=[[0, 1, 2], [3, 4]], key=[2]),
    dict(row=3, lines=[[0, 1, 2, 3], [4, 5]], key=[4]),
    dict(row=5, lines=[[0, 1, 2], [3, 4]], key=[2], cls={2: "night"}),
    dict(row=6, lines=[[0, 1, 2], [3, 4]], key=[4]),
    dict(row=8, lines=[[3, 4]], key=[3, 4], cls={3: "night", 4: "night"}, whole=True, hook=True),
    dict(row=10, lines=[[0, 1, 2], [3]], key=[3]),
    dict(row=11, lines=[[0], [1], [2, 3, 4]], key=[1], cls={4: "exit"}, dead={4: "light"}),   # the red word goes out with the sign
    dict(row=13, lines=[[0, 1, 2, 3], [4, 5]], key=[4, 5]),
    dict(row=14, lines=[[0, 1, 2], [3, 4, 5]], key=[2, 5]),
    dict(row=15, lines=[[0, 1, 2], [3]], key=[3], cls={3: "fire"}),
    dict(row=19, lines=[[3, 4]], key=[3, 4], cls={3: "night", 4: "night"}, hook=True),
    dict(row=22, lines=[[0, 1, 2, 3], [4, 5, 6]], prayer=True, echo=23),
    dict(row=24, lines=[[0, 1, 2], [3, 4, 5, 6]], prayer=True, echo=25),
    dict(row=26, lines=[[0, 1, 2], [3, 4, 5]], prayer=True, echo=27),
    dict(row=28, lines=[[0, 1, 2], [3, 4, 5, 6]], prayer=True, echo=29),
    dict(row=30, lines=[[0, 1, 2], [3, 4, 5, 6]], key=[0]),
    dict(row=32, lines=[[0, 1, 2, 3], [4, 5, 6]], key=[3], cls={3: "night"}),
    dict(row=33, lines=[[0, 1, 2], [3, 4, 5]], key=[5]),
    dict(row=34, lines=[[3, 4]], key=[3, 4], cls={3: "night", 4: "night"}, whole=True, hook=True),
    dict(row=35, lines=[[0, 1, 2]], key=[2]),
    dict(row=36, lines=[[3, 4]], key=[3, 4], cls={3: "night", 4: "night"}, hook=True),
    dict(row=38, lines=[[0, 1, 2], [3]], key=[3]),
    dict(row=47, lines=[[0, 1, 2]], key=[2], whole=True),
]
# the exit sign: shot -> (face top-left at the shot start, scale, [(t, lit)] switch times). lit before the first switch = 0
SIGN = {
    29: ((2080, 120), 0.62, [(97.87, 1)]),             # hook 1 (row 8, words spread: on at the row start), room camera
    37: ((1650, 70), 0.9, [(127.73, 1), (129.24, 0)]),  # row 11: on, then switched off on its last word
    44: ((2080, 120), 0.62, [(151.76, 1)]),             # hook 2 (row 19, its light word)
    74: ((1650, 70), 1.0, [(242.35, 1)]),               # hook 3 (row 34, spread: the row start)
    78: ((2080, 120), 0.62, [(255.12, 1)]),             # hook 4 (row 36, its light word)
    101: ((1470, 70), 1.0, [(335.5, 1)]),               # the end: the last light
}
OVR = {(6, 28): (950, 60), (28, 70): (1150, 150)}                          # (row, shot) -> card top-left, set by eye where the map is fooled
NIGHT_DIM = []                                      # filled from the hook rows: (t_on, t_off)
PRAYER = (211.633, 229.2)
END = (335.5, 337.0)
WAR = (14, 2)                                       # row, word: one picture jolt


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


def _blur(m, r):
    return m.filter(ImageFilter.GaussianBlur(r)) if r > 0 else m


class Layer:
    def __init__(self, song="23"):
        plan = json.load(open(f"{R}/_derived/check/director/23-plan.json", encoding="utf-8"))
        self.shots = plan["shots"]
        spec = json.load(open(f"{R}/metadata/specs/23-fx.json", encoding="utf-8"))
        self.font = spec["font"]
        self.rows = json.load(open(f"{R}/metadata/timing/23.json", encoding="utf-8"))["lines"]
        self.pm = PM.load("23")
        self._fonts = {}
        self._sign()
        yy, xx = torch.meshgrid(torch.linspace(-1, 1, H, device=dev), torch.linspace(-1, 1, W, device=dev), indexing="ij")
        self.vig = (0.55 + 0.45 * (xx ** 2 * 0.8 + yy ** 2 * 1.0).clamp(0, 1.4) / 1.4)[None]
        self.cards = [self._card(c) for c in CARDS]
        for i, c in enumerate(self.cards):                       # each card leaves before the next one comes
            nxt = self.cards[i + 1]["t0"] if i + 1 < len(self.cards) else 1e9
            c["t1"] = min(c["t1"], nxt - 0.08)
        for c in self.cards:
            if c["spec"].get("hook"):
                r = self.rows[c["spec"]["row"]]
                ton = r["start"] if c["spec"].get("whole") else r["words"][3]["start"]
                NIGHT_DIM.append((ton, r["end"] + 0.8))
        self.place = {}
        w = self.rows[WAR[0]]["words"][WAR[1]]; self.war = w["start"]

    # ---- the sign (as in v1) -----------------------------------------------------------------------------------
    def _sign(self):
        s = 4; f = ImageFont.truetype(self.font, 118 * s)
        txt = "EXIT"; bb = f.getbbox(txt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        chev = int(th * 0.62)
        FW = int(tw / s + chev / s * 0.75 + 92); FH = int(th / s + 58); P = 150
        CW, CH = FW + 2 * P, FH + 2 * P
        big = lambda: Image.new("L", (CW * s, CH * s), 0)
        face = big(); ImageDraw.Draw(face).rounded_rectangle([P * s, P * s, (P + FW) * s, (P + FH) * s], 7 * s, fill=255)
        inner = big(); ImageDraw.Draw(inner).rounded_rectangle([(P + 6) * s, (P + 6) * s, (P + FW - 6) * s, (P + FH - 6) * s], 4 * s, fill=255)
        let = big(); d = ImageDraw.Draw(let)
        lx = P * s + 34 * s; ly = P * s + (FH * s - th) // 2 - bb[1]
        d.text((lx - bb[0], ly), txt, font=f, fill=255)
        cx0 = lx + tw + 20 * s; cy = P * s + FH * s // 2; cw = int(chev * 0.62); st = int(chev * 0.22)
        d.polygon([(cx0, cy - chev // 2), (cx0 + st, cy - chev // 2), (cx0 + st + cw, cy), (cx0 + st, cy + chev // 2), (cx0, cy + chev // 2), (cx0 + cw, cy)], fill=255)
        dn = lambda m: m.resize((CW, CH), Image.LANCZOS)
        face, inner, let = dn(face), dn(inner), dn(let)
        A = lambda m: np.asarray(m, np.float32) / 255
        fa, ia, la = A(face), A(inner), A(let)
        core = A(_blur(let, 1.2).point(lambda v: max(0, v - 150) * 255 // 105))
        g1, g2 = A(_blur(let, 7)), A(_blur(let, 24))
        spill = A(_blur(face, 60)); spill = spill / spill.max()
        sh = Image.new("L", (CW, CH), 0); sh.paste(face, (0, 12)); shd = A(_blur(sh, 14))
        yv = np.linspace(0, 1, CH, dtype=np.float32)[:, None] * np.ones((1, CW), np.float32)
        rim = np.clip(fa - ia, 0, 1)
        un = np.zeros((3, CH, CW), np.float32)
        for c, (fc, rc, lc) in enumerate(zip((0.07, 0.07, 0.08), (0.36, 0.37, 0.40), (0.20, 0.05, 0.05))):
            un[c] = fc * ia + rc * (1.25 - 0.6 * yv) * rim
            un[c] = un[c] * (1 - la) + lc * la
        lit = un.copy(); halo = np.clip(g1 * 1.6, 0, 1) * ia
        for c in range(3):
            lit[c] = lit[c] + RED[c] * 0.22 * halo
            lit[c] = lit[c] * (1 - la) + la * (RED[c] * 0.95 + (1 - RED[c]) * 0.35 * core)
        stack = np.concatenate([un, lit, fa[None], g1[None], g2[None], spill[None], shd[None]], 0)
        self.S = torch.from_numpy(stack).to(dev)
        self.P, self.FW, self.FH, self.CW, self.CH = P, FW, FH, CW, CH

    def _rect(self, sh, u):
        r0, r1 = sh["rect_start_px"], sh["rect_end_px"]
        w0, w1 = r0[2] - r0[0], r1[2] - r1[0]
        w = math.exp(math.log(w0) + (math.log(w1) - math.log(w0)) * u); e = u * u * (3 - 2 * u)
        cx = (r0[0] + r0[2]) / 2 + ((r1[0] + r1[2]) / 2 - (r0[0] + r0[2]) / 2) * e
        cy = (r0[1] + r0[3]) / 2 + ((r1[1] + r1[3]) / 2 - (r0[1] + r0[3]) / 2) * e
        return cx - w / 2, cy - w * H / W / 2, w

    def _track(self, si, x, y, t):
        """a wall point placed at (x, y) on the shot's first frame, where it is at t (the shot's push/pull)"""
        sh = self.shots[si]
        if not sh.get("rect_start_px") or not sh.get("rect_end_px"):
            return x, y, 1.0
        u = min(max((t - sh["start"]) / (sh["end"] - sh["start"]), 0), 1)
        ax, ay, aw = self._rect(sh, 0.0); bx, by, bw = self._rect(sh, u)
        sx, sy = ax + x * aw / W, ay + y * aw / W
        return (sx - bx) * W / bw, (sy - by) * W / bw, aw / bw

    def _paste_sign(self, x, fx, fy, sc, k, b):
        P = self.P; ox, oy = fx - P * sc, fy - P * sc
        X0, Y0 = max(int(math.floor(ox)), 0), max(int(math.floor(oy)), 0)
        X1, Y1 = min(int(math.ceil(ox + self.CW * sc)), W), min(int(math.ceil(oy + self.CH * sc)), H)
        if X1 <= X0 or Y1 <= Y0:
            return
        gx = ((torch.arange(X0, X1, device=dev, dtype=torch.float32) + 0.5 - ox) / sc) / self.CW * 2 - 1
        gy = ((torch.arange(Y0, Y1, device=dev, dtype=torch.float32) + 0.5 - oy) / sc) / self.CH * 2 - 1
        g = torch.stack(torch.meshgrid(gy, gx, indexing="ij")[::-1], -1)[None]
        S = F.grid_sample(self.S[None], g, mode="bilinear", padding_mode="zeros", align_corners=False)[0]
        un, lit, fa, g1, g2, sp, shd = S[0:3], S[3:6], S[6:7], S[7:8], S[8:9], S[9:10], S[10:11]
        reg = x[:, Y0:Y1, X0:X1]
        reg.mul_(1 - 0.45 * shd * (1 - 0.6 * k))
        reg += (un + (lit - un) * k - reg) * fa
        red = torch.tensor(RED, device=dev).view(3, 1, 1)
        gl = (0.95 * g1 + 0.55 * b * g2 + 0.30 * sp * (0.6 + 0.4 * b)) * k
        reg.copy_(1 - (1 - reg) * (1 - (gl * red).clamp(0, 1)))

    def _sign_at(self, si, t):
        (x, y), sc, sw = SIGN[si]
        k, ton = 0.0, None
        for ts, v in sw:
            if t >= ts:
                k, ton = float(v), ts
        if k > 0:
            k = ss(ton, ton + 0.06, t); b = 1.0 + 0.8 * math.exp(-(t - ton) / 0.25)
        else:
            b = 1.0
            if ton is not None:                                   # just switched off: the glow dies fast
                k = 1 - ss(ton, ton + 0.15, t)
        fx, fy, z = self._track(si, x, y, t)
        return fx, fy, sc * z, k, b

    def sign_box(self, si):
        (x, y), sc, _ = SIGN[si]
        return (x - 60, y - 60, x + self.FW * sc * 1.15 + 60, y + self.FH * sc * 1.15 + 60)

    # ---- lettering ---------------------------------------------------------------------------------------------
    def _f(self, size):
        if size not in self._fonts:
            self._fonts[size] = ImageFont.truetype(self.font, size * 2)
        return self._fonts[size]

    def _word(self, txt, size, cls):
        top, bot, gc, gs = CLS[cls]; f = self._f(size); s = 2
        bb = f.getbbox(txt); pad = int(size * 0.35)
        w, h = (bb[2] - bb[0]) // s + 2 * pad, (bb[3] - bb[1]) // s + 2 * pad
        m = Image.new("L", (w * s, h * s), 0); ImageDraw.Draw(m).text((pad * s - bb[0], pad * s - bb[1]), txt, font=f, fill=255)
        m = m.resize((w, h), Image.LANCZOS)
        a = np.asarray(m, np.float32) / 255
        yv = np.clip((np.arange(h, dtype=np.float32) - pad) / max(h - 2 * pad, 1), 0, 1)[:, None]
        rgb = np.stack([(top[c] + (bot[c] - top[c]) * yv) / 255 * np.ones((1, w), np.float32) for c in range(3)])
        bed = np.asarray(_blur(m, size * 0.10), np.float32) / 255
        glow = np.asarray(_blur(m, size * 0.16), np.float32) / 255 * gs
        T = lambda v: torch.from_numpy(np.ascontiguousarray(v)).to(dev)
        return dict(rgb=T(rgb), a=T(a[None]), bed=T(np.clip(bed * 1.4, 0, 1)[None]), glow=T(glow[None]),
                    gc=torch.tensor(gc, device=dev, dtype=torch.float32).view(3, 1, 1) / 255, w=w, h=h, pad=pad, cap=(bb[3] - bb[1]) // s)

    def _layout(self, row, lines, sizes, clss, y0):
        out = []; y = y0; maxw = 0
        for ln in lines:
            ws = [(i, self._word(self.rows[row]["words"][i]["w"].upper().strip(",.").replace("…", ""), sizes[i], clss[i])) for i in ln]
            capmax = max(w["cap"] for _, w in ws); xcur = 0
            for i, w in ws:
                out.append(dict(row=row, i=i, spr=w, x=xcur - w["pad"], y=y + capmax - w["cap"] - w["pad"]))
                xcur += w["w"] - 2 * w["pad"] + int(sizes[i] * 0.28)
            maxw = max(maxw, xcur - int(sizes[ln[-1]] * 0.28)); y += int(capmax * 1.42)
        return out, maxw, y

    def _card(self, c):
        r = c["row"]; n = len(self.rows[r]["words"])
        if c.get("prayer"):
            sizes = {i: CALL for i in range(n)}; clss = {i: "whisper" for i in range(n)}
        else:
            sizes = {i: (KEY if i in c.get("key", []) else SMALL) for i in range(n)}
            clss = {i: c.get("cls", {}).get(i, "base") for i in range(n)}
        words, w, y = self._layout(r, c["lines"], sizes, clss, 0)
        rows = [r]
        if c.get("echo") is not None:
            e = c["echo"]; ne = len(self.rows[e]["words"])
            ew, w2, y = self._layout(e, c["lines"], {i: ECHO for i in range(ne)}, {i: "echo" for i in range(ne)}, y + 6)
            for q in ew:
                q["x"] += 30                                         # the answer sits a little to the right
            words += ew; w = max(w, w2 + 30); rows.append(e)
        t0 = min(self.rows[q]["start"] for q in rows)
        t1 = max(self.rows[q]["end"] for q in rows) + 0.7
        for q in words:
            if q["row"] == r and q["i"] in c.get("dead", {}):
                q["dead"] = self._word(self.rows[r]["words"][q["i"]]["w"].upper().strip(",.").replace("…", ""), sizes[q["i"]], "dead")
                q["t_dead"] = self.rows[r]["words"][q["i"]]["start"] + 0.35
            rw = self.rows[q["row"]]
            q["t"] = rw["start"] if (c.get("whole") or rw.get("words_spread")) else rw["words"][q["i"]]["start"]
        return dict(spec=c, words=words, w=w, h=y, t0=t0, t1=t1)

    # ---- placement: per card and shot, the darkest free place, never on a head; never on the sign ---------------
    def _place(self, ci, si, x, t):
        key = (ci, si)
        if key in self.place:
            return self.place[key]
        c = self.cards[ci]; sh = self.shots[si]
        if (c["spec"]["row"], si) in OVR:
            self.place[key] = OVR[(c["spec"]["row"], si)]; return self.place[key]
        a, b = max(c["t0"], sh["start"]), min(c["t1"], sh["end"])
        bw, bh = c["w"] + 30, c["h"] + 20
        lum = (0.3 * x[0] + 0.59 * x[1] + 0.11 * x[2])[None, None]
        lum = F.avg_pool2d(lum, 16)[0, 0].cpu().numpy()
        heads = [h for h in self.pm.heads(a, b) if (h[2] - h[0]) < 700]
        ppl = [p for p in self.pm.people(a, b) if (p[2] - p[0]) < 1300]
        block = [(h[0] - 50, h[1] - 50, h[2] + 50, h[3] + 60) for h in heads]
        soft = [(p[0], p[1], p[2], p[3]) for p in ppl]
        if si in SIGN:
            block.append(self.sign_box(si))
        best = self._search(block + [(q[0] - 20, q[1] - 20, q[2] + 20, q[3]) for q in soft], soft, lum, bw, bh)
        if best is None:                                                 # nowhere off the bodies: off the heads at least
            best = self._search(block, soft, lum, bw, bh)
        p = (best[1] + 15, best[2] + 10) if best else (M + 20, M + 20)
        self.place[key] = p
        return p

    def _search(self, block, soft, lum, bw, bh):
        best = None
        for yy in range(M + 10, H - M - bh, 20):
            for xx in range(M + 10, W - M - bw, 20):
                if any(xx < q[2] and xx + bw > q[0] and yy < q[3] and yy + bh > q[1] for q in block):
                    continue
                ov = sum(max(0, min(xx + bw, q[2]) - max(xx, q[0])) * max(0, min(yy + bh, q[3]) - max(yy, q[1])) for q in soft) / (bw * bh)
                cell = lum[yy // 16:(yy + bh) // 16 + 1, xx // 16:(xx + bw) // 16 + 1]
                L = 0.5 * cell.mean() + 0.5 * np.percentile(cell, 92)               # dark, and no bright patch (a lit sign) inside
                sc = L + 0.5 * ov + 0.00004 * yy
                if best is None or sc < best[0]:
                    best = (sc, xx, yy)
        return best

    def _draw_card(self, x, ci, si, t):
        c = self.cards[ci]
        px, py = self._place(ci, si, x, t)
        fade = 1 - ss(c["t1"] - 0.25, c["t1"], t)
        sh = self.shots[si]
        fade *= 1 - ss(sh["end"] - 0.12, sh["end"], t) if sh["end"] < c["t1"] else 1.0
        if fade <= 0.002:
            return
        for q in c["words"]:
            if t < q["t"] - 0.02:
                continue
            a = ss(q["t"] - 0.02, q["t"] + 0.12, t) * fade
            if q["row"] == c["spec"]["row"] and sh["start"] > q["t"] + 0.1:
                a = fade                                              # already sung before this shot: just there
            s = q["spr"]
            if "dead" in q and t >= q["t_dead"]:
                s = q["dead"]
            dy = int(round(8 * (1 - ss(q["t"] - 0.02, q["t"] + 0.18, t))))
            x0, y0 = int(px + q["x"]), int(py + q["y"] + dy)
            X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + s["w"], W), min(y0 + s["h"], H)
            if X1 <= X0 or Y1 <= Y0:
                continue
            sl = (slice(None), slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
            reg = x[:, Y0:Y1, X0:X1]
            reg.mul_(1 - 0.68 * s["bed"][sl] * a)
            if s["glow"].max() > 0:
                g = (s["glow"][sl] * a * 1.6).clamp(0, 1)
                reg.copy_(1 - (1 - reg) * (1 - s["gc"] * g))
            reg += (s["rgb"][sl] - reg) * s["a"][sl] * a

    # ---- per frame ----------------------------------------------------------------------------------------------
    def apply(self, x, t):
        si = next((i for i, s in enumerate(self.shots) if s["start"] <= t < s["end"]), None)
        if si is None:
            return x
        if self.war <= t < self.war + 0.45:                               # the war word: one jolt of the picture
            k = 1 - (t - self.war) / 0.45; dx = int(round(9 * k * math.sin(55 * (t - self.war)))); dy = int(round(5 * k * math.cos(43 * (t - self.war))))
            x = torch.roll(x, shifts=(dy, dx), dims=(1, 2))
        d = 0.0
        if PRAYER[0] <= t < PRAYER[1]:
            d = 0.38 * ss(PRAYER[0], PRAYER[0] + 1.6, t)
        if t >= END[0]:
            d = max(d, 0.30 * ss(END[0], END[1], t))
        for a, b in NIGHT_DIM:                                           # enter night: the room's light goes down
            if a - 0.1 <= t < b + 1.2:
                d = max(d, 0.30 * ss(a, a + 0.5, t) * (1 - ss(b, b + 1.2, t)))
        r11 = self.rows[11]["words"][4]["start"]                          # shut the light: the room drops with the sign
        if r11 <= t < r11 + 1.4 and si == 37:
            d = max(d, 0.25 * ss(r11, r11 + 0.15, t))
        if d > 0:
            x = x * (1 - d * self.vig)
        if si in SIGN:
            fx, fy, sc, k, b = self._sign_at(si, t)
            self._paste_sign(x, fx, fy, sc, k, b)
        for ci, c in enumerate(self.cards):
            if c["t0"] - 0.05 <= t < c["t1"]:
                self._draw_card(x, ci, si, t)
        return x
