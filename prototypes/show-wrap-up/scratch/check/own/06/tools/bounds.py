import sys, importlib.util
from PIL import ImageFont
sys.path[:0]=[r"$VIBECUT_SHOW_ROOT\setup"]
sp=importlib.util.spec_from_file_location("layer_06", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_06.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L=m.Layer("06")
for e in L.ev:
    bx=[]
    for w in e["words"]:
        tw=ImageFont.truetype(m.MD.DIE,w["size"]).getlength(w["w"]); k=1.2*(1.1 if w["cls"]=="passion" else 1)
        bx.append((w["cx"]-tw/2*k, w["cy"]-w["size"]*0.5*k, w["cx"]+tw/2*k, w["cy"]+w["size"]*0.5*k, w["w"]))
    x0=min(b[0] for b in bx); y0=min(b[1] for b in bx); x1=max(b[2] for b in bx); y1=max(b[3] for b in bx)
    flag="  <-- EDGE" if x0<40 or y0<40 or x1>2520 or y1>1400 else ""
    ov=[(a[4],b[4]) for i,a in enumerate(bx) for b in bx[i+1:] if a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3] and abs(a[1]-b[1])<5]
    print(e["id"], e["size"], [round(v) for v in (x0,y0,x1,y1)], flag, "swell-overlap" if ov else "", ov[:3])
