import numpy as np, json
S=np.load("stats.npy"); d=S[:,0]
P=json.load(open(r"$VIBECUT_SHOW_ROOT\_derived\check\director\15-plan.v2.json"))["shots"]
print("diff percentiles",np.percentile(d[1:],[1,5,25,40,50,60,75,95,99]).round(2))
h,_=np.histogram(d[1:],bins=[0,.2,.4,.6,.8,1,1.5,2,3,4,6,10,20,50,200]); print(h)
thr=float(input()) if False else None
# bimodal threshold guess
import sys
t=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
new=d>t
live=(S[:,1]>18)
print("new frames/s overall", new[:7170].sum()/239.0)
for a,b in [(0,30),(30,60),(60,90),(90,120),(120,150),(150,180),(180,210),(210,236)]:
    print(a,b, round(new[a*30:b*30].sum()/(b-a),2))
# cuts
bad=[]
for s in P[1:-1]:
    f=int(round(s["start"]*30))
    if not new[f]: bad.append((s["i"],s["start"],f,d[f-1:f+3].round(2).tolist()))
print("cuts not on a new frame:",bad)
# freezes: runs of held frames >3
run=0
for i in range(1,7170):
    if not new[i]: run+=1
    else:
        if run>=3: print("hold run",run,"ending frame",i,round(i/30,2), "luma",S[i,1].round(1))
        run=0
# pillar luma
print("pillar mean max",S[:,4].max(), S[:,4].mean())
