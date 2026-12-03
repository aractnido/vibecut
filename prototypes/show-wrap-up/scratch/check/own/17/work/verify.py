import json, soundfile as sf, numpy as np, sys, whisper
R="$VIBECUT_SHOW_ROOT"
y,sr=sf.read(R+"/_derived/scratch/stems/17/vocals_roformer.flac"); y=y.mean(1) if y.ndim>1 else y
idx=np.arange(0,len(y),sr/16000); y16=np.interp(idx,np.arange(len(y)),y).astype(np.float32)
t=json.load(open(R+"/metadata/timing/17.json",encoding="utf-8"))
m=whisper.load_model("large-v3",device="cuda")
for r in t["lines"]:
    if r["status"]!="confirmed": continue
    a=max(0,r["start"]-2.0); b=r["end"]+2.0
    res=m.transcribe(y16[int(a*16000):int(b*16000)],language="en",word_timestamps=True,condition_on_previous_text=False,fp16=True)
    ws=[(w["word"].strip(),round(a+w["start"],2)) for s in res["segments"] for w in s["words"]]
    print(r["row"],round(r["start"],2),round(r["end"],2),"|",ws)
for a,b in [(5,22),(47,76),(105,135),(197,253),(276,292)]:
    res=m.transcribe(y16[int(a*16000):int(b*16000)],language="en",word_timestamps=True,condition_on_previous_text=False,fp16=True)
    print("SPAN",a,b,[(w["word"].strip(),round(a+w["start"],2)) for s in res["segments"] for w in s["words"]])
h=sr//50; e=np.sqrt(np.array([np.mean(y[i:i+h]**2) for i in range(0,len(y)-h,h)])); db=20*np.log10(e+1e-6); db-=np.percentile(db,95)
np.save(R+"/_derived/check/own/17/work/voc_db50.npy",db)
