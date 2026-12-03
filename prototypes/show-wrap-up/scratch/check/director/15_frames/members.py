import numpy as np,sys
f,ytop_max=sys.argv[1],float(sys.argv[2])
d=np.load(f); W,H=int(d['frame_w']),int(d['frame_h']); fps=float(d['fps'])
b=d['box']; fi=d['frame_idx']; kp=d['kp']
print(f,W,H,fps,fi.max()/fps)
cx=(b[:,0]+b[:,2])/2/W; top=b[:,1]/H; h=(b[:,3]-b[:,1])/H
m=top<ytop_max
hist,edges=np.histogram(cx[m],bins=40,range=(0,1))
for c,e in zip(hist,edges): print(f"{e:.3f} {c} " + ("#"*int(60*c/hist.max())))
