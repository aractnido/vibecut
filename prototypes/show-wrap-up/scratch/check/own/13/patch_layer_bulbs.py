"""One-time patch of setup/layers/layer_13.py (2026-12-02): the ray-traced Blender bulbs replace the sphere-traced ones."""
import io
p = "$VIBECUT_SHOW_ROOT/setup/layers/layer_13.py"; s = io.open(p, encoding="utf-8").read()


def cut(a, b, new):
    """replace from marker a up to (not including) marker b"""
    global s
    assert s.count(a) == 1 and s.count(b) >= 1, (s.count(a), s.count(b), a[:50]); i = s.index(a); j = s.index(b, i); s = s[:i] + new + s[j:]


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)


cut("def bulb3d(", "class Layer:", '''BULBS = R + "/setup/layers/assets_13/bulbs"                 # ray traced once in Blender (setup/render_bulbs.py): linear, premultiplied
REFPT = {"GoPro1": (2692.0, 605.0), "GoPro2": (738.0 + 1075.0, 325.0 + 540.0), "Nikon": (1563.0, 327.0)}   # the lens of light 4 in each camera (renderer pixels)
lin = lambda x: torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
unlin = lambda l: torch.where(l <= 0.0031308, l * 12.92, 1.055 * l.clamp(min=1e-8) ** (1 / 2.4) - 0.055)


''')
cut("            # the cable:", "    def _glyph", '''            # the cable: tied up toward the truss at both ends, sagging between the bulbs, with a short drop to every socket
            path = [(pts[0][0] - 150, PADY - 215), (pts[0][0] - 70, PADY - 50)]
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                path += [(xa + (xb - xa) * q, ya - 90 + (yb - ya) * q + 26 * 4 * q * (1 - q)) for q in np.linspace(0, 1, 14)]
            path += [(pts[-1][0] + 70, PADY - 50), (pts[-1][0] + 150, PADY - 215)]
            d.line(path, fill=(9, 22, 12, 255), width=9, joint="curve"); d.line([(px_ - 1.5, py_ - 2) for px_, py_ in path], fill=(34, 62, 40, 255), width=2, joint="curve")
            for x, y in pts:
                d.line([(x, y - 92), (x, y - 74)], fill=(9, 22, 12, 255), width=7)
        t = lambda im: torch.from_numpy(np.asarray(im, np.float32) / 255).to(dev).permute(2, 0, 1)
        b = t(base); self.base = torch.cat([b[:3] * b[3:], b[3:]])                                         # the cable
        # the bulbs (band leader: larger, "like those that you use outside a home"): socket + glass about 230 canvas px, hanging above the letters
        BJ = json.load(open(BULBS + "/bulbs.json", encoding="utf-8")); names = list(BJ["colors"]); upp = BJ["units_per_px"]
        sc_ = 230.0 / ((BJ["glass_len_units"] + 0.51) / upp); bw, bh = int(round(BJ["sprite"][0] * sc_)), int(round(BJ["sprite"][1] * sc_)); top = BJ["socket_top_px"] * sc_
        spw = int(round(BJ["spill_ortho"] / upp * sc_ / 4))                                                 # the light pool, at the glow canvas' quarter scale
        ld = lambda nm, size: F.interpolate(torch.from_numpy(np.load(f"{BULBS}/{nm}.npy").astype(np.float32)).to(dev).permute(2, 0, 1)[None], size=size, mode="area")[0]
        self.bulb = {}; self.glow = {}; made = {}; self.font = ImageFont.truetype(FONT, 250); self.glyph = {}
        for s in SLOTS:
            x, y, _ = self.pos[s]; nm = names[COLS.index(self.col[s])]
            if nm not in made:
                made[nm] = [ld(f"{nm}_{k}", (bh, bw)) for k in ("off_top", "off_room", "off_back", "emit")] + [ld(f"{nm}_spill", (spw, spw))]
            ot, orr, ob, em, spill = made[nm]
            self.bulb[s] = (int(x - bw / 2), int(y - 75 - top), ot[3:4].clamp(0, 1), ot[:3], orr[:3], ob[:3], em[:3])
            self.glow[s] = (int((x - 0) / 4 - spw / 2), int((y + 30) / 4 - spw / 2), spill)
        self.light_y = {}                                        # where the real fixtures hang, as a canvas height, per camera (to read their colour from the frame)
        for cam, pt in REFPT.items():
            ys = np.arange(-900.0, PADY + 60, 2.0); q = (self.Hc[cam] @ np.stack([np.full_like(ys, PADX + 4 * PXL), ys, np.ones_like(ys)])); q = q[:2] / q[2:]
            self.light_y[cam] = float(ys[np.argmin(np.hypot(q[0] - pt[0], q[1] - pt[1]))])

''')
cut("    def compose(self, t):", "    # ---- the room", '''    def lights(self, x, e):
        """The colour of the room and of the real fixture over each bulb, read from this frame (linear)."""
        room = lin(F.avg_pool2d(x[None], 80)[0]).mean((1, 2)); room = (room * 2.2).clamp(0.02, 0.6).view(3, 1, 1); tops = {}
        cam, x0, y0, w, h, ox, oy, ow, oh = e[:9]
        if cam in self.Hc:
            M = np.array([[ow / w, 0, ox - x0 * ow / w], [0, oh / h, oy - y0 * oh / h], [0, 0, 1.0]]) @ self.Hc[cam]
            for s in SLOTS:
                q = M @ np.array([PADX + s * PXL, self.light_y[cam], 1.0]); q2 = M @ np.array([PADX + (s + 1) * PXL, self.light_y[cam], 1.0])
                if q[2] <= 1e-9 or q2[2] <= 1e-9:
                    continue
                px_, py_ = q[0] / q[2], q[1] / q[2]; r = int(max(5, 0.07 * abs(q2[0] / q2[2] - px_)))
                if ox + r <= px_ < ox + ow - r and oy + r <= py_ < oy + oh - r:
                    c = lin(x[:, int(py_) - r:int(py_) + r + 1, int(px_) - r:int(px_) + r + 1]).mean((1, 2)); mx = float(c.max())
                    if mx > 0.05:
                        tops[s] = (c / mx * (0.35 + 0.65 * min(1.0, mx / 0.5))).view(3, 1, 1)
        return room, tops

    def compose(self, t, lc=None):
        if self._cmp[0] == t:
            return self._cmp[1]
        I, L = self.state(t); can = self.base.clone(); glow = torch.zeros(3, CH // 4, CW // 4, device=dev)
        room, tops = lc if lc is not None else (torch.full((3, 1, 1), 0.25, device=dev), {})
        for s in SLOTS:
            x0, y0, m, ot, orr, ob, em = self.bulb[s]; v = I[s]; h, w = m.shape[1:]; ct = tops.get(s, room / float(room.max()) * 0.6); u = min(v, 1.0)
            warm = torch.tensor([1.0, 0.62 + 0.38 * u, 0.32 + 0.68 * u], device=dev).view(3, 1, 1)                # a dim incandescent bulb goes amber
            l_ = ot * ct * 0.45 + orr * room + ob * ct * 0.30 + em * warm * (0.42 * u + 0.33 * max(0.0, min(v, 2.4) - 1.0))   # linear, premultiplied
            rgb = unlin((l_ / m.clamp(min=1e-3)).clamp(0, 1)) * m
            reg = can[:, y0:y0 + h, x0:x0 + w]; reg[:3] = reg[:3] * (1 - m) + rgb; reg[3:] = reg[3:] * (1 - m) + m
            if v > 0.02:                                         # the pool of light it throws on the curtain behind (ray traced), clipped to the canvas
                gx, gy, sp = self.glow[s]; n = sp.shape[1]; a0, b0 = max(0, -gy), max(0, -gx); a1, b1 = min(n, glow.shape[1] - gy), min(n, glow.shape[2] - gx)
                if a1 > a0 and b1 > b0:
                    glow[:, gy + a0:gy + a1, gx + b0:gx + b1] += sp[:, a0:a1, b0:b1] * (0.9 * min(v, 2.4)) * warm
            if s in L:
                c, a = L[s]; lx, ly, lm = self._glyph(s, c); reg = can[:, ly:ly + 420, lx:lx + 420]; la = lm * a
                ink = torch.tensor([240, 234, 220], device=dev, dtype=torch.float32).view(3, 1, 1) / 255 * (0.62 + 0.38 * min(I[s], 1.0))
                reg[:3] = reg[:3] * (1 - la) + ink * la; reg[3:] = reg[3:] * (1 - la) + la
        self._cmp = (t, (can, glow)); return can, glow

''')
rep("        can, glow = self.compose(t); c0 = np.array([CW / 2, CH / 2, 1.0])", "        can, glow = self.compose(t, self._lc); c0 = np.array([CW / 2, CH / 2, 1.0])")
rep("k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3))))); src = torch.cat([can, glow])", "k = int(max(1, min(8, math.floor(0.85 / max(sc, 1e-3))))); src = can")
rep('        smp = F.grid_sample(src[None], grid, mode="bilinear", padding_mode="zeros", align_corners=False)[0]\n',
    '        smp = F.grid_sample(src[None], grid, mode="bilinear", padding_mode="zeros", align_corners=False)[0]\n'
    '        gl = F.grid_sample(glow[None], grid, mode="bilinear", padding_mode="zeros", align_corners=False)[0]      # the light pools: quarter-scale canvas, same place\n')
rep("        reg = reg + smp[4:7] * 0.85 * keep; a = smp[3:4] * keep", "        reg = unlin(lin(reg) + gl * keep).clamp(0, 1); a = smp[3:4] * keep                 # light adds in linear light")
rep("        self._seg = None; self._cmp = (None, None)", "        self._seg = None; self._cmp = (None, None); self._lc = None")
rep("        for e in ents:\n            f = self.fixed(e)", "        self._lc = self.lights(x, ents[0])\n        for e in ents:\n            f = self.fixed(e)")
io.open(p, "w", encoding="utf-8").write(s); print("patched")
