---
name: vibecut
description: Build a fully-automated multicam edit of a whole show from several independent camera/phone sources (fixed cameras, GoPros, phones) -- syncs every clip by audio, cleans each camera (lens/roll correction, phone stabilization, HDR->SDR), measures movement and dance-floor energy, directs shot by shot on the beat from the user's preferred video sources, mixes a soundtrack from the user's preferred audio sources, and renders through a fragment cache so later changes re-encode only the shots that changed. Works with or without a continuous camcorder master. Use this whenever the user wants an automated full-show multicam edit driven by movement/energy/performer signals. Also documents, as method only, a cinematic renderer and designed lyric visuals.
---

# vibecut: the AI director

Status: **end to end.** Proven on two full shows: one with a continuous camcorder master (the
original Nikon-anchor path, documented from "Stage 1" on below), and one with no master at all
(GoPros + phones only -- the `show.json` path in the next two sections).

## Read this first: what is in this repo, and what is only described

This document is a chronicle of two real shows, written as the work happened. Use it like this:

- **Every new show uses the `show.json` pipeline** in the next two sections. A continuous camcorder master, split per
  song, simply becomes the anchor camera. Everything from "Legacy path" down documents the first show: background, not
  a path to follow.
- **Later sections supersede earlier ones.** Review rounds changed rules, and the old statement was usually left in
  place. Known cases: the far camera's move threshold (16 s, later two phrases); dissolves (fixed length, later one
  beat long for both styles); lyric room (450 px panels, later three width tiers, later corners over the picture);
  the lyricist's silence (allowed, later "silence needs a reason"); research batching (4-5 songs per run, later one
  song per run). When two statements disagree, the later section wins.
- **Sections titled as bugs** ("A critical EDL bug", "A second, more damaging sync bug", the GoPro "sync bug" scare)
  describe problems already fixed in the scripts. Keep the rule each one ends with; there is nothing to run.

### What ships, and what is method only

| Capability | In `scripts/`? |
|---|---|
| The `show.json` pipeline: lens/roll correction, shake detection and stabilization, audio sync, soundtrack, people and movement, floor energy, the director's scene script, the cached renderer (`render_cached.py`) | **Yes, runnable** |
| The band zoom for vertical phone shots (`portrait_zoom_band.py` on `portrait_zoom.py`), song map (`song_map.py`), window stabilization (`window_stabilize.py`) | **Yes** |
| Text on a calibrated stage plane through zooms/pans (`stage_text.py`) | **Yes** |
| Dynamics map, reference-video synthesis, director agent (`dynamics_map.py`, `ref_video_scan.py`, `ref_video_synth.py`, `agents/director.md`) | **Yes** |
| Room-mic geometry per band (`mic_arrivals.py`) and the `audio-engineer` agent (`agents/`) | **Yes** |
| The multi-mic mix: standardize every source once, layered recipes, blind-test waves (see "Audio from room mics") | **Method only**, except `mic_arrivals.py` |
| Legacy master-camera path (`build_masters.py`, `build_timeline.py`, `make_song_windows.py`, `render_song.py`, `precise_audio_sync.py`, `sync_by_song_window.py`) | Yes, but tied to the first show's layout |
| Edit statistics (`edit_stats.py`, `edit_stats_report.py`, `edit_stats_html.py`) | Yes, but they read the cinematic renderer's sidecar (`shots`, `phrase_boundaries`, `style`), which `render_cached.py` does not write |
| The **cinematic renderer**: virtual push/pull moves on fixed cameras, vertical cut + fill, beat-length dissolves, phrase-snapped cuts, the body/transition cache, per-song shot overrides | **No. Method only** |
| The **lyric-visuals pipeline**: forced alignment and its validator, room map, palette map, the lyric layer and per-song effect modules, annotation tables, cut prediction, registered overlays, smoke test, gap check | **No. Method only** |
| The full-show builder (join, crossfaded show audio, chapters), instrument tab lanes, the stem-subtraction audio fix | **No. Method only** |

"Method only" means the sections give the design, the rules and the lessons, enough to rebuild the tool, not to run
it. The code lived in one show's working folder. Script names that appear in those sections and in
`agents/producer-brief.md` do not exist here: `render_cinematic.py`, `lyric_layer.py`, `lyric_annot.py`,
`lyric_fx_base.py`, `lyric_fx_NN.py`, `realign_window.py`, `realign_sections.py`, `build_annot_table.py`,
`predict_cuts.py`, `palette_map.py`, `gap_check_room.py`, `smoke_fx.py`, `merge_lyricist.py`, `vocals_tmp.py`. Asked to
"add lyrics to a song", say so first: the pipeline has to be built before it can be run.

Other skills named in the text (`bootlegcam`, `stage-movement-analysis`, `crowd-scene-analysis`, `doodle-video`,
`concert-video-pipeline`) are not part of this repo and are optional. Their scripts (`extract_pose.py`,
`analyze_audio_quality.py`, `detect_blackouts.py`, `detect_zoom_glow.py`, `batch_zoom_glow.py`, `build_song.py`,
`build_fullshow_video.py`, `demo_multicam.py`, `analyze.py`) and their virtual environments (`.venv`, `.venv-depth`, a
`band-analysis` folder) appear in commands copied from the original machine: use any Python environment that has the
packages below, and skip a step that needs a skill you do not have.

### Prerequisites

- An NVIDIA GPU. Every decode and encode goes through NVDEC/NVENC; the final codec is AV1 (`av1_nvenc`), which needs
  an RTX 40-series card or newer.
- `ffmpeg`/`ffprobe` on PATH, built with NVENC/NVDEC, `libvidstab` (phone stabilization) and Vulkan/`libplacebo`
  (phone HDR to SDR).
- Python 3 with `numpy`, `scipy`, `librosa`, `opencv-python`, `ultralytics` (it downloads `yolo11x-pose.pt` on first
  use), `torch` with CUDA (GPU lens correction, portrait zoom, depth) and `Pillow`. `lens_calibrator.py` is a tkinter
  GUI and needs a display.
- The examples use Windows paths and the `py` launcher. The title font defaults to a Windows font; set `render.font`
  in `show.json` elsewhere.

### What the pipeline expects before step 1

- Every clip is already **cut per song and named `NN-Title...`**, two-digit song number first. Files whose name does
  not start with a song number are skipped without a message.
- The anchor camera's folder holds **one file per song**; the song titles are read from those file names.
- A camera that recorded continuously must be split per song first. The legacy section shows how the first show did
  it (`make_song_windows.py`, `build_masters.py`).

### Running it, and how to tell a step worked

Set `VIBECUT_SHOW_ROOT` to the show's working folder (or `cd` there) and call each script by its full path:
`py <this skill>\scripts\sync_to_anchor.py`. The scripts are in the skill folder, not in the show folder.

- **Sync** prints `placed N clips, K verified; wrote timeline.json`. Unverified clips are dropped downstream without
  a message: see "Unverified phone clips" before going on.
- **Movement**: `extract_people.py <that camera's video folder> <that camera's people_dir from show.json>`.
- **Link** prints `<camera>: N clips, P on processed video, L with activity`. L should equal N; "0 with activity"
  means the people folder or the file names do not match, not that nobody moved.
- **Render** prints one line per song, `NN OK ... video X s vs script Y s` or `NN FAILED ...`. A failed song does not
  stop the batch, so read every line.
- **Done** means the user has reviewed every song, and then the full show is built. That builder is not shipped: join
  the song files by stream copy and build one audio track with short crossfades (see "Delivery gotchas").

### Common tasks

- **Render one song:** `render_cached.py NN`.
- **Use another camera at a given moment:** change that song's segments in `highlights_edl.json`, or list intervals
  to avoid in the file named by `director.avoid_shots`, then render the song again. Only changed shots are re-encoded.
  (`metadata/shot_overrides/NN.json`, described under review round 4, belongs to the cinematic renderer.)
- **Add lyric visuals:** not runnable from this repo. Read "Lyric visuals" down to "Review round 4" for the method and
  `agents/` for the roles, then build the pipeline.

## First: ask the user (never assume a camera combination)

Every show has a different mix of cameras and the user has opinions about them. Before writing
`show.json`, ask -- in plain words, one short list:

