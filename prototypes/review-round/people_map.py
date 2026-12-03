"""Where the people are in a song's finished no-lyrics video, over time: plumbing for any lyric layer, so whatever it draws
can sit in the free space of the shot and never on a face. Not tied to lyric lines (setup/tilt_room.py is; this is for
layers that draw other things or only some lines).
Samples the video 4 times a second (GPU decode, half size), YOLO11x-pose (GPU), and writes _derived/overnight/people_NN.json:
  {"fps": 4, "size": [2560, 1440], "cuts": [shot start times from the plan],
   "frames": [{"t", "people": [[x0, y0, x1, y1], ...], "heads": [[x0, y0, x1, y1], ...]}]}      (pixels of the 2560x1440 output)
  heads = a padded box around each detected face/head (nose, eyes, ears keypoints; else the top of the person box).
Helper for layers (import people_map as PM): PM.load(NN) -> object with
  .heads(t0, t1) / .people(t0, t1)  all boxes seen in [t0, t1]
  .free_box(t0, t1, w, h, prefer=(cx, cy), avoid="heads"|"people") -> (x0, y0) of a w x h box free the whole time, nearest to prefer, or None
  .cut_in(t0, t1) -> shot-cut times inside the interval (text should not straddle a cut unless it is placed for both shots)
Usage: <gpu python> setup/people_map.py NN [--video file]"""
import json, os, subprocess, sys
import numpy as np

R = os.environ.get("VIBECUT_SHOW_ROOT", os.environ.get("VIBECUT_SHOW_ROOT", ".")); OW, OH, SW, SH, FPS = 2560, 1440, 1280, 720, 4


class Map:
    def __init__(self, d):
        self.d = d; self.t = np.array([f["t"] for f in d["frames"]]); self.cuts = d["cuts"]

    def _sel(self, t0, t1, key):
        i0 = int(np.searchsorted(self.t, t0 - 0.13)); i1 = int(np.searchsorted(self.t, t1 + 0.13))
        return [b for f in self.d["frames"][i0:max(i1, i0 + 1)] for b in f[key]]

    def heads(self, t0, t1):
        return self._sel(t0, t1, "heads")

    def people(self, t0, t1):
        return self._sel(t0, t1, "people")

    def cut_in(self, t0, t1):
        return [c for c in self.cuts if t0 + 0.05 < c < t1 - 0.05]

    def free_box(self, t0, t1, w, h, prefer=None, avoid="heads", margin=40, step=40):
        boxes = self._sel(t0, t1, avoid); prefer = prefer or (OW / 2, OH * 0.25); best = None
        for y in range(margin, OH - margin - int(h) + 1, step):
            for x in range(margin, OW - margin - int(w) + 1, step):
                if any(x < b[2] and x + w > b[0] and y < b[3] and y + h > b[1] for b in boxes):
                    continue
                d = (x + w / 2 - prefer[0]) ** 2 + (y + h / 2 - prefer[1]) ** 2
                if best is None or d < best[0]:
                    best = (d, x, y)
        return (best[1], best[2]) if best else None


def load(n):
    return Map(json.load(open(os.path.join(R, "_derived", "overnight", f"people_{n}.json"), encoding="utf-8")))


if __name__ == "__main__":
    from ultralytics import YOLO
    n = sys.argv[1]
    title = os.path.basename(json.load(open(os.path.join(R, "_derived", "overnight", f"cams_{n}.json"), encoding="utf-8"))["audio"])[3:].rsplit(".", 1)[0]
    video = sys.argv[sys.argv.index("--video") + 1] if "--video" in sys.argv else os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-{title}.mp4")
    plan = json.load(open(os.path.join(R, "_derived", "check", "director", f"{n}-plan.json"), encoding="utf-8"))
    model = YOLO(os.path.join(R, "yolo11x-pose.pt")); sx, sy = OW / SW, OH / SH; out = []; fs = SW * SH * 3
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-i", video, "-vf", f"fps={FPS},scale={SW}:{SH}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=fs * 8)
    k = 0
    while True:
        bufs = []
        for _ in range(32):
            b = p.stdout.read(fs)
            if len(b) < fs:
                break
            bufs.append(np.frombuffer(b, np.uint8).reshape(SH, SW, 3))
        if not bufs:
            break
        for rs in model.predict(bufs, verbose=False, device=0, conf=0.25, imgsz=1280):
            ppl, heads = [], []
            kp = rs.keypoints.data.cpu().numpy() if rs.keypoints is not None else []
            for j, (x0, y0, x1, y1) in enumerate(rs.boxes.xyxy.cpu().numpy()):
                w, h = x1 - x0, y1 - y0
                if h < 30:
                    continue
                ppl.append([round(float(x0 * sx)), round(float(y0 * sy)), round(float(x1 * sx)), round(float(y1 * sy))])
                f = [q for q in (kp[j][:5] if len(kp) > j else []) if q[2] > 0.4]            # nose, eyes, ears
                if len(f) >= 2:
                    fx = [q[0] for q in f]; fy = [q[1] for q in f]; r = max(max(fx) - min(fx), 0.16 * w, 14) * 0.9
                    cx, cy = float(np.mean(fx)), float(np.mean(fy)); hb = [cx - r, cy - 1.2 * r, cx + r, cy + 1.3 * r]
                else:
                    hb = [x0 - 0.1 * w, y0 - 0.05 * h, x1 + 0.1 * w, y0 + min(0.35 * h, 0.9 * w)]
                heads.append([round(float(max(0, hb[0]) * sx)), round(float(max(0, hb[1]) * sy)), round(float(min(SW, hb[2]) * sx)), round(float(min(SH, hb[3]) * sy))])
            out.append(dict(t=round(k / FPS, 2), people=ppl, heads=heads)); k += 1
    p.wait()
    json.dump(dict(song=n, video=video, fps=FPS, size=[OW, OH], cuts=[round(s["start"], 3) for s in plan["shots"]], frames=out),
              open(os.path.join(R, "_derived", "overnight", f"people_{n}.json"), "w", encoding="utf-8"))
    print(f"{n}: {len(out)} samples, {sum(len(f['people']) for f in out)} person boxes")
