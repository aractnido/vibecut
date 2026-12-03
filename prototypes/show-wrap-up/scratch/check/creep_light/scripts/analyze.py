import json, numpy as np, colorsys, csv
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import median_filter, uniform_filter1d
O = r'$VIBECUT_SHOW_ROOT\_derived\check\creep_light'
FPS = 30000 / 1001
OFF = 1.106
nk = json.load(open(O + r'\nikon_samples.json'))
SECTIONS = [('Talk+intro', 0, 23.4), ('Verse 1', 23.4, 64.5), ('Chorus 1', 64.5, 85.4), ('Verse 2', 85.4, 127.8),
            ('Chorus 2', 127.8, 149.8), ('Bridge/scream', 149.8, 168.1), ('Outro whatever', 168.1, 199.8),
            ('Final quiet chorus', 199.8, 231.5), ('Ending', 231.5, 245)]


def section(t):
    for n, a, b in SECTIONS:
        if a <= t < b:
            return n
    return 'Ending'


CLASSES = [('red', 340, 15, (230, 40, 40)), ('amber', 15, 50, (240, 150, 40)), ('yellow-green', 50, 100, (180, 220, 40)),
           ('green', 100, 160, (40, 200, 80)), ('cyan', 160, 200, (40, 200, 210)), ('blue', 200, 250, (40, 90, 240)),
           ('violet', 250, 285, (130, 60, 230)), ('magenta', 285, 340, (220, 50, 190))]


def classify(b):
    if b['luma'] < 0.06:
        return 'dark'
    if b['sat'] < 0.25:
        return 'mixed/white'
    h = b['hue']
    for n, a, c, _ in CLASSES:
        if ((a <= h < c) if a < c else (h >= a or h < c)):
            return n


COL = {n: c for n, _, _, c in CLASSES}
COL['dark'] = (20, 20, 20)
COL['mixed/white'] = (200, 200, 200)


def circmean(h):
    return float(np.degrees(np.angle(np.mean(np.exp(1j * np.radians(h)))))) % 360


def natural(s):
    return s['hue'] < 50 or s['hue'] > 350


t = np.array([x['t_song'] for x in nk])
n = len(t)
cls_raw = [classify(x['bg']) for x in nk]
cls = list(cls_raw)
for i in range(1, n - 1):
    if cls_raw[i - 1] == cls_raw[i + 1] != cls_raw[i]:
        cls[i] = cls_raw[i - 1]
segs = []
s = 0
for i in range(1, n + 1):
    if i == n or cls[i] != cls[s]:
        segs.append((cls[s], t[s], t[i - 1] + 0.25))
        s = i
dt = 0.25
stats = {}
for c in set(cls):
    idx = [i for i in range(n) if cls[i] == c]
    durs = [b - a for (k, a, b) in segs if k == c]
    B = [nk[i]['bg'] for i in idx]
    sk = [nk[i]['skin'].get('the band leader') for i in idx]
    sk = [q for q in sk if q]
    stats[c] = dict(samples=len(idx), seconds=len(idx) * dt, pct=100 * len(idx) / n, segments=len(durs),
                    median_dwell=float(np.median(durs)), max_dwell=float(max(durs)),
                    luma=float(np.mean([b['luma'] for b in B])), sat=float(np.mean([b['sat'] for b in B])),
                    hue=circmean([b['hue'] for b in B]), warm=float(np.mean([b['warm'] for b in B])),
                    meanRGB=(np.mean([b['meanRGB'] for b in B], 0) * 255).round().astype(int).tolist(),
                    cct_median=float(np.median([b['cct'] for b in B])), duv_median=float(np.median([b['duv'] for b in B])),
                    bass_skin_hue=circmean([q['hue'] for q in sk]) if sk else None,
                    bass_skin_sat=float(np.mean([q['sat'] for q in sk])) if sk else None,
                    bass_skin_natural_pct=100 * float(np.mean([natural(q) for q in sk])) if sk else None)
