import sys, importlib.util
sp = importlib.util.spec_from_file_location("l11", r"$VIBECUT_SHOW_ROOT\setup\layers\layer_11.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L = m.Layer("11")
for tb in L.tubes: print("tube", tb["on"], round(tb["die"],2), [(round(a,2),round(b,2),int(cx),round(sc,2)) for a,b,cx,sc in tb["segs"]])
for s in L.signs: print("sign", {k:(round(v,2) if isinstance(v,float) else v) for k,v in s.items()})
for s in L.clocks: print("clock", {k:(round(v,2) if isinstance(v,float) else v) for k,v in s.items()})
for s in L.dimmers: print("dimmer", {k:(round(v,2) if isinstance(v,float) else v) for k,v in s.items()})
for s in L.texts: print("text", round(s["a"],2), round(s["b"],2), s["box"], [(t["size"]) for t in s["toks"]][:3], len(s["toks"]))
print(L.jolts)
import numpy as np
hs=np.array(L.pm.heads(40.06,42.9)); print(hs[(hs[:,1]<500)])
print([r for a,b,r in L.rects if a<42.9 and b>40.06])
L.rects=[r for r in L.rects if not (r[2][1]==1110)]
for q in (1.0,0.9,0.8,0.7,0.62,0.55):
    print(q, L.free(40.01,42.94,795*q,285*q,(W:=2560)/2 and (1280,300),ymax=840,shrink=False,mg=70))
print(hs[hs[:,1]<420])
hs=np.array(L.pm.heads(85.26,87.9)); print(np.unique(hs[hs[:,1]<450]//20*20,axis=0))
