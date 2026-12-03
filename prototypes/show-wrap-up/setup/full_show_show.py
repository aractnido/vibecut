"""The full show of the venue: opening card + the 23 published songs + closing card, for both versions.
(the band leader 12-01: "create the full show ... and the youtube.txt"; cards: setup/fullshow_cards.py).
Picture: the published files joined by STREAM COPY (no re-encode; checked first that every part has the same codec,
size, frame rate and pixel format). Sound: each part's own track decoded and cut/padded to exactly its picture length
(frames / 30), joined, and encoded once (AAC 256k), so there is no drift and no encoder gap at the joins.
Sources: the local copy when its size equals the published file's (they were delivered from it with a SHA-1 check),
else the copy made from The archive into _derived/fullshow/src (SHA-1 checked at copy time).
Out: _derived/fullshow/<kind>/00-Full Show.mp4 + youtube.txt (title, one-line description, made-with line, chapters).
Parts in 10-bit (old pipeline: 01, 02, 09, 12 no-lyrics) are converted once to 8-bit 4:2:0 like the other 19 (GPU decode,
scale_cuda, av1_nvenc cq 20) by "to8": one stream cannot switch bit depth.
Usage: py setup/full_show_show.py probe | to8 | build nolyrics|lyrics"""
import glob, json, os, subprocess, sys

R = r"$VIBECUT_SHOW_ROOT"; D = os.path.join(R, "_derived"); FS = os.path.join(D, "fullshow")
B = r"$VIBECUT_ARCHIVE"
KINDS = {"nolyrics": ("Videos", "ReviewCine-nolyrics", ".mp4"), "lyrics": ("Videos.WithLyrics", "ReviewCine", ".lyrics.mp4")}


def sources(kind):
    sub, loc, suf = KINDS[kind]; out = []
    for f in sorted(g for g in glob.glob(os.path.join(B, sub, "[0-2][0-9]-*.mp4")) if not os.path.basename(g).startswith("00-")):   # 00- = the full shows          # listing only: nothing is read from The archive
        n = os.path.basename(f)[:2]; sz = os.path.getsize(f); title = os.path.basename(f)[3:-4]
        c = [p for p in glob.glob(os.path.join(D, loc, n + "-*" + suf)) if os.path.getsize(p) == sz and (kind == "lyrics" or p.count(".") == 1)]
        c += [p for p in [os.path.join(FS, "src", sub, os.path.basename(f)), os.path.join(FS, "8bit", sub, os.path.basename(f))]
              if os.path.exists(p) and os.path.getsize(p) == sz]                  # 8bit: the old pipeline's 10-bit songs, converted and (12-01) published as 8-bit
        if not c:
            raise SystemExit(f"no local copy with the published size for {kind} {n}")
        out.append((n, title, c[0]))
    assert [n for n, _, _ in out] == [f"{k:02d}" for k in range(1, 24)], "not 23 songs"
    return out


def probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-show_entries",
                                   "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,nb_read_packets,sample_rate,channels,time_base",
                                   "-of", "json", p], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next(s for s in j["streams"] if s["codec_type"] == "audio")
    return dict(v=(v["codec_name"], v["width"], v["height"], v["r_frame_rate"], v["pix_fmt"]), frames=int(v["nb_read_packets"]),
                a=(a["codec_name"], a["sample_rate"], a["channels"]))


def parts(kind):
    if kind == "lyrics_creepnl":                                     # band leader 12-01: the lyrics show with Creep (15) without lyrics
        S = [x if x[0] != "15" else next(y for y in sources("nolyrics") if y[0] == "15") for x in sources("lyrics")]
    else:
        S = sources(kind)
    return [("in", "Intro", os.path.join(FS, "intro.mp4"))] + S + [("out", "Outro", os.path.join(FS, "outro.mp4"))]


if sys.argv[1] == "probe":
    for kind in KINDS:
        P = [(n, t, p, probe(p)) for n, t, p in parts(kind)]; fmts = {}
        for n, t, p, q in P:
            fmts.setdefault(q["v"], []).append(n)
        print(kind, "video formats:", {str(k): v for k, v in fmts.items()}, "| audio:", sorted({str(q["a"]) for *_, q in P}), "| frames", sum(q["frames"] for *_, q in P), flush=True)
    sys.exit(0)

