r"""stage_plane.py -- place a 3D plane on a fixed camera's full frame, aligned to the real stage, for text or graphics
to live on (the venue 2026-11-27: "a UI ... for rendering 'here i am' and being able to select the plane in 3d ... aligned
to the stage in real life"). Same spirit as lens_calibrator.py: drag sliders / handles, watch it live, Save.

The plane is drawn as a perspective GRID with X (red), Y (green) and Z (blue, the plane's normal) axes, so it can be
lined up against the stage: the floor edge, the truss, the curtain, the drum riser. Its edges are extended across the
frame as thin guide lines. "Text" previews a word on the plane (chrome from the song's lyric module when available).

Usage:
  py stage_plane.py <video> <time_s> <plane_json> [--name here_i_am] [--text "HERE I AM"] [--fx lyric_fx_12]
    video      a fixed camera's file (the FULL frame, e.g. the Nikon's original), time_s = clip time
    plane_json where planes are saved: {"planes": [{"name", "camera_file", "t", "size", "quad", "params", ...}]}

Controls:
  sliders  x, y (plane centre, px), width (px), yaw / pitch / roll (deg), focal (px, perspective strength),
           grid cells, aspect (height / width)
  corners  drag a corner handle to pin the plane to a stage feature (switches to free-quad mode; Reset returns to the
           3D sliders); drag inside the plane to move it
  Text     toggles the word (or --image, e.g. a dartboard) preview; Save writes the quad (full-resolution source pixels, TL, TR, BR, BL) + parameters.
"""
import argparse, json, math, os, subprocess, sys
import tkinter as tk
from tkinter import ttk
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageTk

VIEW_W = 1600                                   # on-screen preview width


def grab(video, t):
    W, H = (int(v) for v in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                            "stream=width,height", "-of", "csv=p=0", video], capture_output=True,
                                           text=True).stdout.strip().split(",")[:2])
    raw = subprocess.run(["ffmpeg", "-v", "error", "-hwaccel", "cuda", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return Image.frombytes("RGB", (W, H), raw)


def project(p, W, H):
    """Corners (TL, TR, BR, BL) and a projector for plane points (u, v in [0,1], n = height along the normal)."""
    yaw, pitch, roll = (math.radians(p[k]) for k in ("yaw", "pitch", "roll"))
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    Ry = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]])
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    f = p["focal"]
    w = p["width"]; h = w * p["aspect"]
    C = np.array([p["x"] - W / 2, p["y"] - H / 2, f])

    def P(u, v, n=0.0):
        q = R @ np.array([(u - 0.5) * w, (v - 0.5) * h, -n * w]) + C
        z = max(q[2], 1e-3)
        return (W / 2 + f * q[0] / z, H / 2 + f * q[1] / z)
    return [P(0, 0), P(1, 0), P(1, 1), P(0, 1)], P


def quad_map(quad):
    """Projector for a free quad (no 3D params): bilinear in the homography of the unit square."""
    Hm = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(quad))

    def P(u, v, n=0.0):
        q = Hm @ np.array([u, v - n, 1.0])
        return (q[0] / q[2], q[1] / q[2])
    return P


