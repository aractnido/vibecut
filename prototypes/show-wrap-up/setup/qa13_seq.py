"""Song 13: frame sequences from the FINISHED lyrics video around the moments that must be right (a chorus pair lighting, the bulbs
blowing and the flip, the spark and the return), plus a close view of the sparking bulb. Usage: py setup/qa13_seq.py [video]"""
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont
R = "$VIBECUT_SHOW_ROOT"; V = sys.argv[1] if len(sys.argv) > 1 else R + "/_derived/ReviewCine/13-Separate Ways.lyrics.mp4"; O = R + "/_derived/check/own/13/"
f = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)


def sheet(times, name, vf="crop=2560:1000:0:0,scale=640:250", tw=640, th=250, cols=4):
    sh = Image.new("RGB", (cols * tw, ((len(times) + cols - 1) // cols) * th)); d = ImageDraw.Draw(sh)
    for i, t in enumerate(times):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", V, "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(raw) == tw * th * 3:
            sh.paste(Image.frombuffer("RGB", (tw, th), raw), ((i % cols) * tw, (i // cols) * th))
        d.text(((i % cols) * tw + 5, (i // cols) * th + 3), f"{i + 1}  {t:.2f}", font=f, fill=(255, 230, 0))
    sh.save(O + name, quality=88)


sheet([79.45, 79.75, 80.05, 80.3, 81.6, 82.0, 82.6, 83.3, 198.0, 198.4, 198.9, 199.2, 199.4, 199.5, 199.65, 200.2, 253.3, 254.2, 255.0, 256.0, 256.6, 256.9, 257.2, 258.2], "qa_final_seq.jpg")
sheet([253.2, 253.35, 253.5, 254.15, 254.3, 254.9, 255.1, 255.7, 256.0, 256.3, 256.6, 256.8], "qa_final_spark.jpg", vf="crop=1100:430:0:120,scale=640:250")
print("ok")
