"""Lyrics timing review player (the band leader, 2026-11-30: "play the nolyrics video in a UI app, and you display the text...
the text can be in a text box, no need to make it hard").
Plays a song's no-lyrics video with its sound; below it a text box shows the lines around the playhead: the current line in
large type with the words already sung in gold, the previous and next lines small. Lines the forced alignment could not
validate are orange. Times come from metadata/lyricist/NN.json (pins) and metadata/lyrics_fix/NN.json (word times).
Keys: Space play/pause, F speed 1x/2x/0.75x, Left/Right -/+5 s, Up/Down -/+1 s, Home = start, T = tap: "a line starts NOW" (saved with the
time to _derived/check/fa/NN-taps.txt; the aligner then uses the taps as anchors). The clock shows the time to the 0.1 s for notes.
Usage: py setup/lyrics_player.py NN [video]"""
import glob, json, os, re, sys
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QSlider, QTextEdit, QVBoxLayout, QHBoxLayout, QWidget, QPushButton

R = os.environ.get("VIBECUT_SHOW_ROOT", "."); n = sys.argv[1]
video = sys.argv[2] if len(sys.argv) > 2 else (glob.glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) or [""])[0]
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())


def load_lines():
    tp = os.path.join(R, "metadata", "timing", n + ".json")          # the current timing (song_timing.py): every karaoke row,
    if os.path.exists(tp) and os.environ.get("PLAYER_OLD") != "1":     # confirmed rows in white/gold, unconfirmed ones in orange
        T = json.load(open(tp, encoding="utf-8"))
        pp = os.path.join(R, "_derived", "check", "director", f"{n}-plan.json")      # the video starts at the plan's start_at:
        OFF = float(json.load(open(pp, encoding="utf-8")).get("start_at", 0) or 0) if os.path.exists(pp) else 0.0   # song time -> video time
        return sorted((dict(t0=l["start"] - OFF, t1=l["end"] - OFF, words=[w["w"] for w in l["words"]], times=[w["start"] - OFF for w in l["words"]],
                            ok=l["status"] == "confirmed", shown=True) for l in T["lines"]), key=lambda x: x["t0"])
    L = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
    fxp = os.path.join(R, "metadata", "lyrics_fix", n + ".json")
    FX = json.load(open(fxp, encoding="utf-8"))["lines"] if os.path.exists(fxp) else []
    out = []
    for e in L:
        if not e.get("pin"):
            continue
        t0, t1 = e["pin"]; words = e["text"].split()
        times = None
        if e.get("word_times") and len(e["word_times"]) == len(words):
            times = [a for a, _ in e["word_times"]]
        else:
            c = [l for l in FX if abs(l["start"] - t0) < 0.08 and len(l["words"]) >= len(words) - 1]
            if c:
                fw = c[0]["words"]; times = []; k = 0
                for w in words:
                    j = next((q for q in range(k, len(fw)) if norm(fw[q]["w"]) == norm(w)), None)
                    times.append(fw[j]["start"] if j is not None else None); k = (j + 1) if j is not None else k
        if not times or any(x is None for x in times):
            times = [t0 + (t1 - t0) * k / max(1, len(words)) for k in range(len(words))]
        ok = e.get("fa", "ok") == "ok" or "MMS-FA" in str(e.get("timing", "")) or "Band leader" in str(e.get("timing", ""))
        out.append(dict(t0=t0, t1=t1, words=words, times=times, ok=ok, shown=e.get("show") != "none"))
    return sorted(out, key=lambda x: x["t0"])


