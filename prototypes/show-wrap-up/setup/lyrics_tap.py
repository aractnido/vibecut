"""Lyrics tapper (the band leader, 2026-11-30, after transcripts and aligners all failed on a live last chorus: "you give
me the song, the lyrics and i click the lyrics when they are sung, more or less").
The song's video with its sound; on the left the official lines, numbered; on the right what has been tapped, in time order.
While the song plays, tap each line when it STARTS:
  Space            tap the highlighted line (it then moves to the next one): the normal flow, one key per line
  click a line     tap THAT line now (a repeat, an extra chorus, a line sung out of order); the highlight continues after it
  Up / Down        move the highlight without tapping (Down = this line is not sung here)
  A                "other words here": the singer says something that is not a line (a shout, an ad-lib)
  Backspace        undo the last tap          Delete (in the right list) removes the selected tap
  P                play / pause               Left / Right  -/+3 s        S  slow (0.75x) on/off
  double-click a tap (right list)  jump the video there
A line may be tapped many times (it is sung many times); a line never tapped is not shown at all.
Taps are "more or less": afterwards the aligner looks only around each tap for the exact word times.
Saved by itself after every tap to metadata/taps/NN.json: {"taps": [{"t", "line" (index or null for other words)}]}.
Usage: py setup/lyrics_tap.py NN [video] [start seconds]"""
import glob, json, os, re, sys
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QApplication, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QPushButton, QSlider, QSplitter, QVBoxLayout, QWidget

R = os.environ.get("VIBECUT_SHOW_ROOT", r"$VIBECUT_SHOW_ROOT"); n = sys.argv[1]
video = sys.argv[2] if len(sys.argv) > 2 else next((p for p in glob.glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) +
                                                    glob.glob(os.path.join(R, "_derived", "check", "night", f"{n}-published-nolyrics.mp4"))), "")
START = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
mm = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"