sec = {}
for nme, a, b in SECTIONS:
    idx = [i for i in range(n) if a <= t[i] < b]
    if not idx:
        continue
    cc = {}
    for i in idx:
        cc[cls[i]] = cc.get(cls[i], 0) + 1
    B = [nk[i]['bg'] for i in idx]
    sk = [nk[i]['skin'].get('the band leader') for i in idx]
    sk = [q for q in sk if q]
    sec[nme] = dict(start=a, end=b, bg_luma=float(np.mean([x['luma'] for x in B])),
                    whole_luma=float(np.mean([nk[i]['whole_luma'] for i in idx])),
                    sat=float(np.mean([x['sat'] for x in B])), warm=float(np.mean([x['warm'] for x in B])),
                    classes={k: round(100 * v / len(idx), 1) for k, v in sorted(cc.items(), key=lambda kv: -kv[1])},
                    bass_skin_natural_pct=100 * float(np.mean([natural(q) for q in sk])) if sk else None,
                    bass_skin_luma=float(np.mean([q['luma'] for q in sk])) if sk else None,
                    clip=float(np.mean([nk[i]['clip_frac'] for i in idx])))
# ---- full rate
fr = np.array(json.load(open(O + r'\fullrate_Nikon.json'))['data'])
tf = np.arange(len(fr)) / FPS + OFF
bg = fr[:, 5:8]
Y = fr[:, 0]
jump = np.abs(np.diff(bg, axis=0)).max(1)
hh = np.array([colorsys.rgb_to_hsv(*x)[0] * 360 for x in np.clip(bg, 1e-4, 1)])
dh = np.abs((np.diff(hh) + 180) % 360 - 180) * FPS
dhs = uniform_filter1d(dh, int(FPS / 2))


def period(x):
    x = x - x.mean(0)
    ac = sum(np.correlate(x[:, c], x[:, c], 'full')[len(x) - 1:] for c in range(x.shape[1]))
    ac /= ac[0]
    z = int(np.argmax(ac < 0))
    if z == 0:
        return None, None
    k = z + int(np.argmax(ac[z:int(20 * FPS)]))
    return k / FPS, float(ac[k])


per = {}
for nme, a, b in SECTIONS:
    sl = slice(max(0, int((a - OFF) * FPS)), int((b - OFF) * FPS))
    p, r = period(bg[sl])
    per[nme] = dict(period_s=p, acf=r, hue_speed_deg_s_median=float(np.median(dh[sl])),
                    whole_luma_sd=float(Y[sl].std()))
p_all, r_all = period(bg)
med = median_filter(Y, size=int(FPS))
spk = Y - med
flash = spk > 0.04
ev = []
i = 0
while i < len(flash):
    if flash[i]:
        j = i
        while j < len(flash) and flash[j]:
            j += 1
        ev.append((round(float(tf[i]), 2), round(float((j - i) / FPS), 3), round(float(spk[i:j].max()), 3)))
        i = j
    else:
        i += 1
dark = Y < 0.12
dk = []
i = 0
while i < len(dark):
    if dark[i]:
        j = i
        while j < len(dark) and dark[j]:
            j += 1
        if (j - i) / FPS >= 0.5:
            dk.append((round(float(tf[i]), 2), round(float((j - i) / FPS), 2), round(float(Y[i:j].min()), 3)))
        i = j
    else:
        i += 1
# other cameras: fullrate whole-frame flashes too
camflash = {}
for c, off in [('GoPro1', 0.0), ('GoPro2', 1.12), ('Phone102', 48.942)]:
    f2 = np.array(json.load(open(O + rf'\fullrate_{c}.json'))['data'])
    fps2 = len(f2) / {'GoPro1': 240.98, 'GoPro2': 239.99, 'Phone102': 190.22}[c]
    y2 = f2[:, 0]
    m2 = median_filter(y2, size=int(fps2))
    camflash[c] = dict(n_spikes=int(np.sum(np.diff((y2 - m2 > 0.04).astype(int)) == 1)), luma_median=float(np.median(y2)),
                       luma_sd=float(y2.std()), fps=fps2)
