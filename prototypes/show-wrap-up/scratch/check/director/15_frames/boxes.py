import numpy as np,sys,json
f=sys.argv[1]; off=float(sys.argv[2]); ytop=float(sys.argv[3]); bands=json.loads(sys.argv[4])
d=np.load(f); W,H=int(d['frame_w']),int(d['frame_h']); fps=float(d['fps'])
b=d['box']; fi=d['frame_idx']; t=fi/fps+off
cx=(b[:,0]+b[:,2])/2/W; top=b[:,1]/H
secs=[(0,22.8),(22.8,53.66),(53.66,64.11),(64.11,84.96),(84.96,116.5),(116.5,126.94),(126.94,150.62),(150.62,168.69),(168.69,186.66),(186.66,199.6),(199.6,209.84),(209.84,230.81),(230.81,241)]
for name,(lo,hi) in bands.items():
  print("==",name)
  for s0,s1 in secs:
    m=(cx>=lo)&(cx<hi)&(top<ytop)&(t>=s0)&(t<s1)
    nfr=int((s1-s0)*fps)
    if m.sum()<5: print(f"{s0:7.2f} none"); continue
    bb=np.median(b[m],0)/[W,H,W,H]
    lo_=np.percentile(b[m],5,0)/[W,H,W,H]; hi_=np.percentile(b[m],95,0)/[W,H,W,H]
    print(f"{s0:7.2f} cov={len(set(fi[m]))/max(nfr,1):.2f} med=[{bb[0]:.3f},{bb[1]:.3f},{bb[2]:.3f},{bb[3]:.3f}] x0p5={lo_[0]:.3f} x1p95={hi_[2]:.3f} y0p5={lo_[1]:.3f}")
