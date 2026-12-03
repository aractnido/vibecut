import json
P=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\07-plan.json"))
B=json.load(open("boxes.json"))["GoPro2"]
def blockers(t):
    s=B[min(len(B)-1,int(round(t*2)))]
    return [b for b in s["boxes"] if b[3]-b[1]>450 and 1050<b[1]<1320]
def hit(r,t):
    out=[]
    for b in blockers(t):
        ox=min(r[2],b[2])-max(r[0],b[0])
        if ox>0.12*(r[2]-r[0]) and b[1]<r[3]-30: out.append((int(b[0]),int(b[1]),int(b[2]),int(ox)))
    return out
for s in P["shots"]:
    rects=[(s["camera"],s["rect_start_px"])] if not s["panels"] else [(p["camera"],p["rect"]) for p in s["panels"]]
    for c,r in rects:
        if c!="GoPro2": continue
        ts=[s["start"]+0.1+k*(s["dur"]-0.2)/4 for k in range(5)]
        h=[(round(t,1),hit(r,t)) for t in ts]; bad=[x for x in h if x[1]]
        if bad: print(s["i"],s["start"],s["subject"],r,len(bad),"/5",bad[:2])
