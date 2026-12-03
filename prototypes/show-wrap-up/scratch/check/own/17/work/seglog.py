import importlib.util, json
sp=importlib.util.spec_from_file_location("l17","$VIBECUT_SHOW_ROOT/setup/layers/layer_17.py"); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
L=m.Layer("17")
for g in L.seg_log: print(g)
json.dump([g for g in L.seg_log if len(g)>4], open("$VIBECUT_SHOW_ROOT/_derived/check/own/17/work/segs.json","w"))
print(len(L.words), sorted(L.rig_pos.items()))
