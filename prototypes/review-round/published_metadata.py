"""Metadata for every published video of <Venue> (band leader 12-01: "why there is so little metadata?").
Why it was missing: when a song was published from Pending, only the video was moved; its Pending\\Metadata json was
deleted instead of moved, and the older jsons in Metadata were never refreshed. This rebuilds one json per published
file in <Videos|Videos.WithLyrics>\\Metadata\\<file>.json from the local data (nothing is read from OneDrive; the local
copy with the same size is hashed): song, title, version, sha1/size/duration, renderer + plan + shots, the lyric layer
and its spec + timing summary, the band leader's approval and every delivery line from the delivery log, and the
full shows' parts list. Old jsons that no longer match the published file are replaced.
Usage: py setup/published_metadata.py"""
import glob, hashlib, json, os, re, subprocess
R = os.environ.get("VIBECUT_SHOW_ROOT", "."); D = os.path.join(R, "_derived"); B = r"$VIBECUT_ARCHIVE"
LOG = open(os.path.join(D, "check", "night", "delivered.log"), encoding="utf-8").read().splitlines()
KINDS = {"Videos": ("nolyrics", "ReviewCine-nolyrics", ".mp4"), "Videos.WithLyrics": ("lyrics", "ReviewCine", ".lyrics.mp4")}


def sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    return h.hexdigest()


def local_copy(sub, f):
    kind, loc, suf = KINDS[sub]; sz = os.path.getsize(f); n = os.path.basename(f)[:2]
    c = [p for p in glob.glob(os.path.join(D, loc, n + "-*" + suf)) if os.path.getsize(p) == sz and (kind == "lyrics" or p.count(".") == 1)]
    c += [p for p in (os.path.join(D, "fullshow", "8bit", sub, os.path.basename(f)), os.path.join(D, "fullshow", "src", sub, os.path.basename(f)))
          if os.path.exists(p) and os.path.getsize(p) == sz]
    c += [p for p in (os.path.join(D, "fullshow", kind, os.path.basename(f)), os.path.join(D, "fullshow", "lyrics_creepnl", os.path.basename(f)))
          if os.path.exists(p) and os.path.getsize(p) == sz]                     # the full shows
    return c[0] if c else None


def frames(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,pix_fmt:format=duration",
                                   "-of", "json", p], capture_output=True, text=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return dict(duration_s=round(float(j["format"]["duration"]), 3), video=f'{v["codec_name"]} {v["width"]}x{v["height"]} {v["pix_fmt"]} 30 fps')


from concurrent.futures import ThreadPoolExecutor          # hashing ~45 GB: many files at once (hashlib releases the GIL)
JOBS = []
for sub in KINDS:
    for f in sorted(glob.glob(os.path.join(B, sub, "[0-2][0-9]-*.mp4"))):
        lc = local_copy(sub, f)
        if lc:
            JOBS.append(lc)
with ThreadPoolExecutor(62) as ex:
    SHA = dict(zip(JOBS, ex.map(sha, JOBS)))
print("hashed", len(SHA), "files", flush=True)
for sub, (kind, _, _) in KINDS.items():
    md = os.path.join(B, sub, "Metadata"); os.makedirs(md, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(B, sub, "[0-2][0-9]-*.mp4"))):
        name = os.path.basename(f); n = name[:2]; lc = local_copy(sub, f)
        if lc is None:
            print("NO LOCAL COPY", sub, name); continue
        s1 = SHA.get(lc) or sha(lc); meta = dict(file=name, sha1=s1, size=os.path.getsize(lc), **frames(lc))
        if n == "00":
            fs = os.path.join(D, "fullshow", {"00-Full Show.mp4": kind, "00-Full Show (Creep no-lyrics).mp4": "lyrics_creepnl"}.get(name, kind), "fullshow.json")
            J = json.load(open(fs, encoding="utf-8")) if os.path.exists(fs) else {}
            meta.update(kind="full show", built_by="setup/full_show.py (picture stream-copied, sound cut to each part's picture and joined)",
                        cards="setup/fullshow_cards.py (opening: venue logo, silent 2.7 s; closing: band logo, silent 6 s)",
                        parts=[dict(n=p["n"], title=p["title"], frames=p["frames"]) for p in J.get("parts", [])],
                        chapters="Metadata/youtube.txt")
        else:
            title = name[3:-4]; pl = os.path.join(D, "check", "director", f"{n}-plan.json")
            meta.update(song_num=n, title=title, version="with lyrics" if kind == "lyrics" else "no lyrics")
            if os.path.exists(pl):
                P = json.load(open(pl, encoding="utf-8"))
                meta.update(renderer="setup/render_song.py", plan=os.path.relpath(pl, R),
                            plan_options={k: P[k] for k in ("start_at", "fade_in_s", "title_over_fade", "sway", "sway_why", "title_style") if k in P},
                            shots=[{k: s.get(k) for k in ("i", "start", "end", "camera", "framing", "subject", "aspect", "rect_start_px", "rect_end_px", "panels", "why")}
                                   for s in P.get("shots", [])])
            if kind == "lyrics":
                lp = os.path.join(R, "setup", "layers", f"layer_{n}.py"); sp = os.path.join(R, "metadata", "specs", f"{n}-own.md")
                tp = os.path.join(R, "metadata", "timing", f"{n}.json")
                meta["lyric_layer"] = os.path.relpath(lp, R) if os.path.exists(lp) else None
                meta["lyric_spec"] = os.path.relpath(sp, R) if os.path.exists(sp) else None
                if os.path.exists(sp):
                    meta["lyric_idea"] = open(sp, encoding="utf-8").read().split("\n", 2)[0].lstrip("# ").strip()
                if os.path.exists(tp):
                    T = json.load(open(tp, encoding="utf-8")); meta["lyric_timing"] = dict(source=T["source"], **T["counts"])
            if n == "12" and kind == "nolyrics":
                meta["note_title"] = "old cine-3 cut; opening title replaced with a plate (setup/retitle_plate.py)"
        if os.path.exists(os.path.join(B, sub, "10-bit", name)):
            meta["converted"] = "the old pipeline's 10-bit file was converted to 8-bit (av1_nvenc cq 20) for the full show; the 10-bit original is in 10-bit/"
        meta["deliveries"] = [l for l in LOG if (l[12:15].strip() == n or f" {n} " in l[11:20] or name in l) and (sub == "Videos.WithLyrics") == ("lyrics" in l.lower() and "nolyrics" not in l.lower() or "WithLyrics" in l)]
        appr = [l for l in meta["deliveries"] if "band leader" in l and ("published" in l or "publish" in l)]
        meta["approved"] = appr[-1] if appr else None
        out = os.path.join(md, name + ".json")
        json.dump(meta, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print(sub, name, s1[:12], len(meta.get("shots", [])), "shots")
