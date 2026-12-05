"""Copy what cannot be rebuilt from the videos and the audio out of the working folder, in two parts:
  Production-Staging  = what the next show reuses (this show's tools, the agents, the song designs, the venue, notes);
  <archive>/Production = this show's record (metadata, cut plans, camera tables, publishing log, settings, fonts).
Every copy is checked by SHA-1; each destination gets a MANIFEST (source, destination, sha1, bytes); Production also gets RESTORE.py.
Nothing is deleted or moved. Usage: python setup/archive_keep.py [--go]   (without --go: counts and sizes only)"""
import csv, glob, hashlib, json, os, re, shutil, subprocess, sys
R = "$VIBECUT_SHOW_ROOT"; SHOW = json.load(open(R + "/show.json", encoding="utf-8")); ARCH = SHOW["places"]["archive"].replace("\\", "/")
STG = "$VIBECUT_STAGING"; PROD = ARCH + "/Production"; GO = "--go" in sys.argv
BAK = re.compile(r"(\.pre-|\.old|\.cut\d|_patch|\.before|\.prev|\.bak|\.nov25-superseded)", re.I); BIG = 20 * 2 ** 20
DESIGN = {"01": "Summer Of 69", "02": "Hit Me With Your Best Shot", "03": "Just Like Heaven", "04": "When I Come Around", "05": "You Shook Me All Night Long", "06": "I Was Made For Lovin' You",
          "07": "Talk Dirty To Me", "08": "Fallen Angel", "09": "Sweet Caroline", "10": "You Give Love A Bad Name", "11": "We're Not Gonna Take It", "12": "Rock You Like A Hurricane",
          "13": "Separate Ways", "14": "Come As You Are", "15": "Creep", "16": "Don't Cry", "17": "Cum On Feel The Noize", "18": "Smells Like Teen Spirit", "19": "Home Sweet Home",
          "20": "Crazy Train", "21": "Zombie (Yungblud)", "22": "Sweet Child O' Mine", "23": "Enter Sandman"}
J = []                                                     # (source, destination, part)


def add(src, dst, part, backups=False):
    src = src.replace("\\", "/")
    if os.path.isfile(src) and (backups or not BAK.search(os.path.basename(src))) and os.path.getsize(src) <= BIG:
        J.append((src, dst.replace("\\", "/"), part))


def tree(src, dst, part, skip=(), backups=False):
    for b, ds, fs in os.walk(src):
        ds[:] = [d for d in ds if d not in skip and d != "__pycache__"]
        for f in fs:
            p = os.path.join(b, f); add(p, dst + "/" + os.path.relpath(p, src).replace(os.sep, "/"), part, backups)


# ---------------- Production-Staging
S1 = STG + "/shows/the show"
for p in glob.glob(R + "/setup/*"):
    add(p, S1 + "/scripts/setup/" + os.path.basename(p), "staging: this show's tools")
for p in glob.glob(R + "/setup/layers/*"):
    add(p, S1 + "/scripts/setup/layers/" + os.path.basename(p), "staging: this show's tools")
tree(R + "/setup/layers/assets_13", S1 + "/scripts/setup/layers/assets_13", "staging: song 13 lights (small assets; the ray-traced passes are rebuilt by render_string.py)", skip=("string", "string2", "string2_body09", "bulbs"))
for d in ("curtain_planes_13", "design_13"):
    tree(R + "/setup/" + d, S1 + "/scripts/setup/" + d, "staging: this show's tools")
tree(R + "/lyric_fx", S1 + "/scripts/lyric_fx", "staging: this show's tools")
for p in glob.glob(os.path.expanduser("~/.claude/agents/*.md")):
    add(p, STG + "/agents/" + os.path.basename(p), "staging: agents")
