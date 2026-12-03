import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
D=r"$VIBECUT_SHOW_ROOT\_derived"
CAMS={"G1":(D+r"\corrected\GoPro1\15-Creep.mp4",0.0),"G2":(D+r"\corrected\GoPro2\15-Creep.mp4",1.12),
"NK":(D+r"\media\Nikon\15-Creep.mp4",1.106),"C1":(D+r"\stabilized\Phone1\15-Creep-01 (the band leader).MOV",1.656),
"C2":(D+r"\stabilized\Phone1\15-Creep-02.MOV",48.942)}
OUT=os.path.dirname(os.path.abspath(__file__))
times=[float(x) for x in sys.argv[2].split(",")]; cams=sys.argv[1].split(",")
full = len(sys.argv)>3
def g(a):
    c,t=a; f,o=CAMS[c]; lt=t-o
    if lt<0: return
    out=os.path.join(OUT,f"{c}_{t:07.2f}{'_full' if full else ''}.jpg")
    vf=[] if full else ["-vf","scale=960:-2"]
    subprocess.run(["ffmpeg","-v","error","-y","-hwaccel","cuda","-ss",f"{lt:.3f}","-i",f,"-frames:v","1",*vf,"-strict","unofficial","-q:v","3",out])
with ThreadPoolExecutor(16) as ex: list(ex.map(g,[(c,t) for c in cams for t in times]))
