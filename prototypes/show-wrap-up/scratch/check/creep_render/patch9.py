p = "$VIBECUT_SHOW_ROOT/setup/render_creep.py"; s = open(p, encoding="utf-8").read()

# ---- the lyric layer: film-subtitle look, burned in under the grain (analog only)
a = s.index("def main():")
s = s[:a] + '''def load_lyrics():
    """Lines to show from the lyricist's picks (metadata/lyricist/15.json) with the aligned word times
    (metadata/lyrics_fix/15.json where a line was re-aligned, else metadata/lyrics/15.json).
    -> [{"t0", "t1", "words": [(text, start, is_key)]}] ; a word pops on at its sung time, the line clears at the next."""
    import re, unicodedata
    def nrm(x):
        x = unicodedata.normalize("NFKD", x.lower()); return re.sub(r"[^a-z0-9]", "", x)
    M = os.path.join(ROOT, "metadata")
    picks = json.load(open(os.path.join(M, "lyricist", "15.json"), encoding="utf-8"))
    src = [l for b in json.load(open(os.path.join(M, "lyrics", "15.json"), encoding="utf-8"))["blocks"] for l in b["lines"]]
    fx = os.path.join(M, "lyrics_fix", "15.json")
    fix = json.load(open(fx, encoding="utf-8"))["lines"] if os.path.exists(fx) else []
    out = []
    for pk in picks:
        if pk.get("show", "none") == "none":
            continue
        cand = [l for l in fix if abs(l["start"] - pk["t"]) < 1.5 and nrm(l["text"])[:8] == nrm(pk["text"])[:8]] or \\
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
        if ws:
            out.append({"t0": ws[0][1], "t1": float(ln["end"]) + 0.8, "words": ws, "small": bool(pk.get("small"))})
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
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        sz = 50 if line["small"] else 66
        f_n = ImageFont.truetype(r"C:\\Windows\\Fonts\\georgiai.ttf", sz)
        f_k = ImageFont.truetype(r"C:\\Windows\\Fonts\\georgiaz.ttf", int(sz * 1.28))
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
''' + s[a + len("def main():\n"):]
s = s.replace('''    ap.add_argument("--plain", action="store_true")
''', '''    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--lyrics", action="store_true", help="burn the lyric layer in (film-subtitle look)")
''')
old = '''    ttl = title_sprite()
'''
new = '''    ttl = title_sprite()
    LYR = load_lyrics() if a.lyrics else []
'''
assert old in s; s = s.replace(old, new)
old = '''    a = ap.parse_args()
'''
new = '''    a = ap.parse_args()
    if a.lyrics and a.out == os.path.join(D, "ReviewCine-nolyrics", "15-Creep.mp4"):
        a.out = os.path.join(D, "ReviewCine", "15-Creep.mp4")           # the with-lyrics review folder
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''                    x = LK.grain(x.clamp(0, 1), f)
'''
new = '''                    for ln in LYR:                                    # lyrics: optical-title look, a little gate weave
                        if ln["t0"] <= t < ln["t1"]:
                            al = lyric_alpha(ln, t)
                            if al is not None:
                                jx, jy = int(round(math.sin(f * 1.7) * 1.2)), int(round(math.cos(f * 2.3) * 1.0))
                                al = torch.roll(al, (jy, jx), (0, 1))
                                x = x + al[None] * (0.80 + 0.04 * math.sin(f * 0.9)) * warm * (1 - x)
                    x = LK.grain(x.clamp(0, 1), f)
'''
assert old in s; s = s.replace(old, new)
open(p, "w", encoding="utf-8").write(s); print("patched")