class Win(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Lyrics timing review - {os.path.basename(video)}")
        try:
            self.lines = load_lines()
        except Exception:                                                    # no timing for this song: plain player (speed, clock)
            self.lines = []
        self.player = QMediaPlayer(); self.audio = QAudioOutput(); self.player.setAudioOutput(self.audio)
        self.vw = QVideoWidget(); self.player.setVideoOutput(self.vw); self.player.setSource(QUrl.fromLocalFile(video))
        self.box = QTextEdit(); self.box.setReadOnly(True); self.box.setMinimumHeight(230)
        self.box.setStyleSheet("background:#111; color:#ddd; border:none;")
        self.clock = QLabel("0:00.0"); self.clock.setFont(QFont("Consolas", 16))
        self.slider = QSlider(Qt.Horizontal); self.slider.sliderMoved.connect(lambda v: self.player.setPosition(v))
        self.player.durationChanged.connect(lambda d: self.slider.setRange(0, d))
        play = QPushButton("Play / Pause (Space)"); play.clicked.connect(self.toggle)
        self.speed = QPushButton("Speed 1x (F)"); self.speed.clicked.connect(self.cycle_speed)     # band leader 12-02: a 2x speed
        bar = QHBoxLayout(); bar.addWidget(play); bar.addWidget(self.speed); bar.addWidget(self.slider, 1); bar.addWidget(self.clock)
        lay = QVBoxLayout(); lay.addWidget(self.vw, 3); lay.addLayout(bar); lay.addWidget(self.box, 1)
        w = QWidget(); w.setLayout(lay); self.setCentralWidget(w)
        for key, f in (("Space", self.toggle), ("Left", lambda: self.seek(-5)), ("Right", lambda: self.seek(5)),
                       ("Up", lambda: self.seek(1)), ("Down", lambda: self.seek(-1)), ("Home", lambda: self.player.setPosition(0)), ("T", self.tap), ("F", self.cycle_speed)):
            QShortcut(QKeySequence(key), self, f)
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(40)
        self.resize(1400, 1000)

    def tap(self):
        t = self.player.position() / 1000.0; m, s = divmod(t, 60)
        with open(os.path.join(R, "_derived", "check", "fa", f"{n}-taps.txt"), "a", encoding="utf-8") as f:
            f.write(f"{t:.2f}\n")
        self.statusBar().showMessage(f"tap saved at {int(m)}:{s:04.1f}", 2500)

    def cycle_speed(self):
        r = {1.0: 2.0, 2.0: 0.75, 0.75: 1.0}.get(round(self.player.playbackRate(), 2), 1.0)
        self.player.setPlaybackRate(r); self.speed.setText(f"Speed {r:g}x (F)")

    def toggle(self):
        self.player.pause() if self.player.playbackState() == QMediaPlayer.PlayingState else self.player.play()

    def seek(self, s):
        self.player.setPosition(max(0, self.player.position() + int(s * 1000)))

    def html_line(self, l, t, big):
        size = 30 if big else 17
        parts = []
        for w, wt in zip(l["words"], l["times"]):
            sung = big and t >= wt
            col = ("#FFC94A" if sung else "#ffffff") if l["ok"] else ("#FFB347" if sung else "#FF8C1A")
            if not big:
                col = "#888" if l["ok"] else "#B86A2A"
            parts.append(f'<span style="color:{col}">{w}</span>')
        tag = "" if l["shown"] else ' <span style="color:#666;font-size:12px">(not shown in the video)</span>'
        m, s = divmod(l["t0"], 60)
        return f'<div style="font-size:{size}px; margin:4px 0"><span style="color:#666;font-size:13px">{int(m)}:{s:04.1f}&nbsp;&nbsp;</span>{" ".join(parts)}{tag}</div>'

    def tick(self):
        t = self.player.position() / 1000.0; m, s = divmod(t, 60); self.clock.setText(f"{int(m)}:{s:04.1f}")
        if not self.slider.isSliderDown():
            self.slider.setValue(self.player.position())
        cur = next((k for k, l in enumerate(self.lines) if l["t0"] - 0.03 <= t <= l["t1"] + 0.4), None)
        nxt = next((k for k, l in enumerate(self.lines) if l["t0"] > t), len(self.lines))
        key = (cur, nxt, round(t, 1))
        if key == getattr(self, "_last", None):
            return
        self._last = key
        prev = [self.lines[k] for k in range(max(0, (cur if cur is not None else nxt) - 2), cur if cur is not None else nxt)]
        nx = self.lines[(cur + 1) if cur is not None else nxt:][:2]
        h = "".join(self.html_line(l, t, False) for l in prev)
        h += self.html_line(self.lines[cur], t, True) if cur is not None else '<div style="font-size:30px;color:#444;margin:4px 0">&nbsp;...</div>'
        h += "".join(self.html_line(l, t, False) for l in nx)
        legend = '<div style="color:#666;font-size:12px;margin-top:8px">gold = sung, white = to come, orange = timing not validated by the aligner</div>'
        self.box.setHtml(h + legend)


app = QApplication(sys.argv); w = Win(); w.show(); w.player.play(); sys.exit(app.exec())
