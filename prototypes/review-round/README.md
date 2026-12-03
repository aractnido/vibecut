# Prototypes: a week of review rounds (one show, 23 songs, two versions each)

Working code from the second review round of one show, copied as it ran and scrubbed of the show (paths come from
`$VIBECUT_SHOW_ROOT`, the archive from `$VIBECUT_ARCHIVE`, the GPU interpreter from `$GPU_PYTHON`; cameras are
`Phone1..3`, people are roles). These are **prototypes: throw-away code that worked once**. Read them for how a problem
was solved; do not run them on a new show unchanged. The lasting part is the list of mistakes below: the band leader
spent more than a week reviewing, and most of that time went to the same mistakes repeated song after song.

## The mistakes we kept making (read this before any lyric or cut work)

### 1. Cutting while the words are still on screen
The most repeated note of the whole round ("you cut when things are half way displaying", "you didn't let the
animation finish", "the line re-builds on the scene change"). It happened on almost every song whose cut and lyric
layer were made separately: the director cut on bars, the layer drew lines on word times, and nobody checked one
against the other. Rules that fixed it:
- A line stays on screen until the **voice actually ends** (vocal stem envelope, held notes included) plus reading
  time (~0.6-0.8 s). Never "last word + 1 s", never "until the cut".
- Cuts go in the **gaps between lines** (on a bar or beat inside the gap) or the shot holds until the line is read.
  Slow songs can hold 5-9 s shots; the band leader asked for that explicitly.
- If a cut inside a line is unavoidable, the line **carries over formed**, same place, same state. Never fade it out
  before the cut and rebuild it after; that reads as a glitch.
- An animation (smoke, chalk writing, ink) must **finish inside its shot**. Know its length before placing the cut.
- Run `qa_cuts_vs_lines.py NN` after every cut or timing change: it lists every cut inside a sung line or less than
  0.6 s after it. Zero flags before anyone watches it. (It counts every sung line; a layer that hides some lines
  must say so.)

### 2. Words on people
Text over the guitarist's head, a board sliding over a face, "memoria" over the crowd. Every placement uses the
people map (`people_map.py`) over the line's **whole time on screen**, not one frame; search a little inside the
shot (samples near a cut belong to the next shot). Narrow shots (vertical, 4:3, phone) have side bands: **lyrics go
there first** ("that is basic"). Re-run the people map whenever the cut changes; a stale map is the usual cause.

### 3. Word timing that was "confirmed" but wrong
- Forced alignment had been run only on some lines; the rest kept machine times checked at the line start only, so a
  word was coloured 2.5 s after it was sung. Run `fa_check_words.py` (both vocal stems must agree) on **every** line.
- When the band leader taps a song, **the taps are the baseline**: alignment may only refine words within a small
  window around each tap (`TAP_TOL`, 0.25 s here). He tapped 9 songs in the end; tapping was faster than any number
  of machine retries.
- First words sitting in silence before the voice: snap them to the vocal onset when the next word allows it.
- Layers that hand-wrote one block per shot broke every time the timing moved ("road" landed in the next shot and
  was drawn late). Build blocks **from the timing file**, so a word sung after a cut goes to the next shot by itself.

### 4. Two timelines, one forgotten
Songs trimmed at the start (`start_at`) have a video timeline and a song timeline. The people map, the review
player, the tapper and the overlay each assumed one of them, and three songs got words placed against people 1-4 s
away. Every tool takes the offset from the plan; taps files record `video_offset_s` and are converted once.

### 5. Rows matched by index across files
The karaoke files contain spacer-only lines; one timing file counted them and the next did not, so row numbers
shifted by two near the end of a song and the layer drew the wrong lines. Match lines **by text**, never by index.

### 6. Shots the band leader had already ruled out
Shown again and again until they were made checks, not memory: the fixed camera's tripod in frame
(`obstruction_rects` in the previous prototypes), the bassist's belly from the low side camera (frame chest-up,
head on a third), an out-of-focus subject (`focus_scan.py`: Laplacian variance of the subject crop on the GPU), the
same person in two panels of a split, the same player twice in a row, a panel that shows only an instrument.

