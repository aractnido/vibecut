"""Publish the approved mixes: _derived\\final\\NN.wav -> archive Audio\\NN-Title.flac (24-bit, tagged), each FLAC decoded
and compared with its WAV before the WAV is deleted (The archive is the copy of record). Sidecars -> Audio\\Metadata."""
import json, os, shutil, subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor

FINAL = r"$VIBECUT_SHOW_ROOT\_derived\final"
OUT = r"$VIBECUT_ARCHIVE\Audio"
TITLES = {"01": "Summer Of 69", "02": "Hit Me With Your Best Shot", "03": "Just Like Heaven", "04": "When I Come Around",
          "05": "You Shook Me All Night Long", "06": "I Was Made For Lovin' You", "07": "Talk Dirty To Me",
          "08": "Fallen Angel", "09": "Sweet Caroline", "10": "You Give Love A Bad Name", "11": "We're Not Gonna Take It",
          "12": "Rock You Like A Hurricane", "13": "Separate Ways", "14": "Come As You Are", "15": "Creep",
          "16": "Don't Cry", "17": "Cum On Feel The Noize", "18": "Smells Like Teen Spirit", "19": "Home Sweet Home",
          "20": "Crazy Train", "21": "Zombie", "22": "Sweet Child O' Mine", "23": "Enter Sandman"}
os.makedirs(os.path.join(OUT, "Metadata"), exist_ok=True)


def pcm(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def one(num):
    src = os.path.join(FINAL, f"{num}.wav")
    dst = os.path.join(OUT, f"{num}-{TITLES[num]}.flac")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-c:a", "flac", "-sample_fmt", "s32", "-bits_per_raw_sample", "24",
                    "-compression_level", "8",
                    "-metadata", f"title={TITLES[num]}", "-metadata", "artist=the band",
                    "-metadata", "album=Live at the venue, City (2026-10-10)", "-metadata", f"track={int(num)}/23",
                    "-metadata", "date=2026", "-metadata", "comment=Room mics (GoPros, Nikon/Rode, phone); mixed by blind test",
                    dst], check=True)
    a, b = pcm(src), pcm(dst)
    err = float(np.max(np.abs(a[:len(b)] - b[:len(a)]))) if len(a) == len(b) else 1.0
    ok = len(a) == len(b) and err < 2e-6                     # 24-bit quantisation only
    if ok:
        shutil.copy2(os.path.join(FINAL, f"{num}.json"), os.path.join(OUT, "Metadata", f"{num}-{TITLES[num]}.json"))
        os.remove(src)
    return num, ok, err, os.path.getsize(dst)


with ThreadPoolExecutor(8) as pool:
    res = list(pool.map(one, sorted(TITLES)))
for num, ok, err, size in res:
    print(f"{num} {'OK ' if ok else 'BAD'} max diff {err:.2e}  {size / 1e6:6.1f} MB")
shutil.copy2(os.path.join(FINAL, "levels.csv"), os.path.join(OUT, "Metadata", "levels.csv"))
print("published", sum(r[1] for r in res), "of", len(res), "->", OUT)