MD = ("lyricist", "taps", "timing", "lyrics", "lyrics_fix", "specs", "briefs", "lyric_annotations", "annot_tables", "song_research", "heard", "dynamics", "sections", "shot_overrides", "lyrics_anchor")
for N, nm in DESIGN.items():
    D = f"{STG}/library/designs/{nm}/show"
    add(f"{R}/setup/layers/layer_{N}.py", f"{D}/layer_{N}.py", "staging: song designs")
    for p in glob.glob(f"{R}/lyric_fx/*_{N}.py"):
        add(p, f"{D}/{os.path.basename(p)}", "staging: song designs")
    add(f"{R}/_derived/check/director/{N}-plan.json", f"{D}/{N}-plan.json", "staging: song designs")
    for sub in MD:
        for p in glob.glob(f"{R}/metadata/{sub}/{N}*"):
            if os.path.isdir(p):
                tree(p, f"{D}/{sub}/{os.path.basename(p)}", "staging: song designs")
            else:
                add(p, f"{D}/{sub}/{os.path.basename(p)}", "staging: song designs")
V = STG + "/library/venues/the venue (City)/show"
tree(R + "/metadata/planes", V + "/planes", "staging: venue", backups=True); tree(R + "/metadata/cameras", V + "/cameras", "staging: venue"); tree(R + "/calib", V + "/calib", "staging: venue", backups=True); tree(R + "/bass", V + "/hand_calibration", "staging: venue", backups=True)
for f in ("venue_research.md", "plane_projection_research.md", "camera_blocks.json"):
    add(R + "/metadata/" + f, V + "/" + f, "staging: venue")
add(R + "/show.json", V + "/show.json", "staging: venue")
C = STG + "/library/designs/Creep/reference_look"
add(R + "/_derived/check/director/15-plan.json", C + "/plans/15-plan.published-132-shots.json", "staging: Creep as published")
for f in ("render_creep.py", "creep_look.py", "look15.json", "look15b.json"):
    add(R + "/setup/" + f, C + "/code/as_published/" + f, "staging: Creep as published")
for p in (R + "/metadata/DIRECTOR_BRIEF.md", R + "/metadata/audio_engineer_notes.md", R + "/metadata/audio_engineer_report_1.md", R + "/metadata/circle_multimic_method.md", R + "/metadata/gemini_music_videos_prompt.md",
          R + "/CREATIVE-HANDOFF.md", R + "/DECISIONS.md", os.path.expanduser("~/.claude/projects/D--tmp/memory/feedback_review_round_lessons.md")):
    add(p, STG + "/notes/the-show/" + os.path.basename(p), "staging: notes")
add("$VIBECUT_REPO/scripts/lens_calibrator.py", STG + "/tools/lens_calibrator.py", "staging: calibrator")
# ---------------- the show's Production folder
tree(R + "/metadata", PROD + "/metadata", "production: metadata", backups=True)
for p in glob.glob(R + "/_derived/check/director/*"):
    if os.path.isfile(p) and p.lower().endswith((".json", ".md", ".py", ".html")) and not p.endswith("-geo.json"):
        add(p, PROD + "/plans/" + os.path.basename(p), "production: cut plans", backups=True)
for p in glob.glob(R + "/_derived/overnight/*.json"):
    add(p, PROD + "/overnight/" + os.path.basename(p), "production: camera tables and line files")
add(R + "/_derived/check/night/delivered.log", PROD + "/log/delivered.log", "production: publishing log")
for f in ("CHECKPOINT.md", "CREATIVE-HANDOFF.md", "DECISIONS.md", "sync_review.md", "show.json", "timeline.json", "timeline.sync-only.json", "highlights_edl.json"):
    add(R + "/" + f, PROD + "/" + f, "production: settings and notes")
tree(R + "/fonts", PROD + "/fonts", "production: fonts")

by = {}
for s, d, part in J:
    q = by.setdefault(part, [0, 0]); q[0] += 1; q[1] += os.path.getsize(s)
for part, (n, b) in by.items():
    print(f"{n:5d} files {b / 2 ** 20:7.1f} MB  {part}")
