import numpy as np
from PIL import Image
from scipy import ndimage as ndi
L=lambda a:0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
a=np.asarray(Image.open('$HOME/Downloads/creep.png').convert('RGB')).astype(np.float32)/255
Y=L(a)
for (cx,cy) in [(710,178),(622,178),(667,9)]:
    yy,xx=np.mgrid[:Y.shape[0],:Y.shape[1]]; r=np.hypot(xx-cx,yy-cy)
    prof=[float(Y[(r>=k)&(r<k+3)].mean()*255) for k in range(0,60,3)]
    print('lamp',cx,cy,[round(p) for p in prof])
for n,(x0,y0,x1,y1) in {'creep2.png':(196,16,1170,700),'creep3.png':(28,2,1000,673),'creep.png':(170,0,1290,714)}.items():
    a=np.asarray(Image.open('$HOME/Downloads/'+n).convert('RGB')).astype(np.float32)[y0:y1,x0:x1]/255
    Y=L(a); gb=ndi.gaussian_filter(Y,6); g=np.hypot(*np.gradient(gb)); flat=g<np.percentile(g,30)
    for s in (1,2,4):
        r=Y-ndi.gaussian_filter(Y,s)
        line=[]
        for lo,hi in [(0.04,0.1),(0.1,0.25),(0.25,0.45),(0.45,0.7),(0.7,1)]:
            m=flat&(gb>=lo)&(gb<hi)
            line.append(f'{lo}-{hi}:{r[m].std()*255:.2f}(n{m.sum()})' if m.sum()>300 else f'{lo}-{hi}:-')
        print(n,'hp sigma',s,' '.join(line))
