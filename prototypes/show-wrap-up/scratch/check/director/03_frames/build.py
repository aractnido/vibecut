import json, math, statistics, re
import dtool
import plan_final as P
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor

ROOT = r'$VIBECUT_SHOW_ROOT'
src = open(dtool.OUT + '/plan_final.py', encoding='utf8').read()
import importlib
importlib.reload(P)

dyn = json.load(open(ROOT + r'\metadata\dynamics\03.json', encoding='utf8'))
bars = dyn['bars']
inten = dyn['bar_intensity']
beats = dyn['beats']


def intensity(a, b):
    tot = 0
    w = 0
    for i, t in enumerate(bars):
        t1 = bars[i + 1] if i + 1 < len(bars) else dyn['duration']
        ov = max(0, min(b, t1) - max(a, t))
        tot += ov * inten[i]
        w += ov
    if a < bars[0]:
        ov = min(b, bars[0]) - a
        tot += ov * inten[0]
        w += ov
    return round(tot / w, 3) if w else None


def grid(t):
    if t <= 0:
        return 'start'
    for i, b in enumerate(bars):
        if abs(b - t) < 0.02:
            return 'bar %d downbeat' % i
    for b in beats:
        if abs(b - t) < 0.02:
            bi = max(i for i, x in enumerate(bars) if x <= b + 0.02)
            n = round((b - bars[bi]) / ((bars[bi + 1] - bars[bi]) / 4)) + 1
            return 'bar %d beat %d' % (bi, n)
    return 'vocal entry (off the grid)'


shots = []
S = P.S
for i, s in enumerate(S):
    start, cam, subj, vis, framing, c0, c1, asp, flash, special, section, why = s
    end = S[i + 1][0] if i + 1 < len(S) else P.END
    dur = end - start
    r0 = P.rect(c0, asp)
    r1 = P.rect(c1, asp)
    rate = math.log(c0[2] / c1[2]) / dur
    drift = math.hypot(c1[0] - c0[0], c1[1] - c0[1])
    if drift > 100:
        move = 'drift %d px (%d px/s)' % (drift, drift / dur) + (' + servo push' if rate > 0.004 else ' + servo pull' if rate < -0.004 else ', constant size')
    elif rate > 0.004:
        move = 'servo push in'
    elif rate < -0.004:
        move = 'servo pull out'
    else:
        move = 'static hold (handheld drift only)'
    outw = 1440 if asp == '4:3' else 1920
    shots.append({
        'i': i, 'start': round(start, 3), 'end': round(end, 3), 'dur': round(dur, 3),
        'start_frame': round(start * 30), 'end_frame': round(end * 30),
        'camera': cam, 'subject': subj, 'roles_visible': vis.split('+'), 'framing': framing, 'aspect': asp,
        'rect_start_px': r0, 'rect_end_px': r1,
        'move': move, 'rate_log_per_s': round(rate, 4),
        'upscale_max': round(outw / min(c0[2], c1[2]), 2),
        'cut': 'plain (hard)', 'cut_on': grid(start), 'flash_frames': flash, 'special': special,
        'thumb_t': round((max(start, 0.3) + end) / 2, 3),
        'section': section, 'intensity': intensity(start, end), 'why': why,
    })

# checks
for a, b in zip(shots, shots[1:]):
    assert abs(a['end'] - b['start']) < 1e-9
assert shots[0]['start'] == 0 and shots[-1]['end'] == 210.3
for s in shots:
    w = s['rect_start_px'][2] - s['rect_start_px'][0]
    h = s['rect_start_px'][3] - s['rect_start_px'][1]
    ar = 4 / 3 if s['aspect'] == '4:3' else 16 / 9
    assert abs(w / h - ar) < 0.01, (s['i'], w, h)
    for r in (s['rect_start_px'], s['rect_end_px']):
        assert r[0] >= 0 and r[1] >= 0 and r[2] <= 3840 and r[3] <= 2160
    assert abs(s['rate_log_per_s']) <= 0.05, (s['i'], s['rate_log_per_s'])
    assert s['upscale_max'] <= 4.01, (s['i'], s['upscale_max'])
    assert not (s['camera'] == 'GoPro2' and s['start'] < 0.3)
    assert s['dur'] >= 1.1
txt = json.dumps(shots)
for name in ('the band leader', 'the guitarist', 'Phone3', 'the drummer'):
    assert name.lower() not in txt.lower(), name

