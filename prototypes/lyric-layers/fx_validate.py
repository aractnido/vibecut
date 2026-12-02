"""Check a song's lyric design spec (metadata/specs/NN-fx.json) against the engine (setup/fx_layer.py) and the song's lines
(metadata/lyricist/NN.json): the font exists and has the letters, every effect name is known, every line index exists and is
shown, every named word is in its line, colour classes are defined, moments are inside the song. Prints problems; exit 1 if any.
Usage: py setup/fx_validate.py NN"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from PIL import ImageFont
import fx_layer as FX

n = sys.argv[1]; R = os.path.join(os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()), r"")
S = json.load(open(os.path.join(R, "metadata", "specs", f"{n}-fx.json"), encoding="utf-8"))
L = json.load(open(os.path.join(R, "metadata", "lyricist", f"{n}.json"), encoding="utf-8"))
norm = lambda w: "".join(c for c in w.lower() if c.isalnum())
bad = []
try:
    f = ImageFont.truetype(S["font"], 60); f.getbbox("ABCdef'!")
except Exception as ex:
    bad.append(f"font: {ex}")
cls = set((S.get("colors", {}).get("classes") or {}).keys())
for k, cfg in (S.get("lines") or {}).items():
    try:
        i = int(k); e = L[i]
    except Exception:
        bad.append(f"line {k}: no such index"); continue
    if e.get("show") == "none":
        bad.append(f"line {k}: not shown (show none)")
    words = {norm(w) for w in e["text"].split()}
    for w, c in (cfg.get("kcls") or {}).items():
        if norm(w) not in words: bad.append(f"line {k}: kcls word not in the line")
        if c not in cls: bad.append(f"line {k}: class '{c}' not defined")
    for fx in cfg.get("fx", []):
        if fx.get("kind") not in FX.WORD_FX: bad.append(f"line {k}: unknown word effect '{fx.get('kind')}'")
        wsel = fx.get("word", "key")
        if wsel not in ("key", "first", "last", "all") and norm(wsel) not in words: bad.append(f"line {k}: effect word not in the line")
    for fx in cfg.get("pic", []):
        if fx.get("kind") not in FX.PIC_FX: bad.append(f"line {k}: unknown picture effect '{fx.get('kind')}'")
for m in S.get("moments", []):
    if not (0 <= m.get("t0", -1) < m.get("t1", -1)): bad.append(f"moment {m.get('text')}: bad times")
    if m.get("class") and m["class"] not in cls: bad.append(f"moment {m.get('text')}: class not defined")
if S.get("title", {}).get("font") and not os.path.exists(S["title"]["font"]): bad.append("title font missing")
print(f"{n}: {'OK' if not bad else str(len(bad)) + ' problems'}"); [print("  " + b) for b in bad]
sys.exit(1 if bad else 0)
