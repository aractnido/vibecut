"""Song map for the venue (staging song_map.py, fed a beat-tracked phrase grid instead of the Circle's published
sidecars). Song time = the anchor per-song file time (the published FLAC starts with it).
1. Beats: librosa beat tracking on drums+bass stems (the steadiest live pulse); the band drifts, so bars are made by
   counting beats (4 per bar), not by a fixed period.
2. Bar phase (which beat is "1"): the phase whose beats carry the most low-end onset energy (kick on 1 and 3) plus
   the stanza-first sung line starts (lines start on a bar line).
3. Phrase phase (which bar starts a 4-bar phrase): the phase that puts the most stanza-first line starts and section
   changes of the drums on a phrase start.
4. staging song_map.song_map() then labels sections, chorus, instrumentals, fills on that grid.
The vocal_intervals the lyrics were validated against (prep_align.py) are kept; song_map's own go to
vocal_intervals_stem. Usage: lime_song_map.py [NN ...]"""
import glob, json, os, sys, tempfile
import numpy as np, soundfile as sf, librosa

ROOT = r"$VIBECUT_SHOW_ROOT"
os.environ["VIBECUT_SHOW_ROOT"] = ROOT
sys.path.insert(0, r"$VIBECUT_STAGING\scripts")
import song_map as SM  # noqa: E402

STEMS = os.path.join(ROOT, "_derived", "scratch", "stems")
SMD = os.path.join(ROOT, "metadata", "song_map")
LY = os.path.join(ROOT, "metadata", "lyrics")
TL = json.load(open(os.path.join(ROOT, "timeline.json"), encoding="utf-8"))
# where the tracker locks onto half time and the off-beat check can't tell (original-recording tempo, checked by ear)
TEMPO_HINT = {"07": 158.0}
ANCHOR = {c["song_num"]: c for c in TL["cameras"]["anchor"]}


def grid(num):
    d, sr = sf.read(os.path.join(STEMS, num, "drums.flac"), dtype="float32")
    b, _ = sf.read(os.path.join(STEMS, num, "bass.flac"), dtype="float32")
    o, _ = sf.read(os.path.join(STEMS, num, "other.flac"), dtype="float32")
    y = d + 0.5 * b
    hop = 512
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, bf = librosa.beat.beat_track(onset_envelope=env, sr=sr, hop_length=hop, units="frames", tightness=200,
                                        start_bpm=TEMPO_HINT.get(num, 120.0))
    bt = librosa.frames_to_time(bf, sr=sr, hop_length=hop)
    # half-time check: a rock song tracked under 95 BPM whose off-beats hit as hard as its beats is really twice as fast
    mid = ((bf[:-1] + bf[1:]) // 2).astype(int)
    r = env[mid].mean() / (env[bf].mean() + 1e-9)
    if float(np.atleast_1d(tempo)[0]) < 95 and r > 0.6:
        bf = np.sort(np.concatenate([bf, mid]))
        bt = librosa.frames_to_time(bf, sr=sr, hop_length=hop)
        tempo = np.atleast_1d(tempo)[0] * 2
    print(f"  {num}: off-beat/beat onset ratio {r:.2f}", flush=True)
    if len(bt) < 32:
        raise RuntimeError(f"{num}: only {len(bt)} beats")
    # low-end onset strength at each beat (kick)
    S = np.abs(librosa.stft(d, n_fft=2048, hop_length=hop))
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    low = np.maximum(0, np.diff(np.log1p(S[f < 150].sum(0)), prepend=0))
    kick = np.array([low[max(0, x - 1):x + 2].max() for x in bf])
    lyr = json.load(open(os.path.join(LY, num + ".json"), encoding="utf-8"))
    ls = sorted((l for bl in lyr["blocks"] for l in bl["lines"] if l.get("ok")), key=lambda l: l["start"])
    firsts = [l["start"] for i, l in enumerate(ls) if i == 0 or l["start"] - ls[i - 1]["end"] >= 1.0]
    period = float(np.median(np.diff(bt)))

    def near(ts, idx):            # how many times in ts fall within 0.35 beat of the beats idx
        bb = bt[idx]
        return sum(1 for x in ts if len(bb) and np.min(np.abs(bb - x)) < 0.35 * period)
    best = max(range(4), key=lambda p: kick[p::4].mean() * 2 + near(firsts, np.arange(p, len(bt), 4)) / max(1, len(firsts)))
    bars = bt[best::4]
    pbest = max(range(4), key=lambda q: near(firsts, np.arange(best + 4 * q, len(bt), 16)))
    pb = [float(x) for x in bars[pbest::4]]
    return float(np.atleast_1d(tempo)[0]), [round(x, 3) for x in pb], len(firsts)


def main():
    nums = sys.argv[1:] or sorted(ANCHOR)
    meta = tempfile.mkdtemp(prefix="lime_sidecars_")
    SM.META = meta
    for num in nums:
        bpm, pb, nf = grid(num)
        json.dump({"phrase_boundaries": pb}, open(os.path.join(meta, f"{num}-x.mp4.json"), "w"))
        song = {"title": ANCHOR[num]["title"], "highlight_abs_start": ANCHOR[num]["start"]}
        m = SM.song_map(num, song, TL)
        p = os.path.join(SMD, num + ".json")
        old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
        if old.get("vocal_intervals"):
            m["vocal_intervals_stem"] = m["vocal_intervals"]
            m["vocal_intervals"] = old["vocal_intervals"]
            m["vocal_intervals_source"] = old.get("source", "prep_align.py")
        m["bpm"] = round(bpm, 1)
        m["grid_source"] = "lime_song_map.py: librosa beats on drums+bass stems, bar/phrase phase from kick + stanza starts"
        json.dump(m, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False,
                  default=lambda x: x.item() if hasattr(x, "item") else str(x))
        secs = "".join(r["section"] for r in m["phrases"])
        print(f"{num} {m['title'][:24]:24s} {bpm:5.1f} BPM bar {m['bar_s']:.2f}s phrases {len(m['phrases'])} "
              f"sections {secs} chorus={m['chorus_section']} stanza-starts {nf} "
              f"shift {m['grid_check']['suggested_phrase_shift_bars']} hist {m['grid_check']['line_start_bar_in_phrase_hist']}",
              flush=True)


if __name__ == "__main__":
    main()
