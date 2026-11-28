"""Find a band member's good moments on a static camera: SELECT moments WHERE smiling (or moving) AND looking up, not
down at the instrument. Use it to give band members short cutaways in a lead-singer song.
GPU: NVDEC of the whole clip, the member's spot cropped on CUDA every --step frames (~7.5/s at step 4); motion = mean
|dY| of the body area vs the previous sample. CPU (named, small): MediaPipe FaceLandmarker on an upscaled face crop per
sample: smile (mouthSmileLeft/Right blendshapes), head pitch, eyes looking down.
Then: runs of >= 3 samples with smile >= 0.15, ranked by smile x duration, with pitch / look-down / motion per run.
Always confirm on a frame sheet with the user: "looking at the keys" fools a smile score, and a sheet beats a number.
Placement rules that came from the user (see SKILL.md): never on a line sung to the beloved, brief like a crowd cutaway,
not over the lead's key moments.
Model: face_landmarker.task (https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)
Usage: python face_moments.py <clip> <offset_s song->file> <x,y,w,h member spot, source px> <out_dir>
       [--face x,y,w,h inside the spot (default: top-left 560x520)] [--step 4] [--model face_landmarker.task]"""
import argparse, json, math, os, subprocess, sys
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_text as STX
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
ap = argparse.ArgumentParser()
ap.add_argument("clip"); ap.add_argument("offset", type=float); ap.add_argument("spot"); ap.add_argument("out_dir")
ap.add_argument("--face", default="0,0,560,520"); ap.add_argument("--step", type=int, default=4)
ap.add_argument("--model", default="face_landmarker.task")
a = ap.parse_args()
r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,color_range:format=duration",
                    "-of", "default=nw=1", a.clip], capture_output=True, text=True).stdout
d = dict(l.split("=", 1) for l in r.strip().splitlines() if "=" in l)
W, H = int(d["width"]), int(d["height"]); nn_, dd_ = d["r_frame_rate"].split("/"); fps = float(nn_) / float(dd_)
full = d.get("color_range") in ("pc", "full")
X0, Y0, CW, CH = [int(v) for v in a.spot.split(",")]; CW -= CW % 2; CH -= CH % 2; X0 -= X0 % 2; Y0 -= Y0 % 2
FX0, FY0, FW, FH = [int(v) for v in a.face.split(",")]
det = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
    base_options=mpt.BaseOptions(model_asset_path=a.model), output_face_blendshapes=True,
    output_facial_transformation_matrixes=True, num_faces=2, min_face_detection_confidence=0.3))
rd = STX.NV12Reader(a.clip, 0, int(float(d["duration"]) * fps), W, H)
rows, prev = [], None
with torch.inference_mode():
    for k, nv in enumerate(rd):
        if k % a.step:
            continue
        y = nv[:H]; uv = nv[H:].view(H // 2, W // 2, 2)
        cy = y[Y0:Y0 + CH, X0:X0 + CW].float()
        body = F.avg_pool2d(cy[None, None, :min(620, CH), :min(520, CW)], 4)[0, 0]
        mot = float((body - prev).abs().mean()) if prev is not None else 0.0
        prev = body
        crop = torch.cat([y[Y0:Y0 + CH, X0:X0 + CW], uv[Y0 // 2:(Y0 + CH) // 2, X0 // 2:(X0 + CW) // 2].reshape(CH // 2, CW)], 0)
        rgb = STX.nv12_to_rgb(crop.contiguous(), CW, CH, full)[:, FY0:FY0 + FH, FX0:FX0 + FW]
        img = (F.interpolate(rgb[None], scale_factor=2, mode="bicubic", align_corners=False)[0].clamp(0, 1).permute(1, 2, 0) * 255).byte().cpu().numpy()
        res = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
        rec = dict(t=round(k / fps + a.offset, 3), motion=round(mot, 3), face=False)
        if res.face_landmarks:
            j = min(range(len(res.face_landmarks)), key=lambda i: np.mean([p.x for p in res.face_landmarks[i]]))
            bs = {c.category_name: c.score for c in res.face_blendshapes[j]}
            M = np.array(res.facial_transformation_matrixes[j])
            rec.update(face=True, smile=round((bs["mouthSmileLeft"] + bs["mouthSmileRight"]) / 2, 3),
                       pitch=round(math.degrees(math.atan2(-M[1, 2], M[2, 2])), 1),
                       look_down=round((bs["eyeLookDownLeft"] + bs["eyeLookDownRight"]) / 2, 3))
        rows.append(rec)
        if len(rows) % 300 == 0:
            print(f"  {rec['t']:6.1f}s  samples {len(rows)}", flush=True)
os.makedirs(a.out_dir, exist_ok=True)
json.dump(dict(clip=a.clip, offset=a.offset, step=a.step, fps=fps, spot=[X0, Y0, CW, CH], rows=rows), open(os.path.join(a.out_dir, "scan.json"), "w"), indent=0)
runs, cur = [], []
for r_ in rows + [dict(face=False)]:
    if r_["face"] and r_["smile"] >= 0.15:
        cur.append(r_)
    else:
        if len(cur) >= 3:
            runs.append(cur)
        cur = []
out = [dict(t0=c[0]["t"], t1=c[-1]["t"], smile=round(float(np.mean([x["smile"] for x in c])), 2), peak=max(x["smile"] for x in c),
            pitch=round(float(np.mean([x["pitch"] for x in c])), 1), down=round(float(np.mean([x["look_down"] for x in c])), 2),
            motion=round(float(np.mean([x["motion"] for x in c])), 1)) for c in runs]
out.sort(key=lambda o: -(o["smile"] * min(o["t1"] - o["t0"] + a.step / fps, 2)))
json.dump(out, open(os.path.join(a.out_dir, "smile_runs.json"), "w"), indent=0)
print(f"{len(rows)} samples, {sum(r_['face'] for r_ in rows)} with a face; {len(out)} smile runs (top 10):")
for o in out[:10]:
    print(f"  {int(o['t0'] // 60)}:{o['t0'] % 60:05.2f}-{o['t1'] % 60:05.2f} smile {o['smile']:.2f} pitch {o['pitch']:5.1f} down {o['down']:.2f} motion {o['motion']:.1f}")
