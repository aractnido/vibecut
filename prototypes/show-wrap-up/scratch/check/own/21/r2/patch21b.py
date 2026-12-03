p = r"$VIBECUT_SHOW_ROOT\setup\layers\layer_21.py"
s = open(p, encoding="utf-8").read()
old_tail = s[s.index('        for L in self.lines:                                            # never carried into a new shot after it is sung'):s.index('    # ---- the no-lyrics picture')]
s = s.replace(old_tail, '''        for L in self.lines:                                            # a cut in the gap after the line ends it (it is sung
            nx = [c for c in self.cuts if L["end"] + 0.2 < c < L["off"]]  # and read); a line is never re-animated by a cut
            if nx and not L["sp"].get("hold_to"):
                L["off"] = nx[0]
            L["fd"] = min(0.9, max(0.3, L["off"] - L["end"]))           # the fade out never starts before the line is sung
            L["span"] = [i for i, s_ in enumerate(self.shots) if s_["start"] < L["off"] and s_["end"] > L["on"]]

    # ---- the voice: vocal stem envelope (250-3500 Hz band energy, 100 a second), normalised per shown line --------
    def _env_init(self):
        import soundfile as sf
        x, sr = sf.read(STEM, dtype="float32"); x = x.mean(1) if x.ndim > 1 else x
        hop, nf = sr // 100, 2048; n = (len(x) - nf) // hop
        win = np.hanning(nf).astype(np.float32); fr = np.fft.rfftfreq(nf, 1 / sr); band = (fr > 250) & (fr < 3500)
        db = np.empty(n, np.float32)
        for k0 in range(0, n, 4000):
            k1 = min(n, k0 + 4000); idx = np.arange(k0, k1)[:, None] * hop + np.arange(nf)[None]
            Sp = np.abs(np.fft.rfft(x[idx] * win, axis=1)) ** 2
            db[k0:k1] = 10 * np.log10(Sp[:, band].sum(1) + 1e-9)
        tt = (np.arange(n) * hop + nf / 2) / sr
        v = np.zeros(n, np.float32)
        for L in self.lines:                                            # bleed-heavy stem: normalise inside each line
            a, b = np.searchsorted(tt, [L["on"] + 0.45, L["end"]])
            if b - a < 10:
                continue
            lo, hi = np.percentile(db[a:b], [20, 97])
            a2, b2 = np.searchsorted(tt, [L["on"], L["off"]])
            v[a2:b2] = np.clip((db[a2:b2] - lo) / max(hi - lo, 3.0), 0, 1) ** 1.3
        e = np.zeros_like(v); c = 0.0                                   # fast attack, slower release (a tube catching)
        for k in range(n):
            c += (v[k] - c) * (0.65 if v[k] > c else 0.10); e[k] = c
        self.env_t, self.env = tt, e
        # the struggle: short dropouts of a failing tube, more of them when the voice falls away (30 a second grid)
        r = np.random.default_rng(2121); K = int(260 * 30)
        self.st_u, self.st_d = r.random((4, K)), r.integers(2, 5, (4, K))
        self.st_depth = r.uniform(0.25, 0.65, (4, K))

    def voice(self, t):
        return float(np.interp(t, self.env_t, self.env))

    def stutter(self, t, ch, rate):
        """1 = steady; < 1 for 2-4 frames when the tube drops out. rate = chance per frame of a dropout starting."""
        k = int(round(t * 30)); m = 1.0
        for j in range(0, 5):
            q = k - j
            if 0 <= q < self.st_u.shape[1] and j < self.st_d[ch, q] and self.st_u[ch, q] < rate:
                m = min(m, self.st_depth[ch, q])
        return m

''')
a = s.index('    def _where(self, L, si):')
b = s.index('    # ---- per frame')
s = s[:a] + '''    def _where(self, L, si):
        """One place for the whole line when every shot it spans is wide (a line that crosses a cut stays put);
        narrow shots put it in the side band."""
        s = self.shots[si]; nw = self._narrow(si)
        if nw:                                                          # the side band (black or blurred fill)
            key = (L["row"], si)
            if key not in self.place:
                words, bw, bh = L["narrow"]; band = (W - nw) // 2
                left = (L["row"] % 2 == 0)
                sc = min(1.0, (band - 60) / max(bw, 1))
                x0 = int((band - bw * sc) / 2) if left else int(W - band + (band - bw * sc) / 2)
                self.place[key] = ("n", x0, int(H * 0.5 - bh * sc / 2), sc)
            return self.place[key]
        whole = all(not self._narrow(j) for j in L["span"])
        key = (L["row"], "w", "all" if whole else si)
        if key in self.place:
            return self.place[key]
        words, bw, bh = L["wide"]
        if whole:
            a, b = L["on"], L["off"]
        else:
            a, b = max(L["on"], s["start"]), min(L["off"], s["end"])
        q = None
        for sc in (1.0, 0.85, 0.72):
            q = self._free(a, b, bw * sc + 40, bh * sc + 40, (W / 2, 260))
            if q:
                break
        p = ("w", q[0] + 20, q[1] + 20, sc) if q else ("w", W // 2 - bw // 2, 120, 0.72)
        self.place[key] = p
        return p

''' + s[b:]
a = s.index('    def warmth(self, t):')
b = s.index('    def apply(self, x, t):')
s = s[:a] + '''    def warmth(self, t):
        """the turn (row 31): a faint tungsten lift of the picture, no red (dark gold)."""
        v = 0.0
        for L in self.lines:
            n = L["sp"].get("glow", 0.0)
            if n and L["on"] <= t < L["off"] + 1.5:
                i = min(L["sp"].get("warm", [0]) or [0]); a = L["wt"].get(i, L["on"])
                v = max(v, n * ss(a, a + 1.5, t) * (1 - ss(L["off"] - 0.5, L["off"] + 1.5, t)))
        return v

''' + s[b:]
s = s.replace("x = (x * (1 + wm * torch.tensor([0.10, 0.02, -0.08], device=dev).view(3, 1, 1))).clamp(0, 1)",
              "x = (x * (1 + wm * torch.tensor([0.06, 0.04, -0.06], device=dev).view(3, 1, 1))).clamp(0, 1)")
