import json, glob, numpy as np
from PIL import Image
from ultralytics import YOLO
m = YOLO("$VIBECUT_SHOW_ROOT/yolo11x-pose.pt")
X0, Y0, X1, Y1 = 1300, 800, 2700, 1500   # raw px crop
res = []
files = sorted(glob.glob("f2/*.jpg"))
for f in files:
    n = int(f[-8:-4]); im = Image.open(f).crop((X0//2, Y0//2, X1//2, Y1//2)).resize(((X1-X0), (Y1-Y0)))
    r = m.predict(np.array(im)[:, :, ::-1], classes=[0], conf=0.3, verbose=False, device=0, imgsz=1408)[0]
    bx = [[round(v) for v in [b[0]+X0, b[1]+Y0, b[2]+X0, b[3]+Y0]] + [round(c, 2)] for b, c in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist())]
    res.append({"t": n/2, "boxes": bx})
json.dump(res, open("boxes_g2stage.json", "w")); print(len(res))