1. **Which cameras** were rolling, and roughly where (fixed on a stand, handheld in the crowd, vertical?).
2. **Preferred video sources**, in order ("the phone near the front is the best angle, the wide
   fixed cams are backup"). This becomes `director.priority`. Cameras not listed fill in by score.
3. **Preferred audio sources**, in order, and which camera fills the gaps. Often NOT the same as
   the video preference (a phone near the PA can sound better than it looks). This becomes
   `soundtrack.priority` / `soundtrack.bed` -- or `anchor.audio: "self"` if a camera recorded the
   board feed.
4. **Which camera covers every song** (one file per song) -- the anchor/clock.
5. **Does any camera see the dance floor**, and should the crowd get shots when it gets going?
6. **Variety**: how many shots in a row on the main camera before a look elsewhere?
7. **Performer framing preferences**, if any (e.g. someone prefers fewer shots from behind).
   Record it neutrally in `director.avoid_shots`; don't put reasons in files.
8. **Final look**: SDR (default -- see "Color" below) and the song title banner (title only by default).
9. **Output size and where things go**: 4K or 2K (at 2K a ~3K GoPro fills the frame; no inset needed),
   the review folder (render there first) and the publish folder (only on the user's go; keep 4K and
   2K side by side as e.g. `MultiCam.4K.AI` / `MultiCam.2K.AI` rather than overwriting).
   - **The layout one user settled on, with plain names:**
     - `Videos/` holds the version without lyrics;
     - `Videos.WithLyrics/` holds the version with lyric visuals;
     - `Audio/` holds the per-song FLACs;
     - each video folder has the songs, `00-Full Show.mp4` and `Metadata/`;
     - `Metadata/` holds the render sidecars, `STATS.html`/`STATS.md`/`stats.csv` and `youtube.txt`.
   - **Publish only a finished version.** A review folder being re-rendered holds a mix of old and new songs.
     Wait for the render, clean its `old/` archive, regenerate the stats, build the full show from that folder,
     copy (overwriting if the user says so), and compare file sizes.
   - **Don't rename folders that something still uses.**
     - Renaming an output folder under a pending publish would silently recreate the old name: repoint the
       publish first.
     - Renaming a source folder (the audio FLACs the renderer muxes) mid-render breaks the remaining songs:
       defer the rename until the renders finish, then update the paths in the scripts.
10. **Per-song style -- harsh or soft.** Propose a two-column split and let the user flip songs; ask why
    when you disagree and write the reason down. Harsh = plain cuts, normal-speed moves; soft = short
    dissolves, half-speed moves. The MELODY decides, not tempo or guitar weight (a heavy riff song with
    a sung melody was soft; tempo trackers rate a gentle sing-along faster than a hard rock song, and a
    loudness/onset/flatness score put the hardest song in the soft half). Don't trust audio features here.
11. **Fixed-camera moves**: virtual push/zoom on the fixed cams? Which camera is too far for anything but
    zooms? For EACH fixed camera, show one full frame with a 10 % grid and ask what the shot must keep
    (the band, the band's logo/sign) and what it must never show (PA, empty floor, a TV, people filming)
    -- that becomes its keep rectangle.
    Is the vertical cut + fill (below) welcome, and how often (default: occasional variation only)?
12. **Crowd participation moments** the user knows about (a song where the room does a gesture): the
    floor should be on screen then. Ask; don't infer it from the lyrics.
13. **Is the final audio coming from elsewhere** (a separate mixing session)? Then render video first and
    mux the delivered per-song audio afterwards; never use a recording that has gaps between songs.

Read the user's reasons as reasons: "use the phone more, the fixed cams are far and dark" asks for
ONE change (the priority); it doesn't also ask to zoom or brighten the fixed cams.

**How to run a review with the user** (they review late at night; keep the load low): one point per
message, short prose, at most one yes/no question. Show candidates as a contact sheet, ONE frame per
moment, labelled with natural numbers (1, 2, 3 -- not timestamps), so they can answer "3, 5, 7 are real".
Never start renders while they are still looking or asking; never chain the next build after a result.

## Shows without a continuous master: the `show.json` pipeline

`examples/show.example.json` documents every key. Order of steps (each script reads `show.json`
from `$VIBECUT_SHOW_ROOT`; the old name `$VIVECUT_SHOW_ROOT` still works):

| Step | Script | Notes |
|---|---|---|
| Fixed cams: lens/roll | `lens_calibrator.py` -> `apply_lens_correction_gpu.py` | interactive per camera, see below |
| Phones: shake | `detect_shakiness.py` -> `apply_stabilization.py` | **always, for every phone camera** -- not optional |
| Sync | `sync_to_anchor.py` | writes `timeline.json`; only `verified` clips are used downstream |
| Soundtrack | `build_soundtrack.py` | preferred audio first, bed fills gaps, levelled, crossfaded; per-camera stems kept |
| Movement | `extract_people.py` per camera | keeps vertical video's shape |
| Link | `link_signals.py` | timeline -> processed video + activity |
| Floor | `floor_energy.py` | dancing per second on cameras that see the floor |
| Direct | `build_highlights_edl.py` | the scene script, `highlights_edl.json` |
| Render | `render_cached.py` | fragments on demand + cache, then stream-copy join + audio |

Render ONE song first and have the user review it before the rest (`render_cached.py 01`); every
later change is cheap because unchanged shots come from the cache.

**Delivery gotchas (all hit on real files):**
- Song titles with apostrophes ("Sweet Child O' Mine", "We're Not Gonna Take It") break ffmpeg concat
  lists (both `'\''` and backslash escaping failed) and shell loops. Join through hard links with plain
  names (`01.mp4`...) and do file loops in Python.
- The full-show builder globs `NN-*.mp4` -- exclude `00-*` or a rebuild swallows the previous full show.
- Replacing one or two songs in a published full show needs no re-encode: re-join the video streams of
  the 25 song files (stream copy) and copy the existing crossfaded audio track over; lengths stay equal.
- Recompute the YouTube chapters from the actual song durations after any re-render (1 s shifts happen).
- Final audio delivered later as per-song FLACs: place each by GCC on several windows (majority of 4
  agreeing within 50 ms) and mux by stream copy; a whole-show FLAC built from untrimmed song files runs
  long -- build the crossfaded show audio from per-song windows instead (`acrossfade` 1 s, triangular).

**Color.** Phones usually record HLG HDR (BT.2020, 10-bit); fixed cams SDR. Mixed unconverted, the
phone shots look washed out next to the SDR shots. Make the final video SDR and convert the phones
(`prep: "hlg_to_sdr"`: libplacebo on the GPU, Hable curve -- visually matched the CPU zscale chain
at 2x the speed). Converting the SDR cameras UP to HLG was tried at four strengths and rejected:
it can't add range the camera never captured, and every version looked flatter than the original.

**Fragments on demand, not a standardization pass.** Converting every clip up front (HDR->SDR,
fps, rotation) processes hours of footage nobody sees and adds an encode generation. Instead each
shot's conversion + framing happens inside its fragment encode, keyed by source/in/out/chain/
title/encoder (`render_cached.py`). An unchanged song re-assembles from cache in seconds. Keep the
processed clips (`corrected/`, `stabilized/`) until the show is final -- they are the cache's sources.

**GPU first, CPU only where no GPU filter exists -- the user's standing rule, not a tuning detail.**
The first cached renderer decoded on the CPU and blurred a full 4K frame per output frame: ~4 fps per
GoPro shot, ~22 shots an hour, ~1 day for one show. `render_cached.py` now decodes on NVDEC for
every camera, scales fixed SDR cameras with `scale_cuda` (frames stay on the GPU), does phones'
HLG->SDR tone map AND resize in one `libplacebo` (Vulkan) pass, blurs the background from a 960x540
copy (the one CPU filter, at 1/16 of the pixels) and encodes on NVENC: ~0.8-1.1x real time per shot,
5-7x faster. Any step left on the CPU must be named as such and justified ("no GPU equivalent in
this ffmpeg build"), never inherited silently from an older script. **This includes analysis scripts**:
a scan that sampled frames with `cv2.VideoCapture` + seeks ran 29 minutes on the CPU; the same scan
reading frames from `ffmpeg -hwaccel cuda ... -vf fps=2 -f rawvideo -pix_fmt bgr24 -` took ~10. Before
running anything that reads video, check how it decodes, and print progress per song so a slow path
shows up in a minute. (Lens correction's full-rate 4K read is the measured exception, see below.)

**Cutting a shot out of a long clip -- three rules, each from a real bug:**
1. `-i clip -ss X` (output seek) is frame-exact but runs every frame from the clip start through the
   WHOLE filter chain and drops them at the output -- most of the render time went to filtering
   discarded 4K frames.
2. `-ss X -i clip` (input seek) alone restarts the timestamps, which changes which frames a
   29.97->30 fps conversion duplicates (not frame-identical to the reference, tested).
3. So: `-ss X-3 -copyts -start_at_zero -i clip`, trim with margin, `fps=30:start_time=0` (grid at the
   clip's t=0), cut on that grid, and take each shot's frame count from the SONG's running timeline
   (frames to its end minus frames to its start). Every cut lands within half a frame of the script
   and per-shot rounding can't accumulate (it had: one shot came out a frame short with time-based trims).

**Variable-frame-rate phones are standardized to constant 30 fps -- never trust the declared rate.**
Some phones (a Samsung at the second show) record variable frame rate: frame gaps from 2 ms to 67 ms,
and the header's `r_frame_rate` says 30, 29.97, 60 or 240 on different clips while the real rate is
~30. Check every phone camera once: `ffprobe -show_entries stream=r_frame_rate,avg_frame_rate` (they
disagree on a VFR clip), or the spread of the frame-timestamp gaps. If a camera is VFR, the standardized
fragment re-times it to constant 30 fps FROM ITS REAL TIMESTAMPS: the `fps=30:start_time=0` step in rule 3
above, applied to every source (an iPhone's steady 29.97 goes through the same grid). Any step that
computes time from a frame index or the declared rate (frame counts, `-r`, seeking by frame number) drifts
on these clips -- always work in timestamps, then let the 30 fps grid do the conversion.

**The director is a priority ORDER, not a bonus.** Crowd moment > forced variety > preferred video
sources > score. Activity has no fixed scale: 0.02-0.08 between cameras at one show, 1-2 at another
where a fixed camera saw a whole moving crowd, so a "+0.6 preferred camera" bonus still lost 22 of
~50 minutes of the preferred camera's shots. Check any hand-picked weight against the real spread of
the signal it competes with.

**Crowd moments.** `floor_energy.py` counts people dancing (shoulder bounce >= 0.03 of body height,
walking removed) inside each fixed camera's floor rectangles. A 10 s mean of 1.5 people dancing was
the 97th percentile at the second show and gave 13 crowd shots, all in the liveliest songs; 2.5 gave
one. Pick the threshold from the show's own percentiles.

**Full coverage skips near misses (known limitation).** A camera is a candidate for a shot only if it
covers the WHOLE window (the invariant below). With ~16 s windows a 23 s phone clip that starts 8 s after
one window and ends 1 s before the next is never used, however good it is. If the user asks "why wasn't
that clip used?", this is the usual answer; a fix would let the director shorten a window to fit.

**Per-clip orientation.** One phone can mix vertical and horizontal clips. Choose the framing per CLIP
from its displayed shape (width/height after the rotation tag), not per camera: a per-camera
"landscape crop" turned two vertical clips into a zoomed-in slice of the middle.

**Phone sync: the trusted-clock rule.** Phones keep good network time, but each phone has its own
steady error (~1 s behind on one Android, scatter ~0.3 s; whole-second `creation_time`). For each clip:
predict its offset from its clock plus the error MEASURED on the nearest verified clip of the same
phone; search only +-1.5 s around that (never widen -- the old +-25 s fallback locked onto a riff
repeat 21 s away); score many 4 s windows every 1.5 s (count a window at z >= 5); take the largest
cluster agreeing within 30 ms, accept if >= 3 windows and >= 40 % of the counted ones; reject any
placement that overlaps another clip from the same phone. It recovered a clip the old search had
dropped ("perfectly on sync" on review), and when re-run it also nudged OTHER clips by small amounts --
apply only the clips you set out to fix, not the whole re-measured timeline.

### Audio from room mics (no multitrack): measure, layer, blind-test

The soundtrack decides whether the video feels like the concert, so treat audio as a first-class step, not a fill-in
from `build_soundtrack.py`'s priority list. Most shows have no multitrack: room mics on cameras, phones, maybe a
console/DAW mix for some songs. The `audio-engineer` agent (`agents/audio-engineer.md`) holds the method below; run it
before building any mix or blind test and after each verdict, and give it the show's notes (room, sources, who sings).

1. **Standardize once.** Every source of a song on the anchor's timeline: offset + clock drift fitted from tapered
   GCC-PHAT windows, ONE resample (soxr), re-measured (target: within 1 ms). Phones get a lag curve (they move:
   1 m = 2.9 ms). Never EQ, mix or blind-test unaligned sources: a console comparison built on per-song console files
   cut at different offsets (and drifting ~28 ppm) was invalid and had to be thrown away.
2. **Read the room from the audio** (`scripts/mic_arrivals.py`): GCC-PHAT averaged over the song, per band, per mic
   pair. One sharp peak = both mics dominated by the same source (usually one PA). Extra peaks at the SAME lags in two
   songs = other sources: the far PA (~16 ms = ~5.6 m at one show), a stage amp vs the PA subs in the bass. A mic with
   several equal peaks is the "room" mic: it hears band and both PAs blended, and a close mic layered under it can only
   match one of its arrivals. Ask the user where each camera stood, then confirm with frames (a tripod in another
   camera's shot) and a depth map; the user may name cameras differently from the files, so use the file names.
3. **Pick a representative song** for every wave: full band, up tempo, the main singer. A solo vocal or a slow song
   hides the band's balance. Prefer a song that has a console/DAW mix too: it is the ruler for tone and timing. A mix
   of the same song from another show (another room, another desk) is a tonal reference only.
4. **Blind-test in small waves** (4-6 variants, two clips: loudest and quietest 25 s where every source has audio),
   loudness-matched (BS.1770), random names, seamless A/B. Change one thing per wave.
5. **What won, so far:**
   - With a console: the console untouched, plus the nearest camera's own stereo as a room layer (presence EQ,
     high-pass 600 Hz, -12 dB), plus the bass from a camera next to the bass amp (35-200 Hz, de-boomed, aligned per
     song to the console's bass, -3 dB vs the console's bass energy), plus a front-row phone above 600 Hz at -12 dB.
   - Without a console: the two far-apart cameras panned hard left/right (each mono, loudness-matched). With no dry
     source underneath, their 13-20 ms spread reads as width, not flam ("yes, wider"). At a second show this pair
     also beat a good stereo camera mic in the middle of the room for "surround", in both clips; layers at -12 dB
     under that room mic were too subtle to hear.
6. **Timing before dB.** The user hears a flam before an EQ difference. Align a layer to one arrival of the main
   source (per band if needed), and test competing arrivals by ear when the main source has several.
7. **Phones:** the holder's own voice is audible; clips of a few seconds add nothing; some phones (Samsung) stamp
   the END of a recording, so check a phone's clock against a camera before trusting it.
8. **Delivery:** median song at -14 LUFS, true peak limited at -1 dBTP; songs with no console are matched to the
   show median, not to their own loudness.

### Cinematic camera work on the fixed cameras (reviewed shot by shot with the user)

Virtual moves are crops of the fixed GoPros, rendered on the GPU (`libplacebo` with per-frame
`crop_x/crop_y/crop_w/crop_h` and `pos_*` expressions: sub-pixel, no jitter; NVDEC in, NVENC out).
Principles from cinematography (motivated moves, ease in/out, restraint, hold-move-hold "re-cinematography"
from virtual-PTZ research), then tuned by review:

- **One move per shot, motivated**: a slow push-in or pull-out (alternating shot to shot) toward the
  musician moving most (pose keypoint motion over the shot). Following pans between musicians
  ("re-frame when the action shifts") was tried and rejected.
- **Easing and speed**: smootherstep (zero speed and acceleration at both ends), zoom interpolated in
  log space, hold one beat at each end so the camera is STILL at every cut. Speed limit = the fastest
  moves the user liked: 0.03 log-zoom/s (they ran 0.014-0.028; 0.064 was "too fast"); a short shot makes
  a smaller move, never a faster one; pieces under 2 bars hold still.
- **Far camera = zooms only, motivated, on a little fill**: alternating in/out on every shot was
  "exaggerated, predictable" -- push in only if the main musician gets busier through the shot, pull out
  if calmer, else hold the wide (max ~1.45x). The fill is NOT the zoom: a version where the window grew
  while the picture scale stayed constant read as "moving the filling", a fake zoom. Make the picture
  scale really change and let the window shrink by only part of it:
  `pos_w = OW * min(1, sqrt(crop_w * UPS / OW))` (UPS ~1.15) -- real zoom, a thin fill only at the tightest.
- **Keep regions, not detections, for fixed cameras**: ask the user what each fixed camera's shot must
  contain (here: the band AND the band's neon logo) and what it must not (a PA speaker on one side, empty
  floor, a TV, people filming at the edge). Store one normalised rectangle per fixed camera; the wide is
  the smallest 16:9 crop holding it. Limits computed from detected people failed -- a person on the floor
  or by the PA loosened them. Pushes are crops INSIDE that wide, anchored to its TOP edge: they move
  toward the band and the logo and "never go down" to the floor; keep the outermost musician whole.
  Agree the rectangle WITH the user on a full frame: draw two yellow horizontal lines (top of the band
  incl. the logo, bottom = just below the lowest feet / stage props) and a green vertical line for the
  side never to show, and adjust until they say yes (it took three rounds: the bottom line had to drop
  below a stage prop and the performer's feet; the side line moved left so the logo wasn't cut).
  On the far camera the push target is the wide's UPPER-LEFT corner region (going up also goes left,
  toward the band, away from an empty side), and any shot longer than ~16 s always makes a slow move
  (direction from the activity trend) -- a 34 s frozen wide read as dead.
- **Busy floor widens the wide**: when >= 1 person is dancing on average over a shot (top ~12 % of shots),
  the floor-facing camera's wide reaches the crowd, still anchored high -- the user liked seeing the room
  jump, as long as the frame didn't sink to the floor.
- **Vertical cut + fill** (a 9:16 slice at nearly full sensor height on a blurred fill -- a sharp
  single-musician close-up): VARIATION only (<= 2 per song, >= 60 s apart, never in the first 20 s --
  open on an establishing shot), exactly one 4-bar phrase long.
- **Never reframe on the same camera** -- landscape -> vertical or vertical -> landscape on one camera
  reads as a cheap "pop" (a jump cut). A vertical always has a different camera on both sides: enter it
  from a phone or the song start, leave it to the preferred phone (else another camera). Entering it
  from the far wide camera was the harshest transition of all (distance, shape and angle all change).
- **Music bars matter**: find downbeats (beat phase with the strongest low-end accent) and 4-bar
  phrases (the phase whose boundaries sit on the biggest beat-synced chroma+MFCC change), then move
  every camera cut to the nearest phrase boundary within 2 bars -- if both cameras have footage there
  and the move doesn't push a camera into an avoided moment. A vertical that ran past the phrase "felt
  like the music told us it was time to change".
- **No cut while someone crosses the stage**: a dissolve while the bassist rushed to the mic was
  disliked; the fixed cameras as a stage motion sensor (torso-centre travel over 0.5 s, confident
  points only) read 0.66 body-heights/s there vs 0.13-0.24 at every liked transition. Threshold 0.35
  (flags ~4 % of a song); if every candidate time is busy, take the calmest beat within 2 beats.
- **Per-song style** (question 10): harsh songs keep plain cuts; soft songs get 20-frame dissolves
  centred on every cut (`xfade_vulkan` on the GPU; each fragment rendered with 10-frame handles, frozen
  frames only where a clip has no footage past the cut) and moves at half speed.
- **Open ideas from review, not built**: when the floor is very active, avoid fixed-cam -> fixed-cam
  cuts (go to a phone that sees the floor); the room's gesture moments (question 12) should show the floor.

### Vertical phone shots: the band zoom (official; `scripts/portrait_zoom_band.py` on `scripts/portrait_zoom.py`)

**Every vertical phone shot uses the band zoom.** It is how vertical footage is shown, not an occasional effect:
the clip opens full height but already cut below the venue ceiling, on a blurred fill, then zooms slowly on the
song's phrases until the band nearly fills a landscape frame. The picture widens as it zooms, so the side fills
shrink; it stops where the phone's real detail runs out. `portrait_zoom_band.py` is the decision layer a renderer
calls: `measure()` once per clip (portrait?, effective detail, max zoom, band limits, shake), `zoom_plan()` per shot
(the zoom ends on the last bar line before the shot's end, in whole bars at the liked speed, a partial trip when
the shot is short), `render()` -> the cached fragment. Only when a clip is not eligible (shake p95 above 150 px, or less than
one phrase after the first bar line) does it fall back to the plain framing: full height on the fill, still with
the start crop. A command line exists for single shots (see the script's docstring).

Each rule below came from a review round (the first ones on one 47 s shot, the band-only and start-crop rules at a
second show filmed from inside the crowd):

- **Limits from the band, never a fixed line.** A hand-set top line was right at the start and cut every head
  40 s later, after the operator stepped closer. Use pose data (`extract_people.py`): top = the highest band
  member's box top minus 7 % (hard: never cuts a head, and leaves room above it so the frame makes sense; 4 % put
  the frame edge on the scalp); bottom = the lowest ankle plus 3 %, capped at 92 % (soft). A ±2 s envelope then a
  1.5 s Gaussian, so the window moves before anyone would be cut.
- **Band members only.** A phone filming from inside the crowd also sees the people in front of it, and counting
  them kept the zoom from tightening (their heads and raised hands set the limits). The crowd in front is cut off
  by the frame's bottom edge and mostly seen from behind; a band member faces the room. Only people whose box ends
  above the bottom edge and whose face is visible (two of nose/eyes) set the limits; everyone big counts only when
  nobody qualifies.
- **Start below the ceiling, keep only the lights** (`top="auto"`, the default). The first seconds of a vertical
  shot showed the room's ceiling; the user asked to cut it and "just leave the lights". "About 25 %" described one
  shot, not a rule, and a skeleton-only margin above the heads still left a lot of ceiling on a shot filmed from
  further back. So the start is found in the picture: light fixtures blow out to near-white, and `lights_row()`
  takes the lowest row of blown-out spots above the band's head line (the truss nearest the band; higher trusses,
  a disco ball and the ceiling are cut away) on 1 frame/s of GPU frames; the shot opens 2 % above it. With no
  lights found (a dark venue), 6 % above the band's head line. Depth is not needed: depth models confuse the
  ceiling with the back curtain, while the lights mark exactly where the frame should start. A number forces a
  fixed fraction, still never below the head limit.
- **The zoom ends at the cut.** A 15 s shot zoomed only during its first phrase, then cut out with half-screen
  fills into a full-width camera ("we jump aggressively the sides"). The zoom now ends on the last bar line before
  the shot's end, as many whole bars as fit at the liked speed, so the fills are thinnest when the cut comes.
- **One picture width per shot.** A shot is rendered in pieces (body, dissolve handles); the sway margin that
  narrows the picture is measured over the whole shot, never per piece.
- **Quality limit from measured detail, not a percentage.** "Stop at 85 %" was arbitrary. The user's rule: never
  enlarge a pixel. A phone's nominal 4K is not real 4K, though: noise reduction, HEVC, low light and stabilization
  leave a dim stage with about 50 % of the nominal detail. `effective_detail()` measures it per clip on the GPU:
  shrink the band region, enlarge it back, and find where SSIM drops (threshold 0.9925, interpolated). The screen
  must get at least 65 % of a true output picture (SSIM about 0.996, the framing the user called balanced):
  `window height >= OUT_H * 0.65 / f_eff`. When the band needs less, open half below the feet and the rest above
  the heads, so the extra is more wall and logo, not floor. Width is always the full frame: only the height sets
  sharpness, so the picture ends slightly narrower than the output, with thin fill strips.
- **Time it in phrases.** A 2.9x zoom from far away in 10 s was dizzy, and 13 s was still too fast. "Perfect" was
  3 phrases (12 bars, phrase boundary to phrase boundary, about 0.05 log-zoom/s). Give bigger zooms more phrases.
  The zoom is in log space toward a fixed point, with smootherstep; after it, the window keeps following the band.
  Ending on a lyric stanza was tried (Whisper word times): it gave 8 or 16 bars and nothing better.
- **Shake: slow sway only, half strength** (`scripts/window_stabilize.py`). The window has spare margin, so it can
  follow the content at no quality cost (horizontally the window narrows by the sway, which costs only width).
  The motion is measured on the GPU with a robust global Lucas-Kanade; phase correlation aliased on evenly spaced
  wall planks, and CPU corner tracking was worse than nothing. Removing all the shake frame by frame made the
  image warp "like water": rolling shutter bends each frame, and parallax slides the other depths. Of four
  variants (half / vertical only / slow sway only / slow sway half) the user picked slow sway half.
- **The fill is derived data.** It reads the same stabilized window, so it never shakes on its own.
- **Blur the fill until nothing in it is recognisable.** At the old blur (sigma 4 at 640x360) people and a guitar
  could still be made out, enlarged on the sides, and pulled the eye. Of 4 / 8 / 12 the user picked 8: only light
  and colour remain.

**Cache:** `fragment()` keys each shot on everything that decides its pixels: source (path, size, mtime), in/out,
frame count, pose file, every limit, quality, zoom and shake parameter, the measured `f_eff`, output size, encoder
and `VERSION`. A hit is reused; a miss is rendered and stored with its spec. The shake path and the detail
measurement have their own caches. The frame grid matches `render_cached.py`, so fragments join with `-c copy`.

How it was reviewed: draw a 10 % grid on 3 frames of the shot (start, middle, end) and let the user say where the
top line goes; render 10 s tests first; then the full shot, then one variable at a time.

### Static landscape cameras: the band wide (`band_wide()` in `scripts/portrait_zoom_band.py`)

A tripod camera's wide used to be a hand-set keep rectangle per camera for the whole show. It failed the first
time the band moved: the singer left the keyboard to sing at centre stage, the rectangle still held the empty
keyboard corner (a third of the frame), and the bassist at the other side was pushed to the edge. Pose tracking
was there all along, but the fixed rectangle overrode it and even filtered the "musicians" to its own width.

The band wide applies the band zoom's rules to a landscape camera, per shot:

- **Band only**, as in the band zoom: a face visible, the box not cut by the bottom edge (the crowd in front is
  seen from behind), plus two rules a static wide needs: the person stays on screen for at least 40 % of the shot
  (a fan at the frame's edge comes and goes) and the box does not touch the frame's sides.
- **The smallest 16:9 window** around the band's 5th-95th percentile envelope over the shot, with 4 % air at the
  sides and **13 % headroom** above the heads, so a band sign or logo over the stage stays whole (the phones' 7 %
  cut it in half).
- **The lights row only when it is close** (within 8 % above that top). On a phone the lights sit just above the
  band; on a stage-front tripod they hang near the top of the frame, and opening there undid the zoom (1.16x
  instead of ~1.6x).
- The keep rectangle stays as the outer limit and the fallback when fewer than two band members are found. The
  push-in onto the most active musician is unchanged, now choosing among the band members anywhere on stage.

`py scripts/portrait_zoom_band.py wide <clip> <pose.npz> <in_s> <out_s>` prints the window for one shot.

### Text on the stage plane, locked through digital zooms (`scripts/stage_text.py`)
A static camera's zoom/pan is a moving crop of its full frame. Text placed in one shot's pixels breaks when the crop
changes: it falls out of a tighter shot, or sits at an angle that no longer matches. Seen first on a final chorus word:
it looked right on the full frame and wrong in the zoomed shot actually used, because the shot's top edge sat below the
text. Fix it once, generally:

1. **Calibrate each static camera once, on the full frame.** The user aligns a grid to the stage front in the
   stage-plane tool (yaw, pitch, roll, focal). Render the grid on a full frame and offer a sheet of pitch values: the
   user judges "the top leans towards the stage" far better than a slider. Save `cameras/<cam>.json`:
   `{"image": [W, H], "focal_px": f, "stage_front": {"yaw", "pitch", "roll"}}`.
2. **Place text on that camera, not on a shot.** Centre pixel (x, y) on the full frame and a width; x/y move freely, the
   camera's angles never change per text.
3. **Precompute one 3x3 per frame.** `H(f) = S(f) . Hs`: `Hs` maps sprite pixels onto the plane (fixed); `S(f)` is the
   frame's crop (x, y, width -> scale). `h_track()` returns `[N, 3, 3]`; save it next to the render. Any program then
   draws with one warp per frame.
4. **Draw at output size on the GPU.** `PlaneCompositor` warps the sprite (drawn once by PIL) through `H(f)` with torch
   `grid_sample`, only inside the sprite's projected box. Sharper than burning text into the 4K source and zooming it.
5. Text is opaque by default; keep it off people by placement (and the people masks), not by transparency.

Measured (4K AV1 static camera, 1080p out, RTX 4090): the H track for a whole song is under 1 ms; the warp +
composite is ~1 ms/frame. The first version ran at 13 fps because 4K RGB went through pipes (ffmpeg's CPU YUV->RGB on
decode: 45 ms/frame). Now 65 fps sustained: NVDEC + `scale_cuda` hand over 8-bit NV12, YUV<->RGB (BT.709) runs on the
GPU, NV12 goes back to NVENC, pinned buffers + reader/writer threads overlap the pipes. Two traps found measuring it:
the YCbCr weights were swapped (red/blue stage light flipped), and colour tags given as ffmpeg OUTPUT options make it
insert a CPU range conversion (Y off by 7); give them on the input side. Always compare a frame against the source
decoded with the right matrix, away from the text. Storage for compute: precompute the H track and the premultiplied
sprite once per song; in a renderer that already has the cropped frame, drawing is only the ~1 ms warp.

Check before any song render: `stage_text.py --keys "t,zoom,cx,cy;..."` renders a few seconds of zoom/pan over the real
clip with the text (or a grid) on the plane, and writes the H track. A camera move multiplies one more matrix into
`H(f)`, so "floating" text (parallax against a virtual move) costs the same.

### Direction that follows the music: dynamics map, reference-video synthesis, director agent
An explosive, dynamic song can't be cut by the clock. Three pieces, in this order:
1. **Dynamics map** (`scripts/dynamics_map.py NN [--stage MIC] [--crowd MIC,MIC]`): per beat, the level of the mix and
   of each stem, plus "crunch" (the other stem at 2-6 kHz). In a room recording the loudness barely moves (the PA and
   the room compress it), but the distortion does, so crunch carries the explosions. Per bar it gives an intensity
   from 0 to 1. It also finds guitar transients at 10 ms (the pre-chorus blasts), builds and drops, high-voice spans,
   and a crowd-vs-stage mic index. Sections come from `metadata/sections/NN.json`, snapped to bars. Seen on a
   room-recorded ballad: the mix moved only ~7 dB, while intensity ran from 0.11 just before the chorus to 0.82 on
   the blast (+16 dB in one hit on the guitar stem). The crowd index could NOT tell the crowd singing apart from the
   PA, because every mic hears the PA; ask the user for those moments.
2. **Reference-video synthesis**, when the user wants a song to follow its official video ("don't reinvent the
   wheel"):
   - `scripts/ref_video_scan.py <video> <outdir>` decodes on NVDEC at ~385 fps and flags repeated frames. One
     reference held only 16 new frames/s, which is part of its look.
   - `scripts/ref_video_synth.py <outdir> NN` finds cuts by structural correlation of band-passed frames. A cut needs
     the frames before and after it to disagree, so a one-frame light flash inside a shot is rejected; colour
     histograms missed most cuts in a one-colour wash.
   - It measures motion per shot with batched GPU Lucas-Kanade (similarity transform, 3-level pyramid, Huber
     weighting, high-passed frames). The self-test recovers a known zoom exactly, and 3,700 pairs take 2 s.
   - It runs YOLO pose per shot (shot size from head size) and measures light and silhouettes.
   - A chroma DTW maps every shot onto OUR performance's time and sections.
   - A person or agent then labels the subject of each shot from the contact sheets (singer, guitarist, crowd, the
     stage seen from the crowd, guitar insert, flash...).
   - Result for one 1992 video: 149 shots, median 1.23 s. Shots were one bar long in the quiet verses, 0.3-0.8 s in
     the choruses with white flash frames on the guitar blasts, and long still takes after the collapse. The edit
     followed the dynamics map almost exactly.
3. **Director agent** (`agents/director.md`): turns the dynamics map, the reference grammar, the coverage and the
   tracks into a draft shot-override file (`NN.director.json`). Every shot comes with its music reason, plus "needs"
   for anything the renderer can't do yet. A review timeline comes before any render.

### A whole song in a reference video's look (shot plan + look renderer, QA'd in rounds)
When the user wants one song to follow its official video ("analog only, the vintage look of the video"), the usual
renderer is the wrong tool: hundreds of sub-second shots, a 4:3 frame, a grade per camera role, flashes, silhouettes.
What worked on the first song done this way (132 shots, 4 minutes, about 6.5 minutes per render at 19 fps on one GPU):
- **One dedicated GPU pass.** Read the director's plan (per shot: camera, a 4:3 crop in source pixels at start and
  end, flash frames, specials). Decode each shot with NVDEC at exactly the output rate (the `fps` filter works on GPU
  frames). Crop with a constant log zoom that is cut mid-move. Shots of the lead performer follow the smoothed head
  track, and tripod cameras get a little handheld drift. Then grade, effects and grain on CUDA, and NVENC out.
- **Look recipe from the colorist's measurements, in this order:** per-camera black floor and gains; diffusion;
  crush; ONE continuous hue curve (per-band remaps tear colours into patches); luminance-preserving split tone;
  chroma blur and highlight desaturation (analog chroma is soft, which also removes hard-edged hue islands);
  halation; grain last, the same on every camera, held on held frames.
- **Stage light can be the opponent.** A rig that is 78 % blue cannot be pulled warm by a split-tone; it has to be
  remapped. The room's light did not follow the song, so the verse/chorus arc comes entirely from the grade.
- **Flashes are overexposed film, not white frames:** gain, colour washing out, and bloom into the dark around the
  light (two wide blurs). A constant veil reads as a digital overlay.
- **Old-video cadence:** about 16 new frames per second, restarted at every cut so a cut always lands on a new frame;
  the rest are held frames. Ask first, because a captured reference may show judder the original never had.
- **Audience silhouettes:** use person masks, as a "vignette that is silhouette-aware". The whole audience sinks to
  black and that black bleeds into a lens vignette. The rules that survived three QA rounds:
  - audience = instances reaching the bottom of the frame, plus limbs touching them;
  - performers are subtracted LAST, after the join and the temporal hold; any instance containing the tracked
    performer's head is a performer; give each camera its own measured performer rule;
  - hold masks over +-1 frame (+-3 smears a waving arm into a wedge); smooth the low-res mask edge;
  - when the audience covers the subject on the static camera, move the shot to a camera with a clear view instead
    of fighting it with masks (21 of 132 shots moved).
- **Lyrics in such a song:** film subtitles under the grain, with a soft dark edge that disappears in flashes. Check
  word times against the vocal stem: forced alignment stretches a word across a silence, and the title word sat 4.6 s
  late twice.
- **QA in rounds by an agent on real frames,** with the analog rule as an explicit check, every shot sampled and
  the hit frames stepped. Three rounds were needed, and round 2 caught a regression that the fix for round 1 had
  introduced (the lead performer blacked out). Re-run QA after every fix round.

**The tools, in order** (all GPU; one `look.json` per song holds every camera-, song- and people-specific number, see
`examples/look.example.json`):
1. `track_pose_full.py`: every-frame pose + ByteTrack per clip, in source px (rotation for sideways phone clips,
   a region for half a wide camera). `seg_people.py`: person masks for the cameras that get audience silhouettes.
2. `head_track.py`: the lead's head per frame, from a seed picked on a sheet, or a rule where following swaps
   people. Verify on a sheet; identity swaps are the classic failure.
3. `match_cameras.py`: floors, gains, contrast and saturation against the main camera, on the lead's upper body at
   the same moments. A starting point; see "grade to the target" below.
4. `ref_grain_shots.py` (grain per shot in the reference) and `grain_out.py` (grain in our render, same method).
5. `ref_look.py` (the look recipe) + `ref_look_render.py look.json [--lyrics] [--t0 --t1]` (the renderer).
6. `regress_cut.py OLD NEW PLAN`: shot-by-shot no-regression check against the cut the user approved.
7. `face_moments.py`: smiling / head-up / moving moments of a band member on a static camera.

**What the feedback round on an approved cut taught** (the user loved the video; the goal was a few changes, not a redo):
- **Scope first, then build.** Restate the change list in the user's words and confirm it ("only this camera",
  "extend this member's moment"). A note about one camera is not a licence to retune all of them.
- **Grade to the target, not with the same numbers.** One camera's dark crowd shots were pushed x1.9 by the shared
  per-shot exposure and its stage lights went to cream blobs: meter that camera on its HIGHLIGHTS (`meter:
  highlights`, the brightest 3 % may reach ~0.80 after the section's EV). Another camera under hard magenta light
  went washed and yellow-brown because the full palette fought the source: lower the palette strength for that
  camera only (`palette: {k, pull, sat, crush}` multipliers) and drop a contrast gamma that flattened it. Show the
  user the untouched source frame next to the options: sometimes "the source is already bad", and that decides it.
- **Option sheets, not guesses.** For a colour complaint, render the same frame 4-6 ways with `REF_LOOK_OVR`
  (camera numbers, palette strength) plus the source, label them, and let the user pick. The first round varied the
  wrong knobs (camera gains) and all six looked alike; vary what actually makes the cast (the palette).
- **Grain: measure before setting it.** Render with `REF_LOOK_GRAIN=0` and measure: after the grade every camera's own
  noise was ~0.5 (8-bit sigma), so a noisy source was NOT the problem; the added crowd-shot grain was (8.1 vs 2.2 on
  close shots). A low-resolution soft source reads grainier under the same grain: scale it per camera (`grain_scale`).
  A compressed reference capture measures far lower than any render; use its ratios between shot types, not its
  absolute level.
- **The tape edge line** (`edge_line`, on by default): an analog capture shows a hot red-magenta line down the LEFT
  edge (each scan line starts right after sync and the colour burst; the electronics and the low-bandwidth tape chroma
  ring there). Measure it on single frames, not an all-frame average (the line moves, so the average smears it into a
  soft glow). A uniform band reads as fake: drive it per scan line from what each line carries at its start, with
  streaks over 2-4 lines.
- **Band members in a lead singer's song.** Cut to them only where the lead is not having a key moment (instrumental
  gaps, a slow push where he barely sings), keep the cuts on the beat grid, and replace an existing insert rather than
  re-cutting a stretch. Guidelines the user gave: a band member is a bandmate, not a love interest, so never on a line
  sung to the beloved (check the lyric under every insert); brief, like the crowd cutaways (~0.6 s); smiling or moving,
  not staring at the instrument; don't obsess over getting someone in. Find candidates with `face_moments.py`, then a
  numbered frame sheet; the user rejects frames a smile score misses. Extend a guitarist's signature moment from a
  second camera on his hands instead of cutting away to a flash: the reference itself uses guitar inserts of 0.3-0.8 s.
- **Check a spotlight before an insert lands.** A drummer's face can white out when a spot hits it mid-shot: end the
  insert on the beat before, and meter it on highlights.
- **Verify every review video's clock.** A side-by-side watch video built with `-itsoffset` and `setpts=PTS-STARTPTS`
  showed song time minus 1.12 s; the user's picks from it were all 1.12 s early. Correlate a frame against the source
  before using times read off any derived video.
- **Keep the approved cut and diff against it** (`regress_cut.py`) before showing a new one; every flag must be a
  planned change (a re-timed shot, a planned camera).

### Calibration by layers (when the look "went too far" or the cameras don't feel like one set)
What happened on the first song: a published cut looked washed, then (after a per-camera patch) one camera went magenta;
it was unpublished and the look was rebuilt in layers, with the user and an outside reviewer (another LLM, the user as
the intermediary) judging sheets, then republished. The user's rule: the main camera's own image is beautiful; the look
must add the analog feel without destroying it. Steps, each judged before the next:
0. **How the cameras see the light.** `light_states.py` measures the stage light's colour every second on the reference
   camera (upper frame, saturated lit pixels -> red / orange / yellow / green / cyan / blue / violet / magenta). Then
   `calib_sheets.py --layer 0`: one moment per light (the purest second where every camera runs) + the user's problem
   moments, all cameras untouched side by side. It shows things no single-camera fix sees: a side camera catches
   back/side spots the front cameras don't (its "magenta" was light in its view, not its colour science); one camera
   is darkest/coolest; a phone lifts shadows (HDR).
1. **The look ladder** (`look_ladder.py look.json --cameras ... --moments ...`): the current look built up one step at
   a time from the source, with the song's exact parameters; the user says where it stops looking good. Here steps 1-4
   (normalize, diffusion, exposure, tone) were fine; step 5 (hue remap: blue -> rose) made blotchy rose/cyan islands and
   step 6 (split tone) washed everything gold. Measure the reference too (`ref_luma_compare.py`): its warm palette came
   from warm stage light (97 % of coloured pixels warm, 0 % blue) and its blacks were LIFTED (~0.067), not crushed;
   forcing 70 % blue stage light into gold is what broke the image.
2. **Option rounds.** Render candidate replacements for the breaking steps as extra rows (`--variant name='{...}'`),
   carry each through the remaining steps (the final rows are what matters), write NOTES.txt (every row, every
   parameter, observations, numbered questions) and put it on the clipboard for the user to pass to the reviewer.
   Package each round in its own folder with the context files (layer 0 sheet, reference stats) so it stands alone.
   Take the reviewer "with a grain of salt": sheets are full uncropped scenes, the real video has crops, crowd
   silhouettes and quick cuts; weigh each point against what a shot shows. What won: hue pull x0.18 (gentle; blue stays
   blue-ish), split tone x0.35, saturation x0.9, black crush x0.3 with a 0.065 lift (milky, not grey), the blue/violet
   cast rule removed (it existed only for the gold look and stripped the stage light), greens -40 % instead of killed.
3. **Per-light camera match to the reference** (`calib_per_light.py`): floor, linear gains, contrast gamma per light
   class on the lead's upper body at the same moments, then a saturation factor after the match. Replace every old
   per-camera workaround with it (`look.json` "match"); the reference camera stays untouched. A camera's leftover
   difference is often light only it sees: tame that hue for that camera under the lights where it happens (`mag_tame`).
4. **Real stretches before a full render**: render ~9 stretches covering every camera and light with the real plan
   (crops, silhouettes, cadence) next to the old cut; keep the old look behind a switch and verify the switch reproduces
   the old cut exactly on the same stretch (partial renders differ from the full one: drift seeds, cadence phase and
   per-shot exposure depend on where a render starts, so compare partial with partial).
5. **Watch the full render for colour the sheets missed.** Here a phone shot became a violet wall: the source said the
   light was magenta for 1 s and then deep BLUE (`frame_sheets.py` on the source + the same moment on every camera), so
   the purple was made by the pipeline (the gentle pull turned blue toward violet, the warm tint and a red gain pushed
   further). Fix: a purple tamer driven by the purple share of each frame of the shot itself (not the reference camera's
   light, which was blue there), smoothed over ~0.2 s: purple-violet rotates toward blue and loses saturation in
   proportion (15 deg / 38 %; 25 deg / 60 % went grey). The user's idea was variable tuning on the reference camera's
   purple index; measuring the shot's own picture catches pipeline-made purple too.
6. **Tentative cuts.** When the user changes the edit late ("put the drummer there", "you -> drummer -> guitarist, the
   guitarist when the riff comes back"), find the cut points in the stems (`vocal_gaps.py`, `stem_scan.py`), insert on
   the beat grid in a NEW plan (`plan_insert.py`), render a short preview with sound first, then the full video under a
   new name so the user can compare it with the current one; publish only what they name.
Tools for the review loop: `frame_sheets.py` (16 numbered frames of a shot, EVERY new frame of a slot as the viewer
sees it, or before/insert/after), `watch_video.py` (a band member cropped from several cameras with a verified song
clock: the user picks moments from it), `edge_line_measure.py` (measure a reference's tape edge line on single frames).

### Edit pacing: measure it, then add soft rules (`scripts/edit_stats.py`)

Hard rules and metadata define what is possible at each moment: who has footage, phrases, how far a clip can zoom,
shake, stage crossings. Soft rules are preferences the director weighs among those options. When the user asks
"are we cutting too much / too randomly?", run `edit_stats.py` on the published sidecars before answering.

What the first full show measured (25 songs, 107 min):
- 2.9 camera changes per minute and a median take of 15 s (p10 6.5 s, p90 43.5 s), slower than music videos
  (2-3 s) and typical concert films (4-8 s). That is fine when the preferred phone carries the story (43 % of the
  time, median take 43 s).
- 82 % of cuts land on a phrase boundary. Next-camera choice is far from random (0.90 bits vs 1.58 random).
- The edit READ as random anyway, because of three patterns:
  - Fixed cam -> fixed cam direct cuts were 59 % of all cuts: with the phone unavailable, the director bounced
    between the two GoPros.
  - 54 ping-pongs (A -> B -> A with B < 8 s, 17 % of cuts).
  - 11 takes under 4 s (the shortest 0.6 s), which look like mistakes.
- Soft songs were NOT slower (median 14.0 s harsh vs 15.4 s soft): the style changed only the transition type.

Soft rules the user approved from that analysis (to wire into the director):
1. **Avoid fixed -> fixed cuts and ping-pong.** Penalise a direct cut between two fixed cameras; prefer going
   through a phone. Penalise A -> B -> A when B would last under ~8 s: extend A or B instead.
2. **Minimum take of one 4-bar phrase** (~7 s at 130 BPM). A take shorter than that merges into its neighbour,
   unless that would break a hard rule (no footage, an avoided moment).
3. **Soft songs hold longer:** target take length ~1.5x the harsh songs' (on top of dissolves and half-speed
   moves), per the research: gentle songs hold angles, energetic ones cut faster.
Re-run `edit_stats.py` after the change; the targets are fixed->fixed well under half of cuts, ping-pong near
zero, no take under one phrase, and soft median ~1.5x harsh.

### Song map: what the music is doing, as director metadata (`scripts/song_map.py`)

Cuts landed on phrases, but the director knew nothing about what the music was doing inside them. The song map
gives it that, per bar and per 4-bar phrase. **Lyrics are a hint, never the source of truth**: the separated
stems carry the reliable signals.

Pipeline: separate, analyze, discard. HTDemucs splits the song window into vocals / drums / bass / other, in
memory on the GPU, in about 4 s per song. The stems are disposable (the user's rule: keep only the metadata;
re-run if more is needed), so nothing is written to disk. Whisper large-v3 transcribes the vocal stem, and the
features (envelopes, onsets, chroma, timbre bands) are measured with torch on the GPU. One Python environment
needs torch, demucs, openai-whisper and scipy.

| Signal | From | Director use (soft rules, not wired yet) |
|---|---|---|
| singing on/off | vocal-stem level | don't cut in the middle of a sung line; with no singing, the camera goes to the instruments |
| solo | guitars/keys loud while vocals are silent | go to the soloist; the moment for the fixed-cam vertical close-up |
| drum fill | onset burst in the last bar of a phrase | the classic cut point: cut as the fill ends |
| sections / chorus | Ward clustering of chroma + timbre + vocal share + drums + energy; repeating lyrics | chorus starts are the strongest cuts and the time for wides; verses hold on the singer |
| energy per phrase | full mix + drum density | busy sections get shorter takes, calm ones longer |
| crowd | repeating hooks + dancing counts | show the room when it sings along or dances |
| banter | voice with the band silent | not music |
| grid check | where stanza-first lines start in the phrase | flags a phrase grid shifted by a bar |

What review taught:
- **Language per song, from a table the user confirms** (they flipped nothing). Detecting it per 30 s window
  failed: banter made a Spanish song "English", and Whisper then invented English lines.
- **Whisper's hallucination rule must be the combined one.** Sung lines over music score no_speech_prob around
  0.9, so dropping on that alone threw out every lyric. Drop only when no_speech > 0.6 AND avg_logprob < -1.0,
  plus compression ratio > 2.4 and stock phrases ("Thank you", "Subscribe to the channel"...).
- **Sections need more than chords.** A live mix barely changes harmony or level between verse and chorus, and
  chroma alone put a whole song in section A. Adding timbre, vocal share and drum density recovered verse /
  chorus / breaks in a song the user knows well.
- **Fills and the grid shift are per song.** Fills were clear in some songs (7) and absent in others (0). The
  suggested phrase shift came out -1 in five songs, +1 in three and 0 elsewhere, and changed with small
  transcription differences, so check it by ear before moving any grid.
- Live vocals are hard: Whisper still misses whole sung stretches. This is why singing on/off comes from the
  stem level, not from the text.

### Director rules from the second review round (signals wired in, then tuned on real songs)

The song map, the vertical zoom metadata and the pacing statistics went into the director. Then the user reviewed
songs and every rule below came from a specific moment they pointed at.

- **The preferred phone wins wherever it covers.** Any fixed-cam take the preferred phone fully covers becomes the
  phone's. Its picture is better and it moves naturally, and the far fixed camera often shows the phone operator
  filming, which "looks silly". A camera change is also never made AWAY from the preferred phone.
- **Section starts are camera-change points.** A natural cut the user pointed at (a bridge starting after a drum
  build-up, the voice coming back in) was never a cut, for two reasons. The director scored ~9 s windows with no
  idea of song structure and picked the same fixed camera on both sides. Then ping-pong removal merged the short
  inserts around it into a 62 s take. Rule: at each section start (song map letter change), if the current take
  has run at least 1 phrase and at least 1 phrase remains, change camera there, phone first. If the boundary falls
  mid-line, cut in the breath just before the voice comes back (here 0.9 s before the boundary). This also splits
  the over-long takes the pacing rules created (cuts per minute had halved, with 30 takes over a minute).
- **Vertical zoom inside the director:**
  - **Start:** on the first BAR line after the shot starts. Not at the cut, and not at the next phrase (waiting a
    phrase made 23-30 s shots ineligible).
  - **Length:** set by the trip at the liked speed (about 0.05 log-zoom/s), at least 2 phrases. A dim clip that can
    only zoom 1.7x needs 2 phrases; a 2.9x trip needs 3.
  - **Partial zooms are fine:** a shot too short for the whole trip zooms over the whole phrases it has, at the same
    speed. "Only by being able to do it, it gives better shots: wider, more dynamic."
  - **Skipped:** horizontal clips, and clips with raw shake p95 over ~150 px.
- **Far fixed camera: two phrases never sit still.** Shots of at least 2 phrases always make a slow move,
  direction by the activity trend, with a 2-beat tolerance (beat tracker vs phrase grid). A 16 s threshold left
  exactly-two-phrase shots (15.2 s) frozen. The move planner must use the SONG's beat: a 123 BPM constant left
  over from the first test made holds and phrase lengths wrong in every other song.
- **Dissolves on the beat.** Harsh songs: half a beat, an eighth note (A/B at 6 and 10 frames; 6 felt right at
  139 BPM = 6.5 frames). Soft songs: two beats (A/B at 24/30/35 frames; about 29 at 126 BPM). Centred on the cut,
  which is a downbeat, so the crossfade's midpoint lands on the beat. That gives 5-11 frames (harsh) and 24-44
  (soft) across one show's tempos.
- **A secondary phone can be not worth it.** A/B the same moments against the preferred phone before investing in
  it. One side-angle phone (behind keyboards and drums, stage lights into the lens, darker) lost 3 of 3 and became
  a last-resort fill only: no zoom, no pose extraction, no re-sync of its unverified clips.

- **The preferred phone has a ceiling.** "Phone first" plus "never cut away from it" produced a whole song as one
  3-minute phone take (and a 5-minute one). The phone keeps priority, but after 4 phrases (harsh) or 6 phrases
  (soft) a section start may cut away from it, to the fixed camera that does NOT show the operator filming. The
  cut-away only needs footage until the next section start; then the phone comes back. A cut-away required to
  cover the whole rest of the phone's take never found footage, so it never happened.

### Cache: shot bodies and transitions are separate fragments

The first dissolve version cached each shot WITH the extra frames its dissolve needed. Changing the dissolve length
(beat-based: harsh 0 -> 3 frames per side, soft 10 -> 14) changed every shot's range, so every key changed and the
whole show re-rendered for more than an hour. The user called it: "body and transitions are separated in the
cache; transitions are only cached when needed (on miss)".

```
cut at b, H = fixed margin (24 frames), h = dissolve frames per side (<= H)

A body:      [ a+H_before , b-H )              key: A's source + range       -> never depends on h
transition:              [ b-H , b+H )         key: A piece, B piece, h, H    -> rendered on a miss only:
                           A ... [blend 2h] ... B    A over [b-H, b+h), B over [b-h, b+H), xfade on the GPU
B body:                          [ b+H , c-H )
song = body + transition + body + ...  joined with concat -c copy (no full-song re-encode)
```

- **Margin per cut:** min(H, a third of either neighbouring shot), so a short shot keeps a body. A missing handle
  at a clip's end becomes frozen frames inside the transition. The A/B handle pieces are deleted once their
  transition exists.
- **Measured on one song:** first run 14 bodies + 13 transitions; a re-run had everything cached; changing the
  dissolve 6 -> 10 frames re-rendered only the 13 transitions (about 1.5 s of video each).
- **Pieces of a moving shot must share the whole shot's plan.** For moves, the keyframes are evaluated on the
  shot's own clock and shifted per piece. For the vertical zoom, detail and the shake path are measured over the
  whole shot (`portrait_zoom.fragment(ref=...)`). Measuring per piece crashed on a 0.3 s handle (no frames to
  sample), and would have framed and stabilised the body and its transition differently: a visible jump.
- **`xfade_vulkan` gotcha:** it passes untouched frames straight through, still in their own input's upload pool.
  With more inputs or longer dissolves, `hwdownload` failed with "Input frame is not in the configured hwframe
  context". A `scale_vulkan=w=iw:h=ih` before the download re-renders every frame into one pool.
- **Whole-song GPU assembly was CPU-bound.** NVENC sat at 5-24 % while one ffmpeg burned CPU, because every frame
  went CUDA decode -> system RAM -> Vulkan -> RAM -> NVENC. Re-encoding only the transitions removes that.
- **Still to do:** skip a song whose plan (shots + dissolve) matches its existing sidecar; and find the ~3.5 min
  per-song planning overhead (tempo and stage-motion recomputed every run) before calling the assembly
  "seconds".

### Unverified phone clips: re-run them with the trusted-clock rule, then let the user pick

Five clips of the preferred phone stayed unverified, one of them the user's favourite footage of a song ("really
fun videos ... discarded"). The timeline had placed each by an audio match 4-24 s away from what its clock
predicted ("far_from_clock"): a repeat of the same phrase. Searching ±1 s around clock + the phone's error
MEASURED on its verified clips of that song (here -0.1 to -0.8 s) gave one dominant peak per clip (correlation
0.53-0.80 against 0.29-0.43 for the runner-up). Show the user a short video per clip with the top 3 placements
back to back (a big number 1/2/3 on screen, final song audio at each placement) and let them pick by ear before
marking the clip verified. The rule was already in this skill. It just hadn't been re-run for this phone's
leftover clips: run it on every phone, every time.

### Lyric visuals: concert-style kinetic typography on the fill (reviewed song by song)

The blurred fill beside vertical shots (and, by choice, the edges of a full-frame shot) can carry lyric visuals the
way a stadium LED wall does. These are key phrases treated as design, appearing exactly when sung. They are NOT
karaoke.

**Text and timing.**
- **The words come from the user's lyrics, never from Whisper.** Whisper wrote "young and racist" for "young and
  restless".
- **Word times come from forced alignment** (MMS-FA, torchaudio, GPU) of those lyrics against the Demucs vocal stem.
  The stems are temporary and deleted after.
- **Whisper's own word times were 0.3-1 s off on live singing.** So was matching vocal attacks one by one.
- **Align in two steps.** One global forced alignment drifted 4-8 s on repeated hooks: the written lyrics have a
  fixed number of repeats and the live performance does not. 26 % of lines drifted more than 1 s.
  1. Run one global MMS-FA pass.
  2. Correct its drift with Whisper anchors: the lines Whisper heard clearly, shifted by the song's measured
     Whisper offset. Lines between anchors are interpolated.
  3. Re-time each line with MMS-FA inside a ±1.5 s window.
- **Order-only matching of the lyrics against Whisper text failed.** Whisper mishears too much: 50 of 62 lines found
  no match.
- **Sparse anchors flag good lines.** In a repeated chorus Whisper heard 4 sentences in 45 s, and its interpolated
  anchors landed 1.4 s late while the local alignment sat exactly on the 8-bar repeat. Accept a flagged line if it
  sits on singing at a plausible pace and within ~1.6 s of its anchor. The musical grid (identical repeats every N
  bars) is the better check for choruses.
- **Spell numbers out for the aligner** ("sixty-nine"), and merge them back to one written word.

**Where text can go.**
- Text goes only where the panel keeps ≥ ~450 px per side. Measure the zoom's REAL framing from its plan; a
  conservative estimate left text visibly off-centre.
- Lay each phrase out once, at the narrowest width it will have on screen. Re-wrapping while a zoom widens the
  picture read as the phrase repeating.
- A phrase ends where the room ends: at a cut to a full-frame camera.
- Match per-clip metadata by camera AND name. Two phones produced clips with the same name, and one landscape clip
  borrowed the other phone's "vertical" metadata.

**Two ways to choose the text.** The user found that the automatic mode "works best as long as we have the forced
alignment".
- **Automatic:** every reliable line inside the chosen moments, word by word, with the song's title words big. A
  curated version (2-3 phrases, from a visual-production review) lost to it.
- **Annotated:** the agent reads and understands the song, then writes an annotation per line: intent, key words,
  visual concept, keyword-only or full line, panel, group, escalation. A production-designer subagent turns the
  concepts into exact specs (fonts, sizes relative to the panel, colours, entrances in frames, effects quantised to
  the beat), and the renderer implements them.

  On a song about a dangerous beautiful man the hook "bello" became a gold stack with a heartbeat. "Peligroso" was
  red with an RGB split. The plea "¿por qué me haces esto? dímelo" sat on one panel and the "BELLO" answer on the
  other. On a song asking the wind to tie two lovers and time to stop, the chorus had wind streaks, ribbons weaving
  around "amárranos", and a tick ring around "tiempo". On "detente" EVERYTHING FREEZES, and the user noticed it
  ("the words stop vibrating"). Each of the three repeats grows: bigger, the other panel, then both panels.

  For the user, understanding the song is the whole point. Always annotate from its meaning.

**Rules that came out of review.**
- **Audio-reactive letters, without drawing an equalizer.** Use the doodle-video skill's 14-band spectrum (60 Hz-7 kHz,
  log spaced, per-band 10-95th percentile normalisation, ×0.8 decay). Each letter takes one band; the band lifts,
  scales and brightens it.
- **Treatment by song style.** Harsh songs: words slam in (2-frame 115 % overshoot plus a flash) and cut out. Soft
  songs: words rise from blur over 0.3 s and dissolve over 0.7 s.
- **Typography that is too straight reads as stiff.** A "TIEMPO" in a straight sans was "odd". Curved along its
  ring, with letters riding the audio, it worked.
- **Plain verse lines must not look typed.** Centre them in balanced rows, feature the longest content word (bigger,
  another font), and drop each word in on its beat.
- **Text over a full-frame picture is allowed, never on a face.** Use the clip's pose data for head boxes and pick a
  face-free height per phrase and panel. A panel with no free height gets no text. Big bold letters on a musician's
  face "may aggravate" them.
- **Call and response must not collide.** A plea holds through its answer but yields to the next line on its panel.
  A minimum hold never runs into the next line on the same panel.

**Engineering.**
- Text is a cached layer burned into the pieces that touch a moment, so other pieces are never touched. The cache
  key MUST include a hash of the drawing code and the annotation. Without it, a design fix silently served the old
  piece.
- Text frames depend only on their time. Draw each piece in up to 6 parallel chunks (consumer-GPU NVENC session
  limit), each with its own ffmpeg (frame-accurate seek on a re-encode), and join them with `-c copy`. Frames with
  nothing on screen are written blank without drawing.
- Never overwrite a version the user praised while iterating. Archive earlier renders (`old/<name> (<timestamp>)`)
  and give new variants another name.
- Cut review samples with the audio re-encoded, and check that both streams start at 0. A sample cut with `-ss`
  before `-i` and audio `-c copy` kept ~1 s of negative audio pre-roll. Players disagreed, and the user tuned a
  phantom "+1 s" lyric offset that was really this file bug.

**A "frame jump" on a phone shot was the stabiliser, fooled by stage lights.** At first it looked like real camera
motion: the frame timestamps were a perfect 30 fps, and a 2× zoom magnified the jump. Measuring frame-to-frame
motion in three places settled it:

| Source | Motion per frame |
|---|---|
| Phone original | 1-2 px, smooth |
| Phone stabiliser output | a 17 px jump on the exact frame the stage light switched from purple to green |
| Final video | the same jump |

See *Blinking lights fool motion estimation* below for the fix. Motion-compensated interpolation (ffmpeg
`minterpolate`, given 4 frames of context) can soften a single bad frame, but fix the cause first.

### Second big review round: notes, then groups, then root causes, then systematic fixes

The user watched every song and dictated short notes ("song, second, what"). The process that worked:
1. **Collect.** Log every note verbatim in a FEEDBACK file and fix nothing yet. Notes can be scratched later (one
   was: "she didn't record at that time").
2. **Group.** Sort the notes by kind: lyrics with meaning, text room, timing, glyphs, beat motion, the director,
   missing text.
3. **Root cause.** Find each group's cause in data or code, measured and not guessed. Two first guesses were wrong:
   - A cut away from a great phone shot was not the phone ceiling: the phone covered only the start of a long
     fixed-cam take.
   - A song with "no text" was not a render bug: its phone shot had turned out to be landscape after a metadata
     fix, so the hand-picked lyric window was stale.
4. **Fix systematically.** Fix in code so every song gets it, then re-render only the affected pieces (the
   fragment cache does that).

**Two versions of every song.** Render one without lyrics, to judge cuts, transitions, zoom and camera work. Render
one with lyrics, where every song gets the meaningful words, "without overdoing it, but every song gets
something". Use the same cache; the lyrics version only re-renders the pieces that carry text, plus any shot the
lyric-aware director changes. Put them in two folders.

**Edit statistics as a page.** `scripts/edit_stats_report.py <folder> [<previous folder>] [--annotations <dir>]
[--title "..."]` writes `STATS.md`, `stats.csv` and `STATS.html` next to the videos. The page has:
- stat tiles;
- a per-song stacked bar of camera time, with hover values;
- a sortable per-song table: cuts per minute, shot median, min and max and which camera held the longest take,
  cuts on a phrase line, verticals and zooms, short A-B-A ping-pongs, dissolve length, the director's pacing
  counters, and lyric lines chosen against those with a panel;
- a comparison line against the previous round.

The text version, `scripts/edit_stats.py`, is still there for the console.

### Lyrics for every song: researcher, then lyricist, then designer agents (`agents/`)

Three subagents, each with one job; the definitions are in this repo's `agents/` folder. **Install:** a skill's
`agents/` folder is not registered automatically. Copy `song-researcher.md`, `lyricist.md`, `kinetic-typography.md`
`lyric-qa.md` and `colorist.md` (and `audio-engineer.md`, for the soundtrack) to `.claude/agents/` (project) or `~/.claude/agents/`
and start a new session. If an agent type is
unavailable, spawn a general-purpose agent and tell it to read the file and act as that role. `producer-brief.md`
is not an agent definition: it is the prompt for one general-purpose agent that prepares one song. The agents
describe roles; the scripts they mention are not shipped (see "What ships" at the top).

The roles:
- **`song-researcher`**: who wrote the song, when, why it matters, who sings it and how. Then the subtext: the
  metaphors, who speaks to whom, the turn in the last chorus, call and response. It writes a reading; it doesn't
  design. Its quality bar is a reading the user loved. Run one per 4-5 songs in parallel.
- **`lyricist`**: which sung words matter, line by line. A hero word plus at most one or two supporting words; the
  full line only for the hook, a dialogue line or the song's turn. Repeats get fewer words. Leave silence. It
  never rephrases: only sung words, in order, because their times come from the alignment. It never drops a
  negation.
- **`kinetic-typography`**: turns the reading and the annotation into an exact render spec (Wp-relative sizes,
  hex colours, beat-quantised effects).
- **`colorist`**: owns how the picture looks, not the words: colour washes and tritones for split-screen panels,
  grading between cameras, colour transitions. Its first rule came from a review: a flat duotone killed a sparkle drum
  kit's shine, so washes are tritones that keep highlights white. It hands back numbered review sheets (always with
  "Original") and an exact colour spec.

The chain is:
1. The researcher writes the reading; the agent (you) finalises it.
2. The lyricist chooses the words.
3. You write the annotation (`show`, `words`, `key`, optional `panel` L/R, optional `at`).
4. The designer writes the spec.
5. You implement it, render and check.

Pass the user's own notes to the agents as requirements: "X on the left, Y on the right", "this word is sung
long". The researchers also caught facts that change the visuals:
- A lyric the user misremembered (a name).
- A line that contains a slur, which must never be shown.
- A song whose own artist stopped performing it over gun violence: no gun imagery.

**Copyright rule for agents.** One research batch was blocked mid-output for reproducing lyrics. Ask agents to
cite only fragments of at most 5 words plus the line time, and to put only the first 2-5 words of a line in the
annotation's `text` field. The renderer matches lines by fragment.

**Renderer rules added in this round:**
- **Zoom in and keep the text.** Zooming in is preferred, but text then shrinks with the panel instead of
  disappearing. The panel floor is 160 px; under 300 px only the hero word(s) show. "Don't say 'I didn't write
  anything because there was no space after the zoom'."
- **A negation is never dropped,** even in a one-word panel. "take" alone flips "not gonna take it".
- **Collapsed alignment.** When the local alignment put several different lines on the same start (one line
  showed before it was sung), use the line's Whisper-anchored time. The annotation can also pin a time with
  `at`, for shouted call-and-response hooks the aligner misplaced, or a long held word.
- **Held words move with the beat.** A word sung longer than a beat pulses on each beat (+12 %) and vibrates:
  "fire awaaaay", "take".
- **The director knows the lyrics** (lyrics version only):
  - never cut away from the phone while a chosen line is being sung;
  - in songs with no phone footage, a fixed camera may turn into a vertical slice during phrases that carry chosen
    lines, so the words get side panels (up to 3 extra verticals per song).

**Corrections from the next review: a fallback is not a new default.** The user's note had been "while the zoom
leaves no room, fall back to fewer words". It was over-applied in two ways, and the result was called "dull":
- **The lyricist's keywords became the default for every line.** A wide panel showed "guys" instead of "Me and some
  guys", and loose keywords kept stray punctuation ("vale piensen,", "quit,").
- **Every song lost the look the user loved.** It moved from the warm automatic look (cream text, soft glow,
  title words in orange, full phrases that vanish quickly) to an undesigned generic one.

Rules now:
- **The word count adapts to the room, line by line:**
  - a wide panel (450 px and up) shows the whole sung line;
  - a medium panel (300-450 px) shows the lyricist's picked words;
  - a narrow panel shows the hero word, and a negation is always kept.

  A line the user split across panels, or pinned to one, stays exactly as picked.
- **Never replace a look the user praised in order to fix something else.** Keep it as the base, and send any new
  per-song design to the designer agent, building on that look.
- **A line leaves one beat after its last word is sung** (at least 1.5 s on screen). Holding until the next line
  on the same panel left words "on forever".
- **The cut follows the text.** No cut, from any rule, may fall inside a shown line. It moves to just after the
  line (the outgoing shot runs on, if its clip has footage), or else to just before it. Each shot keeps at least
  half a phrase. A cut in the middle of a phrase read as "split brain".
- **The user's examples are illustrations, not specifications.** ("Jimmy / quit" showed the idea of fewer words; it
  was not a required layout.)

**Director rule from this round, for both versions: the preferred phone wins the START of a fixed-cam take.** The
"phone first" rule only replaced fixed-cam takes the phone covered completely. A great phone shot lost a 20 s take
it covered for its first 8 s.

Now the phone takes the start, under these limits:
- whole bars;
- at least one phrase;
- the fixed camera keeps at least one minimum take;
- a phone take that then runs straight on is joined.

The preferred phone's ceiling went up from 4/6 to 5/7 phrases (harsh/soft).

### Rolling the designed lyrics out safely, and what each pilot taught
**Roll out in growing batches.** Design one song and get it approved, then 2 more, then 3. Each pilot surfaced a
general bug before it could spread to 25 songs.

**One shared look, one small module per song.** The approved song's code became a shared base: phrase layout, the
warm glow, title-word emphasis, word entrances and exits, and the room-adaptive tiers. Each song then adds only its
signature details in a module of its own, drawn from the designer agent's spec. Include the base and every module
in the render cache key, or a change to the base never reaches the cached pieces.

**Re-aligning collapsed lines: jointly, then validated.** A whole-song alignment can collapse repeated lines, so
words go missing from the screen even though the panel has room. The first repair aligned each line alone inside
one voice block and kept the best score. It was wrong twice:
- one voice block often holds two or three lines;
- forced alignment always places a line somewhere, and scores of different lines can't be compared.

A line came out 3.6 s late, and the user caught it. Now:
- the lines of a section are aligned together, in sung order, with a wildcard token between lines for breaths;
- a result is accepted only when every word sits on detected singing (±0.3 s), there is no gap over 1.5 s inside
  a line, lines are ordered without overlapping, and the pace is plausible (0.6-7 words/s);
- a rejection prints where every word landed, so the cause is visible;
- verify with timestamped frames before reporting.

**When the order of a repeated chorus can't be confirmed, show its meaning instead of every line.** One chorus
repeats the same phrase in an order the lyrics file didn't match, and nothing validated. Its meaning is the
repeated shrug of the title phrase, so the screen showed only that phrase, stacking up on its sung onsets. The
user loved it. A block with no evidence of singing stays empty.

**Cuts and text: think in visible text blocks, not single lines.** Moving a cut out of one line put it in the
middle of the line before it, because the two overlapped on opposite panels. The rule now:
- merge every line's on-screen span (entrance to exit, any panel) into continuous text blocks;
- move a cut that falls inside a block to the block's nearest edge, toward the shot that has room for text first,
  within the clips' footage and keeping at least a bar per shot;
- repeat until stable;
- every render prints "cuts inside text", which must be empty.

**Two room bugs the pilots found:**
- A line starting a few frames before a shot with side panels measured zero room and was dropped. Measure the
  room from the first frame that has panels.
- The "no cut-away while a line is sung" rule kept a horizontal phone clip that has no panels. It then cancelled
  the fixed camera's vertical slice, which did have room. Apply the rule only to vertical phone clips.

**Publishing a mixed set.** The lyrics folder can mix approved designed songs with songs still on the previous
version. Never publish an undesigned look the user called dull. Rebuild the full show from the exact set, check
that video and audio lengths match, compare each copy's size with its source, and give the upload text a title
that says which version it is (for example "| With Lyrics" or "| Full Concert").

### The room-map workflow: every sung line with room gets text (a production line of agents)
The designed rollout still left whole verses empty. One song lost 14 lines, and the reason was structural: "room"
had only ever meant side panels, so lines sung over horizontal shots never reached the lyricist, and the lyricist
left silences by default. The band leader: "this song could be almost fully written, so many good stuff".

**The chain now, per song:**
1. **Room map before any agent runs.** For every sung line: "panel" (side-panel width over the line), "pic" (corner
   boxes over the picture with no head in them for the whole line), or "none". Measure it on the rendered no-lyrics
   video at 2 fps: panel width only inside zoom/vertical shots, heads from a pose model on the same frames.
2. **Lyricist with the room map.** Every sung line with room shows something. Silence needs a reason: repeat,
   echo, filler, unreliable, slur. Corner lines carry at most 3 words; panel lines show the whole line when it fits.
3. **Timing, validated.** Collapsed or overlapping sections are re-aligned jointly (forced alignment) and only
   validated results are used. Two validator additions:
   - singing of 3 s or more inside the window that no line covers means a line is missing from the text (a repeat
     of a chant was left out and the old validator passed);
   - a held one- or two-word line may be slow.

   Speech-to-text is for discovery only (what is sung, its order, shouts missing from the lyrics file). No
   speech-to-text timestamp is ever drawn.
4. **Designer.** Every chosen line, in its room. Corner text uses one shared tier in the base look: frame-pixel
   sizes, a soft dark plate and a drop shadow. Never aim for "sparse".
5. **Implement, smoke-test, gap-check.** Draw one frame at each line's start, middle and end with the song's
   module before rendering (a missing import cost a full render). Then check that every chosen line has an event.
6. **Render, then QA on real frames, then publish.**

**A QA agent, taught with every past review note** (`agents/lyric-qa.md`). It reviews each render on timestamped
frames and returns PASS or issues with timestamp, likely root cause and who fixes it. It found things the automated
checks passed:
- text on screen through a 26-frame crossfade (the cut check tested only the cut instant);
- a corner line over the stage sign, a monitor, an exit sign (the room map only knew faces);
- a praised panel line that lost its panel because a new corner line merged into its text block and pushed the cut;
- signature effects too small to read on a phone.

**Director rules that came out of QA:**
- Text blocks for cut placement are padded by half the song's dissolve, not a fixed 0.1 s.
- Corner text and panel text merge into one block only when they truly overlap. A cut between them is where the
  room changes, so it is where the shot should change.
- A cut that still can't leave the text becomes a plain cut: no crossfade under words.

**One producer agent per song, for scale.** Passing every specialist's report through the orchestrator does not
scale to a whole show. A producer agent plays lyricist, timing and designer for one song from a shared brief,
writes everything to disk (picks, validated fixes, spec, module, line table) and passes the smoke test and gap
check. The orchestrator keeps what must be serial or independent: rendering (one at a time), QA and publishing.
- **Copyright.** Agents were stopped by the content filter for typing lyrics. Picks use word indexes into the
  lyrics file, files are built by scripts that read it, and no message carries more than 5 lyric words.
- **GPU contention is real.** Six producers running speech-to-text, room maps and previews beside a render
  saturated the GPU: encoder and decoder errors, dead background jobs, agents waiting for hours on files that never
  came. Cap the concurrent GPU jobs, use one render queue with retry, and wake agents whose waiters died.
- **A fix found by QA goes back to the song's producer**, who knows its module.

**Distinctive screams and crowd shouts are signature moments, never filler.** A shout the audience knows may be in
no lyrics file. Find it in the audio (speech-to-text on the stem and the full mix), confirm it with a validated
forced alignment on a tight window, and give it a bold crowd treatment.

**Registered overlays.** Effects tied to a performer's body (doodle bursts on claps, tracked with pose and beat)
are saved as a transparent layer plus a registration file per song, and re-applied after every render of that song,
so a re-render never loses them. Lessons from the clap overlay:
- a clap counts when the beat, the clap sound and raised arms agree;
- when the pose is unsure, use the nearest sure position;
- a burst always sits above the head;
- short pose dropouts under stage light are bridged.

**Extending an approved song.** When the leader asks for corner text on a song he already approved, the approved
lines must stay pixel-identical. Add rows; never restyle.

### The artist's identity and the video's palette (a song loved, "but it doesn't look like the band")
A heavy-metal cover came out with effects the band leader loved and lettering that could have belonged to any song.
Tracing it through the chain showed a gap between two roles:
- the researcher had one line on the artist and nothing visual (it had been run for several songs at once, and
  nobody asked what the band LOOKS like);
- the designer treated the shared base look as the whole look and never chose a font.

Now:
- **Research, one song per run,** adds: the artist's visual identity in that era (logo lettering, cover art,
  colours), the genre's visual codes, the song's place in the band's story, its meta-meaning (slogans, rituals,
  memes), what the audience does, and a "do not" list (logos to evoke but never copy, imagery the artist rejects).
  It ends with hand-off lines for the designer, the lyricist and QA.
