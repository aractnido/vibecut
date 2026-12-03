"""cut-3 helper: single-frame GPU grabs (sequential), optional rect boxes drawn. Usage: g.py out.jpg cam:t[:x0,y0,x1,y1] ... [--w 960] [--cols 3] [--boxes]"""
import json, subprocess, sys, os
from PIL import Image, ImageDraw
R = '$VIBECUT_SHOW_ROOT'; D = R + '/_derived/check/director/13_frames/cut3'
cams = json.load(open(R + '/_derived/overnight/cams_13.json'))['cams']
LET = dict(Nikon=[(38, 294, 1411, 541), (1797, 490, 2447, 642)], GoPro1=[(1997, 720, 2567, 897), (2841, 500, 3342, 764)], GoPro2=[(1219, 866, 1749, 952), (1909, 927, 2179, 986)])
def src(cam, t):
    for f, off, a, b in cams[cam]:
        if a <= t <= b: return f, t - off
    raise Exception((cam, t))
def grab(cam, t, rect=None, w=960, boxes=False):
    f, ft = src(cam, t)
    o = f'{D}/_t_{cam}_{t:.2f}.png'
    vf = 'scale=1920:-2'
    if not os.path.exists(o):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-hwaccel', 'cuda', '-ss', f'{ft:.3f}', '-i', f, '-frames:v', '1', '-vf', vf, o], check=True)
    im = Image.open(o).convert('RGB'); W = {'Nikon': 3840, 'GoPro1': 3342, 'GoPro2': 3840}[cam]; s = im.width / W
    if boxes or rect is None:
        d = ImageDraw.Draw(im)
        if boxes:
            for b in LET[cam]: d.rectangle([v * s for v in b], outline=(255, 255, 0), width=2)
    if rect:
        if boxes and False: pass
        im = im.crop([round(v * s) for v in rect])
    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    ImageDraw.Draw(im).text((4, 2), f'{cam} {t:.2f}' + (f' {rect}' if rect else ''), fill=(255, 255, 0))
    return im
if __name__ == '__main__':
    a = sys.argv[1:]; w = 960; cols = 3; boxes = '--boxes' in a
    if '--w' in a: w = int(a[a.index('--w') + 1])
    if '--cols' in a: cols = int(a[a.index('--cols') + 1])
    out = a[0]; items = [x for x in a[1:] if ':' in x and not x.startswith('--')]
    ims = []
    for it in items:
        p = it.split(':'); cam = p[0]; t = float(p[1]); rect = [int(float(v)) for v in p[2].split(',')] if len(p) > 2 else None
        ims.append(grab(cam, t, rect, w, boxes))
    H = max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * w, rows * H), (20, 20, 20))
    for k, im in enumerate(ims): sh.paste(im, ((k % cols) * w, (k // cols) * H))
    sh.save(out if os.path.isabs(out) or out[1:2] == ':' else D + '/' + out, quality=88)
