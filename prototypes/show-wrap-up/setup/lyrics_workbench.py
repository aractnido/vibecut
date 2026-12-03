"""Lyrics workbench (the band leader, 2026-11-30: "create a ui with 4 text boxes, transcript (readonly), FA, transcript
(editable), official lyrics ... i'll edit the editable one so it matches what i hear").
The song's video with its sound on top; below it four boxes side by side:
  1. Transcript (read-only)    what Whisper heard in this performance, one phrase per line with its start time
  2. FA (read-only)            the lines as they are timed now (forced alignment / pins); hidden lines are marked
  3. Heard (editable)          starts as a copy of the transcript; the band leader edits it until it says what he hears.
                               One line per sung phrase, "m:ss.s  words". Saved by itself to metadata/heard/NN.txt.
  4. Official (read-only)      the official lyric lines, numbered (the numbers are the line indexes used everywhere else)
The line at the playhead is highlighted in boxes 1-3. Double-click a line in any box to jump the video to its time.
Keys (they work while typing in the editable box):
  Ctrl+Space play/pause    Alt+Left/Right -/+2 s    Alt+Up/Down -/+10 s
  Ctrl+T  put the current time at the start of the line being edited (replaces a time already there)
  Ctrl+Enter  new line that starts with the current time
  Ctrl+S  save now (it also saves by itself a second after every change)
Usage: py setup/lyrics_workbench.py NN [video]"""
import glob, json, os, re, sys
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QFont, QKeySequence, QShortcut, QTextCursor, QTextFormat
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (QApplication, QHBoxLayout, QLabel, QMainWindow, QPlainTextEdit, QPushButton, QSlider, QSplitter, QTextEdit,
                               QVBoxLayout, QWidget)

R = os.environ.get("VIBECUT_SHOW_ROOT", r"$VIBECUT_SHOW_ROOT"); n = sys.argv[1]
video = sys.argv[2] if len(sys.argv) > 2 else next((p for p in glob.glob(os.path.join(R, "_derived", "ReviewCine-nolyrics", f"{n}-*.mp4")) +
                                                    glob.glob(os.path.join(R, "_derived", "check", "night", f"{n}-published-nolyrics.mp4"))), "")
mm = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
TS = re.compile(r"^\s*(\d+):(\d\d(?:\.\d+)?)")


def t_of(line):
    m = TS.match(line)
    return int(m.group(1)) * 60 + float(m.group(2)) if m else None


def transcript():
    """The reading with the most words (transcribe_concert.py writes several); one phrase per line."""
    best = []
    for f in glob.glob(os.path.join(R, "_derived", "overnight", f"whisper_{n}*.json")):
        segs = json.load(open(f, encoding="utf-8"))
        if sum(len(s["words"]) for s in segs) > sum(len(s["words"]) for s in best):
            best = segs
    out = []
    for s in best:
        cur = []
        for w in s["words"]:                              # a new line at every breath (0.6 s) or after 8 words
            if cur and (w["start"] - cur[-1]["end"] > 0.6 or len(cur) >= 8):
                out.append(cur); cur = []
            cur.append(w)
        if cur:
            out.append(cur)
    return [f"{mm(p[0]['start'])}  " + "".join(w["w"] for w in p).strip() for p in out]


def fa_lines(L):
    out = []
    for i, e in enumerate(L):
        if e.get("pin"):
            out.append((e["pin"][0], f"{mm(e['pin'][0])}  [{i}] {e['text']}" + ("   (hidden)" if e.get("show") == "none" else "")))
    return [s for _, s in sorted(out)]


def sts_lines():
    """The official lines aligned with stable-ts on the RoFormer stem (setup/sts_align.py), each with a verdict:
    ok = confident and at a singable pace; check = middling; bad = low confidence or collapsed (no duration / too fast)."""
    p = os.path.join(R, "metadata", "lyrics_sts", n + ".json")
    if not os.path.exists(p):
        return None
    out = []
    for l in sorted(json.load(open(p, encoding="utf-8"))["lines"], key=lambda l: (l["start"], l["i"])):
        pace = (l["end"] - l["start"]) / max(1, len(l["words"]))
        v = "bad" if l["conf"] < 0.3 or pace < 0.12 else ("ok" if l["conf"] >= 0.6 else "check")
        out.append(dict(i=l["i"], t=l["start"], text=l["text"], conf=l["conf"], v=v))
    return out


