# vibecut 🎬🎥

Automatically direct a multicam edit of your live show, instead of scrubbing through five angles
of a two-hour concert by hand.

You've got a camcorder running the whole set, plus a few phones and action cams scattered around
pointed at the stage. Nobody's clocks agree, nobody's framing is consistent, and nobody filmed
the whole show on one camera. 🎸 `vibecut` takes that whole pile of footage and builds a single
continuous multicam edit: it figures out where every clip really falls on a shared timeline, then
decides shot-by-shot which camera is actually the most interesting one to be on right now — who's
moving, who's in frame, who's about to do something — and cuts to it. On the beat, not on a
stopwatch. 🥁

This is an agentic skill. `SKILL.md` holds the agent's instructions, written for an AI agent to
read and drive the scripts in `scripts/`. 🤖 You bring the raw footage and tell the agent roughly
who shot what, and it figures out the sync, the scoring, and the editing.

## What it does for you 🎛️

One skill, six jobs. Each one stands on its own, so you can stop after the edit or go all the way to a show with
lyrics on screen.

### 1. Puts every clip on one timeline 🕰️
Nobody's clock agrees, so the clocks are ignored. Every clip is placed by its **audio**, cross-correlated against
the one camera that covers the song, with the false matches that a repeated chorus invites caught and thrown out.
Works with a continuous camcorder master, and with no master at all.

### 2. Cleans up each camera 🧼
Lens and roll correction for action cams, shake detection and stabilization for phones, phone HDR brought down to
SDR, and cameras matched to each other **per stage light**, so a cut from the camcorder to a phone doesn't change
the colour of the room.

### 3. Directs the edit 🎬
It scores every camera, shot by shot: who's moving, who's in frame, how good the picture is, what the song is doing.
Then it cuts **on the beat and on the phrase**, gives every camera its moment, and doesn't ping-pong. Fixed cameras
get slow virtual pushes; vertical phone clips get a band zoom that follows the players. A `director` agent can take a
song's dynamics and write the plan shot by shot.

### 4. Builds the sound 🎚️
A soundtrack from the audio sources **you** prefer (often not the cameras you prefer to watch), with per-camera
stems kept. For shows recorded on room mics there's the geometry of who arrives when at each mic, and an
`audio-engineer` agent that proposes the mix and the blind tests.

### 5. Puts the lyrics on stage ✍️
Not captions. Words timed to what was actually sung, placed in the free space of each shot, and able to sit on a
calibrated plane of the stage so they hold through zooms and cuts. Each song gets its own look.

### 6. Makes review cheap ✅
Every shot is rendered once into a fragment cache. Say "not that camera here" and only that shot is re-encoded.
Edit statistics tell you how the cameras and the players shared the screen.

## Why this is hard 🧩

Every camera's clock is wrong in a different way. Phone clocks drift and reset, action-cam clocks
run fast or slow by minutes over a long show, and nobody hits record at the same instant anyway.
None of that can be trusted — the only honest signal for "when did this clip really happen" is
the audio itself, cross-correlated against the one camera that ran continuously for the whole
show.

Knowing *when* a clip happened isn't the same as knowing whether it's worth showing. A camera
can be rock-steady and perfectly in frame while nobody's doing anything, and a phone footage
clip can be a shaky mess exactly when the moment is great. A good director score has to weigh
movement, energy, and shot quality together, resist flickering between cameras every two
seconds, and still give every camera at least one look rather than just parking on whichever
scores highest in a vacuum. Read `SKILL.md` for the full reasoning, the bugs that got found
fixing this on real footage (clock drift, audio aliasing onto a repeated chorus, frame-rounding
drift accumulating over a whole song), and why each design choice exists.

## Requirements ⚙️

`ffmpeg`/`ffprobe` on PATH, an NVIDIA GPU (every encode goes through NVENC, no CPU fallback), and
Python 3 with `numpy`, `scipy`, `librosa`, `opencv-python`, `torch` (CUDA) and `Pillow`. Pose/movement extraction
uses a YOLO pose model (`ultralytics`). The `ffmpeg` build needs `libvidstab` (phone stabilization) and
Vulkan/`libplacebo` (phone HDR→SDR); the final codec is AV1, which needs an RTX 40-series card or newer.

## Quick start 🚀

The agent starts by asking you a few questions — which cameras you had, your **preferred video
sources** and your **preferred audio sources** (often not the same), which camera covers every
song, whether any camera sees the dance floor — and writes them into a `show.json`
(`examples/show.example.json` documents every key). Your clips must already be cut per song and named
`NN-Title...` (two-digit song number first). Then point the scripts at your show's working folder and call them
from wherever this repo is:

```powershell
$env:VIBECUT_SHOW_ROOT = "C:\path\to\your\show"     # the folder that holds show.json
$s = "C:\path\to\vibecut\scripts"
py $s\sync_to_anchor.py          # every clip placed on one timeline, by audio
py $s\build_soundtrack.py        # soundtrack from your preferred audio sources, per-camera stems kept
py $s\extract_people.py <a camera's video folder> <its people_dir>   # per camera: who's in frame, how much they move
py $s\link_signals.py
py $s\floor_energy.py            # dancing on the floor, for crowd moments
py $s\build_highlights_edl.py    # the director writes the scene script
py $s\render_cached.py 01        # render one song, review it, then the rest
```

Rendering goes through a fragment cache: every shot is encoded once (phone HDR converted to SDR on
the way), so when you say "not that camera here", only that shot is re-encoded.

Scripts read `show.json` from the folder named by `VIBECUT_SHOW_ROOT`, or from the current folder (the old name
`VIVECUT_SHOW_ROOT` is still accepted). A show with one continuous camcorder master uses the same pipeline, with
the camcorder as the anchor; the original master-camera scripts are kept and documented as the legacy path.

Not everything above ships as a finished tool. `SKILL.md` starts with a table of what is runnable in `scripts/` and
what is described as method; `prototypes/` holds working code from real shows (per-song lyric layers, review and
publishing tools) to read and adapt.

## Status

Proven end-to-end on two real shows: a 22-song, 5-camera show with a camcorder master, and a
25-song show with no master at all (two fixed action cams + two phones, one of them vertical).
A third show (23 songs, a mirrorless camera, two action cams and three phones) added a lyric layer per song
and objects composited onto the stage.
