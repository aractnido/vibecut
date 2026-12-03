import sys
from PIL import Image, ImageDraw, ImageFont
cam, t0, t1, step, x0, y0, x1, y1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), *map(int, sys.argv[5:9]), sys.argv[9]
ts = []; t = t0
while t <= t1 + 1e-6: ts.append(round(t, 2)); t += step
w = 400; h = int(w * (y1 - y0) / (x1 - x0)); cols = 6
rows = (len(ts) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * h), 'black'); d = ImageDraw.Draw(S)
f = ImageFont.truetype('arial.ttf', 22)
for i, t in enumerate(ts):
    try: im = Image.open(f"{cam}/{int(round(t*2)):04d}.jpg")
    except Exception: continue
    im = im.crop((x0//2, y0//2, x1//2, y1//2)).resize((w, h))
    S.paste(im, ((i % cols) * w, (i // cols) * h))
    d.text(((i % cols) * w + 5, (i // cols) * h + 3), f"{t}", fill='yellow', font=f)
    # grid every 200 raw px
    for gx in range((x0//200+1)*200, x1, 200):
        X = (i % cols) * w + int((gx - x0) * w / (x1 - x0)); d.line([(X, (i//cols)*h+h-12), (X, (i//cols)*h+h)], fill='cyan')
S.save(out, quality=85)