a = s.index('    def _draw(self, x, L, si, t):')
s = s[:a] + '''    def _draw(self, x, L, si, t):
        p = self._where(L, si); mode, X0, Y0, sc = p
        words = (L["narrow"] if mode == "n" else L["wide"])[0]
        op = ss(L["on"], L["on"] + 0.9, t) * (1 - ss(L["off"] - L["fd"], L["off"], t))   # in once; never again at a cut
        sp = L["sp"]; v = self.voice(t) if t < L["end"] + 0.6 else 0.0
        drift = -8 * ss(L["on"], L["off"], t)
        for n_, q in enumerate(words):
            i = q["i"]; S = q["s"]; a_t = L["wt"][i]; e_t = L["we"][i]
            singing = a_t - 0.06 <= t <= e_t + 0.12
            sung = ss(a_t - 0.06, a_t + 0.08, t)                        # 0 before its time, 1 once it has been sung
            if singing:
                b = 0.62 + 0.38 * v                                     # lit by the voice, blinking with it
            else:
                b = 0.34 + (0.16 + 0.22 * v) * sung                     # not yet: dark steel; sung: an ember that breathes
            rate = 0.012 + 0.07 * (1 - v) * sung                        # the struggle: dropouts when the voice falls away
            b *= self.stutter(t, n_ % 4, rate)
            fill, oa, ocol = 1.0, 0.0, HOLLOW
            warm = i in sp.get("warm", [])
            if i in sp.get("hollow", []):                               # sung lit, then the light inside dies -> an outline
                d = ss(a_t + 0.3, max(e_t, a_t + 1.0) + 0.6, t)
                if 0.05 < d < 0.95:
                    b *= self.stutter(t + 0.37, (n_ + 1) % 4, 0.30)       # it gutters while it goes
                fill = 1 - d; oa = d * (0.75 + 0.25 * self.stutter(t + 0.11, (n_ + 2) % 4, 0.05))
                col = light(b)
            elif warm:                                                  # an empty outline that fills with amber as he asks
                u = ss(a_t - 0.1, e_t + 0.5, t)
                if sp.get("unanswered") and i in sp["unanswered"]:      # the last plea: no answer, the filament goes out
                    g = ss(sp["unanswered"][i], sp["unanswered"][i] + 2.5, t)
                    u *= 1 - g
                    if 0.02 < g < 0.98:
                        b *= self.stutter(t + 0.53, (n_ + 3) % 4, 0.25)
                fill = u; oa = 1.0; ocol = mix(STEEL, HOLLOW, 0.8)
                col = mix(AMBER_LO, AMBER, 0.25 + 0.85 * b)
            else:
                col = light(b)
            glow = max(0.0, (b - 0.70) / 0.30) * fill if singing else 0.0
            self._paste(x, S, X0 + q["x"] * sc, Y0 + q["y"] * sc + drift, sc, fill * op, oa * op, col, ocol, op,
                        glow * op, AMBER if warm else BLOOM)

    def _paste(self, x, S, X, Y, sc, fa, oa, col, ocol, bed, glow, gcol):
        if fa <= 0.003 and oa <= 0.003 and bed <= 0.003:
            return
        if sc != 1.0:
            key = ("_sc", round(sc, 3))
            if key not in S:
                hh, ww = max(1, int(S["h"] * sc)), max(1, int(S["w"] * sc))
                rs = lambda v: F.interpolate(v[None, None], (hh, ww), mode="area")[0, 0]
                S[key] = dict(a=rs(S["a"]), o=rs(S["o"]), halo=rs(S["halo"]), bed=rs(S["bed"]), w=ww, h=hh)
            S = S[key]
        X, Y = int(round(X)), int(round(Y)); h, w = S["h"], S["w"]
        x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X + w, W), min(Y + h, H)
        if x1 <= x0 or y1 <= y0:
            return
        sl = (slice(y0 - Y, y1 - Y), slice(x0 - X, x1 - X))
        reg = x[:, y0:y1, x0:x1]
        reg.mul_(1 - S["bed"][sl] * 0.78 * bed)                         # the deep dark bed: strong dark contrast
        if glow > 0.003:                                                # the bloom of a lit tube on the sung peaks
            g = torch.tensor(gcol, device=dev).view(3, 1, 1)
            reg.add_(g * (S["halo"][sl] * 0.55 * glow)).clamp_(0, 1)
        c = torch.tensor(col, device=dev).view(3, 1, 1); oc = torch.tensor(ocol, device=dev).view(3, 1, 1)
        reg += (oc - reg) * (S["o"][sl] * oa).clamp(0, 1)
        reg += (c - reg) * (S["a"][sl] * fa).clamp(0, 1)


def mix(a, b, u):
    u = min(max(u, 0.0), 1.0)
    return tuple(p + (q - p) * u for p, q in zip(a, b))


def light(b):
    """brightness 0..1 -> the tube's colour: dark steel, cold white, then white on the peak."""
    return mix(STEEL, COLD, b / 0.85) if b < 0.85 else mix(COLD, WHITE, (b - 0.85) / 0.15)
'''
open(p, "w", encoding="utf-8").write(s)
print("ok")