- **A palette map of the video** (per shot: dominant colours, brightness, how bright and busy each corner is),
  measured before designing, like the room map.
- **The designer takes shapes from the band and colours against the video:** the hook and title words carry a nod
  to the artist's lettering; one main palette per song is chosen for contrast over all its shots. The shared base
  still gives layout, tiers, timing and legibility.
- **QA asks:** does the hook's lettering look like this artist, and does the text sit in the picture's palette?
- Songs already approved keep their look unless the band leader asks.

### Review round 4: hand-fixed shots, fixing a wrong note, drawings that follow people
The band leader reviewed the designed lyric videos song by song. Most notes were small, and each one became either a
tool or a checklist item.

**Hand-fixed shots (opt-in, per song).** Some requests are exactly what the pacing rules remove: "he says the line,
she answers, the camera goes to each of them, line by line", or "cut to the other camera before my mistake". A file
`metadata/shot_overrides/NN.json` lists shots `{start, end, source}` (optional `mode`, `hold`, `cut: "plain"`,
`join`) that REPLACE whatever the director scheduled in their span. It is applied after every director pass, in both
versions (with and without lyrics) and in the cut prediction, so nothing merges or moves them and the prediction
equals the render. `join` melts an override into the director's shot of the same take next to it, which lets one file
end at the same time in both versions although the director's own cut differs between them. Regression rule: the
predicted cuts of every song without an override file must be byte-identical before and after touching this code.
- **Call and answer:** cut in the middle of the gap between the two voices (validated word times), plain cuts when
  text sits on both sides, each line living entirely inside its own shot. Check whether the answer really exists for
  every line: the first answer was missing from the lyrics and was found by its higher register.
