"""Give timeline.json the camera view the staging director and renderer read (another show's lowercase keys:
gopro1, gopro2, nikon, phone1, phone2), next to the sync's own keys (kept untouched; backup first).
Per clip: file = the processed picture with the SAME time axis as the synced original (lens-corrected GoPros,
stabilized/standardized phones; a duration mismatch over 0.1 s keeps the original), audio_file = the original,
verified/offset as real booleans/floats, activity = _derived\\people\\<Cam>\\<name>-activity.json when present.
Override (2026-11-27): show.json "burned" = {"NN": {"<camera key>": "<path>"}} replaces that song's processed picture
with a copy that has graphics burned in (song 02's dartboard on GoPro1, setup/burn_plane_02.py). The burned file must
keep the processed file's time axis (same length within 0.1 s, same dims) and basename (people/activity/blackout
sidecars are found by basename); only "file" changes, sync and offset fields are untouched.
Usage: director_timeline.py"""
import json, os, shutil, subprocess

ROOT = r"$VIBECUT_SHOW_ROOT"
D = os.path.join(ROOT, "_derived")
P = os.path.join(ROOT, "timeline.json")
CAMS = {"gopro1": ("GoPro1", ["media"]),   # 2026-11-30: the corrected GoPro1 now lives in _derived/media/GoPro1
         "gopro2": ("GoPro2", ["corrected"]), "nikon": ("Nikon", []),
        "phone1": ("Phone1", ["stabilized", "standard"]), "phone2": ("Phone2", ["stabilized", "standard"])}


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


tl = json.load(open(P, encoding="utf-8"))
bk = os.path.join(ROOT, "timeline.sync-only.json")
if not os.path.exists(bk):
    shutil.copy2(P, bk)
BURNED = json.load(open(os.path.join(ROOT, "show.json"), encoding="utf-8")).get("burned") or {}
for key, (cam, kinds) in CAMS.items():
    out, proc, act, burned = [], 0, 0, 0
    for c in tl["cameras"].get(cam, []):
        c = dict(c)
        c["verified"] = str(c.get("verified")).lower() == "true"
        c["offset_in_song"] = float(c.get("offset_in_song") or 0)
        orig = c["audio_file"]
        name = os.path.basename(orig)
        for k in kinds:
            for cand in (os.path.join(D, k, cam, name), os.path.join(D, k, cam, os.path.splitext(name)[0] + ".mp4")):
                if os.path.exists(cand) and os.path.normcase(cand) != os.path.normcase(orig):
                    if abs(dur(cand) - dur(orig)) <= 0.1:
                        c["file"] = cand; proc += 1
                    else:
                        print(f"  {cam} {name}: {k} length differs, keeping {os.path.basename(c['file'])}")
                    break
            else:
                continue
            break
        bf = (BURNED.get(c["song_num"]) or {}).get(key)  # show.json "burned": graphics burned into the picture
        if bf:
            if os.path.exists(bf) and abs(dur(bf) - dur(c["file"])) <= 0.1:
                c["file"] = bf; burned += 1
            else:
                print(f"  {cam} {name}: burned file missing or length differs, keeping {os.path.basename(c['file'])}")
        a = os.path.join(D, "people", cam, os.path.splitext(os.path.basename(c["file"]))[0] + "-activity.json")
        if not os.path.exists(a):
            a = os.path.join(D, "people", cam, os.path.splitext(name)[0] + "-activity.json")
        if os.path.exists(a):
            c["activity"] = a; act += 1
        out.append(c)
    # metadata/camera_blocks.json (song time) -> a per-clip blackout file (clip time) the director already honours
    blocks = json.load(open(os.path.join(ROOT, "metadata", "camera_blocks.json"), encoding="utf-8"))         if os.path.exists(os.path.join(ROOT, "metadata", "camera_blocks.json")) else {}
    anchor = {c["song_num"]: c for c in tl["cameras"].get("GoPro1", [])}
    from datetime import datetime as _D
    _p = lambda x: _D.fromisoformat(x.replace("Z", "+00:00"))  # noqa: E731
    for c in out:
        iv = (blocks.get(c["song_num"]) or {}).get(key)
        if not iv or c["song_num"] not in anchor:
            continue
        off = (_p(c["start"]) - _p(anchor[c["song_num"]]["start"])).total_seconds()
        bf = os.path.join(D, "blackout", cam, os.path.splitext(os.path.basename(c["file"]))[0] + ".json")
        os.makedirs(os.path.dirname(bf), exist_ok=True)
        json.dump({"blackout_intervals": [[a - off, b - off] for a, b in iv], "source": "metadata/camera_blocks.json"},
                  open(bf, "w", encoding="utf-8"))
        c["blackout"] = bf
    tl["cameras"][key] = out
    print(f"{key}: {len(out)} clips, {proc} on processed files, {burned} burned, {act} with activity")
json.dump(tl, open(P, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("updated", P, "(sync-only copy:", bk + ")")
