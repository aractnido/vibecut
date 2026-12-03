p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()
old = '''        if ws:
            out.append({"t0": ws[0][1], "t1": float(ln["end"]) + 0.8, "words": ws, "small": bool(pk.get("small"))})'''
new = '''        if ws and pk.get("times"):                               # times checked by hand on the vocal stem
            assert len(pk["times"]) == len(ws), pk["t"]
            ws = [(w, float(tt), k) for (w, _, k), tt in zip(ws, pk["times"])]
        if ws:
            out.append({"t0": ws[0][1], "t1": float(pk["end"]) if pk.get("end") else float(ln["end"]) + 0.8, "words": ws,
                        "small": bool(pk.get("small"))})'''
assert old in s; open(p, "w", encoding="utf-8").write(s.replace(old, new)); print("patched")
