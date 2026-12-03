import json, sys
sys.path.insert(0, '$VIBECUT_SHOW_ROOT/_derived/check/director/13_frames/cut3')
from g import grab, D
from PIL import Image, ImageDraw
T = json.load(open('$VIBECUT_SHOW_ROOT/metadata/timing/13.json', encoding='utf-8'))
L = [l for l in T['lines'] if l.get('words')]
C = [(0, 700, 520, 1220), (1230, 620, 1750, 1140), (2300, 680, 2900, 1280)]
cell = 230; per = 24
for pg in range(0, len(L), per):
    ss = L[pg:pg + per]; cols = 4; rows = (len(ss) + cols - 1) // cols
    sh = Image.new('RGB', (cols * 3 * cell + (cols - 1) * 10, rows * cell), (0, 0, 0))
    for k, l in enumerate(ss):
        w = l['words']; t = (w[0]['start'] + w[-1]['end']) / 2
        if w[-1]['end'] - w[0]['start'] < 0.5: t = w[0]['start'] + 0.15
        for j, r in enumerate(C):
            im = grab('Nikon', round(t, 2), list(r), cell).resize((cell, cell))
            x = (k % cols) * (3 * cell + 10) + j * cell; y = (k // cols) * cell
            sh.paste(im, (x, y))
        ImageDraw.Draw(sh).text(((k % cols) * (3 * cell + 10) + 4, (k // cols) * cell + 14), f"row {l['row']} t={t:.2f}", fill=(0, 255, 0))
    sh.save(f'{D}/sing_{pg // per}.jpg', quality=88)
