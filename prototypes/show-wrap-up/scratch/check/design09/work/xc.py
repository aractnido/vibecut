import numpy as np, soundfile as sf, librosa
x,sr=sf.read("$VIBECUT_SHOW_ROOT/_derived/scratch/stems/09/vocals.flac"); x=x.mean(1) if x.ndim>1 else x
x=librosa.resample(x,orig_sr=sr,target_sr=22050); sr=22050
hop=512
C=librosa.feature.chroma_cqt(y=x,sr=sr,hop_length=hop)
fps=sr/hop
def seg(a,b): return C[:,int(a*fps):int(b*fps)]
ref=seg(151.3,159.6)  # chorus 2: inclined + bahs + believe...would
best=[]
for s in np.arange(76.0,84.0,0.05):
    q=seg(s,s+8.3)
    n=min(q.shape[1],ref.shape[1])
    a=ref[:,:n].ravel(); b=q[:,:n].ravel()
    best.append((float(np.corrcoef(a,b)[0,1]),round(s,2)))
best.sort(reverse=True); print("chorus2 inclined-block [151.3] best matches in chorus1:",best[:6])
ref=seg(144.6,151.3)
best=[]
for s in np.arange(70.0,76.0,0.05):
    q=seg(s,s+6.7); n=min(q.shape[1],ref.shape[1])
    best.append((float(np.corrcoef(ref[:,:n].ravel(),q[:,:n].ravel())[0,1]),round(s,2)))
best.sort(reverse=True); print("good-times block [144.6]:",best[:6])
for (ra,rb),(lo,hi) in [((180.7,184.5),(200.5,205.0)),((180.7,184.5),(142.5,146.5)),((176.0,179.3),(208.5,211.0)),((192.0,195.6),(213.5,216.5))]:
    ref=seg(ra,rb); best=[]
    for s in np.arange(lo,hi,0.05):
        q=seg(s,s+rb-ra); n=min(q.shape[1],ref.shape[1])
        best.append((round(float(np.corrcoef(ref[:,:n].ravel(),q[:,:n].ravel())[0,1]),3),round(s,2)))
    best.sort(reverse=True); print(ra,"->",best[:4])