- **A drawing tracked on a person** (a halo over a praying singer) is tracked per camera and switches camera with
  the cuts; a tracker's start rule that worked on one framing picked a bystander on another.

**A wrong note.** Two tools, used together, and "cut" means the picture only:
1. Move the camera away before it starts: to a framing that does not show the player, right after the previous lyric
   line has left the screen (the dissolve needs its text-free margin).
2. Lower only that instrument: separate it with a source-separation model on an excerpt, then
   `new = mix - k(t) * stem`, with short ramps placed between notes. Everything outside the window stays bit-identical
   because the mix itself is never re-synthesised. Apply it to the MASTER audio file every render reads, keep the
   original beside it, and verify: samples changed only inside the window, tags and cover intact. Measure honestly:
   the low band dropped far less than the nominal 10 dB because the kick drum shares it; at the bass-note
   frequencies it was 8-9 dB.

**Instrument tab lanes.** On a portrait shot with blurred side panels, the notes being played can scroll as two
vertical tab lanes (guitar on one side, bass on the other; draw as many strings as the instrument has). Fingering
comes from tabs the band supplies; timing comes from the recording's onsets; detected pitch only confirms, and where
the performance differs from the tab, follow the audio and list those places for the player. Find the tuning first
(fret numbers stay as written whatever the absolute pitch). It is a registered overlay, and it must fade out before a
slow zoom grows the picture into the panel.

