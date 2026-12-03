"""Song 13: a test clip of the light string on ONE camera's WHOLE picture, with no cut, no push and no crop (band leader 12-03: "render
03:03 in gopro1 for 5 seconds, full frame, i want to see if it is just the zoom"). The camera's media file is decoded on the GPU, scaled to
2560x1440, and the song's layer draws on it with a made-up geometry entry (the whole picture, locked off). Colours are the camera's own
(no match to the Nikon). Usage: <gpu python> setup/string_clip_fullframe.py <song seconds> <duration> [GoPro1|Nikon]  -> _derived/check/own/13/"""
import importlib.util, json, subprocess, sys
import numpy as np, torch
R = "$VIBECUT_SHOW_ROOT"; t0, dur = float(sys.argv[1]), float(sys.argv[2]); cam = sys.argv[3] if len(sys.argv) > 3 else "GoPro1"
SRC = {"GoPro1": (R + "/_derived/media/GoPro1/13-Separate Ways.mp4", 0.2, 3342, 1880), "Nikon": (R + "/_derived/media/Nikon/13-Separate Ways.mp4", 4.617, 3840, 2160)}[cam]
sp = importlib.util.spec_from_file_location("layer_13", R + "/setup/layers/layer_13.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L = m.Layer("13"); W, H = m.W, m.H
n0 = int(round(t0 * 30)); n = int(round(dur * 30)); SHOT = 9000
for i in range(n0, n0 + n):
    L.frames[i - L.f0] = [[cam, 0.0, 0.0, float(SRC[2]), float(SRC[3]), 0, 0, W, H, SHOT]]
L.shot_t0[SHOT] = t0; L.ash_ref[SHOT] = [float(SRC[2]), float(SRC[3]), W / SRC[2], 0.0, 0.0]
audio = json.load(open(R + "/_derived/overnight/cams_13.json", encoding="utf-8"))["audio"]; out = R + f"/_derived/check/own/13/full_{cam.lower()}_{t0:.0f}.mp4"
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t0 + SRC[1]:.3f}", "-t", f"{dur + 0.5:.3f}", "-i", SRC[0], "-vf", f"fps=30,scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", audio,
                        "-map", "0:v", "-map", "1:a", "-c:v", "av1_nvenc", "-cq", "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", out], stdin=subprocess.PIPE)
with torch.inference_mode():
    for i in range(n):
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        x = torch.frombuffer(bytearray(b), dtype=torch.uint8).view(H, W, 3).to("cuda").permute(2, 0, 1).float() / 255
        y = L.apply(x, (n0 + i) / 30); enc.stdin.write((y.clamp(0, 1) * 255).byte().permute(1, 2, 0).contiguous().cpu().numpy().tobytes())
enc.stdin.close(); enc.wait(); dec.kill(); print("ok", out, i + 1, "frames")