### 7. Concepts that were not about the song
"Not Nirvana at all", "childish", "the home looks silly", "type writing, doesn't go with the mood". What was approved
every time: an idea read from the song's research and its music video, carried by **the room itself** (snow and haze
in the real stage light, words standing on the calibrated stage plane with the crowd passing in front, phones held up
from the real crowd, the picture going quiet/loud with the band), with **small** lyrics that are not the protagonist.
What failed: drawn props (pedals, houses, signs, TVs, cars), clip-art, big type, colours the band leader dislikes
(pinks on a dark song). Two songs must not share a concept or a font in the same show.

### 8. Endings and openings
Fades that ate the last cymbal splash and its ring: check the stems at the end before placing the fade. A slow fade
in from black with the title already on screen read better than the title fading with the picture
(`title_over_fade` in `render_song.py`).

### 9. Publishing and bookkeeping
- Publishing moved the video and **deleted** its metadata instead of moving it; the metadata had to be rebuilt by
  re-hashing 45 GB (`published_metadata.py`). Move video and metadata together; keep the full SHA-1 at publish time.
- Joining the full show with the concat demuxer gave broken timestamps (frozen stretches, jumps) because the parts had
  different time bases (1/15360 vs 1/16000) and two pipelines wrote 10-bit and 8-bit AV1. `full_show.py` appends the
  raw AV1 streams and stamps exact 30 fps once; check every frame's timestamp and decode the whole file on the GPU.
- Never hydrate the archive needlessly (probing published files on a cloud drive downloads them); match local copies
  by size instead, and leave the full show hydrated only when it is about to be uploaded.

### 10. How the work was run
- Several agents launched GPU jobs at the same moment despite the one-job rule; check the GPU **immediately** before
  launching, not minutes before. At most 3 background agents.
- Agents cost the most tokens. QA that a script can do (cuts vs lines, heads vs boxes) is a script; an agent looks at
  frames only where the script flags something.
- Separate voices with a vocals-only model (Mel-Band RoFormer). Demucs' `--two-stems` only merges outputs; it does
  not skip any work.
- Ambiguous notes: restate the plan in one line and let the band leader correct it, instead of asking a menu of
  questions; a review note about one song stays about that song.

## Files

| File | What it is |
|---|---|
| `qa_cuts_vs_lines.py` | Cut-vs-lyrics QA from the timing file, the plan and the vocal envelope (CPU, instant) |
| `fa_check_words.py` | Forced-alignment pass on every line; both stems must agree before a word moves |
| `song_timing.py` | Timing from taps or machine alignment; `TAP_TOL` keeps alignment near the taps |
| `retime_from.py` | Re-align from a corrected line onward |
| `lyrics_tap.py`, `lyrics_player.py` | Tapper and review player (video offset, 2x speed) |
| `anchor_confirm.py` | Confirms more lines from a transcript near-match plus both-stem alignment |
| `focus_scan.py` | Out-of-focus shots by camera and framing (GPU) |
| `people_map.py`, `seg_shot.py`, `seg_refine_sam.py` | Heads and bodies per shot; YOLO masks refined with SAM 2.1 |
| `render_song.py` | The renderer of this show, with `title_over_fade`, `sway` in the cache key, per-song fades |
| `retitle_plate.py` | New opening title over an old cut whose burnt-in title cannot be removed |
| `fullshow_cards.py`, `full_show.py` | Opening and closing cards; the full show joined without re-encoding and with exact timestamps |
| `deliver_pending.py`, `unpublish.py`, `published_metadata.py` | Checked moves to and from the archive, and the per-file metadata |
| `edit_stats.py` | Edit statistics including each band member's featured and in-frame screen time per song |
| `camera_palettes.py` | Dominant colours and black/mid/white levels per camera, to start a colour match |
