"""Creep: every camera through one palette and through two related palettes (magenta-leaning / gold-leaning)."""
src = open(r"_derived\check\creep_mock\mock_v2.py", encoding="utf-8").read()
exec(src[:src.index("# Phone1 close-up")])            # grading functions (GPU) from the v2 mock
def crop43(img, cx, cy=None, zoom=1.0):
    _, H, W = img.shape
    ch = H/zoom; cw = ch*4/3
    if cw > W: cw = W; ch = W*3/4
    cy = H/2 if cy is None else cy
    x0 = int(min(max(cx-cw/2,0),W-cw)); y0 = int(min(max(cy-ch/2,0),H-ch))
    return F.interpolate(img[:, y0:y0+int(ch), x0:x0+int(cw)][None], size=(1080,1440), mode="bilinear", antialias=True)[0]
ROSE = (1.0,0.62,0.55)                                  # magenta-leaning palette: rose highlights, deeper magenta shadows
MAG2 = (0.66,0.12,0.55)
GOLD2, UMBER = (1.0,0.86,0.36), (0.50,0.22,0.34)        # gold-leaning palette: yellow-gold highlights, warm umber-plum shadows
P = {"one palette (v2)":       lambda x: film2(split(x, MAGENTA, GOLD, 0.45)),
     "palette M (magenta-lean)": lambda x: film2(split(x, MAG2, ROSE, 0.50)),
     "palette Y (gold-lean)":    lambda x: film2(split(x, UMBER, GOLD2, 0.50))}
z = np.load(r"_derived\people\Phone1\15-Creep-02.npz"); i = int(np.argmax(z["box"][:,3]-z["box"][:,1]))
bx = z["box"][i]; sc = 3840/float(z["frame_w"]); ct = int(z["frame_idx"][i])/float(z["fps"])
CAMS = [("Nikon (wide)", grab(NIK, 62), 2600, None, 1.0),
        ("GoPro1", grab(r"_derived\corrected\GoPro1\15-Creep.mp4", 62), 1229, None, 1.0),
        ("GoPro2", grab(r"_derived\corrected\GoPro2\15-Creep.mp4", 62), 1075, None, 1.0),
        ("Phone1 (close)", grab(CLA, ct), (bx[0]+bx[2])/2*sc, (bx[1]*0.85+bx[3]*0.15)*sc, 2.2)]
TW, TH, RW = 640, 480, 853
font = ImageFont.truetype(r"C:\Windows\Fonts\bahnschrift.ttf", 22)
sheet = Image.new("RGB", (RW+3*TW, len(CAMS)*(TH+34)+40), (18,18,20)); d = ImageDraw.Draw(sheet)
for j, c in enumerate(["original"]+list(P)): d.text(((0 if j==0 else RW+(j-1)*TW)+10, 8), f"{chr(65+j)}  {c}", font=font, fill=(235,235,235))
for r, (name, img, cx, cy, zm) in enumerate(CAMS):
    y0 = 40+r*(TH+34)
    _, H, W = img.shape; ow = int(480*W/H) if W >= H else 853
    o = F.interpolate(img[None], size=(480, min(853, int(480*W/H))), mode="bilinear", antialias=True)[0]
    sheet.paste(Image.fromarray((o.permute(1,2,0)*255).byte().cpu().numpy()), (0, y0))
    c = crop43(img, cx, cy, zm)
    for j, fn in enumerate(P.values()):
        t = F.interpolate(fn(c)[None], size=(TH,TW), mode="bilinear", antialias=True)[0]
        sheet.paste(Image.fromarray((t.permute(1,2,0)*255).byte().cpu().numpy()), (RW+j*TW, y0))
    d.text((10, y0+TH+4), f"{r+1}  {name}", font=font, fill=(200,200,200))
sheet.save(r"_derived\check\creep_mock\creep_cameras.jpg", quality=92); print("ok")
