import subprocess, numpy as np, json
R="$VIBECUT_SHOW_ROOT"
raw=subprocess.run(["ffmpeg","-v","error","-i",R+"/_derived/scratch/stems/19/vocals_roformer.flac","-ac","1","-ar","8000","-f","f32le","-"],capture_output=True).stdout
a=np.frombuffer(raw,np.float32); hop=400
e=np.sqrt(np.convolve(a*a,np.ones(800)/800,'same'))[::hop]; db=20*np.log10(e+1e-6); ref=np.percentile(db,95)
on=db>ref-22
# phrases: voiced runs, merge gaps <0.35s
ph=[];i=0;n=len(on)
while i<n:
    if on[i]:
        j=i
        while j<n and on[j]: j+=1
        ph.append([i*0.05,j*0.05]); i=j
    else: i+=1
m=[]
for p in ph:
    if m and p[0]-m[-1][1]<0.35: m[-1][1]=p[1]
    elif p[1]-p[0]>=0.1: m.append(p)
t=json.load(open(R+'/metadata/timing/19.json',encoding='utf-8'))
print("phrases:"); print(' '.join(f"{p[0]:.2f}-{p[1]:.2f}" for p in m))
for r in t['lines']:
    if r['status']!='confirmed': continue
    s=r['start']; near=min(m,key=lambda p:abs(p[0]-s))
    inside=[p for p in m if p[0]-0.1<=s<=p[1]]
    lv=db[int(s/0.05):int(r['end']/0.05)+1].mean()-ref
    print(r['row'],s,r['end'],"nearest onset %.2f (d=%.2f)"%(near[0],s-near[0]),"inside" if inside else "IN SILENCE","lvl %.1f"%lv)
