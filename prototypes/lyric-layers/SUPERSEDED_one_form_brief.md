# Lyric design brief for one song

You design the lyrics version of ONE song of the band live at the venue (a sports bar), the show date. The
band leader said: "go, create, be creative, use all the information previously gathered about band, song, videos, context
as inspiration". You have artistic freedom. Each song has its own spirit; nothing here is a look to copy.

## What the band leader loves and hates (learned today, the hard way)
- LOVED (05): "great shaking effect, that is what I love": animations that ACT OUT what the line says, on the word that
  says it (the picture shook on "the walls start shaking", the motor word's O's turned into gears, "sightless" went out of
  focus, the knockout word was punched in and the last word dropped).
- HATED (overnight batch): "cheap karaoke", "zero animations", "you just put it down as closed caption, boring", the same
  font for every song, and a static design made "with restraint". Restraint means no clutter, NOT stillness.
- Full lines on screen (every word lights on its sung time; that and placement in the free space of each shot are done by
  the engine). Colour can carry meaning (06: magenta = love, red = passion, violet = night: his idea).
- Never: text on faces (engine handles), crude lines on screen (lines marked "show": "none" stay hidden), logos/wordmarks,
  copying the official video (see its "Never copy or echo" list), animating anyone's body, freeze frames.
- The title card at the start must fit the song (handwriting "makes no sense" for KISS).

## Read first
1. Song research: `<library>\library\designs\<Song Title>\research.md`
2. The official video: same folder, `music_video.md` (only Crazy Train and Zombie were really watched; trust research.md on facts)
3. Artist assets if any: `<library>\library\artists\<Artist>\` (KISS has a font)
4. The room: `<library>\library\venues\the venue (the town)\VENUE.md` (blue LED rig, little amber; the venue's lime #86BC4D)
5. The song's lines and times: `<show>\metadata\lyricist\NN.json` (index = line number; "text"; "pin" [t0,t1] = sung;
   "show": "none" = never shown). Music: `metadata\dynamics\NN.json` (beats, bars, sections), `metadata\song_map\NN.json`.
   Earlier notes from the band leader for the song: `metadata\song_research\NN.md` and any `metadata\specs\NN-concept.md`.
6. The engine and its exact spec format: `<show>\setup\fx_layer.py` (docstring). Two finished designs to learn
   the level from (not to copy): `setup\tilt_layer.py` (05) and `setup\made_layer.py` (06).

## Ideas already used at this show (do not repeat the object or the look)
01 bar chalkboard · 02 dartboard with a heart · 03 "her colour" (colour as the story) · 04 napkin map in marker · 05 pinball
backglass "Tilt" (white lamps, red key words, TILT at the band stop) · 06 KISS lettering (Die Nasty), gold with
magenta/red/violet by meaning, starburst glints · 07 an 80s home phone (being designed) · 09 game-night scoreboard ·
15 Creep in the 1992 video look. Fonts already used: Bookman Old Style (05), Die Nasty (06), chalk (01), Impact (02).

## What you deliver (write the files yourself)
1. `<show>\metadata\specs\NN-fx.json`: the spec for `setup\fx_layer.py` (schema in its docstring):
   font (a Windows font in C:\Windows\Fonts, or a free OFL font you download from github.com/google/fonts into
   `<show>\fonts\NN\` with its OFL.txt), colours and colour classes, how words light, beat pulse spans, a
   per-line table of effects for the lines that deserve one (aim: 1-2 meaningful effects on most shown lines, a big
   moment or two per song, every effect with a short "why" naming what in the line it acts out), moments (big words at
   exact times for the song's signature beats), and the title card font/colour.
2. `<show>\metadata\specs\NN-concept.md`: under 25 lines: the idea in one sentence, why (song, video, room),
   palette and type with why, the 3-4 signature moments with times.
Then run `py <show>\setup\fx_validate.py NN` and fix until it prints OK. Never write scripts or test files under <show>\_derived (derived data only, the band leader's rule); test in your own temp folder.

The engine draws only type, colour, light and motion (no drawn objects). Express your object or idea through those:
lettering that behaves like the thing, colour, effects, moments. Refer to lyric lines by index and time; never quote more
than 5 consecutive lyric words in your files or messages. Use roles (guitar, keys, bass, drums), never names. Do not edit
any file other than your two outputs (and a font folder if you download one).
Return: the idea in one sentence, the font, the 3 strongest moments, and the validator's last line.
