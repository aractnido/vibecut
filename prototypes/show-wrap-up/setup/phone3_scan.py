"""SELECT * FROM Phone3 WHERE moving AND smiling AND camera = Nikon (the band leader 2026-11-28, Creep).
GPU: NVDEC full Nikon file -> crop of Phone3's keyboard spot (static tripod; rect from the plan's PHONE3 shots) on CUDA, every
4th frame (~7.5/s): motion = mean |dY| of her body area vs the previous sample. CPU (named): MediaPipe FaceLandmarker on a
small face crop per sample: smile (mouthSmileL/R blendshapes), head pitch (looking down at the keys or up), eyes.
Out: _derived/check/creep_render/phone3/scan.json + ranked list."""
import json, os, subprocess, sys, math
import numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, r"$VIBECUT_REPO/scripts")
import stage_text as STX
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
D = r"$VIBECUT_SHOW_ROOT/_derived"; OUT = D + "/check/creep_render/phone3"
SRC = D + "/media/Nikon/15-Creep.mp4"; OFF = 1.106; W, H = 3840, 2160
fps = eval(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout.strip())
X0, Y0, CW, CH = 0, 678, 1114, 836                      # Phone3's spot (plan shots 4/16)
FX0, FY0, FW, FH = 0, 0, 560, 520                       # her head/shoulders inside that crop (generous: she moves)
STEP = 4
opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=D + "/models/face_landmarker.task"),
                                    output_face_blendshapes=True, output_facial_transformation_matrixes=True, num_faces=2,
                                    min_face_detection_confidence=0.3)
det = vision.FaceLandmarker.create_from_options(opts)
n = int(242 * fps)
rd = STX.NV12Reader(SRC, 0, n, W, H)
rows, prev = [], None
with torch.inference_mode():
    for k, nv in enumerate(rd):
        if k % STEP: continue
        t_song = k / fps + OFF
        y = nv[:H].float()
        uv = nv[H:].view(H // 2, W // 2, 2)
        cy = y[Y0:Y0 + CH, X0:X0 + CW]
        body = F.avg_pool2d(cy[None, None, :620, :520], 4)[0, 0]
        mot = float((body - prev).abs().mean()) if prev is not None else 0.0
        prev = body
        rgb = STX.nv12_to_rgb(torch.cat([y[Y0:Y0 + CH, X0:X0 + CW], uv[Y0 // 2:(Y0 + CH) // 2, X0 // 2:(X0 + CW) // 2].reshape(CH // 2, CW)], 0).to(torch.uint8), CW, CH, False)
        face = rgb[:, FY0:FY0 + FH, FX0:FX0 + FW]
        face = F.interpolate(face[None], scale_factor=2, mode="bicubic", align_corners=False)[0].clamp(0, 1)
        img = (face.permute(1, 2, 0) * 255).byte().cpu().numpy()
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)))
        rec = dict(t=round(t_song, 3), motion=round(mot, 3), face=False)
        if r.face_landmarks:
            # the face nearest her spot (leftmost large face)
            j = min(range(len(r.face_landmarks)), key=lambda i: np.mean([p.x for p in r.face_landmarks[i]]))
            bs = {c.category_name: c.score for c in r.face_blendshapes[j]}
            M = np.array(r.facial_transformation_matrixes[j])
            pitch = math.degrees(math.atan2(-M[1, 2], M[2, 2]))           # + = head up, - = down
            yaw = math.degrees(math.asin(max(-1, min(1, M[0, 2]))))
            rec.update(face=True, smile=round((bs["mouthSmileLeft"] + bs["mouthSmileRight"]) / 2, 3),
                       jaw=round(bs["jawOpen"], 3), pitch=round(pitch, 1), yaw=round(yaw, 1),
                       look_down=round((bs["eyeLookDownLeft"] + bs["eyeLookDownRight"]) / 2, 3))
        rows.append(rec)
        if len(rows) % 150 == 0:
            print(f"  {t_song:6.1f}s  samples {len(rows)}  faces {sum(r_['face'] for r_ in rows)}", flush=True)
json.dump(dict(src=SRC, offset=OFF, step=STEP, fps=fps, crop=[X0, Y0, CW, CH], rows=rows), open(OUT + "/scan.json", "w"), indent=0)
print("samples", len(rows), "with face", sum(r_["face"] for r_ in rows))