**Words that were never said there.** A joke line was force-aligned onto the first matching words; its last two
words scored near zero and were reported as "buried under the lead voice". The band leader corrected it: a spoken
invitation first, then the joke screamed over the chorus hook. A forced line whose words score near zero is probably
not said at that point: ask what is really said. A line sung over a hook follows the hook's rhythm, and still gets
its own forced alignment.

**The band leader's ear is an anchor.** One bridge had unvalidated timing; he said one phrase was sung four seconds
earlier than drawn. A joint, ordered re-alignment of the whole list with his time as a hard constraint validated every
line, showed the items come at a steady spacing, and moved the section's punchline by eight seconds.

**Checklist items that came out of it** (all in `agents/lyric-qa.md`): a speech bubble's pointer ends beside or above
the head, never across the face, for its whole life; signature drawings need time to be enjoyed (about 2.5 s, and a
moving object completes a journey); corner text on a zoomed fixed camera sits inside the picture at its smallest
size in the shot, slam overshoot included (the blurred border itself is the approved style); an on-screen title can
differ from the file's title (`display_title`).

**Running it.** One render at a time through a queue. Forty frame-hashing workers starved the renders and one failed
with an OS handle error: cap helper jobs at a handful of processes. An agent with no file activity for an hour is
stalled: stop it and resume it from its transcript. Re-checks are cheapest when the SAME reviewer is resumed with an
old-versus-new comparison of the whole song. An approved video is moved to the archive, not copied: no second copy
stays in the working folder.

### Blinking lights fool motion estimation

Bright stage lights facing the camera (blinders, strobes, colour washes) look like camera motion to every motion
estimator: vidstab, feature matching and phase correlation alike. A solo with 83 light-flash frames in 10 s gave:

| Stabilisation | Jumps over 12 px | Largest jump |
|---|---|---|
| Plain phone stabiliser | 20 | 54 px |
| Light-proof phone stabiliser (detection on `format=gray,histeq`) | 10 | 24 px |
| Phone original, no stabilisation | 12 | 24 px |

Rules:
- **Detect phone motion on a light-normalised copy.** `apply_stabilization.py` now runs vidstabdetect on
  `format=gray,histeq=strength=0.6` and transforms the real frames.
- **Treat dense light flashes as a "don't stabilise here" hint.** A frame-to-frame brightness step over 6/255, or a
  colour step over 10/255 at low resolution, marks a flash. Where they are dense, skip the zoom window's own
  stabilisation too. The user picked "light-proof phone stabiliser, no zoom stabilisation" by eye on a
  side-by-side of the three versions, numbered 1/2/3.

Workflow that worked: 1-minute A/B/C... variants of ONE song, then 5-second clips with one transition
each (a harsh song with plain cuts, a soft one with dissolves) so every transition type is judged in
isolation, then the whole show. Keep the preferred phone's priority: the moves are for the fixed cams.

### Performer framing: a detector the user trains in two rounds

For a "fewer shots of X from behind" preference: crop X's head from the SKELETON (head keypoints, else
above the shoulders) -- not the top of the person box, which follows raised arms and scored hands as
"back of head". Score each crop with CLIP zero-shot (face-with-glasses vs back-of-head prompts) AND a
small logistic probe trained on CLIP embeddings of the user's labelled frames; a frame counts only if
both agree. Validate leave-one-moment-out before trusting it (an arms-raised veto looked good and
failed on a real back view with an arm up). Show a numbered contact sheet, one frame per moment; the
user labels "real / almost / wrong person" -- false alarms in close shots were a DIFFERENT person in
the performer's usual spot, so check identity before calling the classifier wrong. Fix confirmed
moments surgically in the scene script: leave the camera on the last beat before the turn, come back
on the first beat after, plain cuts, no leftover under 2 s, replacement = neighbouring shot's camera,
else preferred phone, else another fixed cam. Re-render only the songs that changed.

### Lessons from the second show (no master, GoPros + phones)

- **GCC-PHAT locked onto window edges** (lag = -(len(ref)-len(sig))): PHAT whitening turns a window's
  hard start/stop and sub-80 Hz rumble into the strongest feature. `audio_sync_utils.prep()` (DC
  removal, 80 Hz high-pass, Tukey taper) fixed it; use `gcc_phat_robust()` in new code.
- **Two agreeing windows can agree on the same wrong chorus repeat** when a clip is short and its
  windows overlap. For cameras with a trusted clock (phones with network time), reject an offset more
  than 2 s from that camera's median clock error (10 of 89 clips; a frame check sided with the clock).
- **A fixed camera's clock can be off by most of an hour** (54:39 here): two phones agreed within a
  second across ~50 clips, which pinned it. Chaptered cameras are compared to the anchor per song.
- **CuPy + an NVENC batch at the same time reset the GPU** ("invalid device"), killing the batch mid-clip
  and leaving truncated files. Sync now forces the CPU FFT; audit output durations after any batch.
- **Vertical phone video was squashed** to 1920x1080 for detection (~3x sideways), skewing detections
  and the phones' activity scores. `extract_people.py` now keeps the displayed shape (1080x1920).
- **Appearance matching (CLIP) confused two look-alike band members** (sunglasses, black tees) even with
  every member as a reference. Movement identifies people far better: the seated person is the
  drummer, a guitarist who never leaves the mic isn't the one walking around. Follow a performer's
  skeleton track from a moment that's clearly them; re-picking "whoever stands in their spot" each
  frame grabbed the wrong person as soon as they walked.
- **"Face not visible" is not "turned away"**: tight phone close-ups crop the head out entirely and
  read as a back view to a keypoint test. Require the head region in frame before calling a back view.

## Lyric versions: one layer per song, and timing from what was sung (prototypes)

Code: `prototypes/lyric-layers/` (working copies from one show, not wired into `scripts/`; its README lists every file
and its state). Three lessons, each paid for with a rejected batch:

- **One layer per song, per show.** A lyric design is its own file, written from an idea about that song: it may draw
  an object, show six words, or show every line. A shared spec-driven engine plus one brief produced 14 videos that
  differed only in font and colour ("take away the font and nothing is left"). Share only the plumbing with no taste
  in it (word times, the free-space map, compositing, encoding); keep any effects engine as a toolbox a song may
  borrow from.
- **Notes are guidelines for that song, not rules for all.** Hardening what the band leader said about one song into
  a requirement in a brief or in code is how the look-alike batch happened.
- **Forced alignment times words; it does not decide what was sung.** A live singer repeats, skips, reorders and
  shouts to the room. Use the karaoke/MIDI lines as the anchor and the transcript of the performance for what was
  sung: anchor each line on its near match, re-anchor at the next near match when they stop agreeing, label voice
  with no line (ad-lib, repeat, unclear), never force a line onto it, and run forced alignment last, inside an
  anchored line's window (`prototypes/lyric-layers/anchor_align.py`). A validator that only asks "is there singing
  here" passes anything inside a long chorus.

## Review rounds: the mistakes that cost a week (read before any cut or lyric work)

One show (23 songs, with and without lyrics) took more than a week of the band leader's review, mostly for the same
mistakes repeated song after song. The full list and the tools that now prevent them are in
`prototypes/review-round/README.md` (prototypes: throw-away code that worked once). The whole working set of that show at wrap-up, with the later lessons (composited objects that float, checking frames by counting, publishing bookkeeping): `prototypes/show-wrap-up/README.md`. In short:
1. **Never cut while words are on screen.** A line stays until the voice ends (vocal envelope) plus reading time; cuts
   go in the gaps between lines; an animation finishes in its shot; a line that must cross a cut carries over formed,
   never rebuilt. Run `qa_cuts_vs_lines.py` after every cut or timing change.
2. **Never put words on people.** People map over the line's whole time on screen; side bands on narrow shots first.
3. **Timing:** forced alignment on every line with both vocal stems agreeing; human taps are the baseline when they
   exist; layers build their blocks from the timing file, not by hand per shot.
4. **One timeline convention** (video vs song time with `start_at`), **lines matched by text, not index.**
5. **Checks, not memory,** for what was already ruled out: obstructions, unflattering angles, focus, duplicates.
6. **Concepts from the song and the room** (real light, stage plane, real crowd), small lyrics, no props or clip-art.
7. **Bookkeeping:** move metadata with the video; join full shows on raw streams with exact timestamps.
8. **Run lean:** one GPU job at a time checked right before launch, at most 3 agents, scripts before agents for QA.

