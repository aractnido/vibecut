import json,subprocess,sys
cams=json.load(open('$VIBECUT_SHOW_ROOT/_derived/overnight/cams_13.json'))['cams']
def src(cam,t):
    for f,off,a,b in cams[cam]:
        if a<=t<=b: return f,t-off
    raise Exception((cam,t))
def grab(cam,t,out,rect=None,w=960):
    f,ft=src(cam,t)
    vf=f"scale={w}:-2" if not rect else f"crop={rect[2]-rect[0]}:{rect[3]-rect[1]}:{rect[0]}:{rect[1]},scale={w}:-2"
    subprocess.run(['ffmpeg','-y','-loglevel','error','-hwaccel','cuda','-ss',f'{ft:.3f}','-i',f,'-frames:v','1','-vf',vf,out],check=True)
if __name__=='__main__':
    cam=sys.argv[1]
    for t in sys.argv[2:]:
        grab(cam,float(t),f'$VIBECUT_SHOW_ROOT/_derived/check/director/13_frames/{cam}_{t}.jpg',w=1280)
