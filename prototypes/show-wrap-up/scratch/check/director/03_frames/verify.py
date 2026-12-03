import sys, importlib
import dtool
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
P = importlib.import_module(sys.argv[1])
font = ImageFont.truetype('arial.ttf', 15)
per = int(sys.argv[2])
sel = [int(x) for x in sys.argv[3:]] if len(sys.argv) > 3 else list(range(len(P.S)))
jobs = []
for i in sel:
    s = P.S[i]
    e = P.S[i + 1][0] if i + 1 < len(P.S) else P.END
    t0 = max(s[0], 0.3 if s[1] == 'GoPro2' else 0)
    for u, t in [(0.02, t0 + 0.05), (0.5, (t0 + e) / 2), (0.98, e - 0.07)]:
        jobs.append((i, s, t, P.rect(P.interp(s[4], s[5], u), s[6])))


def g(j):
    i, s, t, r = j
    h = 300 if s[6] == '4:3' else 224
    return dtool.grab(s[1], round(t, 2), r, 400, h)


with ThreadPoolExecutor(8) as ex:
    files = list(ex.map(g, jobs))
for k in range(0, len(sel), per):
    chunk = sel[k:k + per]
    Sx = Image.new('RGB', (2 * (3 * 400 + 10), ((len(chunk) + 1) // 2) * 322), 'black')
    d = ImageDraw.Draw(Sx)
    for n, i in enumerate(chunk):
        for c in range(3):
            j = jobs[(k + n) * 3 + c]
            im = Image.open(files[(k + n) * 3 + c])
            x = (n % 2) * 1210 + c * 400
            y = (n // 2) * 322
            Sx.paste(im, (x, y + 20))
            if c == 0:
                d.text((x + 3, y + 2), '#%d %.2f %s %s %s' % (i, j[1][0], j[1][1], j[1][3], j[1][6]), fill='yellow', font=font)
            else:
                d.text((x + 3, y + 2), 't=%.2f' % j[2], fill='white', font=font)
    out = '%s/verify_%02d.jpg' % (dtool.OUT, chunk[0])
    Sx.save(out, quality=88)
    print(out)