print(f"{len(J):5d} files {sum(os.path.getsize(s) for s, _, _ in J) / 2 ** 20:7.1f} MB  total; destinations unique: {len({d for _, d, _ in J}) == len(J)}")
diff = [d for s, d, _ in J if os.path.exists(d) and hashlib.sha1(open(d, 'rb').read()).hexdigest() != hashlib.sha1(open(s, 'rb').read()).hexdigest()]
print("existing files that would be replaced:", len(diff)); [print("   ", d.replace(STG, "<staging>")) for d in diff[:12]]
if not GO:
    sys.exit(0)
h = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest(); rows = []; bad = 0
for s, d, part in J:
    os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d); a, b = h(s), h(d); bad += a != b; rows.append((part, s, d, a, os.path.getsize(s)))
fr = subprocess.run([SHOW["python"], "-m", "pip", "freeze"], capture_output=True, text=True).stdout
for root, pre in ((STG, "staging"), (PROD, "production")):
    mine = [r for r in rows if r[0].startswith(pre)]
    os.makedirs(root + ("/shows/the show" if pre == "staging" else ""), exist_ok=True); mp = (root + "/shows/the show/MANIFEST.csv") if pre == "staging" else root + "/MANIFEST.csv"
    w = csv.writer(open(mp, "w", newline="", encoding="utf-8")); w.writerow(["part", "source", "destination", "sha1", "bytes"]); w.writerows(mine)
    open(os.path.dirname(mp) + "/gpu-python-packages.txt", "w", encoding="utf-8").write(fr)
open(PROD + "/RESTORE.py", "w", encoding="utf-8").write('"""Put this show\'s kept files back where the tools expect them (the working folder), from MANIFEST.csv files.\nUsage: python RESTORE.py [--go]  (without --go: lists what would be copied; never overwrites a different file)"""\n'
    'import csv, hashlib, os, shutil, sys\nH = os.path.dirname(os.path.abspath(__file__)); go = "--go" in sys.argv; n = 0\n'
    'for m in (H + "/MANIFEST.csv", r"' + STG + '/shows/the show/MANIFEST.csv"):\n    if not os.path.exists(m):\n        print("missing", m); continue\n'
    '    for r in csv.DictReader(open(m, encoding="utf-8")):\n        s, d = r["destination"], r["source"]\n        if not os.path.exists(s):\n            print("missing in the archive:", s); continue\n'
    '        if os.path.exists(d):\n            if hashlib.sha1(open(d, "rb").read()).hexdigest() != r["sha1"]:\n                print("kept (differs):", d)\n            continue\n'
    '        n += 1\n        if go:\n            os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(s, d)\nprint(n, "files", "restored" if go else "would be restored")\n')
open(PROD + "/README.md", "w", encoding="utf-8").write("# The show: what was kept from the working folder\n\nEverything here could not be rebuilt from the videos and the audio.\n\n"
    "- `metadata/`: taps, lyricist picks, timing, planes, research, specs, briefs\n- `plans/`: the director's cut plans, every version (the published one is `NN-plan.json`; exceptions are in `log/delivered.log` and CHECKPOINT.md)\n"
    "- `overnight/`: per-song camera tables and line files the renderer reads\n- `log/delivered.log`: every publication, with time and SHA-1\n- `CHECKPOINT.md`, `DECISIONS.md`, `CREATIVE-HANDOFF.md`, `show.json`, `timeline.json`: settings and the running notes (read CHECKPOINT's last sections first)\n"
    "- `fonts/`\n- `MANIFEST.csv`: source, destination, SHA-1; `RESTORE.py` puts the files back in the working folder\n- `gpu-python-packages.txt`: the Python environment (pip freeze)\n\n"
    "The tools, the agents, the song designs and the venue's calibration are in `Production-Staging` (`shows/the show`, `agents`, `library/designs/<song>/show`, `library/venues`).\n"
    "Not kept (rebuilt from the sources): renders, caches, stems, people tracks, the ray-traced light passes of song 13 (`setup/render_string.py`), models.\n")
print("copied", len(rows), "files; SHA-1 mismatches:", bad)
