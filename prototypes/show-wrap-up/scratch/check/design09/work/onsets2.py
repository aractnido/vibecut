import json, numpy as np, soundfile as sf, librosa
R="$VIBECUT_SHOW_ROOT"
bars=np.array(json.load(open(f"{R}/metadata/song_map/09.json"))["bars"])
x,sr=sf.read(f"{R}/_derived/scratch/stems/09/vocals.flac"); x=x.mean(1) if x.ndim>1 else x
o=librosa.onset.onset_strength(y=x,sr=sr,hop_length=256); to=np.arange(len(o))*256/sr
def beats(a,b):
    out=[]
    for x0,x1 in zip(bars,bars[1:]):
        for q in range(4):
            y=x0+(x1-x0)*q/4
            if a<=y<=b: out.append((round(y,2),"|" if q==0 else "."))
    return out
def peaks(a,b):
    m=(to>=a)&(to<=b); oo=o[m]; tt=to[m]
    pk=librosa.util.peak_pick(oo,pre_max=4,post_max=4,pre_avg=8,post_avg=8,delta=0.15*oo.max(),wait=6)
    return [(round(float(tt[p]),2),round(float(oo[p]/oo.max()),2)) for p in pk]
for name,a,b in [("bah1",69.8,72.6),("good1",75.5,79.3),("bah inc1",81.5,83.8),("bah2",142.2,145.0),("good2",148.0,151.8),("bah inc2",154.0,156.2),
                 ("bah3",178.2,181.0),("good3",183.8,187.6),("bah4",189.6,192.3),("bah5",200.6,203.5),("good5",205.5,209.8),("bah6",211.6,214.9),("end",217.0,233)]:
    print(name, "beats", beats(a,b)); print("   peaks", peaks(a,b))
print("----")
import sys
for a,b in [(72.2,76.3),(144.6,148.6),(180.6,184.6),(201.4,206.7),(174,176.6),(158,176)]:
    print(a,b,"beats",[x for x in beats(a,b) if x[1]=="|"]); print("  peaks",peaks(a,b))
print("====")
for a,b in [(44.5,53.5),(117.5,125.6)]:
    print(a,b,"beats",[x for x in beats(a,b) if x[1]=="|"]); print("  peaks",peaks(a,b))
