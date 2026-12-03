"""Build Library\\Production-Staging from another show 2026's archived Production (copy, never move).
Template = show-agnostic scripts + agents + a design library keyed by song TITLE (reusable across shows).
Usage: py make_staging.py [--go]   (without --go: dry run, prints the plan)"""
import os, shutil, sys, glob, hashlib
from concurrent.futures import ThreadPoolExecutor

CIRCLE = r"$VIBECUT_LIBRARY\Shows\2026-11-13 another show\Production"
WORK = r"$WORK\concerts-processed\OtherShow-Multicam"
DST = r"$VIBECUT_STAGING"
SC = os.path.join(CIRCLE, r"Scripts\multicam\scripts")
GO = "--go" in sys.argv

# one-offs, tests, Circle-only fixes, the CPU legacy renderer, the Spanish aligner
EXCLUDE = {"_patch_circle.py", "_patch_gpu.py", "_patch_legacy.py", "_patch_trim.py", "_make_2k.py",
           "ab_phone2.py", "resync_phone2.py", "drop_local_nolyrics.py", "drop_local_published.py",
           "back_detector_test.py", "back_tune.py", "back_tune2.py", "back_tune3.py", "cinematic_test.py",
           "portrait_zoom_test.py", "portrait_zoom_samples.py", "test_gpu_seek.py", "test_s16_clip01.py",
           "transitions_demo.py", "render_song_circle.py", "lyrics_align_mms.py", "repair_frames.py",
           "whisper17.py"}
# per-song effect modules are show data: they go to the design library, not to scripts/
FX_KEEP_IN_SCRIPTS = {"lyric_fx_base.py"}
TOOLS = ["smoke_fx.py", "merge_lyricist.py", "fullshow_verify.py", "youtube_titles.py", "publish_lyrics.sh",
         "publish_nolyrics.sh", "fullshow_lyrics_rebuild.sh", "fullshow_nolyrics_rebuild.sh", "render_queue.sh"]

# Circle song number -> title of the 8 songs the venue repeats (design library entries)
REUSE = {"01": "Summer Of 69", "05": "Hit Me With Your Best Shot", "09": "Sweet Caroline",
         "10": "You Give Love A Bad Name", "15": "Separate Ways", "16": "Sweet Child O' Mine",
         "17": "Enter Sandman", "22": "We're Not Gonna Take It"}
LD = os.path.join(CIRCLE, r"10 Lyrics design\metadata")

plan = []  # (src, dst)
for f in sorted(os.listdir(SC)):
    p = os.path.join(SC, f)
    if os.path.isdir(p):
        for g in os.listdir(p):
            plan.append((os.path.join(p, g), os.path.join(DST, "scripts", "lib", g)))
        continue
    if f in EXCLUDE or (f.startswith("lyric_fx_") and f not in FX_KEEP_IN_SCRIPTS):
        continue
    plan.append((p, os.path.join(DST, "scripts", f)))
for f in TOOLS:
    plan.append((os.path.join(CIRCLE, r"Scripts\multicam\scratch", f), os.path.join(DST, "tools", f)))
plan.append((os.path.join(CIRCLE, r"Scripts\multicam\covers\make_covers.py"), os.path.join(DST, "tools", "make_covers.py")))
for p in glob.glob(os.path.join(CIRCLE, r"Scripts\audio\scripts", "*")):
    if os.path.isfile(p):
        plan.append((p, os.path.join(DST, "scripts", "audio", os.path.basename(p))))
for p in glob.glob(os.path.expanduser(r"~\.claude\agents\*.md")):
    plan.append((p, os.path.join(DST, "agents", os.path.basename(p))))
plan.append((r"$VIBECUT_REPO\agents\producer-brief.md", os.path.join(DST, "agents", "producer-brief.md")))
# karaoke song STRUCTURE (no lyric text), show-agnostic: library/karaoke
for p in glob.glob(os.path.join(WORK, r"metadata\karaoke\*.json")):
    if os.path.basename(p) != "show_index.json":
        plan.append((p, os.path.join(DST, "library", "karaoke", os.path.basename(p))))
# design library, keyed by title
for n, title in REUSE.items():
    d = os.path.join(DST, "library", "designs", title)
    srcs = {f"lyric_fx_{n}.py": os.path.join(SC, f"lyric_fx_{n}.py"),
            "annotation.json": os.path.join(LD, "lyric_annotations", f"{n}.json"),
            "annot_table.json": os.path.join(LD, "annot_tables", f"{n}.json"),
            "lyricist.json": os.path.join(LD, "lyricist", f"{n}.json"),
            "research.md": os.path.join(LD, "song_research", f"{n}.md"),
            "spec.md": os.path.join(LD, "specs", f"{n}.md"),
            "overlay.json": os.path.join(CIRCLE, r"11 Overlays\metadata\overlays", f"{n}.json"),
            "circle_lyrics_fix.json": os.path.join(CIRCLE, r"8 Lyrics text & timing\metadata\lyrics_fix", f"{n}.json")}
    if n == "01":
        srcs["lyric_fx_summer.py"] = os.path.join(SC, "lyric_fx_summer.py")
        srcs["annotation.approved.json"] = os.path.join(LD, "lyric_annotations", "01.approved.json")
    for name, s in srcs.items():
        if os.path.exists(s):
            plan.append((s, os.path.join(d, name)))

missing = [s for s, _ in plan if not os.path.exists(s)]
print(f"{len(plan)} files planned, {len(missing)} missing")
for m in missing:
    print("  MISSING", m)
if not GO:
    for s, d in plan:
        print(os.path.relpath(d, DST))
    sys.exit()

def cp(sd):
    s, d = sd
    if not os.path.exists(s):
        return 0
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copy2(s, d)
    a = hashlib.sha1(open(s, "rb").read()).hexdigest()
    b = hashlib.sha1(open(d, "rb").read()).hexdigest()
    if a != b:
        raise SystemExit("checksum mismatch " + d)
    return 1

with ThreadPoolExecutor(max(1, os.cpu_count() - 2)) as pool:
    n = sum(pool.map(cp, plan))
print("copied + verified", n)