COL = {"ok": "#7fd67f", "check": "#e8c15a", "bad": "#ff7a6b"}
NL = chr(10)


class Box(QPlainTextEdit):
    def __init__(self, win, read_only):
        super().__init__(); self.win = win; self.setReadOnly(read_only); self.setFont(QFont("Segoe UI", 12))
        self.setLineWrapMode(QPlainTextEdit.NoWrap if read_only else QPlainTextEdit.WidgetWidth)
        self.setStyleSheet("background:#141414; color:#e4e4e4; border:1px solid #333; selection-background-color:#3a5a8a;")

    def mouseDoubleClickEvent(self, ev):
        t = t_of(self.cursorForPosition(ev.position().toPoint()).block().text())
        if t is not None:
            self.win.player.setPosition(int(t * 1000))
        else:
            super().mouseDoubleClickEvent(ev)

    def mark(self, t):
        """Highlight the last line whose time is <= t."""
        best = None; b = self.document().begin()
        while b.isValid():
            x = t_of(b.text())
            if x is not None and x <= t + 0.05:
                best = b
            b = b.next()
        sel = []
        if best is not None:
            s = QTextEdit.ExtraSelection(); s.format.setBackground(QColor("#3b3200")); s.format.setProperty(QTextFormat.FullWidthSelection, True)
            c = QTextCursor(best); s.cursor = c; sel.append(s)
            if self.isReadOnly() and best.blockNumber() != getattr(self, "_last", -1):
                self._last = best.blockNumber(); v = QTextCursor(best); self.setTextCursor(v); self.centerCursor()
        self.setExtraSelections(getattr(self, "colors", []) + sel)

    def paint(self, verdicts):
        """Colour each line's text by its verdict (one per block, in order)."""
        self.colors = []; b = self.document().begin()
        for v in verdicts:
            if not b.isValid():
                break
            s = QTextEdit.ExtraSelection(); s.format.setForeground(QColor(COL[v])); c = QTextCursor(b); c.select(QTextCursor.LineUnderCursor); s.cursor = c
            self.colors.append(s); b = b.next()
        self.setExtraSelections(self.colors)


