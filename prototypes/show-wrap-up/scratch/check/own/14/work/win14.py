import json, numpy as np, soundfile as sf, os
R=r"$VIBECUT_SHOW_ROOT"
T=json.load(open(R+"/metadata/timing/14.json",encoding="utf-8")); D=json.load(open(R+"/metadata/dynamics/14.json"))
bars=np.array(D['bars']); beats=np.array(D['beats'])
for st in ("vocals_roformer.flac","vocals.flac"):
    sp=os.path.join(R,"_derived","scratch","stems","14",st)
    if os.path.exists(sp): break
a,sr=sf.read(sp); a=a.mean(1) if a.ndim>1 else a; h=sr//50
env=np.sqrt(np.convolve(a[:len(a)//h*h]**2,np.ones(h)/h,"same")[::h]); FLOOR=max(0.004,0.08*np.percentile(env,98))
print(st)
def ve(e,lim):
    i=int(e*50); j=i
    while j<min(len(env),int(lim*50)) and env[j]>FLOOR: j+=1
    return max(e,j/50)
L=sorted(T['lines'],key=lambda l:l['start']); out=[]
for k,l in enumerate(L):
    s=l['words'][0]['start']; e=l['words'][-1]['end']; nxt=L[k+1]['start'] if k+1<len(L) else e+3
    v=ve(e,min(nxt,e+2.5)); out.append((l['row'],s,e,v,nxt))
    lo=v+0.6; hi=nxt+0.05
    bb=[round(x,2) for x in bars if lo<=x<=hi]; bt=[round(x,2) for x in beats if lo<=x<=hi]
    print(f"row {l['row']:2d} {s:7.2f}-{e:7.2f} voice {v:7.2f} next {nxt:7.2f} window [{lo:.2f},{hi:.2f}] bars {bb} beats {bt}")
json.dump(out,open(R+"/_derived/check/own/14/voice_ends.json","w") if os.path.isdir(R+"/_derived/check/own/14") else open(os.devnull,"w"))