## A fixed camera with something in its way: trace the obstruction, fit framings against it

When a static camera has an obstruction in view (another camera's tripod, a speaker stack, a pillar), shots that show it
get rejected. Do not guess a safe zone and do not draw one straight line: a straight line drawn for a leaning tripod was
too cautious and cut off a player standing beside the tripod's pole. What was approved at first sight:

1. Grab one full-resolution frame from the corrected file the renderer reads; crop the obstruction with a 100 px grid
   (`ffmpeg -vf crop=...,drawgrid=w=100:h=100`) and read its edge per height range: camera body, head, pole, then the
   leg slanting out. Write it as a piecewise edge in a calib JSON (`examples/obstruction.example.json`).
2. Draw the edge back on the frame and show the band leader before using it. Check it on frames from a few songs.
3. `prototypes/lyric-layers/obstruction_rects.py CALIB --fit FRAME OUT`: the largest 16:9 framings at five sizes pushed
   tight against the edge, each containing the players' band of the frame. Show them; they become the camera's
   allowed framings for the director.
4. `--check PLAN...` lists every shot or panel of that camera whose framing touches the obstruction (start and end
   rect over its whole height, + margin). Fix by moving the framing right of the edge when the subject is still well
   framed there, else switch to another camera on the same subject. The check must report 0 before rendering.
5. A recut moves things under any lyric art placed per shot: re-place the art and re-render the lyrics version too.

## Legacy path: the first show (one continuous camcorder master)

Everything from here to the end documents the first show: a camcorder that recorded the whole concert, split per
song, with camera names (`nikon`, `iris`, `nova`) and folder names from that show. **A new show does not follow this
part**; it uses the `show.json` pipeline near the top, with the camcorder as the anchor. Read on for background: why
each design choice exists, and the bugs that shaped the scripts. "Stage 1" is camera metadata and the timeline,
"Stages 2-3" are the director and the renderer of that show. Commands here were copied from the original machine and
name other skills and environments (see "What ships" at the top).

This skill was first built as a thin layer over several existing skills, not a reimplementation of their
logic:
- **`bootlegcam`** -- per-clip technical metadata (`analyze_audio_quality.py`, `detect_blackouts.py`,
  `detect_zoom_glow.py`), the `clip_override` boost/only data shape (the eventual target shape for this
  skill's own automated director output), and `build_fullshow_video.py`'s per-song concat pattern
  (the architecture Stage 3 needs to avoid bootlegcam's own documented one-giant-filter-graph RAM
  blowup at whole-show scale).
- **`stage-movement-analysis`** -- band-member pose/activity extraction (`extract_pose.py`,
  `analyze.py`'s per-second activity math).
- **`crowd-scene-analysis`** -- track/appearance classification for people in frame, and
  `demo_multicam.py`'s GCC-PHAT audio-sync + camera-switch skeleton.
- **`doodle-video`**'s `pick_window()` -- precedent for combining a movement signal and an energy
  signal into one score.

The `show.json` pipeline is show-agnostic: its scripts read cameras and folders from `show.json`. The legacy
scripts are not: without a `show.json`, `build_highlights_edl.py` falls back to the first show's camera roster, and
`render_song.py` and `sync_by_song_window.py` expect that show's layout.

## Stage 1 — camera metadata + unified timeline

### 1. Song windows (ground truth every other camera is checked/assigned against)

Any camera that already produces one file per song with a correct real-world clock (e.g. a GoPro set
to chapter-per-song, or any camera a human already split/labeled) can be turned into the reference
song-windows CSV:

```powershell
py scripts\make_song_windows.py <camera_dir> <out.csv>
```

Output columns: `song,creation_time,duration` -- `song` is the source file's own basename, so the next
step recovers both the song number and a human-readable title from it.

### 2. Masters/ folder (bootlegcam's own `NN-Title[-X].ext` convention)

```powershell
py scripts\build_masters.py --out <Masters dir> --song-windows windows.csv ^
  --labeled <name>=<dir>              # already "NN-Title...ext", any suffix normalized away
  --raw <name>=<dir>                  # no song label; assigned by real-timestamp overlap
  --offset-corrected "<name>=<dir>=<seconds>"   # like --raw, but the camera's clock is off by a
                                                 # known constant (see "Finding a clock offset" below)
```

- A `--labeled` clip's real timestamp is sanity-checked (not trusted blindly) against the song window
  its filename claims -- a mismatch prints a warning, doesn't stop the run.
- A `--raw`/`--offset-corrected` clip whose real `[start,end)` overlaps TWO songs becomes a bridge
  clip, named `NN-MM-Title to Title-X.ext`, same convention `bootlegcam` itself uses for a clip that
  bridges a song change.
- Letters (`-A`, `-B`, ...) are assigned **per song bucket**, not per contributor -- one contributor
  routinely has several clips for the same song (restarted recording, multi-clip coverage), so the
  letter must stay unique within that song's file listing, not just unique per source. (Real bug hit
  and fixed building this: assigning one fixed letter per contributor silently overwrote 9 of 91 clips
  the first time this ran, since two contributors' multi-clip songs collided on the same letter.)
- `--offset-corrected`'s correction is baked into the OUTPUT file's own `creation_time` metadata via a
  lossless remux (`-c copy`), never left as something only this script's in-memory state knows -- every
  later stage reads a self-consistent file.
- Writes `<out>\manifest.json`: every clip's final name, source contributor, and real `[start,end)`
  window -- the clip-level backbone of the unified timeline.

**Finding a camera's clock offset** (needed for `--offset-corrected`): compare the same song's
real-world start time from the reference camera (song-windows CSV) against the suspect camera's own
`creation_time` for that song's file, at 2-3 well-spread songs. A constant offset across all of them
(not drifting) confirms a one-time wrong clock setting, not real drift -- use that constant. First
hit at Microsoft Give 2026 (2026-10-23): one GoPro's clock read 19 days 16:19:18 behind, confirmed
identical across 3 anchor songs before trusting it as a flat correction.

**Clock metadata gets you to the nearest second; it does NOT get you frame-accurate sync --
verify with real audio cross-correlation, not just `creation_time` math.** Hit at Give 2026: after
the whole-day clock fix above, GoPro1/GoPro2 still LOOKED visibly out of sync in an actual render
(a cut to GoPro landed on the wrong beat/moment). GCC-PHAT audio cross-correlation of each GoPro's
own audio against the Nikon master (same technique `crowd-scene-analysis/scripts/demo_multicam.py`
already uses for its camera sync) found a consistent **~0.88s** residual error, present on BOTH
GoPro1 and GoPro2, confirmed via 8 independent measurements (z-scores 14.5-29.9, all comfortably
above a z>8 confidence floor) spread across the full ~90-minute show -- not a drift that grows over
time, a roughly CONSTANT sub-second offset on top of the whole-second clock correction. Likely
cause: GoPro's `creation_time` tag reflects something like when recording was triggered, not the
true timestamp of the first captured frame -- a known category of camera/encoder metadata quirk,
not something specific to this one correction. Fixed by shifting every GoPro1/GoPro2 clip's
`start`/`end` in `timeline.json` by the measured constant (not touching the underlying files,
since `timeline.json` is the one thing every downstream script reads). The `gcc_phat()` function
is ~10 lines (FFT-based phase correlation, see `demo_multicam.py`) -- cheap enough to re-run this
verification on any future show rather than trusting whole-second clock math alone. If a future
measurement shows the error growing with elapsed time instead of staying flat, that's real clock
drift, not this fixed-latency quirk -- fit a linear correction against elapsed time instead of a
flat constant in that case.

### 3. Per-clip technical metadata (reused as-is from `bootlegcam`)

No new code needed -- these already work against any Masters-convention folder:

```powershell
py <bootlegcam>\scripts\windows\analyze_audio_quality.py <Masters> <Metadata>
py <bootlegcam>\scripts\windows\detect_blackouts.py <Masters> <Metadata>
py <bootlegcam>\scripts\windows\batch_zoom_glow.py <Masters> <Metadata>
```

Each writes one `<clip>-<type>.json` sidecar per clip into the shared `Metadata` folder.
`analyze_audio_quality.py` deliberately skips clips whose name starts with `00-` (soundcheck/
pre-show, same convention `bootlegcam` itself uses) -- a `null` for those in the timeline is
expected, not a bug.

### 4. Per-clip audio energy, person detection/activity, and depth (new, generalized)

Three new scripts, all under `scripts\`, all needing the `.venv`/`.venv-depth` environments
already set up for `stage-movement-analysis` (reused, not duplicated -- see that skill's
SKILL.md "Setup" if they don't exist yet):

```powershell
# CPU-only, cheap. Needs stage-movement-analysis's .venv (has scipy):
<band-analysis>\.venv\Scripts\python.exe scripts\audio_energy.py <Masters> <AudioEnergy>

# GPU (YOLO11x-pose, same model/fps as stage-movement-analysis's extract_pose.py, but NO
# role-matching -- every detected person gets a per-clip-local track_id, nothing claims two
# tracks in different clips/cameras are the same real person):
<band-analysis>\.venv\Scripts\python.exe scripts\extract_people.py <Masters> <People>

# GPU (Video Depth Anything vits, reusing stage-movement-analysis's own vendored checkpoint by
# path -- not copied). Needs extract_people.py's output first (samples depth at its detections'
# locations) and the SEPARATE .venv-depth environment:
<band-analysis>\.venv-depth\Scripts\python.exe scripts\extract_depth.py <Masters> <People> <Depth>
```

Why these had to be new instead of reused directly: `stage-movement-analysis`'s
`extract_pose.py`/`extract_depth.py` assume a single fixed Nikon wide shot with exactly 4 band
roles at known stage-position anchors (`demo_labels.ROLES`). A phone/GoPro clip's framing is
arbitrary -- one person close-up, several people, a pan across the room -- so role-position
priors don't apply. `extract_people.py` detects however many people are actually in frame and
tracks them locally (greedy nearest-centroid matching across sampled frames, bridging a short
occlusion gap) purely to measure movement continuously; it makes no identity claim beyond "this
is probably the same person for the next few seconds within this one clip." Expect real
fragmentation (one real person showing up as several short-lived track_ids) on a shaky/zooming
phone clip -- this is a known, accepted limitation of a first pass, not something worth
over-engineering before Stage 2's design is settled; the per-second activity curve (mean and max
speed across whatever's currently tracked) is usable signal even with imperfect continuity.

`extract_depth.py` also writes a coarse per-clip "room depth profile" (a downsampled grid of the
clip's own median depth map) independent of any detected person -- useful on its own for
understanding a camera's framing of a small, boxy room (e.g. "this camera's left third of frame
is all near wall") when deciding how to crop/zoom later, not just how far a given performer is.
Depth is the slow step: unlike the 10fps-sampled pose/activity work, Video Depth Anything needs
every frame at the source's native fps for temporal consistency, so a 60fps clip costs ~6x a
10fps-equivalent one -- budget real time for this across a whole multicam Masters folder.

### 5. The unified real-world timeline

```powershell
py scripts\build_timeline.py --out timeline.json ^
  --masters-manifest <Masters>\manifest.json --song-windows windows.csv ^
  --canciones <concert-video-pipeline show folder>\Canciones.txt --nikon-songs <Songs-4K> ^
  --metadata-dir <Metadata> --audioenergy-dir <AudioEnergy> --people-dir <People> --depth-dir <Depth>
```

Every other script in this skill works in a camera's own local/internal time. This is where
everything moves onto ONE real-world UTC axis -- the question Stage 2's director logic actually
needs answered ("what was happening, for real, at 19:42:10 UTC, across every camera that was
rolling"), not "what's at frame 1234 of this one file."

The Nikon continuous master has no `creation_time` of its own -- `concert-video-pipeline`'s
`Songs-4K` output is split by a human reading the INTERNAL recording clock off `Canciones.txt`
(`"01-Summer Of 69,00:53:13"` = 53:13 into the raw recording). Real-world time for the Nikon is
recovered by an AFFINE FIT: for every song number in both `Canciones.txt` and the reference
`--song-windows` CSV, `real_utc_start - internal_seconds` should be one constant if the Nikon's
internal clock runs at a true, non-drifting rate. Confirmed for Give 2026 across all 22 songs:
offsets spread only 10 seconds show-to-show (well inside the slop of a human reading a
minute:second timestamp off a scrubber) -- the script takes the MEDIAN across every matched
song, not a single anchor, and prints the full spread so a future show with a worse spread is
obvious immediately rather than silently trusted.

The output JSON is an INDEX, not a data dump: large/binary per-clip signals (a zoom/glow trace,
a depth npz) stay as file-path pointers, not inlined. It's meant to be re-run as more Stage-1
scripts finish -- nothing requires every signal to exist yet; a sidecar that isn't there yet is
just `null`.

### Optional: per-camera lens/roll correction (GoPro wide-angle footage)

A GoPro's wide-angle lens shows real barrel/fisheye distortion, and a GoPro that's just hand-set
on a stand (not surveyed/leveled) usually has a few degrees of roll tilt too -- both need fixing
before that camera's footage is usable for cuts/crops later, and `bootlegcam`'s own `build_song.py`
has no lens-correction step of its own (its filter chain assumes already-rectilinear source).

Three scripts: `scripts\lens_calibrator.py` (interactive GUI), `scripts\apply_lens_correction.py`
(CPU batch render), and `scripts\apply_lens_correction_gpu.py` (GPU batch render -- **use this
one for any real batch**, see "GPU vs CPU" below; the CPU version exists mainly as a reference
implementation and a no-GPU fallback).

```powershell
# 1. find one camera's correction INTERACTIVELY (GUI, live preview) against one representative
#    frame -- there's no reliable way to recover the exact GoPro model/FOV-mode setting from
#    file metadata after it's passed through this skill's own remuxing, so this is calibrated by
#    eye against the real room (wall seams, mic stands, speaker edges), not guessed from specs:
py scripts\lens_calibrator.py <one_frame.png>

# resume known-good geometry on the ORIGINAL (not pre-corrected) frame -- sliders start at these
# values instead of the usual first-guess defaults, so re-opening the tool to dial in shadows/
# brightness/blacks doesn't mean re-dragging k1/k2/rotation/crop back to where they already were:
py scripts\lens_calibrator.py <one_frame.png> k1 k2 angle_deg crop_top crop_right crop_bottom crop_left

# 2. apply the locked-in values to every clip for THAT camera (one calibration per camera, not
#    per clip -- a GoPro mounted once for the whole show has one fixed lens/roll correction):
<band-analysis>\.venv\Scripts\python.exe scripts\apply_lens_correction_gpu.py <Masters> "<glob>" <out_dir> ^
  k1 k2 angle_deg crop_top crop_right crop_bottom crop_left [--parallel 3]
# add `--demo <start_sec> <duration_sec>` to render a short snippet of one clip first, before
# committing to a full-length batch run across every clip for that camera. `--shadow`/
# `--brightness`/`--blacks` pass through tone adjustments (see below); omit all three to leave
# tone untouched and apply geometry correction only.
```

`lens_calibrator.py`'s sliders: `k1`/`k2` (barrel correction, negative = un-fisheye), `rotation`
(degrees, **positive = clockwise** -- easy to get backwards when thinking in words like "rotate
right", since that's ambiguous between "turn the content clockwise" and "make the right edge
go up", which are opposite operations), four independent crop sliders (top/right/bottom/left)
with a "lock aspect ratio" toggle that applies one further CENTERED trim on whichever axis ends
up oversized so the output always lands back on the source's own aspect ratio without silently
overriding whichever sides were actually dialed in, and three independent TONE sliders --
`shadows` (0-1, local lift that fades to ~0 in bright areas, so stage lighting highlights don't
blow out), `brightness` (-1 to 1, flat global shift, affects highlights too -- unlike shadows
this CAN blow out or crush), `blacks` (-1 to 1, Lightroom-style: negative crushes toward more
contrast, positive lifts toward flatter/hazier). All three operate on the LAB L channel only
(hue/saturation of actual stage lighting untouched) and have NO ffmpeg-filter equivalent -- only
`apply_lens_correction.py`/`apply_lens_correction_gpu.py`'s own `--shadow`/`--brightness`/
`--blacks` flags reproduce them for a real render; the "Save" button's printed command line is
the authoritative source for the exact flags to use, including these.

Opening one of this tool's own earlier saves (filename contains `_k1...`) is detected
automatically and resets k1/k2/rotation/crop to neutral (0) instead of the usual starting
guesses, since the geometry is already baked into those pixels -- re-applying it would double-
distort. This auto-detection only fires when no explicit CLI values are passed; the resume-mode
CLI args above always win.

### GPU vs CPU -- use GPU, the CPU path cost real days on this project

`apply_lens_correction_gpu.py` runs the same k1/k2/rotation/crop math as the CPU version (same
`build_remap`/`crop_box`/`apply_tone` functions, imported directly -- not re-derived, so results
match what was approved in the GUI either way) but as `torch` CUDA `grid_sample` calls instead of
`cv2.remap`/`warpAffine`, encoding via NVENC (`h264_nvenc`) instead of libx264. On an RTX 4090
this was roughly **7x faster** than CPU on real full-length 4K60 GoPro footage (a ~46min/clip CPU
render became ~6min/clip) -- CPU software x264 encoding of 4K was the actual bottleneck, not the
per-frame remap math itself.

`--parallel N` runs N clips' pipelines concurrently (threads -- cv2 decode and torch CUDA calls
both release the GIL during the actual work, so this is real overlap, not just interleaving). A
single clip's pipeline barely dents the GPU on its own (`nvidia-smi dmon -s u` showed low single-
digit % on the `sm`/`enc` columns running one clip alone); `--parallel 3` pushed `sm` up to
60-100% and meaningfully cut total wall-clock time for a multi-clip batch. Start at `--parallel 3`
and watch `nvidia-smi dmon` while it runs -- back off if NVENC starts erroring (consumer GPUs
have historically capped concurrent encode sessions, though this wasn't hit at 3 on a 4090).

**NVDEC decode was tried and reverted -- don't re-attempt without re-proving it on a timed
before/after.** Decoding via `ffmpeg -hwaccel cuda` is fast in isolation (~36fps raw for this
footage), but wiring it into the script via a background reader thread + queue made the full
pipeline SLOWER end-to-end than plain `cv2.VideoCapture` decode (3m15s+ vs 56s for the same 30s
demo clip, abandoned before it even finished). Best guess: each raw 4K frame is ~25MB, and
shuttling that through Python twice per frame (decode pipe -> queue -> encode pipe) costs more in
Python/GIL/memory-copy overhead than NVDEC saves over cv2's already-reasonable decode speed. A
real fix would mean keeping frames in GPU memory end-to-end (NVIDIA's VPF/PyNvVideoCodec, not
plain ffmpeg subprocess pipes) -- a bigger lift, not done here. Batch size for the GPU transform
(`--batch`, default 16) also isn't worth tuning further: the transform itself is sub-millisecond
on a 4090 regardless of batch size, so it was never the bottleneck -- a quick batch=64 test came
out slower than batch=16, almost certainly from unrelated pipeline noise, not batch size itself.

Found building this for Give 2026's two GoPros: despite being similar camera hardware, GoPro1
and GoPro2 needed genuinely different k1/rotation/crop values -- mounting angle and exact framing
differ per camera, so a value found on one camera is a reasonable STARTING point for calibrating
the next one, never a value to copy over unchanged. GoPro's in-camera FOV modes (Linear/Wide/
SuperView) have very different distortion strength (roughly 90°/120-130°/170° by third-party
measurement, not an official spec); `ffmpeg`'s own `lenscorrection` filter is a simple two-
parameter radial model that matches a moderate ("Wide"/"Linear"-like) distortion reasonably but
visibly overcorrects into the opposite (pincushion) bend if pushed toward "SuperView"-strength
`k1`, so don't assume a stronger `k1` is always a better correction -- compare against real room
geometry (see below), not just "more correction = more correct."

`apply_lens_correction.py` deliberately reimplements the SAME remap/rotate/crop math as
`lens_calibrator.py` (imported directly, not re-derived) rather than handing the chosen k1/k2 to
ffmpeg's own `lenscorrection` filter for the production render -- that filter uses a different
distortion model, not guaranteed to reproduce the exact result a human approved in the GUI.

**Measuring the actual roll angle, not guessing it:** an automated Hough-line vertical-deviation
measurement (`cv2.HoughLinesP` + filter to near-vertical segments + weighted-mean/median angle)
is far more reliable than eyeballing a handful of rotated preview images, but only once the input
is restricted to real architectural lines:
- Ceiling LED light strips are the brightest, highest-contrast edges in a typical conference-room
  shot and get picked up as fake "lines" by Canny despite not being structural -- either crop them
  out of the detection region entirely, or suppress very bright pixels first (a `curves` tone
  limiter before edge detection) so they can't produce an edge at all.
- Floor carpet texture produces hundreds of short, high-contrast, near-random-angle edges that
  overwhelm real signal if the floor is left in the detection region -- crop it out too; restrict
  to a wall-only vertical band (excludes both the ceiling lights above and the floor below) for a
  clean result.
- Cross-check across multiple independent samples (a tight band-only ROI, the full-frame wall
  band, a different crop) rather than trusting one run -- genuine agreement across differently-
  cropped detections (this skill's build: three independent measurements landing within 3.0-4.1°
  of each other) is real confidence; a single run's number alone isn't.

### Required for every phone camera: handheld-shake detection + stabilization

`bootlegcam`'s own `build_song.py` already reads an optional `shakiness-report.csv`
(`steadiness_score()`/`load_shakiness_map()`) if one happens to exist beside a Masters folder, but
nothing in that skill ever generates one -- a real gap, filled here for phone clips (GoPros get fixed
mounts and lens correction instead; phones get handheld).

```powershell
<band-analysis>\.venv\Scripts\python.exe scripts\detect_shakiness.py <Masters> <out_shakiness.csv> ^
  [--sample-fps 5]
<band-analysis>\.venv\Scripts\python.exe scripts\apply_stabilization.py <Masters> <shakiness.csv> ^
  <out_dir> [--threshold 12.0]
```

`detect_shakiness.py`'s metric (`jitter_std_px`, the exact column name `build_song.py` expects):
sample frames at a low fixed rate, estimate frame-to-frame global motion via phase correlation
(`cv2.phaseCorrelate`), then take the STANDARD DEVIATION of that displacement across the clip -- not
its mean. A smooth intentional pan has large but CONSISTENT displacement (low std); handheld jitter
has small but ERRATIC displacement (high std) -- std, not raw motion magnitude, is what actually
separates "camera is moving on purpose" from "camera is shaking."

`apply_stabilization.py` is threshold-gated on purpose: only clips above `--threshold` get the
two-pass `vidstabdetect`+`vidstabtransform` re-encode; everything else is hardlinked through
unchanged. Stabilization has a real visual cost (a slight crop, occasional warping on fast content)
that isn't worth paying on footage that's already steady. The motion-estimation/warp itself
(`libvidstab`) is CPU-only -- no CUDA path available for that filter -- but the final encode uses
NVENC (`h264_nvenc`), same reasoning as the lens-correction GPU script below: software x264
encoding of 4K was the real cost, not the per-frame filter math.

Two layered ffmpeg filtergraph quoting gotchas hit building this, both from the same root cause (a
Windows path handed to an ffmpeg filter OPTION, where `:` is a key=value separator):
- A drive letter's literal `:` must be escaped as `\:`, and backslashes read more reliably as forward
  slashes in a filter string -- the same fix used everywhere else in this project.
- That alone isn't enough once the path also contains spaces (ordinary for a clip filename) -- the
  whole value then needs wrapping in single quotes, e.g. `result='D\:/path/with spaces.trf'`, or
  `vidstabdetect`/`vidstabtransform` fail to parse the filtergraph at all despite the colon being
  escaped correctly.
- And a literal apostrophe INSIDE a filename (e.g. `...Lovin' You...`) then terminates that wrapping
  single-quoted value early, breaking the parse the same way again, one layer up. ffmpeg's own
  escaping rule for a quote inside a quote is to close the quote, emit an escaped quote, then reopen
  it (`'` -> `'\''`) -- `quote_val()` in `apply_stabilization.py` handles all three layers together;
  use it rather than hand-building the filter string again.

### Known gotchas (hit building this for real footage)

- A long CPU-bound batch job left running unattended can get silently killed by low system memory
  pressure, well before it's actually done -- hit on a CPU `apply_lens_correction.py` run for
  GoPro2 that died mid-clip-15 with no error, leaving 20/23 clips actually written to disk (the
  rest just silently missing, not corrupt). Always check the OUTPUT FOLDER'S clip count against
  the source folder's, don't trust "the job looked like it was progressing" or an empty/stale log
  (see next point) as proof it finished -- diff the two directory listings before assuming a batch
  is complete.
- A batch script's own print()-based progress log can sit completely empty, or frozen at an early
  line, for the ENTIRE run, even though real work is happening -- Python stdout is block-buffered
  (not line-buffered) once it's redirected to a file instead of a terminal, so progress lines only
  actually land on disk in bursts, or all at once at exit. Don't diagnose a job as hung from an
  empty/stale log file alone; check the output folder's file sizes/timestamps and `ps`/`nvidia-smi`
  for real liveness instead.
- `apply_lens_correction_gpu.py`'s `--parallel N` run can leave the python process alive for a
  while (observed: still running several minutes later) even after every expected output file is
  already written and matches the source clip count -- don't assume "process still running" means
  "still working." Once the output folder's count matches the source count, it's safe to kill the
  process rather than wait on it.
- If the machine gets sluggish/unresponsive from several ffmpeg processes' RAM usage (seen running
  two camera's batches concurrently, ~3GB resident each), Windows' `EmptyWorkingSet` (psapi.dll,
  callable from PowerShell via `Add-Type`+P/Invoke) forcibly trims a process's resident RAM back to
  near-zero without killing it -- but trimming SEVERAL processes at once triggers a page-fault storm
  as they all reload pages simultaneously, which can itself freeze the machine for a bit. Trim only
  one or two at a time, or better, just kill any process whose work is already actually done (see
  above) instead of trimming a process still running.
- Apostrophe/quote characters in filenames render as mojibake in a terminal/Bash tool's captured
  output (`Lovin'` showing as `Lovin�`) -- this is a display artifact of that output path, not real
  file corruption. Verify the actual on-disk bytes with `ascii(filename)` in Python before concluding
  anything is actually broken.
- A genuinely different apostrophe character between two contributors' own files (e.g. a curly quote
  `'` vs an acute accent `´`) is a real source-data discrepancy, not a bug in this script -- harmless
  for the pipeline since only the `NN` prefix is load-bearing, not exact title spelling.
- Filenames with an apostrophe break Bash/MSYS glob expansion when shelling out to ffmpeg/ffprobe
  (same gotcha documented in `concert-video-pipeline` and `flac-album-art`) -- this skill's own
  scripts avoid it by using Python's `os.listdir`/`subprocess` directly rather than shell globbing.
- `ffprobe -of csv=p=0` with multiple `-show_entries` fields prints a TRAILING comma (e.g.
  `"3840,2160,60000/1001,"`), which silently produces one extra empty field on `.split(",")` --
  `extract_depth.py` hit this (`ValueError: too many values to unpack`); fixed with
  `.rstrip(",")` before splitting. Check for this on any new ffprobe csv parsing, not just here.
- A per-second-bucket slice built from a float fps (`int(s * fps)`) fails with `TypeError: slice
  indices must be integers` if the cast is forgotten on just one of the two bounds -- caught in
  `extract_people.py`'s `build_activity()`. Cast both bounds to `int(...)` explicitly rather than
  relying on one of them already being an int from elsewhere.
- `Canciones.txt` lines have NO leading line-number column in the real file -- that's an
  artifact the Read tool prints for display. A parser written against what Read shows (expecting
  `"<n>\t<label>,<time>"`) will match nothing against the real file's `"<label>,<time>"` lines.

## Stages 2-3 — the director, as first built for the master-camera show

The director lives in `scripts\build_highlights_edl.py`. This section describes how it was first
built for the show with a continuous master; with a `show.json` it also takes the anchor, the user's
preferred video sources, crowd moments and framing preferences from config (see the top sections).
It keeps every song in FULL (dead air trimmed only -- NOT a compressed ~30min highlights reel; that
was the original design, dropped per direct request: "we are no longer targeting a full video of 30
minutes, but the full show, without long pauses") and cuts between cameras throughout, as a
three-layer system, in order:

1. **Per-song window: real start to real end, not a compressed "highlight."** Opens at the song's
   actual first note (`find_song_onset()` -- fine-grained RMS-envelope analysis on the real audio,
   ~23ms resolution via librosa, NOT the coarse 1-second AudioEnergy trace, which is too coarse to
   tell an individual quiet pickup note from room silence around it -- defined as the first point
   where loudness jumps `ONSET_RISE_DB` dB above the local noise floor). Closes wherever SUSTAINED
   quiet begins afterward (`find_song_end()` -- same RMS technique, scanning for a sustained drop
   instead of a rise): applause fading, between-song banter, tuning. Verified on song 01 two
   independent ways (manual RMS-envelope reading AND librosa's own `onset_detect`, a different
   algorithm) before trusting it: both found the real first guitar pluck at ~1.49s, while the OLD
   loudest-contiguous-stretch approach had opened the clip at 18s, deep into the first verse,
   reading as "the video starts late, music already going." `LEAD_IN_SEC` is small (0.1s) on
   purpose -- enough to not clip the attack transient, not enough to skip past an instrumental
   intro to the vocals (an earlier `LEAD_IN_SEC=5.0` did exactly that, confirmed by ear: "you
   started it right when the lyrics start, but the song starts with just guitar first").
2. **Tempo-aware, beat-snapped cut timing** -- `librosa.beat.beat_track` runs on the song's own
   audio (extracted via a scratch ffmpeg WAV), giving a real per-song BPM and beat grid. Nominal
   shot length scales inversely from a 120bpm reference (`SEG_LEN_REF=11.0s`, clamped to
   `[MIN_SEG=6s, MAX_SEG=18s]`) so a fast song gets shorter shots and a slow one gets longer ones, and
   every cut point snaps to the NEAREST real beat (`nearest_beat()`) instead of an arbitrary
   fixed-clock boundary -- a cut landing exactly on a beat reads as intentional, same as real concert-
   video editing practice; one that doesn't reads as sloppy.
3. **Per-segment camera scoring** -- for each cut segment, every camera with a usable clip is scored
   (preferring a lens-corrected/stabilized version via `resolve_clip_path()`, falling back to the raw
   `Masters/` file if a corrected one isn't ready yet) on: mean person/pose activity
   (`extract_people.py`'s `activity.json`), a zoom/glow quality multiplier, blackout disqualification,
   a SMALL flat bonus for the camera carrying the chosen audio track (`NIKON_BONUS=0.05`), a small
   stickiness bonus for the currently-held camera (`STICKY_BONUS=0.04`, avoids flicker between
   near-tied cameras), a one-time-per-song novelty bonus for any camera not yet shown this song
   (`NOVELTY_BONUS=0.12` -- without this, a slightly lower-scoring but still decent angle never gets
   shown at all once Nikon is narrowly winning; real multicam editing samples every available angle
   at least once), a forced-variety cap (`MAX_DWELL_CHUNKS=2` -- never holds one camera long enough
   to get boring to watch), and an ANTICIPATION bonus (`ANTICIPATE_BONUS=0.20`): each candidate also
   samples its OWN activity a few seconds past the segment being scored (`ANTICIPATE_SEC=5.0`) and
   earns the bonus now if that future activity is meaningfully higher (`ANTICIPATE_RISE_RATIO=1.4`)
   than its current activity -- biasing the director to already be on a camera just before, say,
   someone walks over and grabs a mic, rather than reacting to it after the fact. This is a genuine
   first implementation of a real multicam-editing idea ("show anticipation, not just reaction,"
   confirmed via web research on live-music-video editing conventions), not something any of the
   reused skills already did.

   **The bonus values above were originally sized WITHOUT checking them against real measured
   activity deltas between cameras -- a mistake, caught and fixed.** Those deltas run ~0.02-0.08 on
   this footage, so the ORIGINAL `NIKON_BONUS=0.15`+`STICKY_BONUS=0.10` (plus up to
   `ANTICIPATE_BONUS=0.20`) easily outweighed the actual content signal, making Nikon win almost
   every segment regardless of which camera actually had the more active/interesting shot --
   confirmed on song 01: GoPro1 measured HIGHER raw activity than Nikon on one real segment (0.121
   vs 0.098) and still lost under the old weights. Rebalancing to the small values above (plus
   adding `NOVELTY_BONUS`, which didn't exist before) shifted Nikon from 20.9min to 11.5min of
   screen time across the show, with GoPro1 0.1min->5.3min and GoPro2 0.2min->4.2min -- i.e. the
   director actually started cutting to other cameras instead of defaulting to Nikon by construction.
   Lesson: ANY hand-picked scoring weight needs to be checked against the real scale of the signal
   it's supposed to compete with, not just picked to "feel reasonable."

Audio is locked to ONE camera's track (the Nikon master) for the whole output and never switched --
picture cuts between cameras freely, but the soundtrack stays one continuous recording throughout,
the way a real multicam mix works; switching audio sources mid-song is a tell that gives away a sloppy
edit.

Generalized after the second show: without a `show.json` the script keeps this first show's roster
and `CORRECTED_DIRS`; with one, the roster comes from config (proven by reproducing the second show's
scene script shot-for-shot). Still outstanding from the original plan: real crowd-member-becomes-
performer attribution (still an unsolved re-ID problem, not attempted here -- this director scores
existing per-camera activity/audio signal, it doesn't try to track a specific person across cameras or
across an occlusion gap) and the privacy/face-anonymization idea for non-performer attendees.

## A critical EDL bug: partial clip coverage was silently clamped, not excluded

**The single most damaging bug found building this show.** `build_highlights_edl.py`'s candidate loop
used to accept a camera clip for a segment window `[abs_lo, abs_hi)` as long as the clip's real
`[start,end)` OVERLAPPED that window at all, then CLAMPED `loc_lo`/`loc_hi` to whatever the clip
actually covered (`max(abs_lo, c_start)` / `min(abs_hi, c_end)`) -- while leaving the segment's own
`abs_start`/`abs_end` metadata at the ORIGINAL, unclamped nominal window. That silently created
segments where the real-world time span claimed didn't match the clip-local span actually rendered
(e.g. a clip starting 9s into a nominally-9s window got clamped to 0-9s of ITS OWN local time while
the segment still claimed to span the full original 9s of real time) -- and since `render_song.py`'s
audio timeline is built purely from cumulative rendered-segment durations, not re-synced per segment,
this silently shifted video ahead of (or behind) the continuous Nikon audio track from that point
onward, for the REST of the song. This is what caused a multi-hour "Iris's sync keeps being wrong
no matter how many times I fix the offset" debugging saga -- every individual clip offset fix was
correct, the bug was structural, in the EDL builder itself, not in any camera's calibration.

**Fix:** require FULL window coverage to even be a candidate (`c_start <= abs_lo and c_end >= abs_hi`)
-- no more partial-overlap clamping; a clip that doesn't fully cover a segment's window is simply not
considered for it, and the segment falls to the next-best fully-covering candidate instead.

**The real fix, long-term, is the automated QA assertion that now runs after every segment is picked:**
```python
real_span = (abs_hi - abs_lo).total_seconds()
clip_span = loc_hi - loc_lo
assert abs(real_span - clip_span) < 0.05, f"EDL span mismatch ..."
```
This is the direct answer to "when are you going to have a skill to do quality assurance" -- rather
than trusting a human to re-notice this bug class by eye in a future show, any future regression of
it now fails LOUDLY and immediately at EDL-build time, not after a multi-hour frame-by-frame hunt.
**Any new candidate-selection logic added to this script needs an invariant like this one** -- the
general lesson is: whenever a script CLAIMS a segment covers real-world time X, assert that what it
actually renders for that segment really is X seconds long, don't just trust the claim.

## Per-song rendering (`render_song.py`): 4K canvas, per-source treatments, provenance

`render_song.py` (the first show's renderer; for new shows prefer `render_cached.py`, which applies
the same treatments per camera from `show.json`, converts phone HDR to SDR inside each fragment, and
caches every shot) turns one song's EDL entry into a finished video:

- **True 4K throughout** (3840x2160) -- every camera at Give 2026 shoots native 4K, so nothing needs
  upscaling. Three per-source treatments, chosen by `treatment_for(seg)`:
  - **Landscape (Nikon)**: scale-to-fill + center crop.
  - **Portrait (Iris/Nova phones)**: blurred scaled-to-fill background + sharp foreground at
    full output height -- fills the frame without pillarboxing or reading as picture-in-picture.
  - **GoPro**: downscale to 2560x1440 ("2K") centered, same blurred-fill border technique as portrait
    -- GoPro's wide-angle glass is already soft after lens correction eats into the frame, so scaling
    it UP to fill 3840x2160 would visibly magnify that softness further. Centering it at a smaller,
    native-ish size instead avoids upscaling already-mediocre glass.
- **Audio is always the Nikon master**, trimmed to the highlight window, muxed in once at the end --
  never switched per-segment, same reasoning as the three-layer director system above.
- **Standing provenance JSON**: `write_provenance()` runs automatically after every render, writing
  `<output>.mp4.json` next to the video -- every transition's render-time position, source camera,
  exact clip file + trim range, real-world UTC window, and the director's own score for that pick.
  This is now a permanent feature of this script, not a one-off for this show -- it's what made
  answering "what is the provenance of that video at minute 2" a 10-second JSON lookup instead of
  another round of frame-scrubbing.
- **Final-output codec: `av1_nvenc`** (preset p7, cq 23, uncapped vbr, 10-bit `yuv420p10le` with explicit BT.709 limited-range tags) -- matches
  `concert-video-pipeline`'s own established final-master standard (see its `04-Publish-Video.ps1`).
  Originally this script used `h264_nvenc` (cq 18, preset p5), inherited from the lens-correction/
  stabilization scripts rather than matched to the project's actual final-render convention --
  measured real difference re-encoding one already-rendered song: **42.9% smaller** at AV1 cq23 vs the
  original H.264 cq18 output, same visual quality tier. AV1 NVENC hardware encode needs an Ada-
  generation GPU (RTX 40-series+) -- same requirement `concert-video-pipeline` already documents.
  The output is 10-bit to match the camcorder master's own depth, and the colour tags are pinned explicitly: a
  first 10-bit render without them was unplayable. YouTube converts everything to 8-bit BT.709 limited-range on
  ingest regardless of what is uploaded (confirmed against YouTube's own published encoding guidance) -- true 10-bit only matters for genuine HDR mastering
  much bigger undertaking: BT.2020 primaries + PQ/HLG transfer function + mastering-display metadata,
  none of which this footage was shot or graded for), not just "upload more bits."
  **Switching codecs mid-show is dangerous**: all 22 songs must share identical encode parameters for
  the final `-c copy` concat to work -- changing the NVENC constant only takes effect for render
  invocations AFTER the edit; already-running render processes keep whatever was loaded in memory
  when they started. Never flip the codec while some songs are rendered and others aren't yet, without
  an explicit plan to re-render the already-done ones for consistency.

## Precise per-clip sync: two tools, and why ANY bounded audio search can still alias

Camera-clock metadata (even after a whole-second/whole-day fix) gets you to roughly the right
second, not frame-accurate sync -- see the GoPro ~0.88s residual-latency finding above. Two scripts
refine individual clips' real-world offsets further:

- **`precise_audio_sync.py`** -- GCC-PHAT search in a small margin (`SEARCH_MARGIN_SEC`, default 20s)
  around a clip's EXISTING metadata offset. Works well when that metadata is already roughly right
  (Iris, GoPro1/2 here) -- useless when the existing metadata is wrong by MORE than the margin,
  since a narrow search around a bad anchor just can't reach the true answer.
- **`sync_by_song_window.py`** -- for a camera whose metadata can be wrong by **far** more than any
  reasonable margin (an Android/OneDrive phone here, see below), anchor the search to the clip's
  SONG WINDOW instead of its own bad metadata: every clip's filename already encodes which song it
  belongs to, and that song's real-world window is independently validated (Nikon's own per-song
  split, cross-checked across all 22 songs). Search the clip's audio against that FULL SONG's Nikon
  audio -- still a bounded search (one song's length, minutes), nowhere near the original
  whole-show aliasing bug, but reaches far enough to recover a clip whose clock is off by minutes.

**Even this bounded, song-scoped search can still alias onto the WRONG repeat of a chorus/verse
within the SAME song.** Confirmed twice on real clips: a repeated 4-line chorus block appearing both
near a song's start and again in its outro got matched to the wrong occurrence despite a z-score of
29+ (high confidence does NOT mean correct when the content genuinely repeats) -- caught only by
pulling the actual matched frame on both sides and finding the lyric/scene content didn't agree with
what the user described having seen. **Don't trust a single automated measurement's z-score alone for
an irregular-content camera (open-mic guests, repeated hooks) -- cross-validate with a second,
INDEPENDENT signal before applying a correction**, in order of rigor:
1. A visual/lyric anchor from a human who actually watched the footage (fastest, catches gross errors).
2. The karaoke lyric screen's white->yellow transition, frame-matched between the two cameras (see
   below) -- the project's actual ground truth, accurate to source frame rate (~16.7ms at 59.94fps).
3. A SECOND, independently-scoped audio correlation (e.g. a tight window centered on the candidate
   point rather than the original full-song-window search) -- if two differently-scoped audio
   searches and a visual check all land within a few hundred ms of each other, that triangulation
   (not any single method alone) is what justifies calling an offset "verified," not just "measured."

**The karaoke lyric screen as ground truth**: find a frame where a specific lyric is in WHITE (not yet
sung) transitioning to YELLOW (currently singing), visible in both cameras -- the precise transition
timestamp in each gives a frame-verified offset, immune to audio-repetition aliasing since it's a
visual event, not a content-correlation guess. When a target camera's own framing doesn't show the
screen at the moment needed, scan several nearby seconds on the REFERENCE camera (which usually has
an unobstructed view) to map out the song's lyric structure, then infer where the target camera's
own content (a described gesture, a visible partial lyric through a gap between people, a distinctive
musical section like a guitar solo) should fall relative to that map -- a non-lyric visual/structural
anchor (someone visibly holding up a phone in the wide shot, a guitar solo instrumental section with
no lyrics active) is a perfectly valid cross-check too, just slightly less frame-precise than an exact
lyric transition.

**Per-clip, not per-camera-flat, is the right model for an unreliable camera.** Iris's and
GoPro1/2's corrections cluster TIGHTLY (Iris: -48.7 to -50.2s across 33 clips, essentially one flat
constant -- consistent with a single wrong clock SETTING, not drift) -- but an Android phone whose
app/OneDrive-upload pipeline rewrites `creation_time` per-file can have WILDLY inconsistent errors
even across clips of the same device (56-90s range just among 3 samples checked) -- this is NOT a
flat offset problem, don't try to find "the" constant for a camera like this; calibrate per clip.

**Root cause, if the camera is Android + OneDrive**: checked every timestamp location a video file
can carry (container-level `creation_time`, both stream-level `creation_time` tags, and the raw
`mvhd`/`tkhd`/`mdhd` boxes) -- all agreed exactly, which is itself the tell: a camera naturally
writing these wouldn't have every box agree with mechanical precision; something rewrote the whole
file's timestamp set at once, after the fact. OneDrive's handling of Android-camera-uploaded video
dates is a widely-reported issue (shows upload date instead of capture date for video specifically).
There's no better field to fall back to in the file itself once this has happened -- the fix has to
stay content-based (audio correlation + frame verification), there's nothing left to trust in the
metadata.

## Diagnosing a long GPU batch job: don't trust "no new output" alone

A `apply_lens_correction_gpu.py` batch run (fixing several truncated clips, see below) appeared to
produce ZERO output for over two hours and looked indistinguishable from hung -- it wasn't. Two
things resolved the ambiguity, neither of which is "wait and see":
- **CPU-time sampling, not wall-clock elapsed time.** `PowerShell Get-Process | Select Id,CPU,StartTime`
  -- if the worker's accumulated CPU time is CLIMBING between two checks a few minutes apart, it's
  genuinely computing regardless of what its log file shows; flat/unchanged CPU time across two checks
  is the real "it's actually stuck" signal.
- **The script's own stdout can be buffered for the ENTIRE multi-hour run**, then flush everything at
  once right as the job finishes or reaches a natural boundary -- confirmed directly: a task's output
  file that looked completely empty for 2+ hours suddenly contained the full, complete per-frame
  progress log for 3 whole clips the moment the first phase finished. This is the SAME buffering
  gotcha already documented above for `print()`-based progress logs, just confirmed again at a much
  larger scale (hours, not seconds) -- don't conclude "no output = no progress" from a task's captured
  stdout file; cross-check actual output file timestamps/sizes and CPU time instead.
- **Resource contention compounds this badly.** The same job that took 2+ hours to process its first
  (longest, 289s) clip sped up dramatically once two OTHER unrelated GPU-heavy processes (concurrent
  song renders) finished and stopped competing for the same CPU/NVENC resources -- always account for
  what ELSE is running on the GPU/CPU before concluding a job's slowness is abnormal.

**A batch lens-correction run can silently leave SOME clips truncated or missing, not just entirely
missing or entirely fine.** An interrupted `--parallel N` run (killed mid-batch, for whatever reason)
left the clips that were mid-flight at the moment of interruption as PARTIAL files -- `ffprobe`-valid,
playable, just much shorter than the source (one clip ended up at 5% of its real length) -- which
looks like "it finished successfully" to any check that only verifies the output file EXISTS, not
that its duration actually matches the source. **Always audit corrected-folder durations against
their raw-folder source durations** (`raw * 0.9` as a rough "is this suspiciously short" threshold)
before trusting a corrected folder is complete, especially after any run that could have been
interrupted (manual stop, crash, machine sleep) -- this exact gotcha caused 7 clips across two
cameras to sit silently broken for a full day before a render failure (`moov atom not found`, i.e.
genuinely corrupt/unfinalized, for the worst-affected one) finally surfaced it.

## Cancelling a background `xargs -P N` batch: TaskStop alone may not be enough

Stopping the harness's own tracked background task for an `xargs -P N | bash -c '...'` pipeline does
not reliably kill the underlying OS process tree on this platform -- confirmed directly: after
"stopping" such a task, the exact same worker PIDs were still alive and running, and killing just
those visible leaf `py`/`ffmpeg` workers didn't help either -- `xargs` itself (a separate, not
necessarily visible-at-a-glance process) immediately dispatched fresh replacement workers from its
remaining queue. **The actual `xargs` process has to be found and killed directly** (`ps aux | grep
xargs`, not just the leaf workers) to stop a batch like this for real; always re-check `ps aux` after
any stop/kill attempt on a multi-process batch rather than assuming the first kill worked.

## A second, more damaging sync bug: per-segment frame-rounding drift, not a camera problem at all

After the EDL full-coverage fix above, a user report of "the video looks a little off, not sure
where" (on the single continuous Nikon track, not any one camera) led to a MUCH more important find
than the GoPro-clip-offset chase that first looked promising: `render_song.py` built each song's
AUDIO track from the EDL's NOMINAL duration (`highlight_local_end - highlight_local_start`), but
every per-segment VIDEO cut uses frame-accurate seeking (`-ss` after `-i`), which still means
"nearest frame," not exact-to-the-millisecond. A segment length that isn't an exact multiple of one
frame (33.4ms at 29.97fps) rounds slightly on extraction, and those per-segment roundings do NOT
reliably cancel out over a whole song -- measured directly on song 03 (25 segments): a net **-43ms**
by the end (video running behind audio), confirmed again on song 01 at -167ms. Above the ~45ms
threshold where lip-sync drift starts reading as "off," and it hit EVERY song and EVERY camera,
since the bug is in the cut-and-concat step itself, not in any one camera's clock/offset -- this is
exactly why it was first mistaken for a GoPro sync problem (see below) before the real mechanism was
found.

**Fix:** after concatenating all of a song's video segments (`video_noaudio.mp4`), `probe_duration()`
measures that file's REAL, actual length via `ffprobe`, and the Nikon audio extraction is trimmed to
THAT measured number, not the EDL's nominal one. This doesn't eliminate the underlying per-segment
rounding, just stops it from compounding into a growing whole-song drift -- the right fix given the
rounding itself is an unavoidable consequence of frame-granular cuts, not a bug to "solve away."
**Lesson for any future duration-sensitive pipeline step here**: never trust a sum of nominal
per-piece durations to equal a concatenated file's real duration once each piece went through its own
independent extraction -- measure the real thing once assembled, don't just add up the plan.

## GoPro "sync bug" scare: mostly a repeat of the same aliasing risk, caught by rigor, not luck

`precise_audio_sync.py` flagged 8 of 23 GoPro2 clips and 7 of 23 GoPro1 clips as `SUSPICIOUS`
(10-40s "corrections"). Two of them (song 03 GoPro2, song 04 GoPro1) were individually re-verified
with a UNIQUE, non-repeating anchor (a song's one-time outro/title line, each song's outro visually
confirmed matching on BOTH cameras at the EXISTING metadata offset, not the tool's "measured" value)
and **both turned out to already be correct** -- the tool's own wide-window search had aliased onto a
repeated chorus phrase elsewhere in the song, the exact failure class this project has now hit three
separate times (`sync_by_song_window.py`'s own docstring, Nova's clips, now GoPro's). **A
physically-impossible "measured" value is a fast, free sanity check before even reaching for a frame
grab**: one of the two disproven clips' alternate offset would have placed its content past the end
of the Nikon reference file entirely -- if a correction implies a timestamp the source media
physically cannot contain, that alone rules it out. The remaining ~11 flagged clips were NOT
individually re-verified (the real bug turned out to be the duration-drift issue above, not camera
offsets) -- treat them as genuinely unverified, not as "probably fine" or "probably broken," if this
ever needs revisiting.

## Shared helper modules now exist -- use them, don't re-duplicate

`clip_utils.py` (`find_clips()`/`CLIP_GLOBS`) and `audio_sync_utils.py` (`SR`/`parse()`/`fmt()`/
`aud()`/`gcc_phat()`) were pulled out of 5 and 2 scripts respectively after a code review found both
byte-for-byte duplicated everywhere they were needed -- a real risk specifically for `gcc_phat()`,
since this project already found and fixed a sign-convention bug in it once, and a copy-pasted
function doesn't receive a fix made to its sibling. Any new script needing clip discovery or
GCC-PHAT audio correlation should import from these, not write a new copy.

`gcc_phat()` now runs on CuPy/cuFFT when available, falling back to NumPy automatically
(`cupy-cuda12x` + the matching `nvidia-cufft-cu12`/`nvidia-cuda-nvrtc-cu12`/`nvidia-cuda-nvcc-cu12`
packages, installed into the project's own venv since CuPy's JIT paths need real CUDA headers, not
just the runtime driver). Verified numerically identical to the NumPy path on both a synthetic
known-offset test and a full real-clip batch re-run (byte-identical z-scores and deltas).
**Honest caveat**: these clips' own FFTs are small (tens of thousands of samples) and most of
`precise_audio_sync.py`'s wall-clock time is actually ffmpeg audio extraction via subprocess, not the
correlation math -- don't expect a dramatic end-to-end speedup from this alone; the real win is
checking many clips back-to-back in one long-lived process, not a single isolated call.

## GPU-accelerating `render_song.py`'s per-segment pipeline: one real win, one real dead end

Probed this project's actual RTX 4090 before touching anything (`nvidia-smi`, `ffmpeg -hwaccels
-filters -buildconf`), per the standing rule to measure real hardware rather than assume generic
limits: compute capability 8.9 (Ada), `av1_nvenc`/`h264_nvenc`/`hevc_nvenc` encoders, `av1_cuvid`/
`h264_cuvid`/`hevc_cuvid` decoders, and `scale_cuda`/`overlay_cuda`/`pad_cuda`/`hwupload_cuda` filters
all available -- but **no `crop_cuda` and no GPU blur filter** in this ffmpeg build, so any treatment
needing those still needs a `hwdownload`/`hwupload_cuda` round-trip for just that step. Also
confirmed empirically (not assumed from "consumer cards cap NVENC sessions"): **6 concurrent real
`av1_nvenc` encode sessions at production settings all succeeded with zero failures** on this card --
Ada Lovelace lifted the old consumer session cap, so `render_song.py`'s current `-P 3` xargs
concurrency isn't GPU-session-limited and could go higher if CPU/decode throughput allows.

**The landscape (Nikon) treatment is now GPU-accelerated** (`LANDSCAPE_VF_GPU`: `-hwaccel cuda
-hwaccel_output_format cuda` decode + `scale_cuda` instead of CPU decode + `scale`), verified
**pixel-identical** to the old CPU path on a real segment (mean AND max absolute pixel difference
both exactly 0.0) while cutting wall-clock time by ~42% on an 8-second segment. `crop` still needs a
`hwdownload` first since no GPU crop filter exists, but everything before it -- decode and the
expensive scale -- now runs on NVDEC/the GPU instead of the CPU.

*(Superseded for new shows: `render_cached.py` takes the GPU path for these treatments too -- the user's
rule is GPU first, and a sub-1/255 background-blur difference isn't worth a 5-7x slower render. The
history below explains why `render_song.py` stayed on the CPU.)*

**The portrait/GoPro blur-fill treatments (`PORTRAIT_FC`/`GOPRO_FC`) deliberately were NOT converted**,
despite building and testing a working GPU version (`scale_cuda` for both bg/fg layers, `hwdownload`/
`hwupload_cuda` bracketing the `gblur` step since neither has a GPU equivalent, `overlay_cuda` for the
composite). It ran and encoded successfully, ~47% faster -- but came out with a small, real,
unexplained pixel drift versus the CPU reference (mean abs diff 0.96/255, max 27/255, ~2.1% of pixels
affected by >5/255). Two targeted fixes (forcing `yuv420p`/`nv12` pixel-layout consistency around the
blur step, forcing `scale_cuda`'s `interp_algo` to match the CPU `scale` filter's bicubic default)
made no difference at all to the diff, meaning the actual cause is still unknown -- possibly a
genuine (if small) numeric difference in how `gblur` or `overlay_cuda` compute versus their CPU
equivalents, not a parameter mismatch. **Do not ship this path without root-causing that
discrepancy first** -- it was deliberately left on the proven CPU implementation rather than trade an
unverified small error for a speed win, consistent with this project's own "if you know where it
matches, match it exactly" standard. `overlay_cuda` in this ffmpeg build also only accepts 8-bit
`nv12` as its main input, not `p010le` -- not a real quality loss for GoPro/phone sources (their own
source material is already 8-bit h264), but a hard constraint worth knowing before attempting this
again: the final `format=yuv420p10le` upconversion has to happen AFTER `hwdownload`, in its own
separate `format` step -- `hwdownload` itself must target the GPU frame's actual native format.

## Archiving incrementally while a batch is still running

For a long multi-song batch, don't wait for all songs to finish before moving anything -- a simple
polling loop (`while true; do mv any-newly-complete-pair; sleep 20; done`, launched detached via
`nohup ... & disown`) moves each song to its final destination within ~20s of completion, so an
OneDrive-synced archive starts uploading immediately rather than sitting idle for the whole batch's
multi-hour runtime. Same Win32-process-visibility gotcha as everything else backgrounded this way:
managing it (checking it's alive, stopping it) needs PowerShell `Get-Process`/`Stop-Process`, not
bash `ps`/`kill`. A cosmetic artifact hit running this: the move-log can show the SAME filename
"moved" several times in a row a few seconds apart -- confirmed harmless (the destination only ever
ends up with one copy, verified via direct `ls`), most likely the watcher's own glob re-matching a
file across loop iterations faster than the two `mv` calls complete; not worth chasing further since
the actual archived content was always correct, just don't be alarmed by it.

## A corrected clip can still have a small residual -- the big fix isn't automatically the whole fix

Even after a clip's LARGE aliasing-class error is found and fixed (Nova's song 02 clip: originally
off by -67.9s, fixed), a SMALLER leftover residual (-0.686s, confirmed via a tight GCC-PHAT check
plus two matching karaoke-lyric frames at the corrected timing) can still remain and be genuinely
perceptible as "video lags sound" once someone actually watches the rendered result -- a coarse fix
gets the right PART of the song, a fine one gets the right FRAME. **Spot-checking a "fixed" clip's
final rendered output once, by actually watching it, is still worth doing** -- the automated
pipeline's own EDL-consistency assertions can't catch a residual this small, since they check internal
arithmetic consistency, not real-world audio/video alignment.

## Known content signal not yet used: zoom/glow metadata already tracks aggressive zooming

`detect_zoom_glow.py`'s existing metadata (`bootlegcam`, reused as-is for Stage 1) already tracks
`box_area_frac` (a zoom-level proxy over time) and an explicit `zoom_transitions` list -- but that
list only flags a transition when it causes exposure blowout afterward, not zoom frequency/
aggressiveness on its own. A camera operator with a very zoom-happy style (confirmed on this show)
is therefore NOT currently penalized by the director's scoring even though the raw signal to detect
it already exists in this same sidecar -- a real, understood gap, not yet built.
