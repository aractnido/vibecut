import json,sys
sys.path.insert(0,"$VIBECUT_SHOW_ROOT/setup"); import people_map as PM
pm=PM.load("17"); p=json.load(open("$VIBECUT_SHOW_ROOT/_derived/check/director/17-plan.json",encoding="utf-8"))
out={}
for i,s in enumerate(p["shots"]):
    a,b=s["start"]+0.05,s["end"]-0.05; r=[]
    for (w,h) in [(1160,300),(900,260),(640,260)]:
        for av in ("people","heads"):
            for pref in [(1280,220),(1280,1200),(500,400),(2060,400)]:
                q=pm.free_box(a,b,w,h,prefer=pref,avoid=av)
                if q: r.append((w,h,av,q)); break
            if r and r[-1][:3]==(w,h,av): break
        if r: break
    out[i]=r[0] if r else None
    print(i,round(a,1),s["framing"],out[i])