if sys.argv[1] == "to8":
    for kind in KINDS:
        sub = KINDS[kind][0]
        for n, t, p in sources(kind):
            if probe(p)["v"][4] != "yuv420p10le":      # (done 12-01: the 8-bit files are now the published ones; the 10-bit ones are in <sub>/10-bit)
                continue
            o = os.path.join(FS, "8bit", sub, os.path.basename(glob.glob(os.path.join(B, sub, n + "-*.mp4"))[0])); os.makedirs(os.path.dirname(o), exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-stats", "-hwaccel", "cuda", "-hwaccel_output_format", "cuda", "-i", p,
                            "-vf", "scale_cuda=format=nv12", "-c:v", "av1_nvenc", "-preset", "p7", "-rc", "vbr", "-cq", "20", "-b:v", "0",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy", o], check=True)
            a, b = probe(p), probe(o); print("8-bit", kind, n, a["frames"], "->", b["frames"], b["v"][4], flush=True); assert a["frames"] == b["frames"]
    sys.exit(0)

kind = sys.argv[2]; out_dir = os.path.join(FS, kind); os.makedirs(out_dir, exist_ok=True); tmp = os.path.join(out_dir, "tmp"); os.makedirs(tmp, exist_ok=True)
P = [(n, t, p, probe(p)) for n, t, p in parts(kind)]
assert len({q["v"] for *_, q in P}) == 1, "video formats differ: stream copy is not possible"
# sound: every part cut/padded to exactly frames / 30 s, 48 kHz stereo PCM
wavs = []
for n, t, p, q in P:
    w = os.path.join(tmp, f"{n}.wav"); dur = q["frames"] / 30
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-vn", "-af", f"aresample=48000,apad=whole_dur={dur:.6f},atrim=end={dur:.6f}", "-ac", "2",
                    "-c:a", "pcm_s24le", w], check=True)
    wavs.append(w); print("audio", n, f"{dur:.3f} s", flush=True)
al = os.path.join(tmp, "audio.txt"); open(al, "w", encoding="utf-8").write("".join(f"file '{w.replace(os.sep, '/')}'\n" for w in wavs))
# picture: the parts' time bases differ (1/15360 old pipeline, 1/16000 new), and the concat demuxer then writes broken
# timestamps (found 12-01: jumps and frozen stretches). So each part's AV1 stream is taken out raw (OBU, stream copy),
# the raw streams are appended, and the whole is given clean timestamps at exactly 30 fps when it is put in the mp4.
obu = os.path.join(tmp, "all.obu")
with open(obu, "wb") as fo:
    for n, t, p, q in P:
        pr = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-an", "-c:v", "copy", "-f", "obu", "-"], stdout=subprocess.PIPE)
        while True:
            b = pr.stdout.read(1 << 24)
            if not b:
                break
            fo.write(b)
        assert pr.wait() == 0, n; print("video", n, flush=True)
out = os.path.join(out_dir, "00-Full Show.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-f", "obu", "-i", obu, "-f", "concat", "-safe", "0", "-i", al,
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-video_track_timescale", "15360",
                "-movflags", "+faststart", out], check=True)
os.remove(obu)
# chapters: a song's chapter starts where its picture starts; the first one starts at 0:00 (the 2.7 s card is under 10 s)
t = 0.0; lines = []; table = []
for n, title, p, q in P:
    if n not in ("in", "out"):
        st = 0.0 if n == "01" else t; m, s = divmod(int(st), 60); h, m = divmod(m, 60)
        lines.append((f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}") + " " + title); table.append((n, round(t, 3)))
    t += q["frames"] / 30
total = t; got = probe(out)
ver = "" if kind == "nolyrics" else " with Lyrics"
if kind == "lyrics_creepnl":
    out_final = os.path.join(out_dir, "00-Full Show (Creep no-lyrics).mp4"); os.replace(out, out_final); out = out_final
txt = (f"the band - Live at the venue | Full Concert{ver}\n\n"
       f"The full show{', with the lyrics on screen' if ver else ''}, edited from multiple cameras around the stage. Recorded at the venue, City, on October 10, 2026.\n\n"
       "Made with https://github.com/aractnido/vibecut\n\n" + "\n".join(lines) + "\n")
open(os.path.join(out_dir, "youtube.txt"), "w", encoding="utf-8").write(txt)
json.dump(dict(kind=kind, parts=[dict(n=n, title=t_, src=p, frames=q["frames"]) for n, t_, p, q in P], starts=table, total_s=round(total, 3),
               out_frames=got["frames"]), open(os.path.join(out_dir, "fullshow.json"), "w", encoding="utf-8"), indent=1)
print(f"{kind}: wrote {out}  parts {sum(q['frames'] for *_, q in P)} frames, file {got['frames']} frames, {total / 60:.2f} min", flush=True)