class App:
    def __init__(self, root, frame, args):
        self.root, self.frame, self.args = root, frame, args
        self.W, self.H = frame.size
        vw = max(800, min(VIEW_W, root.winfo_screenwidth() - 480, int((root.winfo_screenheight() - 140) * self.W / self.H)))
        self.s = vw / self.W                     # fit the screen, leaving room for the slider panel
        self.bg = frame.resize((vw, int(self.H * self.s)), Image.LANCZOS)
        self.free = None                         # explicit quad (source px) once a corner is dragged
        self.word = None
        self.p = {"x": self.W * 0.5, "y": self.H * 0.35, "width": self.W * 0.30, "yaw": 0.0, "pitch": 0.0,
                  "roll": 0.0, "focal": self.W * 0.9, "aspect": 0.25, "cells": 8}
        if args.aspect:
            self.p["aspect"] = args.aspect
        if args.image:
            self.p["width"] = self.W * 0.15
        prev = self.load_prev()
        if prev:
            self.p.update(prev.get("params", {}))
            if prev.get("mode") == "free":
                self.free = [tuple(c) for c in prev["quad"]]
        self.canvas = tk.Canvas(root, width=self.bg.width, height=self.bg.height, bg="black", highlightthickness=0)
        self.canvas.grid(row=0, column=0, rowspan=20, sticky="nw")
        # maximize / resize support (2026-12-02): the preview refits the window; F11 or the Maximize button toggles it
        root.resizable(True, True); self._fit_job = None
        root.bind("<Configure>", lambda e: self._on_resize(e))
        root.bind("<F11>", lambda e: self.toggle_max())
        root.protocol("WM_DELETE_WINDOW", self._close)                      # autosave on close (2026-12-02: a plane was lost)
        self.vars = {}
        rng = {"x": (0, self.W), "y": (0, self.H), "width": (50, self.W), "yaw": (-80, 80), "pitch": (-85, 85),
               "roll": (-45, 45), "focal": (self.W * 0.3, self.W * 3), "aspect": (0.05, 1.5), "cells": (2, 20)}
        for i, k in enumerate(rng):
            ttk.Label(root, text=k).grid(row=i, column=1, sticky="e")
            v = tk.DoubleVar(value=self.p[k]); self.vars[k] = v
            ttk.Scale(root, from_=rng[k][0], to=rng[k][1], variable=v, length=260,
                      command=lambda _e, k=k: self.slider(k)).grid(row=i, column=2)
        r = len(rng)
        self.show_text = tk.BooleanVar(value=bool(args.image))
        ttk.Checkbutton(root, text="Text preview", variable=self.show_text, command=self.redraw).grid(row=r, column=2, sticky="w")
        ttk.Button(root, text="Reset to 3D sliders", command=self.reset).grid(row=r + 1, column=2, sticky="w")
        ttk.Button(root, text="Save", command=self.save).grid(row=r + 2, column=2, sticky="w")
        ttk.Button(root, text="Maximize (F11)", command=self.toggle_max).grid(row=r + 3, column=2, sticky="w")
        self.status = ttk.Label(root, text="", wraplength=360); self.status.grid(row=r + 4, column=1, columnspan=2)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.drag_i = None
        # keyboard / wheel (work even if the slider panel is off-screen): wheel = size, arrows = yaw / pitch,
        # q / e = roll, s = save
        self.canvas.bind("<MouseWheel>", lambda e: self.nudge("width", 1.06 if e.delta > 0 else 1 / 1.06, mul=True))
        for key, (k, d) in {"<Left>": ("yaw", -2), "<Right>": ("yaw", 2), "<Up>": ("pitch", 2), "<Down>": ("pitch", -2),
                            "q": ("roll", -2), "e": ("roll", 2)}.items():
            root.bind(key, lambda _e, k=k, d=d: self.nudge(k, d))
        root.bind("s", lambda _e: self.save())
        ttk.Label(root, text="wheel: size  arrows: yaw/pitch  q/e: roll  drag: move / corners  s: save",
                  wraplength=360).grid(row=len(rng) + 4, column=1, columnspan=2)
        self.redraw()

    def nudge(self, k, d, mul=False):
        self.free = None if k in ("yaw", "pitch", "roll") else self.free
        self.p[k] = self.p[k] * d if mul else self.p[k] + d
        if k in self.vars:
            self.vars[k].set(self.p[k])
        if self.free and k == "width":            # free quad: scale about its centre
            cx = sum(x for x, _ in self.free) / 4; cy = sum(y for _, y in self.free) / 4
            self.free = [(cx + (x - cx) * d, cy + (y - cy) * d) for x, y in self.free]
        self.redraw()

    # ---------- state
    def load_prev(self):
        if os.path.exists(self.args.plane_json):
            for pl in json.load(open(self.args.plane_json, encoding="utf-8")).get("planes", []):
                if pl.get("name") == self.args.name:
                    return pl
        return None

    def slider(self, k):
        self.p[k] = float(self.vars[k].get())
        if k == "cells":
            self.p[k] = int(round(self.p[k]))
        if self.free is None or k in ("cells",):
            self.redraw()

    def reset(self):
        self.free = None
        self.redraw()

    def corners(self):
        return self.free if self.free else project(self.p, self.W, self.H)[0]

    def projector(self):
        return quad_map(self.free) if self.free else project(self.p, self.W, self.H)[1]

    # ---------- mouse
    def press(self, e):
        x, y = e.x / self.s, e.y / self.s
        cs = self.corners()
        d = [math.hypot(x - cx, y - cy) for cx, cy in cs]
        i = int(np.argmin(d))
        self.drag_i = i if d[i] * self.s < 14 else ("move" if cv2.pointPolygonTest(
            np.float32(cs).reshape(-1, 1, 2), (x, y), False) >= 0 else None)
        self.last = (x, y)

    def drag(self, e):
        x, y = e.x / self.s, e.y / self.s
        if self.drag_i is None:
            return
        if self.drag_i == "move":
            dx, dy = x - self.last[0], y - self.last[1]
            if self.free:
                self.free = [(cx + dx, cy + dy) for cx, cy in self.free]
            else:
                self.p["x"] += dx; self.p["y"] += dy
                self.vars["x"].set(self.p["x"]); self.vars["y"].set(self.p["y"])
        else:
            if self.free is None:
                self.free = [tuple(c) for c in self.corners()]
            self.free[self.drag_i] = (x, y)
        self.last = (x, y)
        self.redraw()

    # ---------- drawing
    def word_img(self):
        if self.word is None and self.args.image:
            self.word = Image.open(self.args.image).convert("RGBA")
        if self.word is None:
            try:
                sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))] + (self.args.fx_path or [])
                M = __import__(self.args.fx)
                sp = M.sprite(self.args.text, "chrome", 300)
                self.word = M.compose(sp)[0]
            except Exception:
                f = ImageFont.truetype(r"C:\Windows\Fonts\FRAHVIT.TTF", 300)
                b = f.getbbox(self.args.text)
                im = Image.new("RGBA", (b[2] - b[0] + 40, b[3] - b[1] + 40), (0, 0, 0, 0))
                ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), self.args.text, font=f, fill=(235, 238, 245, 255),
                                        stroke_width=6, stroke_fill=(20, 20, 26, 255))
                self.word = im
        return self.word

    def _close(self):
        try:
            self.save()
        finally:
            self.root.destroy()

    def toggle_max(self):
        self.root.state("normal" if self.root.state() == "zoomed" else "zoomed")

    def _on_resize(self, e):
        if e.widget is not self.root:
            return
        if self._fit_job:
            self.root.after_cancel(self._fit_job)
        self._fit_job = self.root.after(120, self._refit)

    def _refit(self):
        self._fit_job = None
        aw = self.root.winfo_width() - 470; ah = self.root.winfo_height() - 20      # room for the slider panel
        vw = int(max(600, min(aw, ah * self.W / self.H)))
        if abs(vw - self.bg.width) < 8:
            return
        self.s = vw / self.W
        self.bg = self.frame.resize((vw, int(self.H * self.s)), Image.LANCZOS)
        self.canvas.config(width=self.bg.width, height=self.bg.height)
        self.redraw()

    def redraw(self):
        img = self.bg.copy().convert("RGBA")
        s = self.s
        cs = self.corners()
        P = self.projector()
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if self.show_text.get():
            w = self.word_img()
            src = np.float32([[0, 0], [w.width, 0], [w.width, w.height], [0, w.height]])
            Hm = cv2.getPerspectiveTransform(src, np.float32([[x * s, y * s] for x, y in cs]))
            warped = cv2.warpPerspective(np.array(w), Hm, img.size, flags=cv2.INTER_LINEAR)
            lay.alpha_composite(Image.fromarray(warped))
        # extended edge guides
        for a, b in zip(cs, cs[1:] + cs[:1]):
            ax, ay, bx, by = a[0] * s, a[1] * s, b[0] * s, b[1] * s
            dx, dy = bx - ax, by - ay
            L = math.hypot(dx, dy) or 1
            k = 4000 / L
            d.line([(ax - dx * k, ay - dy * k), (bx + dx * k, by + dy * k)], fill=(255, 255, 255, 70), width=1)
        # grid
        n = self.p["cells"]
        rows = max(1, int(round(n * self.p["aspect"]))) if not self.free else n
        for i in range(n + 1):
            u = i / n
            d.line([tuple(np.array(P(u, 0)) * s), tuple(np.array(P(u, 1)) * s)], fill=(255, 220, 0, 150), width=1)
        for j in range(rows + 1):
            v = j / rows
            d.line([tuple(np.array(P(0, v)) * s), tuple(np.array(P(1, v)) * s)], fill=(255, 220, 0, 150), width=1)
        d.polygon([(x * s, y * s) for x, y in cs], outline=(255, 220, 0, 255))
        # XYZ axes at the plane's centre
        o = np.array(P(0.5, 0.5)) * s
        for tip, col, lab in ((P(0.75, 0.5), (255, 60, 60, 255), "X"), (P(0.5, 0.25), (60, 255, 90, 255), "Y"),
                              (P(0.5, 0.5, 0.25), (80, 150, 255, 255), "Z")):
            t_ = np.array(tip) * s
            d.line([tuple(o), tuple(t_)], fill=col, width=4)
            d.text(tuple(t_ + 6), lab, fill=col)
        for x, y in cs:
            d.ellipse([x * s - 7, y * s - 7, x * s + 7, y * s + 7], outline=(255, 255, 255, 255), width=2)
        img.alpha_composite(lay)
        self.tkimg = ImageTk.PhotoImage(img)
        self.canvas.delete("all"); self.canvas.create_image(0, 0, anchor="nw", image=self.tkimg)
        self.status.config(text=("free quad (corners pinned)" if self.free else "3D sliders") +
                           "  |  quad px: " + ", ".join(f"({x:.0f},{y:.0f})" for x, y in cs))

    def save(self):
        cs = self.corners()
        db = json.load(open(self.args.plane_json, encoding="utf-8")) if os.path.exists(self.args.plane_json) else {"planes": []}
        db["planes"] = [p for p in db["planes"] if p.get("name") != self.args.name]
        db["planes"].append({"name": self.args.name, "text": self.args.text, "camera_file": self.args.video,
                             "t": self.args.t, "size": [self.W, self.H], "mode": "free" if self.free else "3d",
                             "quad": [[round(x, 1), round(y, 1)] for x, y in cs],
                             "params": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in self.p.items()},
                             "note": "quad = TL, TR, BR, BL in the camera file's full-resolution pixels"})
        os.makedirs(os.path.dirname(os.path.abspath(self.args.plane_json)), exist_ok=True)
        json.dump(db, open(self.args.plane_json, "w", encoding="utf-8"), indent=1)
        self.status.config(text="saved -> " + self.args.plane_json)
        print(json.dumps(db["planes"][-1]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video"); ap.add_argument("t", type=float); ap.add_argument("plane_json")
    ap.add_argument("--name", default="here_i_am"); ap.add_argument("--text", default="HERE I AM")
    ap.add_argument("--fx", default=None, help="lyric module with sprite(text, 'chrome', size), e.g. lyric_fx_12")
    ap.add_argument("--fx-path", action="append", help="folder(s) to import the lyric module from")
    ap.add_argument("--image", default=None, help="preview this RGBA image on the plane instead of text (e.g. a board)")
    ap.add_argument("--aspect", type=float, default=None, help="starting plane aspect (height / width), e.g. 1 for a round board")
    args = ap.parse_args()
    frame = grab(args.video, args.t)
    root = tk.Tk(); root.title(f"stage_plane: {args.name} @ {args.t:.2f}s  {frame.size[0]}x{frame.size[1]}")
    App(root, frame, args)
    root.mainloop()


if __name__ == "__main__":
    main()