durs = [s['dur'] for s in shots]
roles = ['keys', 'guitar', 'drums', 'bass']
prim = {r: 0.0 for r in roles}
visb = {r: 0.0 for r in roles}
for s in shots:
    subj = roles if s['subject'] == 'band' else s['subject'].split('+')
    for r in roles:
        if r in s['roles_visible']:
            visb[r] += s['dur']
        if r in subj and r in s['roles_visible']:
            prim[r] += s['dur']
plan = {
    'song': '03', 'title': 'Just Like Heaven', 'fps': 30, 'n_shots': len(shots),
    'median_shot_s': round(statistics.median(durs), 3), 'mean_shot_s': round(sum(durs) / len(durs), 3),
    'sources': {
        'GoPro1': '_derived/media/GoPro1/03-Just Like Heaven.mp4 (raw 3840x2160, 29.97 fps), file t = song',
        'GoPro2': '_derived/media/GoPro2/03-Just Like Heaven.mp4 (raw 3840x2160, 29.97 fps), file t = song - 0.3',
    },
    'rect_format': 'source pixels [x0, y0, x1, y1] of a crop with the shot\'s "aspect" (4:3 or 16:9); the rect moves from rect_start_px to rect_end_px over the shot: centre linear, width in log space (constant servo rate)',
    'aspect_plan': '4:3 for 0-137.71; 16:9 for 137.71-171.36 (from "strange as angels" through the instrumental); 4:3 for 171.36-210.3. Both switches are hard cuts with a camera and subject change.',
    'look_notes': '1987 video look (VHS texture, ~16 new frames/s judder, handheld drift, dust, no colour grade) is the renderer\'s; crops go up to 4x upscale (upscale_max per shot, vs 1440x1080 or 1920x1080).',
    'grammar': 'hard cuts only, on the beat grid (cut_on) or a vocal entry; flash_frames on the 4 biggest hits (15.21, 79.8, 137.71, 165.85); no dissolves; fade_out 208.0-210.3 on the last shot.',
    'seconds_per_role_as_subject': {r: round(prim[r], 1) for r in roles},
    'seconds_per_role_visible': {r: round(visb[r], 1) for r in roles},
    'roles_note': 'subject "band" counts for every role visible in that wide; two-shots count for both roles.',
    'shots': shots,
}
json.dump(plan, open(ROOT + r'\_derived\check\director\03-plan.json', 'w', encoding='utf8'), indent=1, ensure_ascii=False)

# contact sheet
font = ImageFont.truetype('arialbd.ttf', 17)
small = ImageFont.truetype('arial.ttf', 13)
CW, CH = 360, 270


def thumb(s):
    u = (s['thumb_t'] - s['start']) / s['dur']
    c0 = S[s['i']][5]
    c1 = S[s['i']][6]
    r = P.rect(P.interp(c0, c1, u), s['aspect'])
    h = CH if s['aspect'] == '4:3' else round(CW * 9 / 16 / 2) * 2
    return dtool.grab(s['camera'], s['thumb_t'], r, CW, h)


with ThreadPoolExecutor(8) as ex:
    files = list(ex.map(thumb, shots))
cols = 8
rows = (len(shots) + cols - 1) // cols
sheet = Image.new('RGB', (cols * CW, rows * (CH + 40)), (0, 0, 0))
d = ImageDraw.Draw(sheet)
for s, f in zip(shots, files):
    im = Image.open(f)
    x = (s['i'] % cols) * CW
    y = (s['i'] // cols) * (CH + 40)
    sheet.paste(im, (x, y + 40 + (CH - im.height) // 2))
    m, sec = divmod(s['start'], 60)
    d.text((x + 4, y + 2), '%d  %d:%05.2f  %.1fs  %s' % (s['i'], m, sec, s['dur'], s['aspect']), fill=(255, 255, 0), font=font)
    d.text((x + 4, y + 23), '%s  %s%s' % (s['camera'], s['framing'][:30], '  FLASH' if s['flash_frames'] else ''), fill=(220, 220, 220), font=small)
sheet.save(ROOT + r'\_derived\check\director\03-contact.jpg', quality=88)
print(sheet.size, len(shots), plan['median_shot_s'], plan['mean_shot_s'], min(durs), max(durs))
print('subject', plan['seconds_per_role_as_subject'])
print('visible', plan['seconds_per_role_visible'])
print('cams', {c: round(sum(s['dur'] for s in shots if s['camera'] == c), 1) for c in ('GoPro1', 'GoPro2')})
for s in shots:
    print(s['i'], s['start'], s['end'], s['camera'], s['aspect'], s['subject'], s['framing'], s['move'], s['rate_log_per_s'], s['upscale_max'], s['cut_on'], s['intensity'])
