import sys, grab
cam=sys.argv[1]; t0,t1,st=map(float,sys.argv[2:5]); rect=[int(v) for v in sys.argv[5:9]]; out=sys.argv[9]
cols=int(sys.argv[10]) if len(sys.argv)>10 else 4
ts=[]; t=t0
while t<=t1+1e-6: ts.append(round(t,2)); t+=st
grab.crop_sheet(cam,ts,rect,out,cols)
