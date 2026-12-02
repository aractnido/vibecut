# Prototypes: lyric layers, lyric timing, overnight queue

Working code from one show, copied as it ran, with the show's folder read from `$VIBECUT_SHOW_ROOT`. These are
prototypes: they are not wired into `scripts/`, they still assume that show's folder layout
(`metadata/lyricist/NN.json`, `metadata/song_map/NN.json`, `_derived/...`), and several carry one song's design on
purpose. Read them for how a problem was solved; do not run them on a new show unchanged.

## What was learned (read this before reusing anything)

**One layer per song, per show.** Two songs here got a layer of their own, written from an idea about that song
(`tilt_layer.py`, `made_layer.py`). Both were approved. Then 14 songs were designed through one shared effects engine
(`fx_layer.py`) and one brief (`SUPERSEDED_one_form_brief.md`) that told every agent "full lines on screen", "1-2
effects on most lines" and "no drawn objects". The band leader's verdict: the videos are all the same; take away the
font and the colour and nothing is left. The concepts had names like a phone, taillights, a candle, and none of those
was on screen. The cheap path per render was the expensive one overall: every song needed review and redo.

So: a song's layer is its own file. It may show six words and a drawing, or every line, or none. What is shared is
only the plumbing with no taste in it: word times, the free-space map, compositing and encoding. `fx_layer.py` stays
as a toolbox a song may borrow from, never as the form every song fills in.

**Notes are guidelines, not rules.** What the band leader says about one song is about that song. The superseded
brief is kept as the example of what happens when notes on two songs are hardened into requirements for all.

**Forced alignment times words; it does not decide what was sung.** See `anchor_align.py` below.

## Files

| File | What it is | State |
|---|---|---|
| `tilt_layer.py`, `tilt_events.py` | One song's own layer (pinball "Tilt": lamps, gears in a word, a picture shake on the line that says so) | approved for its song |
| `made_layer.py` | One song's own layer (band lettering, colour by meaning, starburst glints) | approved for its song |
| `napkin_layer.py` | One song's own layer (a map drawn in marker on a napkin) | built, never reviewed |
| `fx_layer.py`, `fx_validate.py` | Spec-driven effects engine (30 word effects, 10 picture effects, timed "moments") and its validator | works; rejected as the one form for every song. Toolbox only |
| `SUPERSEDED_one_form_brief.md` | The agent brief that produced 14 look-alike designs | do not reuse; kept as the lesson |
| `lyric_styles.py`, `build_lyrics.py` | The earlier template looks and Whisper-timed events | rejected ("cheap karaoke"); `build_lyrics.py` is still imported for its word matcher |
| `overlay_lyrics.py` | Puts a song's layer over its no-lyrics video (GPU decode and encode); picks the song's own layer first | works |
| `lyric_events.py` | Lyric events (lines, words, word times) from the lyricist's picks | works |
| `tilt_room.py` | Free space per shot from pose detection, so text sits where the shot has room and never on a face | works (GPU) |
| `anchor_align.py` | **Karaoke lines as anchor, concert transcript near matches** (see below) | new; tested on 3 songs |
| `fa_song.py`, `fa_fix.py`, `realign_idx.py`, `realign_window.py` | Forced alignment (MMS-FA) by section, a second pass, and a per-line wrapper that picks lines by index | work, but see the flaw below |
| `lyrics_player.py` | Review player: the video plus the current lyric line in a text box; a key taps a line start | works |
| `gopro1_correct.py`, `gopro1_map.py`, `gopro1_convert_plans.py` | Re-correct one camera from its originals on the GPU, and convert every shot plan's coordinates from the old correction to the new one (0.27 px median error) | works |
| `render_song.py` | The show's renderer with per-song keys: `sway`, `title_style`, `tail_without_vocals_from`, `fade_out` | works; differs from `scripts/render_song.py`, not merged |
| `obstruction_rects.py` | A fixed camera with a tripod (or anything) in its view: the obstruction's traced edge per height, a check of every plan's framings against it, and 16:9 framings fitted tight against it (see SKILL.md) | approved on one show |
| `night_queue.py` | One queue for all heavy GPU work, delivering with a SHA-1 check | works |

## Lyric timing for a live performance: `anchor_align.py`

The flaw it fixes: the old chain was karaoke text -> forced alignment inside a time window -> a validator that asks
"is there singing here". Forced alignment returns a time for every line whether it was sung or not. In a live last
chorus the singer changed the order and the stem had near-continuous singing, so every line was pinned somewhere and
all of them "validated". Shouts to the room either got no text or had a lyric line pinned on them.

The method (the band leader's): the karaoke/MIDI lines are the anchor; the transcript of this performance is walked
alongside; when they stop agreeing, the next near match of the transcript to a line is the next anchor. Between
anchors nothing is forced: voice with no line is labelled ad-lib, repeat or unclear, and lines with no match are
placed in order in the singing that is left (unconfirmed) or marked not sung. Forced alignment runs last, inside an
anchored line's own window, for word times only.

What the test showed (three songs, Whisper large-v3 on the vocal stem, no prompt):

| Song | Shown lines | Anchored | Between (unconfirmed) | Not sung |
|---|---|---|---|---|
| A | 45 | 8 | 33 | 4 |
| B | 39 | 27 | 10 | 2 |
| C | 46 | 6 | 18 | 22 |

Where it found anchors they agree with the hand-checked times (median 0.12 s on song A). But on two of three songs
the transcript is too poor to anchor most lines: Whisper misread whole verses on the separated stem. The method is
only as good as the transcript. Known limits and next steps:

- Get a better transcript first: Whisper with the karaoke text as its prompt, on the full mix as well as the stem,
  and keep the better reading per phrase. Not run yet.
- "Between" lines are spread by word count over the singing that is left. The karaoke file here has no timing; with a
  timed MIDI, its own spacing scaled to the band's tempo should place them.
- Clearly heard words that are a misread lyric are labelled ad-lib. A human still decides; the report lists every
  stretch to listen to (`_derived/check/fa/NN-anchor.txt`).
- Nothing the renderer reads changes without `--apply`.

## Running one

```
set VIBECUT_SHOW_ROOT=<the show's working folder>
set VIBECUT_GPU_PYTHON=<python with torch, ultralytics, whisper>     (tilt_room, realign)
set VIBECUT_ARCHIVE=<the show's archive folder>                      (night_queue only)
py prototypes/lyric-layers/anchor_align.py 05
```

Fonts are not included. Lyric text is not included: lines are always referred to by index and time.
