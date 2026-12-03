"""Luminance of the official Creep video vs our cut 7, whole video. GPU decode (NVDEC + scale_cuda), display luma (Rec.709
Y' as stored, 0-1 after range expansion), picture area only. Stats over all pixels of all frames + per 10 s."""
import subprocess, numpy as np, json
def frames(path, crop, w=320, h=240):
    vf = f"crop={crop}," if crop else ""
    p = subprocess.Popen(["ffmpeg","-v","error","-hwaccel","cuda","-i",path,"-vf",f"{vf}scale={w}:{h},format=gray","-f","rawvideo","-"],stdout=subprocess.PIPE,bufsize=w*h*64)
    while True:
        b = p.stdout.read(w*h)
        if len(b) < w*h: break
        yield np.frombuffer(b, np.uint8)
def stats(path, crop, fps, limited=True):
    hist = np.zeros(256, np.int64); per = []
    for i, f in enumerate(frames(path, crop)):
        hist += np.bincount(f, minlength=256)
        if i % int(fps) == 0: per.append(float(f.mean()))
    lv = np.arange(256, dtype=float)
    x = np.clip((lv - 16) / 219, 0, 1) if limited else lv / 255
    n = hist.sum(); c = np.cumsum(hist) / n
    pct = lambda q: float(x[np.searchsorted(c, q)])
    mean = float((hist * x).sum() / n)
    return dict(mean=round(mean,3), p1=pct(.01), p5=pct(.05), p25=pct(.25), median=pct(.5), p75=pct(.75), p95=pct(.95), p99=pct(.99),
                black_share=round(float(hist[x < 0.06].sum() / n),3), dark_share=round(float(hist[x < 0.20].sum() / n),3),
                bright_share=round(float(hist[x > 0.70].sum() / n),3), white_share=round(float(hist[x > 0.92].sum() / n),3)), per, hist
R = {}
for name, path, crop, fps in (("official 1992", r"_derived\refs\15-official\creep full.mp4", None, 30),
                              ("ours cut 10", r"_derived\ReviewCine-nolyrics\15-Creep.mp4", "1920:1440:320:0", 30)):
    lim = name != "official 1992"                      # the official file is a full-range capture (codes 0-255)
    st, per, hist = stats(path, crop, fps, limited=lim); R[name] = dict(stats=st, per_second=per, limited=lim)
    print(name, json.dumps({k: (round(v,3) if isinstance(v,float) else v) for k, v in st.items()}))
json.dump(R, open(r"_derived\check\creep_luma\luma.json","w"))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(2,1,figsize=(16,7)); 
for name, c in (("official 1992","#f0c040"),("ours cut 10","#e8a0b8")):
    p = np.array(R[name]["per_second"]); p = np.clip((p-16)/219,0,1) if R[name]["limited"] else p/255; k=np.ones(5)/5
    ax[0].plot(np.convolve(p,k,mode="same"), color=c, label=name)
ax[0].set_ylabel("mean luma (5 s average)"); ax[0].set_xlabel("video time, s (the official runs ~5 s shorter; not aligned)"); ax[0].legend()
labels=["mean","p5","p25","median","p75","p95","p99","black_share","dark_share","bright_share","white_share"]
xs=np.arange(len(labels))
for j,(name,c) in enumerate((("official 1992","#f0c040"),("ours cut 10","#e8a0b8"))):
    ax[1].bar(xs+j*0.38-0.19,[R[name]["stats"][l] for l in labels],0.38,color=c,label=name)
ax[1].set_xticks(xs); ax[1].set_xticklabels(labels); ax[1].legend()
for a in ax: a.set_facecolor("#16161a"); a.tick_params(colors="#bbb"); a.yaxis.label.set_color("#ccc"); a.xaxis.label.set_color("#ccc")
fig.patch.set_facecolor("#101013"); fig.savefig(r"_derived\check\creep_luma\luma.png",dpi=80,bbox_inches="tight")
