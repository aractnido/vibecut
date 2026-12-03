p = '$VIBECUT_SHOW_ROOT/setup/layers/layer_18.py'; s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new)
rep('self.shots = [(round(s["start"] * 30) / 30 - 0.002',
    'self.S0 = float(plan.get("start_at", 0.0))                                # the video (and the people map made from it) starts at this song time\n        self.shots = [(round(s["start"] * 30) / 30 - 0.002')
rep('heads = np.array(self.pm.heads(t0 + 0.05, t1 - 0.05) or', 'heads = np.array(self.pm.heads(t0 + 0.05 - self.S0, t1 - 0.05 - self.S0) or')
rep('ppl = np.array(self.pm.people(t0 + 0.05, t1 - 0.05) or', 'ppl = np.array(self.pm.people(t0 + 0.05 - self.S0, t1 - 0.05 - self.S0) or')
open(p, 'w', encoding='utf-8').write(s); print('patched')
p = '$VIBECUT_SHOW_ROOT/_derived/check/own/18/stills.py'; s = open(p).read()
old = '"-ss", f"{max(0, t - 0.05):.3f}"'; assert old in s
s = s.replace(old, '"-ss", f"{max(0, t - S0 - 0.05):.3f}"').replace('W, H = 2560, 1440; cols', 'S0 = 2.3          # both videos start at song time 2.3 s (plan "start_at")\nW, H = 2560, 1440; cols')
open(p, 'w').write(s)