cams = {}
for c in ['GoPro1', 'GoPro2', 'Phone101', 'Phone102']:
    r = json.load(open(O + rf'\samples_{c}.json'))
    r = [x for x in r if x['gen']]
    tc = np.array([x['t_song'] for x in r])
    ni = np.clip(np.round((tc - OFF) * 4).astype(int), 0, n - 1)
    ng = [nk[i]['gen'] for i in ni]
    w1 = np.array([x['gen']['warm'] for x in r]); w0 = np.array([g['warm'] for g in ng])
    s1 = np.array([x['gen']['sat'] for x in r]); s0 = np.array([g['sat'] for g in ng])
    l1 = np.array([x['gen']['luma'] for x in r]); l0 = np.array([g['luma'] for g in ng])
    h1 = np.array([x['gen']['hue'] for x in r]); h0 = np.array([g['hue'] for g in ng])
    dhh = (h1 - h0 + 180) % 360 - 180
    cc = {}
    for x in r:
        k = classify(x['gen']); cc[k] = cc.get(k, 0) + 1
    cams[c] = dict(span=[round(float(tc.min()), 1), round(float(tc.max()), 1)], n=len(r), warm=float(w1.mean()),
                   nikon_warm_same_t=float(w0.mean()), warm_corr=float(np.corrcoef(w1, w0)[0, 1]),
                   sat=float(s1.mean()), nikon_sat_same_t=float(s0.mean()), upper_luma=float(l1.mean()),
                   nikon_upper_luma_same_t=float(l0.mean()), hue_diff_median=float(np.median(dhh)),
                   hue_diff_abs_median=float(np.median(np.abs(dhh))),
                   clip=float(np.mean([x['clip_frac'] for x in r])),
                   classes={k: round(100 * v / len(r), 1) for k, v in sorted(cc.items(), key=lambda kv: -kv[1])},
                   whole_luma=float(np.mean([x['whole_luma'] for x in r])))
ng_all = [x['gen'] for x in nk]
cc = {}
for x in ng_all:
    k = classify(x); cc[k] = cc.get(k, 0) + 1
cams['Nikon'] = dict(span=[round(float(t.min()), 1), round(float(t.max()), 1)], n=n,
                     warm=float(np.mean([g['warm'] for g in ng_all])), sat=float(np.mean([g['sat'] for g in ng_all])),
                     upper_luma=float(np.mean([g['luma'] for g in ng_all])),
                     clip=float(np.mean([x['clip_frac'] for x in nk])),
                     classes={k: round(100 * v / n, 1) for k, v in sorted(cc.items(), key=lambda kv: -kv[1])},
                     whole_luma=float(np.mean([x['whole_luma'] for x in nk])))
skin = {}
for who in ['the band leader', 'the guitarist', 'Phone3']:
    sk = [x['skin'][who] for x in nk if who in x['skin']]
    skin[who] = dict(n=len(sk), natural_pct=100 * float(np.mean([natural(q) for q in sk])),
                     blue_violet_pct=100 * float(np.mean([200 <= q['hue'] < 300 for q in sk])),
                     magenta_pct=100 * float(np.mean([300 <= q['hue'] <= 350 for q in sk])),
                     luma=float(np.mean([q['luma'] for q in sk])), sat=float(np.mean([q['sat'] for q in sk])),
                     hue_when_natural=circmean([q['hue'] for q in sk if natural(q)]))
res = dict(states=stats, skin=skin, sections=sec, periods=per, period_all=[p_all, r_all],
           flashes=dict(threshold='whole-frame luma > 1 s running median + 0.04', n=len(ev), events=ev),
           camflash=camflash, dark=dict(threshold='whole-frame luma < 0.12 for >= 0.5 s', n=len(dk), events=dk),
           cuts=dict(max_frame_jump=float(jump.max()), p999=float(np.percentile(jump, 99.9))),
           hue_speed_deg_s=dict(median=float(np.median(dh)), p90_halfsec=float(np.percentile(dhs, 90))),
           whole_luma=dict(min=float(Y.min()), p5=float(np.percentile(Y, 5)), median=float(np.median(Y)),
                           p95=float(np.percentile(Y, 95)), max=float(Y.max())),
           cams=cams, segments=len(segs))