class Win(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle(f"Lyrics tapper: song {n}")
        self.L = self.karaoke_lines()
        self.p = os.path.join(R, "metadata", "taps", n + ".json"); os.makedirs(os.path.dirname(self.p), exist_ok=True)
        self.taps = json.load(open(self.p, encoding="utf-8"))["taps"] if os.path.exists(self.p) else []
        self.vw = QVideoWidget(); self.player = QMediaPlayer(); self.audio = QAudioOutput(); self.player.setAudioOutput(self.audio); self.player.setVideoOutput(self.vw)
        self.player.setSource(QUrl.fromLocalFile(video))
        self.clock = QLabel("0:00.0"); self.clock.setFont(QFont("Consolas", 22, QFont.Bold)); self.clock.setStyleSheet("color:#ffd24a;")
        self.slider = QSlider(Qt.Horizontal); self.slider.sliderMoved.connect(self.player.setPosition); self.slider.setFocusPolicy(Qt.NoFocus)
        self.player.durationChanged.connect(lambda d: self.slider.setRange(0, d))
        play = QPushButton("Play / Pause (P)"); play.clicked.connect(self.toggle); play.setFocusPolicy(Qt.NoFocus)
        self.msg = QLabel(""); self.msg.setStyleSheet("color:#8c8; font-size:14px;")
        bar = QHBoxLayout(); bar.addWidget(play); bar.addWidget(self.clock); bar.addWidget(self.slider, 1); bar.addWidget(self.msg)
        self.lines = QListWidget(); self.done = QListWidget()
        for w in (self.lines, self.done):
            w.setFont(QFont("Segoe UI", 13)); w.setFocusPolicy(Qt.NoFocus)
            w.setStyleSheet("QListWidget { background:#141414; color:#e4e4e4; border:1px solid #333; } QListWidget::item:selected { background:#5a4a00; color:#fff; }")
        self.done.setFocusPolicy(Qt.ClickFocus)
        for i, e in enumerate(self.L):
            self.lines.addItem(QListWidgetItem(""))
        self.lines.itemClicked.connect(lambda it: self.tap(self.lines.row(it)))
        self.done.itemDoubleClicked.connect(lambda it: self.player.setPosition(int(it.data(Qt.UserRole) * 1000)))
        cols = QSplitter(Qt.Horizontal)
        for title, w in (("MIDI KARAOKE, screen by screen: Space = the highlighted line starts NOW; click = that line starts NOW", self.lines), ("TAPPED (in time order): double-click = jump there, Delete = remove", self.done)):
            c = QWidget(); v = QVBoxLayout(c); v.setContentsMargins(2, 2, 2, 2); lab = QLabel(title); lab.setStyleSheet("color:#bbb; font-weight:bold;"); v.addWidget(lab); v.addWidget(w); cols.addWidget(c)
        split = QSplitter(Qt.Vertical); split.addWidget(self.vw); split.addWidget(cols); split.setSizes([480, 520])
        c = QWidget(); lay = QVBoxLayout(c); lay.addWidget(split, 1); lay.addLayout(bar)
        hint = QLabel("Space = tap highlighted line   |   click = tap that line   |   Up/Down = move highlight (Down = not sung)   |   A = other words here   |   Backspace = undo   |   P = play/pause   |   Left/Right = 3 s   |   S = slow")
        hint.setStyleSheet("color:#888;"); lay.addWidget(hint); self.setCentralWidget(c); self.setStyleSheet("QMainWindow, QWidget { background:#1b1b1b; }")
        for key, fn in (("Space", lambda: self.tap(self.lines.currentRow())), ("P", self.toggle), ("Left", lambda: self.seek(-3)), ("Right", lambda: self.seek(3)),
                        ("Up", lambda: self.move(-1)), ("Down", lambda: self.move(1)), ("A", lambda: self.tap(None)), ("Backspace", self.undo), ("Delete", self.delete), ("S", self.slow)):
            sc = QShortcut(QKeySequence(key), self); sc.setContext(Qt.ApplicationShortcut); sc.activated.connect(fn)
        self.tick = QTimer(self); self.tick.timeout.connect(self.update_pos); self.tick.start(100)
        first = next((i for i, e in enumerate(self.L) if not any(t["line"] == i for t in self.taps)), 0)
        self.lines.setCurrentRow(first); self.refresh()
        if START:
            QTimer.singleShot(600, lambda: self.player.setPosition(int(START * 1000)))

    def karaoke_lines(self):
        """The band's MIDI karaoke file, screen by screen, exactly what the singer reads on stage (metadata/karaoke/*.json,
        named by metadata/lyrics/NN.json "karaoke"). Each row: text, its screen, and "line" = the index of the same line
        in metadata/lyricist/NN.json (None when the lyricist file has no such line), so taps can drive the video's lines.
        Falls back to the lyricist lines when the song has no karaoke file."""
        import difflib, re
        lyr = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
        try:
            if json.load(open(os.path.join(R, "metadata", "lyrics", n + ".json"), encoding="utf-8")).get("tap_rows") == "lyricist":     # this song is tapped on the video's own lines
                return [dict(text=e["text"], screen=None, line=i) for i, e in enumerate(lyr)]
        except Exception:
            pass
        try:
            src = json.load(open(os.path.join(R, "metadata", "lyrics", n + ".json"), encoding="utf-8"))["karaoke"]
            K = json.load(open(os.path.join(R, "metadata", "karaoke", os.path.splitext(src)[0] + ".json"), encoding="utf-8"))
        except Exception:
            return [dict(text=e["text"], screen=None, line=i) for i, e in enumerate(lyr)]
        rows = [dict(text=t, screen=b.get("screen"), line=None) for b in K["blocks"] for t in b.get("lines", []) if re.search(r"[A-Za-z0-9]", t)]   # spacer-only lines (e.g. U+3164 fillers) are not lyrics
        key = lambda t: " ".join(re.sub(r"[^a-z ]", "", t.lower()).split())
        sm = difflib.SequenceMatcher(None, [key(r["text"]) for r in rows], [key(e["text"]) for e in lyr], autojunk=False)
        for a, b, size in sm.get_matching_blocks():
            for d in range(size):
                rows[a + d]["line"] = b + d
        return rows

    def now(self):
        return round(self.player.position() / 1000.0, 2)

    def toggle(self):
        self.player.pause() if self.player.playbackState() == QMediaPlayer.PlayingState else self.player.play()

    def slow(self):
        self.player.setPlaybackRate(0.75 if self.player.playbackRate() == 1.0 else 1.0); self.msg.setText(f"speed {self.player.playbackRate():.2f}x")

    def seek(self, d):
        self.player.setPosition(max(0, int((self.now() + d) * 1000)))

    def move(self, d):
        self.lines.setCurrentRow(max(0, min(self.lines.count() - 1, self.lines.currentRow() + d))); self.lines.scrollToItem(self.lines.currentItem(), QListWidget.PositionAtCenter)

    def tap(self, i):
        t = self.now(); self.taps.append(dict(t=t, line=i, lyricist_line=(self.L[i]["line"] if i is not None else None))); self.taps.sort(key=lambda x: x["t"])
        if i is not None:
            self.lines.setCurrentRow(min(self.lines.count() - 1, i + 1)); self.lines.scrollToItem(self.lines.currentItem(), QListWidget.PositionAtCenter)
        self.last = dict(t=t, line=i); self.save(); self.refresh(); self.msg.setText(f"tapped {mm(t)}" + (f"  line {i}" if i is not None else "  other words"))

    def undo(self):
        last = getattr(self, "last", None) or (self.taps[-1] if self.taps else None)
        if last and last in self.taps:
            self.taps.remove(last); self.last = None
            if last["line"] is not None:
                self.lines.setCurrentRow(last["line"])
            self.save(); self.refresh(); self.msg.setText(f"removed the tap at {mm(last['t'])}")

    def delete(self):
        it = self.done.currentItem()
        if it:
            t = it.data(Qt.UserRole); self.taps = [x for x in self.taps if x["t"] != t]; self.save(); self.refresh()

    def save(self):
        json.dump(dict(song=n, rows="MIDI karaoke lines in screen order (line = row here; lyricist_line = index in metadata/lyricist)", taps=self.taps), open(self.p, "w", encoding="utf-8"), indent=1)

    def refresh(self):
        for i, e in enumerate(self.L):
            ts = [mm(x["t"]) for x in self.taps if x["line"] == i]
            it = self.lines.item(i); it.setText((f"screen {e['screen']:>2}   " if e.get("screen") is not None else f"[{i}]  ") + e["text"] + ("      <- " + ", ".join(ts) if ts else ""))
            it.setForeground(QColor("#7fd67f") if ts else QColor("#e4e4e4"))
            it.setBackground(QColor("#1d1d1d") if (e.get("screen") or 0) % 2 else QColor("#121212"))
        self.done.clear()
        for x in self.taps:
            it = QListWidgetItem(f"{mm(x['t'])}   " + (self.L[x['line']]['text'] if x["line"] is not None else "(other words)"))
            it.setData(Qt.UserRole, x["t"]); it.setForeground(QColor("#e8c15a") if x["line"] is None else QColor("#e4e4e4")); self.done.addItem(it)

    def update_pos(self):
        t = self.now(); self.clock.setText(mm(t))
        if not self.slider.isSliderDown():
            self.slider.setValue(self.player.position())
        row = max((k for k, x in enumerate(self.taps) if x["t"] <= t + 0.05), default=-1)     # the tap at the playhead, in the right list
        if row != getattr(self, "_row", -2) and self.done.count() > row >= 0 and not self.done.hasFocus():
            self._row = row; self.done.setCurrentRow(row); self.done.scrollToItem(self.done.currentItem(), QListWidget.PositionAtCenter)


app = QApplication(sys.argv); w = Win(); w.showMaximized(); sys.exit(app.exec())
