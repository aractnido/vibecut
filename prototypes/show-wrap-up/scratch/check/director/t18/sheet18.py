import json, subprocess, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
D = '$VIBECUT_SHOW_ROOT/_derived/check/director/'
M = '$VIBECUT_SHOW_ROOT/_derived/media/'
OFF = {'GoPro1': 0.0, 'GoPro2': 4.746, 'Nikon': 3.049}
plan = json.load(open(D + '18-plan.json'))
os.makedirs(D + 't18/th', exist_ok=True)
W, H = 320, 180


def grab(cam, t, rect, w, h, out):
    x0, y0, x1, y1 = rect
    cmd = ['ffmpeg', '-v', 'error', '-y', '-hwaccel', 'cuda', '-ss', f'{t + OFF[cam]:.3f}', '-i',
           M + f'{cam}/18-Smells Like Teen Spirit.mp4', '-frames:v', '1',
           '-vf', f'crop={x1 - x0}:{y1 - y0}:{x0}:{y0},scale={w}:{h}', out]
    subprocess.run(cmd, check=True)


def work(s):
    mid = (s['start'] + s['end']) / 2
    out = D + f't18/th/{s["i"]}.png'
    if s['camera'] == 'panels':
        ims = []
        for k, p in enumerate(s['panels']):
            o = D + f't18/th/{s["i"]}_{k}.png'
            r = p['rect']; ar = (r[2] - r[0]) / (r[3] - r[1])
            grab(p['camera'], mid, r, int(H * ar), H, o)
            ims.append(Image.open(o))
        im = Image.new('RGB', (W, H))
        x = 0
        for a in ims:
            im.paste(a, (x, 0)); x += a.width + 2
        im.save(out)
    else:
        r = s['rect_start_px']
        if s['aspect'] == '9:16':
            ar = (r[2] - r[0]) / (r[3] - r[1]); w = int(H * ar)
            grab(s['camera'], mid, r, w, H, out)
            a = Image.open(out); im = Image.new('RGB', (W, H)); im.paste(a, ((W - w) // 2, 0)); im.save(out)
        else:
            # interpolate rect at mid for moves
            e = s['rect_end_px']
            rm = [round((a + b) / 2) for a, b in zip(r, e)]
            grab(s['camera'], mid, rm, W, H, out)
    return s['i']


with ThreadPoolExecutor(12) as ex:
    list(ex.map(work, plan['shots']))
cols = 8
rows = (len(plan['shots']) + cols - 1) // cols
sheet = Image.new('RGB', (cols * W, rows * (H + 14)))
dr = ImageDraw.Draw(sheet)
for s in plan['shots']:
    i = s['i']; cx = (i % cols) * W; cy = (i // cols) * (H + 14)
    sheet.paste(Image.open(D + f't18/th/{i}.png'), (cx, cy + 14))
    dr.text((cx + 2, cy + 1), f'{i} {s["start"]:.1f}-{s["end"]:.1f} {s["camera"][:3]} {s.get("framing","")}', fill=(255, 255, 0))
sheet.save(D + '18-contact.jpg', quality=88)
print(sheet.size)