json.dump(res, open(O + r'\stats.json', 'w'), indent=1)
# ---- table
order = sorted(stats, key=lambda k: -stats[k]['pct'])
L = ['| state | % song | s | segments | median dwell s | max dwell s | bg luma | sat | mean hue | warm idx | mean RGB | the band leader face natural-hue % |',
     '|---|---|---|---|---|---|---|---|---|---|---|---|']
for k in order:
    q = stats[k]
    nat = '-' if q['bass_skin_natural_pct'] is None else str(round(q['bass_skin_natural_pct']))
    L.append(f"| {k} | {q['pct']:.1f} | {q['seconds']:.0f} | {q['segments']} | {q['median_dwell']:.2f} | {q['max_dwell']:.2f} | "
             f"{q['luma']:.3f} | {q['sat']:.2f} | {q['hue']:.0f} | {q['warm']:+.2f} | #{''.join('%02X' % v for v in q['meanRGB'])} | {nat} |")
open(O + r'\state_table.md', 'w').write('\n'.join(L) + '\n')
with open(O + r'\samples_nikon.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['t_song', 't_nikon_file', 'section', 'state', 'bg_luma', 'bg_hue', 'bg_sat', 'bg_warm', 'bg_cct', 'bg_duv',
                'whole_luma', 'bass_face_hue', 'bass_face_sat', 'bass_face_luma'])
    for i, x in enumerate(nk):
        b = x['bg']; d = x['skin'].get('the band leader')
        w.writerow([round(x['t_song'], 2), x['t_file'], section(x['t_song']), cls[i], round(b['luma'], 4), round(b['hue']),
                    round(b['sat'], 3), round(b['warm'], 3), round(b['cct']), round(b['duv'], 3), round(x['whole_luma'], 4)]
                   + ([round(d['hue']), round(d['sat'], 3), round(d['luma'], 3)] if d else ['', '', '']))
# ---- strip image
PX = 2; Wd = n * PX; LM = 190
rows = []


def norm(c, target=0.8):
    c = np.array(c, float); m = c.max()
    return (c / m * target * 255).clip(0, 255) if m > 1e-3 else c * 0


rows.append(('Nikon backdrop (x2.2)', [np.clip(np.array(x['bg']['meanRGB']) * 255 * 2.2, 0, 255) for x in nk], 34))
rows.append(('Nikon backdrop hue (norm.)', [norm(x['bg']['meanRGB']) for x in nk], 34))
rows.append(('Nikon state', [COL[c] for c in cls], 22))
rows.append(('the band leader face (x1.6)', [np.clip(np.array(x['skin']['the band leader']['meanRGB']) * 255 * 1.6, 0, 255) if 'the band leader' in x['skin'] else (0, 0, 0) for x in nk], 26))
for c in ['GoPro1', 'GoPro2', 'Phone101', 'Phone102']:
    r = json.load(open(O + rf'\samples_{c}.json'))
    arr = [(35, 35, 35)] * n
    for x in r:
        i = int(round((x['t_song'] - OFF) * 4))
        if 0 <= i < n and x['gen']:
            arr[i] = norm(x['gen']['meanRGB'])
    rows.append((f'{c} upper frame (norm.)', arr, 20))
GROUPS=[('blue/violet',range(13,19),(60,80,230)),('magenta/pink',range(19,23),(220,50,190)),('red/amber',[23,0,1,2,3],(240,90,30)),('green/cyan',range(6,13),(40,200,140))]
share=np.array([[sum(x['bg']['hist'][b] for b in g) for _,g,_ in GROUPS] for x in nk])
rows.append(('Nikon hue mix (stacked)',None,40))
res['hue_mix']={nme:{GROUPS[k][0]:round(100*float(share[[i for i in range(n) if a<=t[i]<b]][:,k].mean()),1) for k in range(4)} for nme,a,b in SECTIONS}
res['hue_mix']['whole']={GROUPS[k][0]:round(100*float(share[:,k].mean()),1) for k in range(4)}
res['warm_accent_gt30pct']=round(100*float(np.mean(share[:,1]+share[:,2]>0.3)),1)
json.dump(res, open(O + r'\stats.json', 'w'), indent=1)
top = 44
H = top + sum(h + 4 for _, _, h in rows) + 110 + 90
img = Image.new('RGB', (LM + Wd + 20, H), (14, 14, 14))
d = ImageDraw.Draw(img)
try:
    F = ImageFont.truetype('arial.ttf', 13); FB = ImageFont.truetype('arialbd.ttf', 16)
