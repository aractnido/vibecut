import io
p = "$VIBECUT_SHOW_ROOT/setup/layers/layer_13.py"; s = io.open(p, encoding="utf-8").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
rep("        self.os0, self.os1 = self.chor[1][1] + 0.05, self.chor[2][0] - 0.12                                # the other side: the solo\n",
    "        self.blow = float(self.bars[self.bars >= self.chor[1][1] + 0.4][0])                                # the bulbs blow on the first downbeat after chorus 2:\n"
    "        self.os0, self.os1 = self.blow + 0.05, self.chor[2][0] - 0.12                                      # the last word is read first; then the other side (the solo)\n"
    "        for e in ev:                                         # no word survives the blow\n"
    "            if e[\"on\"][0] < self.blow:\n"
    "                e[\"off\"] = min(e[\"off\"], self.blow - 0.03)\n")
rep("        self.pop = {s: self.chor[1][1] + rnd.uniform(-0.05, 0.16) for s in SLOTS}", "        self.pop = {s: self.blow + rnd.uniform(-0.10, 0.03) for s in SLOTS}")
rep("        inch = next((k for k, (a, b) in enumerate(self.chor) if a - 0.3 <= t <= b + 0.5), None)",
    "        inch = next((k for k, (a, b) in enumerate(self.chor) if a - 0.3 <= t <= (self.blow + 0.2 if k == 1 else b + 0.5)), None)")
rep("                    a_, b_ = self.chor[1]\n                    if t > b_ - 0.9:\n                        v = max(v, 1.0 + 0.8 * min(1.0, (t - (b_ - 0.9)) / 0.9))",
    "                    b_ = self.blow\n                    if t > b_ - 1.3:\n                        v = max(v, 1.0 + 0.8 * min(1.0, (t - (b_ - 1.3)) / 1.3))")
rep("        for e in self.ev:\n            if e[\"on\"][0] - 0.05 <= t < e[\"off\"] + 0.3:",
    "        for e in self.ev:\n            if e[\"on\"][0] - 0.05 <= t < e[\"off\"] + 0.3 and not self.os0 - 0.02 <= t < self.os1:")
rep("                    if a > 0.02:\n                        L[s] = (c, a)", "                    if a > 0.02 and not (e[\"on\"][0] < self.blow <= t + 0.2 and t >= self.pop[s]):\n                        L[s] = (c, a)")
io.open(p, "w", encoding="utf-8").write(s); print("patched")
