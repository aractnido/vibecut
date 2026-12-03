import json, sys, numpy as np, soundfile as sf, librosa
R="$VIBECUT_SHOW_ROOT"
bars=np.array(json.load(open(f"{R}/metadata/song_map/09.json"))["bars"])
def load(p):
    x,sr=sf.read(p); x=x.mean(1) if x.ndim>1 else x; return x,sr
S={k:load(f"{R}/_derived/scratch/stems/09/{k}.flac") for k in ("vocals","other","drums")}
S["g2"]=load(f"{R}/_derived/std/09-GoPro2.wav")
for w in sys.argv[1:]:
    a,b=map(float,w.split(":"))
    bb=bars[(bars>=a-2)&(bars<=b)]
    print(f"== {a}-{b} bars:", np.round(bb,2).tolist())
    for k,(x,sr) in S.items():
        seg=x[int(a*sr):int(b*sr)]
        o=librosa.onset.onset_strength(y=seg,sr=sr,hop_length=512)
        on=librosa.onset.onset_detect(onset_envelope=o,sr=sr,hop_length=512,units="time",delta=0.25*o.max()/max(o.std(),1e-9)*0+0.3*o.std())
        st=[ (round(a+t,2), round(float(o[int(t*sr/512)])/o.max(),2)) for t in on]
        st=[s for s in st if s[1]>0.25]
        print(k, st)