class Win(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle(f"Lyrics workbench: song {n}")
        L = json.load(open(os.path.join(R, "metadata", "lyricist", n + ".json"), encoding="utf-8"))
        self.heard_p = os.path.join(R, "metadata", "heard", n + ".txt"); os.makedirs(os.path.dirname(self.heard_p), exist_ok=True)
        S = sts_lines(); prev = fa_lines(L)
        if S:
            fa_text = NL.join(f"{mm(l['t'])}  [{l['i']}] {l['text']}    ({l['conf']:.2f})" for l in S); start = NL.join(f"{mm(l['t'])}  {l['text']}" for l in S)
        else:
            fa_text = NL.join(prev); start = NL.join(re.sub(r" *\[\d+\]", "", x).replace("   (hidden)", "") for x in prev)
        self.vw = QVideoWidget(); self.player = QMediaPlayer(); self.audio = QAudioOutput(); self.player.setAudioOutput(self.audio); self.player.setVideoOutput(self.vw)
        self.player.setSource(QUrl.fromLocalFile(video))
        self.clock = QLabel("0:00.0"); self.clock.setFont(QFont("Consolas", 20, QFont.Bold)); self.clock.setStyleSheet("color:#ffd24a;")
        self.slider = QSlider(Qt.Horizontal); self.slider.sliderMoved.connect(self.player.setPosition)
        self.player.durationChanged.connect(lambda d: self.slider.setRange(0, d))
        play = QPushButton("Play / Pause  (Ctrl+Space)"); play.clicked.connect(self.toggle)
        self.saved = QLabel(""); self.saved.setStyleSheet("color:#8c8;")
        bar = QHBoxLayout(); bar.addWidget(play); bar.addWidget(self.clock); bar.addWidget(self.slider, 1); bar.addWidget(self.saved)
        self.b_tr, self.b_fa, self.b_ed, self.b_of = Box(self, True), Box(self, True), Box(self, False), Box(self, True)
        self.b_tr.setPlainText(NL.join(prev)); self.b_fa.setPlainText(fa_text)
        if S:
            self.b_fa.paint([l["v"] for l in S])
        self.b_of.setPlainText("\n".join(f"[{i}] {e['text']}" for i, e in enumerate(L)))
        self.b_ed.setPlainText(open(self.heard_p, encoding="utf-8").read() if os.path.exists(self.heard_p) else start)
        self.b_ed.setStyleSheet("background:#10201a; color:#f2f2f2; border:2px solid #4a8; selection-background-color:#3a5a8a;")
        cols = QSplitter(Qt.Horizontal)
        for title, box in (("1. Previous timing (read-only; the Whisper transcript is dropped)", self.b_tr),
                           ("2. New alignment: green = confident, yellow = check, red = wrong or unsure", self.b_fa),
                           ("3. Heard: EDIT THIS until it says what you hear", self.b_ed), ("4. Official (read-only)", self.b_of)):
            w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(2, 2, 2, 2); lab = QLabel(title); lab.setStyleSheet("color:#bbb; font-weight:bold;"); v.addWidget(lab); v.addWidget(box); cols.addWidget(w)
        split = QSplitter(Qt.Vertical); split.addWidget(self.vw); split.addWidget(cols); split.setSizes([520, 480])
        c = QWidget(); lay = QVBoxLayout(c); lay.addWidget(split, 1); lay.addLayout(bar)
        hint = QLabel("Double-click a line = jump there   |   Ctrl+T = current time on this line   |   Ctrl+Enter = new line at the current time   |   Alt+Left/Right = 2 s   |   Alt+Up/Down = 10 s   |   saves by itself")
        hint.setStyleSheet("color:#888;"); lay.addWidget(hint); self.setCentralWidget(c); self.setStyleSheet("QMainWindow, QWidget { background:#1b1b1b; }")
        for key, fn in (("Ctrl+Space", self.toggle), ("Alt+Left", lambda: self.seek(-2)), ("Alt+Right", lambda: self.seek(2)), ("Alt+Up", lambda: self.seek(-10)),
                        ("Alt+Down", lambda: self.seek(10)), ("Ctrl+T", self.stamp), ("Ctrl+Return", self.newline), ("Ctrl+S", self.save)):
            sc = QShortcut(QKeySequence(key), self); sc.setContext(Qt.ApplicationShortcut); sc.activated.connect(fn)
        self.tick = QTimer(self); self.tick.timeout.connect(self.update_pos); self.tick.start(100)
        self.deb = QTimer(self); self.deb.setSingleShot(True); self.deb.timeout.connect(self.save); self.b_ed.textChanged.connect(lambda: self.deb.start(1000))
        self.b_ed.setFocus()

    def now(self):
        return self.player.position() / 1000.0

    def toggle(self):
        self.player.pause() if self.player.playbackState() == QMediaPlayer.PlayingState else self.player.play()

    def seek(self, d):
        self.player.setPosition(max(0, int((self.now() + d) * 1000)))

    def stamp(self):
        c = self.b_ed.textCursor(); c.movePosition(QTextCursor.StartOfBlock); txt = c.block().text(); m = TS.match(txt)
        if m:
            c.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, m.end())
            c.insertText(mm(self.now()))
        else:
            c.insertText(mm(self.now()) + "  ")

    def newline(self):
        c = self.b_ed.textCursor(); c.movePosition(QTextCursor.EndOfBlock); c.insertText("\n" + mm(self.now()) + "  "); self.b_ed.setTextCursor(c)

    def save(self):
        open(self.heard_p, "w", encoding="utf-8").write(self.b_ed.toPlainText()); self.saved.setText("saved " + mm(self.now()))

    def update_pos(self):
        t = self.now(); self.clock.setText(mm(t))
        if not self.slider.isSliderDown():
            self.slider.setValue(self.player.position())
        for b in (self.b_tr, self.b_fa, self.b_ed):
            b.mark(t)

    def closeEvent(self, ev):
        self.save(); super().closeEvent(ev)


app = QApplication(sys.argv); w = Win(); w.showMaximized(); sys.exit(app.exec())
