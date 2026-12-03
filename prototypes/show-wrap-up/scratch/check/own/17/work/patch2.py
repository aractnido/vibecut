p = '$VIBECUT_SHOW_ROOT/setup/layers/layer_17.py'; s = open(p, encoding='utf-8').read()
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
rep('''            for pi, pt in enumerate(parts):
                segs.append(''', '''            for pi in range(len(parts) - 1, 0, -1):                # after a cut the row so far is shown again, already sung
                t0 = self.shots[parts[pi]["shot"]][0] + 0.02; prev = [dict(tk, vis=t0, carried=True) for q in parts[:pi] for tk in q["toks"]]
                parts[pi]["toks"] = prev + parts[pi]["toks"]
            for pi, pt in enumerate(parts):
                for tk in pt["toks"]:
                    tk.setdefault("vis", tk["on"])
                segs.append(''')
rep('toks=pt["toks"], on=pt["toks"][0]["on"], end=', 'toks=pt["toks"], on=pt["toks"][0]["vis"], end=')
rep('g["off"] = min(b - 0.04, max(g["toks"][-1]["on"] + 1.1, g["end"] + 0.7),', 'g["off"] = min(b - 0.04, max(g["toks"][-1]["on"] + 1.1, g["end"] + 0.7),')
rep('            if wd["act"] and wd["act"].startswith("fault"):\n                k = int(wd["act"][-1]); self.pic.append(', '            if wd.get("carried"):\n                continue\n            if wd["act"] and wd["act"].startswith("fault"):\n                k = int(wd["act"][-1]); self.pic.append(')
rep('a = (1.0 if d >= 0 else 0.0) * (1 - ss(wd["off"] - 0.08, wd["off"], t))', 'a = (1.0 if t >= wd["vis"] else 0.0) * (1 - ss(wd["off"] - 0.08, wd["off"], t))')
rep('if wd["on"] - 0.01 <= t < wd["off"]:', 'if wd["vis"] - 0.01 <= t < wd["off"]:')
rep('key = (wd["row"], wd["j"])', 'key = (wd["row"], wd["j"], wd["size"])')
rep('SEG_AT = {}  ', 'SEG_AT = {(4, 0): (1480, 140), (7, 0): (1060, 90), (41, 0): (1150, 400)}  ')
rep('SEG_SKIP = set()  ', 'SEG_SKIP = {(26, 0), (55, 0)}  ')
rep('RIG_SHOTS = [5.5, 10.87, 34.43, 51.07, 107.1, 110.4, 140.2,', 'RIG_SHOTS = [5.5, 10.87, 34.43, 51.07, 107.1, 140.2,')
rep('RIG_AT = {5.5: (1150, 330), 10.87: (280, 80), 34.43: (960, 470)}', 'RIG_AT = {5.5: (1150, 330), 10.87: (280, 80), 34.43: (960, 470), 198.93: (1180, 60)}')
open(p, 'w', encoding='utf-8').write(s); print('ok')
