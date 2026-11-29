"""A watch video for the user to find moments: one region (e.g. one band member's spot) cropped from up to 3 cameras side by
side, with the SONG time burned in and the song's audio, so the times the user reads off it can go straight into a plan.
Each camera is cut with -ss at its own file time (song time - offset), so output time + start = song time exactly.
(An earlier version used -itsoffset + setpts=PTS-STARTPTS: its clock ran 1.12 s behind the song and every time the user
picked from it was off by that much.) The clock is VERIFIED at the end: frames of the output are correlated against the
first camera's source at the burned-in time and the measured offset is printed; it must be ~0.
GPU decode, AV1 NVENC.
Config (.json): {"start": 0, "end": 240, "audio": "...", "out": "...", "cameras": [{"name", "path", "offset", "crop": "w:h:x:y"}]}
Usage: python watch_video.py config.json"""
import json, os, subprocess, sys
import numpy as np
ROOT = os.environ.get("VIBECUT_SHOW_ROOT", os.getcwd()); P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
C = json.load(open(sys.argv[1], encoding="utf-8")); t0, t1 = float(C["start"]), float(C["end"]); cams = C["cameras"]
FONT = "C\\:/Windows/Fonts/bahnschrift.ttf"
cmd = ["ffmpeg", "-v", "error", "-y"]
for c in cams:
    cmd += ["-hwaccel", "cuda", "-ss", f"{max(0.0, t0 - float(c['offset'])):.4f}", "-t", f"{t1 - t0:.4f}", "-i", P(c["path"])]
cmd += ["-ss", f"{t0:.4f}", "-t", f"{t1 - t0:.4f}", "-i", P(C["audio"])]
fc = "".join(f"[{i}:v]crop={c['crop']},scale=960:720,setpts=PTS-STARTPTS,drawtext=fontfile='{FONT}':text='{c['name']}':x=16:y=670:fontsize=36:fontcolor=white[v{i}];"
             for i, c in enumerate(cams))
fc += "".join(f"[v{i}]" for i in range(len(cams))) + (f"hstack={len(cams)}" if len(cams) > 1 else "null")
fc += (f",format=yuv420p,drawtext=fontfile='{FONT}':text='%{{eif\\:floor((t+{t0})/60)\\:d}}\\:%{{eif\\:mod(floor(t+{t0}),60)\\:d\\:2}}.%{{eif\\:mod(floor((t+{t0})*100),100)\\:d\\:2}}'"
       f":x=20:y=20:fontsize=56:fontcolor=yellow:box=1:boxcolor=black@0.7[v]")
out = P(C["out"]); os.makedirs(os.path.dirname(out), exist_ok=True)
cmd += ["-filter_complex", fc, "-map", "[v]", "-map", f"{len(cams)}:a", "-c:v", "av1_nvenc", "-cq", "30", "-c:a", "aac", "-b:a", "160k", out]
subprocess.run(cmd, check=True)


def g(src, ss, vf):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.3f" % ss, "-i", src, "-frames:v", "1", "-vf", vf + ",scale=160:120,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).astype(float)


c0 = cams[0]; shifts = []
for q in (0.25, 0.5, 0.75):
    tt = t0 + (t1 - t0) * q; a = g(out, tt - t0, "crop=960:720:0:0")
    best = max((np.corrcoef(a, g(P(c0["path"]), tt - float(c0["offset"]) + d, f"crop={c0['crop']}"))[0, 1], d) for d in np.arange(-1.0, 1.01, 0.1))
    shifts.append(best[1])
print(f"-> {out}; clock check vs {c0['name']}: offsets {['%+.1f' % s for s in shifts]} s (must be ~0)")