except Exception:
    F = FB = ImageFont.load_default()
d.text((10, 10), '15 Creep - stage light per sample (4/s), song time (Nikon file = song - 1.106 s). Orange tick = loudest scream 159.5-163.5; red ticks = flashes',
       fill=(230, 230, 230), font=FB)
y = top
for name, cols, h in rows:
    d.text((8, y + h // 2 - 7), name, fill=(200, 200, 200), font=F)
    if cols is None:
        for i in range(n):
            yy=y
            for k,(_,_,cc_) in enumerate(GROUPS):
                hk=share[i,k]*h; d.rectangle([LM+i*PX,int(yy),LM+i*PX+PX-1,int(yy+hk)],fill=cc_); yy+=hk
        y += h + 4; continue
    for i, c in enumerate(cols):
        d.rectangle([LM + i * PX, y, LM + i * PX + PX - 1, y + h], fill=tuple(int(v) for v in c))
    y += h + 4
ph = 110
d.text((8, y + 35), 'luma 0..0.35\nbackdrop (white)\nwhole frame (yellow)', fill=(200, 200, 200), font=F)
d.rectangle([LM, y, LM + Wd, y + ph], outline=(60, 60, 60))
for arr, col in [([x['bg']['luma'] for x in nk], (240, 240, 240)), ([x['whole_luma'] for x in nk], (240, 200, 60))]:
    pts = [(LM + i * PX, y + ph - min(v / 0.35, 1) * ph) for i, v in enumerate(arr)]
    d.line(pts, fill=col, width=1)
for e in ev:
    xx = LM + int((e[0] - OFF) * 4) * PX
    d.line([(xx, y), (xx, y + 10)], fill=(255, 70, 70), width=2)
y += ph + 6
for k, (nme, a, b) in enumerate(SECTIONS):
    x0 = LM + int(max(a - OFF, 0) * 4) * PX
    d.line([(x0, top - 4), (x0, y + (k % 2) * 16 + 2)], fill=(255, 255, 255), width=1)
    d.text((x0 + 3, y + (k % 2) * 16), nme, fill=(255, 255, 255), font=F)
for s_ in range(0, 245, 10):
    xx = LM + int((s_ - OFF) * 4) * PX
    if xx >= LM:
        d.line([(xx, y + 36), (xx, y + 42)], fill=(150, 150, 150))
        d.text((xx - 6, y + 44), str(s_), fill=(150, 150, 150), font=F)
xx = LM + int((159.5 - OFF) * 4) * PX; xx2 = LM + int((163.5 - OFF) * 4) * PX
d.rectangle([xx, top - 10, xx2, top - 3], fill=(255, 90, 0))
lx = LM
for k in ['blue', 'violet', 'magenta', 'red', 'amber', 'yellow-green', 'green', 'cyan', 'mixed/white']:
    d.rectangle([lx, H - 22, lx + 14, H - 8], fill=COL[k]); d.text((lx + 18, H - 22), k, fill=(220, 220, 220), font=F); lx += 110
img.save(O + r'\creep_light_timeline.png')
out = {k: v for k, v in res.items() if k not in ('flashes', 'dark', 'states')}
print(json.dumps(out, indent=1))
print('hue_mix',json.dumps(res['hue_mix'],indent=0),res['warm_accent_gt30pct'])
print('flashes', len(ev), ev[:40])
print('dark', dk)
print(open(O + r'\state_table.md').read())
