import numpy as np, json
from PIL import Image
from scipy import ndimage as ndi
refs={'creep.png':(170,0,1290,714,None),'creep2.png':(196,16,1170,700,735),'creep3.png':(28,2,1000,673,731)}
def luma(a): return 0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
out={}
for n,(x0,y0,x1,y1,H) in refs.items():
    a=np.asarray(Image.open('$HOME/Downloads/'+n).convert('RGB')).astype(np.float32)/255
    full=a; a=a[y0:y1,x0:x1]
    Y=luma(a)
    # chroma
    Cb=(a[...,2]-Y)/1.8556; Cr=(a[...,0]-Y)/1.5748
    res={}
    hp=lambda c: c-ndi.gaussian_filter(c,2.0)
    rY,rCb,rCr=hp(Y),hp(Cb),hp(Cr)
    # local flatness: low gradient of blurred image
    gb=ndi.gaussian_filter(Y,3); g=np.hypot(*np.gradient(gb))
    flat=g<np.percentile(g,40)
    bins=[0,0.04,0.08,0.15,0.25,0.4,0.6,1.01]
    tab=[]
    for lo,hi in zip(bins[:-1],bins[1:]):
        m=flat&(gb>=lo)&(gb<hi)
        if m.sum()<500: continue
        tab.append(dict(lum=f'{lo:.2f}-{hi:.2f}',n=int(m.sum()),sdY=float(rY[m].std()*255),sdCb=float(rCb[m].std()*255),sdCr=float(rCr[m].std()*255),
            meanRGB=[round(float(a[...,i][m].mean()*255),1) for i in range(3)]))
    res['noise_by_luma']=tab
    # grain size: autocorrelation of residual in flat mid region
    m=flat&(gb>0.08)
    r=np.where(m,rY,0); r=r-r[m].mean()*m
    F=np.fft.fft2(r); ac=np.fft.ifft2(np.abs(F)**2).real; ac=np.fft.fftshift(ac); cy,cx=np.array(ac.shape)//2; ac/=ac[cy,cx]
    prof=ac[cy,cx:cx+10]; res['acf_x']=[round(float(v),3) for v in prof]
    res['acf_y']=[round(float(v),3) for v in ac[cy:cy+10,cx]]
    hw=float(np.interp(0.5,prof[::-1],np.arange(10)[::-1]))
    res['acf_halfwidth_px']=hw
    if H: res['picture_h_px']=H; res['grain_halfwidth_frac_h']=hw/H; res['grain_halfwidth_at_1440p_px']=hw/H*1440
    res['luma_pct']={p:round(float(np.percentile(Y,p)*255),1) for p in (0.5,1,5,25,50,75,95,99,99.9)}
    # shadow / mid cast
    for nm,(lo,hi) in {'shadows':(0.03,0.12),'mids':(0.2,0.5),'highs':(0.6,0.95)}.items():
        mm=(Y>=lo)&(Y<hi)
        if mm.sum()>200: res['cast_'+nm]=[round(float(a[...,i][mm].mean()*255),1) for i in range(3)]
    # softness: mean gradient magnitude 90th pct of luma
    gy,gx=np.gradient(ndi.gaussian_filter(Y,0.7)); res['grad_p99']=float(np.percentile(np.hypot(gx,gy),99)*255)
    # left edge line
    if n!='creep2.png':
        col=full[y0+50:y1-50, max(0,x0-30):x0+10].mean(0)*255
        res['left_edge_cols_RGB']=[[int(v) for v in c] for c in col]
    else:
        col=full[100:600,185:210].mean(0)*255; res['left_edge_cols_RGB']=[[int(v) for v in c] for c in col]
    out[n]=res
print(json.dumps(out,indent=1))
json.dump(out,open(r'$VIBECUT_SHOW_ROOT\_derived\check\creep_light\ref_grain.json','w'),indent=1)
