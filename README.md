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

One skill, seven jobs. Each one stands on its own, so you can stop after the edit or go all the way to a show with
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
Not captions. Every song gets **its own design**, built from what the song is about, and the words act it out:
chalk on a board, spray paint on a wall, a night sky that falls on "tonight", a heart that beats on the kick.
- **Timed to what was really sung.** You tap each line as you hear it, a forced aligner finds every word inside
  your tap, and a line you never tapped is simply not shown. Live ad-libs and skipped verses stop being a problem.
- **Placed where there is room.** People are found in every frame, so words sit in the free space of the shot and
  never on a face; narrow and vertical shots use their side bands.
- **Part of the stage, not on top of it.** Text can live on a calibrated plane of the stage and stay there through
  pushes, pans and cuts between cameras.
- **Edited like lyrics, not transcribed.** A lyricist agent picks the words that carry the line; a researcher agent
  reads the song first.

### 6. Builds things that were never there 💡
Want a string of Christmas lights hanging over the band, spelling the words as they are sung? It gets **ray traced
in Blender** on your GPU (glass bulbs, cable, the light each bulb throws on the curtain behind it), rendered once
as separate light passes, then mixed per frame so every bulb can blink on its own.
- The same object sits in the same place in **every camera**, on planes measured from the stage itself.
- Players, mic stands and speakers pass **in front** of it: people are segmented per frame, fixed things once.
- It takes the room's light: the colour of the real fixtures above it, the folds of the curtain it hangs on.
- It moves with the camera, down to the **sub-pixel shake** of an action cam hanging next to the PA.
- The picture can go somewhere else entirely for a solo (a cold tone, ash drifting in the stage light) and come back.

### 7. Makes review cheap ✅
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

## How to use it 🤖

This is a skill for an agent, not a program you run by hand. Point your agent at this repo and at your footage, and
tell it roughly who shot what. It reads `SKILL.md`, asks you a few questions (which cameras you had, which you prefer
to watch and which you prefer to hear, which one covers every song), writes them into a `show.json`
(`examples/show.example.json` documents every key), and drives the scripts from there.

Not every job above ships as a finished tool. `SKILL.md` starts with a table of what is runnable in `scripts/` and
what is described as method; `prototypes/` holds working code from real shows (per-song lyric layers, review and
publishing tools) for the agent to read and adapt.
