# Prototypes: the whole working set of one show, at wrap-up

Every script written for one multicam show (23 songs, two versions each, two full shows), copied as it ran and scrubbed
of the show: paths are `$VIBECUT_SHOW_ROOT`, `$VIBECUT_ARCHIVE`, `$VIBECUT_STAGING`, `$GPU_PYTHON`; phones are `Phone1..3`;
people are roles (guitar, keys, bass, drums); runs of lyric text are cut to their first words. 644 files.
These are **prototypes: throw-away code that worked once**. Read them for how a problem was solved; do not run them
on a new show unchanged. Backups of a script (`.pre-*`, `.old*`, `.cutN`) were versions, not scripts, and are left out.

- `setup/` the show's tools (ingest, sync, plans, renderers, timing, QA, delivery, full show, stats)
- `setup/layers/` one lyric layer per song; `lyric_fx/` the earlier effect files
- `setup/curtain_planes/`, `setup/design/` plane and look tools of the composited-object song
- `scratch/` one-off checks, mock-ups and the director agents' work files, kept because a fix often started there

## What the last days taught (on top of `../review-round/README.md`)

### 1. A drawn object "floats" for reasons that are not the drawing
A ray-traced light string was locked to a calibrated plane and still read as floating on one camera. In order of what
it turned out to be:
- **The camera itself moves.** A hanging action camera shakes with the PA: about +-1 source pixel, frame to frame.
  A static overlay on a shaking picture swims. `setup/cam_shake_13.py` measures it per frame (edge-only phase
  correlation on tiles brought back to source pixels, then a vote so moving heads, players and smoke fall out) and the
  layer moves the object with the picture. Checked by numbers: object vs scene 0.28 px apart before, 0.05 px after.
- **Real things move behind it.** Moving-head fixtures swing right behind the string; the eye reads the string as
  sliding against them. A brightness key, softer blur and grain did not fix it. The band leader's call: on that camera
  no push, no handheld; the object follows the shake and that is enough.
- **Do not trust an eye-fit of yaw / pitch / focal.** With the focal free, a calibrator finds many planes for the same
  four corners (focal 10,702 px with yaw 45 deg, or 3,456 px with yaw 28 deg). Measure the wall's vanishing point from
  the picture's own long edges (`setup/curtain_planes/vp_check.py`, `nikon_focal_locked.py`) before arguing about a plane.
- **"Evenly spaced" fixtures were not.** A plane built on that assumption disagreed with the stage in two cameras; the
  hand-corrected plane agreed. Check an assumption against a second camera before building on it.
- One object can need **two planes**: bulbs tilted one way, painted letters another (`setup/curtain_planes/string_planes.py`),
  carried to the other cameras as the same physical tilt.
- Effects that live "in the room" (ash, snow) must go through each frame's own camera window, or they stick to the screen.

### 2. Check frames by counting, not by seeking
`ffmpeg -ss` on these AV1 files returned frames seconds away from the asked time, with and without hardware decode.
Two wrong conclusions came from it in one afternoon. For any check that depends on the exact time, decode
sequentially and count frames.

### 3. Know which code draws the published video
A song's lyrics were "not fully there". Taps, alignment and a full render later, they were still not there: the
published video was drawn by a different layer file, which printed only a few hand-placed lines and never read the
tapped list. Before fixing an output, open the file that produced it and confirm what it reads.

### 4. Labels are not pictures
"No shots of the bass player alone on the side camera" was first applied to shots *labelled* bass. Four shots
labelled as two-shots were, on screen, the bass player in profile at his microphone. Judge by frames.

### 5. Split lines the way they are sung
The tap list comes from the stage karaoke file; the singer breaks some lines in two ("Tonight," then the rest). A line
that is sung in two phrases is two lines. When a list is edited mid-tapping, carry the existing taps to the new
indexes instead of asking for a re-tap, and mark any tap the machine placed.

### 6. Publishing is bookkeeping
- A newer render of a song sat undelivered while its older version was reviewed and published. List local renders
  newer than what is in the review folder before asking for a review.
- A full show is a join of published files: confirm every part by SHA-1, not by size and name.
- When the reviewer is typing while work runs, compare the queue time of a short follow-up with the time of the last
  reply before treating it as a new request; and after the "ready" sound, send the message at once.

### 7. Stats are numbers; check what they were computed from
- A song's stats row said one camera led the edit. It had been computed from an older plan (135 shots), not from the published cut
  (132 shots). Before sharing a number, match the plan it came from against the published file's own shot list
  (`setup/edit_stats_show.py` now reads the published plan).
- A stats page is tables. The band leader removed, in order, the "why" paragraph, the rules, the sources and the legends:
  "we are just sharing stats". Explanations belong in the notes, not on the page that gets shared.

### 8. A thumbnail is a search problem first
- "All four faces in a square" was found with the pose tracks, not by scrubbing video: frames where four people on stage show
  nose and both eyes and fit one square (`setup/thumb_find.py`, `thumb_sheet.py`, `thumb_around.py` for the frames around a pick).
- The same search proved a negative (`setup/thumb_clear.py`): no clear square with all four existed from the front camera, because
  the four only fit when one player walks forward, and then someone stands in front. Say that, then design around it: the title
  block went where the obstruction was.
- Ask where the picture is shown before choosing its shape. A square was asked for; the player and the car both show 16:9, and the
  player's controls cover the bottom, so the published one is 16:9 with the title at the top (`setup/thumb_make_169.py`).
  A second version of a video gets the same picture plus a tag (`setup/thumb_tag.py`), so the pair still reads as a pair.

### 9. A rejected trial, kept as one
`setup/supercut_pick.py`, `supercut_sheet.py` and `supercut_ig.py` built a one-minute vertical reel (hooks ranked by loudness,
pose movement and crowd, 9:16 windows cut from the camera sources, cuts on bar lines). The band leader rejected the result
outright. The tools ran; the cut was not good. Do not reuse the pick as it is: ask what was wrong first.

### 10. Close a show by copying what cannot be rebuilt
`setup/archive_keep.py`: one list of (source, destination), a dry run that prints counts, sizes and what would be replaced, then
copies checked by SHA-1, a manifest and a restore script. Two destinations: what the next show reuses, and this show's record.
Rebuildable data (renders, caches, ray-traced passes) stays out and the README says so.
