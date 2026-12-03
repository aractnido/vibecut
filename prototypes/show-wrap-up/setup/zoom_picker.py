r"""zoom_picker.py -- desktop tool (Tk, like lens_calibrator.py) for the band director to pick how far each shot of 03
can zoom. Frames come from zoom_tool_03.py (_derived\check\zoomtool: 3 full-4K frames per shot, GoPro2 lens-corrected).

  mouse wheel        zoom in/out where the pointer is
  left drag          pan
  16:9 / 4:3         aspect of the crop (keeps centre and height)
  edit: both/start/end   one framing for the whole shot, or the start / end of a move (shows that frame)
  view: fit / 100 %  fit = the whole crop; 100 % = actual output pixels (the render is 2560x1440: judge softness here)
  Left / Right, PgUp / PgDn   previous / next shot;  R = reset this shot to the plan;  1 / 2 = 16:9 / 4:3
Every change is saved at once to _derived\check\zoomtool\03-zoom-picks.json (in frame coordinates = 4K source pixels;
GoPro2: the lens-corrected 4K frame). The zoom readout is output height / crop height (1440 / crop px); the reference
is the keys shot at 0:22, 4.0x ("ideal, no more").
Usage: py zoom_picker.py [--start SHOT]"""
import argparse, json, os, sys
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

D = r"$VIBECUT_SHOW_ROOT\_derived\check\zoomtool"
PICKS = os.path.join(D, "03-zoom-picks.json")
CAM_MODE = "--cameras" in sys.argv
if CAM_MODE:
    PICKS = os.path.join(D, "03-zoom-limits.json")       # one framing per CAMERA: its max zoom
W, H, OUT_H = 3840, 2160, 1440
PV_W, PV_H = 1280, 720                       # preview box
REF = 4.0


class App:
    def __init__(self, root, start):
        self.root = root; root.title("03 zoom picker")
        self.data = json.load(open(os.path.join(D, "data_cameras.json" if CAM_MODE else "data.json"), encoding="utf-8"))
        self.picks = json.load(open(PICKS, encoding="utf-8")) if os.path.exists(PICKS) else {}
        self.idx = max(0, min(start, len(self.data) - 1))
        self.edit = tk.StringVar(value="both"); self.aspect = tk.StringVar(value="16:9"); self.view = tk.StringVar(value="fit")
        self.cache = {}
        left = tk.Frame(root); left.pack(side=tk.LEFT, fill=tk.Y, padx=6, pady=6)
        self.lb = tk.Listbox(left, width=46, height=40, font=("Consolas", 9), exportselection=False)
        self.lb.pack(side=tk.LEFT, fill=tk.Y); self.lb.bind("<<ListboxSelect>>", lambda e: self.goto(self.lb.curselection()[0]))
        sb = tk.Scrollbar(left, command=self.lb.yview); sb.pack(side=tk.LEFT, fill=tk.Y); self.lb.config(yscrollcommand=sb.set)
        right = tk.Frame(root); right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6, pady=6)
        self.cv = tk.Canvas(right, width=PV_W, height=PV_H, bg="#111", highlightthickness=0)
        self.cv.bind("<Configure>", self.on_resize)
        bar = tk.Frame(right); bar.pack(side=tk.BOTTOM, fill=tk.X, pady=4)
        for txt, v, var in (("16:9", "16:9", self.aspect), ("4:3", "4:3", self.aspect)):
            tk.Radiobutton(bar, text=txt, value=v, variable=var, command=self.set_aspect, indicatoron=0, width=6).pack(side=tk.LEFT)
        tk.Label(bar, text="   edit:").pack(side=tk.LEFT)
        for v in ("both", "start", "end"):
            tk.Radiobutton(bar, text=v, value=v, variable=self.edit, command=self.redraw, indicatoron=0, width=6).pack(side=tk.LEFT)
        tk.Label(bar, text="   view:").pack(side=tk.LEFT)
        for v in ("fit", "100 %"):
            tk.Radiobutton(bar, text=v, value=v, variable=self.view, command=self.redraw, indicatoron=0, width=6).pack(side=tk.LEFT)
        tk.Button(bar, text="< prev", command=lambda: self.goto(self.idx - 1)).pack(side=tk.LEFT, padx=(16, 2))
        tk.Button(bar, text="next >", command=lambda: self.goto(self.idx + 1)).pack(side=tk.LEFT)
        tk.Button(bar, text="reset to plan (R)", command=self.reset).pack(side=tk.LEFT, padx=10)
        self.zoom_lbl = tk.Label(right, text="", font=("Consolas", 16, "bold"), anchor="w"); self.zoom_lbl.pack(side=tk.BOTTOM, fill=tk.X)
        self.info = tk.Label(right, text="", font=("Consolas", 9), anchor="w", justify="left", wraplength=1600); self.info.pack(side=tk.BOTTOM, fill=tk.X)
        self.cv.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.cv.bind("<MouseWheel>", self.wheel); self.cv.bind("<ButtonPress-1>", self.press); self.cv.bind("<B1-Motion>", self.drag)
        for k, f in (("<Left>", -1), ("<Right>", 1), ("<Prior>", -1), ("<Next>", 1)):
            root.bind(k, lambda e, f=f: self.goto(self.idx + f))
        root.bind("r", lambda e: self.reset()); root.bind("R", lambda e: self.reset())
        root.bind("1", lambda e: (self.aspect.set("16:9"), self.set_aspect())); root.bind("2", lambda e: (self.aspect.set("4:3"), self.set_aspect()))
        self.fill_list(); self.goto(self.idx)

    def on_resize(self, e):
        global PV_W, PV_H
        PV_W, PV_H = max(320, e.width), max(180, e.height); self.redraw()

    # ---- state
    def cur(self):
        d = self.data[self.idx]; p = self.picks.get(str(d["i"]))
        return p if p else dict(aspect=d["aspect"], r0=list(d["r0"]), r1=list(d["r1"]))

    def put(self, p):
        self.picks[str(self.data[self.idx]["i"])] = p
        json.dump(self.picks, open(PICKS, "w", encoding="utf-8"), indent=1); self.fill_list(keep=True)

    def rect(self):
        p = self.cur(); return p["r1"] if self.edit.get() == "end" else p["r0"]

    def set_rect(self, r):
        p = self.cur(); e = self.edit.get()
        if e in ("both", "start"):
            p["r0"] = r
        if e in ("both", "end"):
            p["r1"] = r
        self.put(p)

    @staticmethod
    def zoom_of(r): return OUT_H / max(1.0, r[3] - r[1])

    def fit(self, cx, cy, h, aspect):
        ar = 16 / 9 if aspect == "16:9" else 4 / 3
        h = max(120.0, min(h, H, W / ar)); w = h * ar
        x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
        return [round(x0), round(y0), round(x0 + w), round(y0 + h)]

    # ---- list / navigation
    def fill_list(self, keep=False):
        top = self.lb.yview()[0]; self.lb.delete(0, tk.END)
        for d in self.data:
            p = self.picks.get(str(d["i"])); r = (p or d)["r0"]; asp = (p or d)["aspect"]
            star = "*" if p else " "
            self.lb.insert(tk.END, f"{star}{d['camera']}  max zoom {self.zoom_of(r):3.1f}x  {asp}") if CAM_MODE else self.lb.insert(tk.END, f"{star}{d['i']:2d} {int(d['start'] // 60)}:{d['start'] % 60:05.2f} {d['end'] - d['start']:4.1f}s {d['camera'][-1]} {asp:4s} {self.zoom_of(r):3.1f}x {d['subject'][:12]}")
        self.lb.selection_clear(0, tk.END); self.lb.selection_set(self.idx)
        if keep:
            self.lb.yview_moveto(top)
        else:
            self.lb.see(self.idx)

    def goto(self, i):
        self.idx = max(0, min(i, len(self.data) - 1)); self.aspect.set(self.cur()["aspect"]); self.fill_list(); self.redraw()

    def reset(self):
        self.picks.pop(str(self.data[self.idx]["i"]), None)
        json.dump(self.picks, open(PICKS, "w", encoding="utf-8"), indent=1); self.goto(self.idx)

    # ---- drawing
    def frame(self):
        k = {"start": "s", "end": "e"}.get(self.edit.get(), "m"); key = (self.data[self.idx]["i"], k)
        if key not in self.cache:
            if len(self.cache) > 9:
                self.cache.pop(next(iter(self.cache)))
            d = self.data[self.idx]
            self.cache[key] = Image.open(d["img"] if "img" in d else os.path.join(D, "f", f"{key[0]:02d}{k}.jpg")).convert("RGB")
        return self.cache[key]

    def view_geom(self):
        """crop rect -> preview: returns (scale preview px per source px, ox, oy, pw, ph, src box)."""
        r = self.rect(); cw, ch = r[2] - r[0], r[3] - r[1]
        out_w = round(OUT_H * cw / ch)                                  # the render's size for this crop (2560 or 1920 wide)
        if self.view.get() == "fit":
            s = min(PV_W / cw, PV_H / ch); pw, ph = round(cw * s), round(ch * s)
            return s, (PV_W - pw) // 2, (PV_H - ph) // 2, pw, ph, tuple(r)
        s = out_w / cw                                                  # 100 %: one preview px = one output px, centre
        vw, vh = PV_W / s, PV_H / s; cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        box = (cx - vw / 2, cy - vh / 2, cx + vw / 2, cy + vh / 2)
        return s, 0, 0, PV_W, PV_H, box

    def redraw(self):
        d = self.data[self.idx]; p = self.cur(); r = self.rect()
        s, ox, oy, pw, ph, box = self.view_geom()
        im = self.frame().resize((pw, ph), Image.BILINEAR, box=box)
        self.tk_im = ImageTk.PhotoImage(im); self.cv.delete("all"); self.cv.create_image(ox, oy, image=self.tk_im, anchor="nw")
        if self.view.get() == "100 %":
            self.cv.create_text(10, 10, text="100 % (actual output pixels, centre of the crop)", fill="yellow", anchor="nw", font=("Consolas", 11))
        z = self.zoom_of(r); col = "#2a2" if z <= 2.7 else ("#c90" if z <= REF + 0.05 else "#d22")
        z0, z1 = self.zoom_of(p["r0"]), self.zoom_of(p["r1"])
        self.zoom_lbl.config(fg=col, text=(f"{d['camera']}   MAX ZOOM {z:.2f}x   (saved as you go)   reference 0:22 keys = {REF:.1f}x   aspect {p['aspect']}") if CAM_MODE else f"shot {d['i']}   zoom {z:.2f}x   (start {z0:.2f}x / end {z1:.2f}x)   reference 0:22 keys = {REF:.1f}x   aspect {p['aspect']}"
                                          + ("   [edited]" if str(d["i"]) in self.picks else "   [plan]"))
        self.info.config(text=f"{int(d['start'] // 60)}:{d['start'] % 60:05.2f}-{int(d['end'] // 60)}:{d['end'] % 60:05.2f}  {d['camera']}  {d['subject']}  {d['framing']}\n{d['why']}")

    # ---- mouse
    def to_src(self, x, y):
        s, ox, oy, pw, ph, box = self.view_geom()
        return box[0] + (x - ox) / pw * (box[2] - box[0]), box[1] + (y - oy) / ph * (box[3] - box[1])

    def wheel(self, e):
        r = self.rect(); f = 0.9 if e.delta > 0 else 1 / 0.9
        mx, my = self.to_src(e.x, e.y)                                  # this source point stays under the pointer
        h = (r[3] - r[1]) * f; ar = (r[2] - r[0]) / (r[3] - r[1])
        u, v = (mx - r[0]) / (r[2] - r[0]), (my - r[1]) / (r[3] - r[1])
        w = h * ar; x0, y0 = mx - u * w, my - v * h
        self.set_rect(self.fit(x0 + w / 2, y0 + h / 2, h, self.cur()["aspect"])); self.redraw()

    def press(self, e): self.last = (e.x, e.y)

    def drag(self, e):
        s, ox, oy, pw, ph, box = self.view_geom(); r = self.rect()
        dx = (e.x - self.last[0]) / pw * (box[2] - box[0]); dy = (e.y - self.last[1]) / ph * (box[3] - box[1]); self.last = (e.x, e.y)
        self.set_rect(self.fit((r[0] + r[2]) / 2 - dx, (r[1] + r[3]) / 2 - dy, r[3] - r[1], self.cur()["aspect"])); self.redraw()

    def set_aspect(self):
        p = self.cur(); a = self.aspect.get(); p["aspect"] = a
        for k in ("r0", "r1"):
            r = p[k]; p[k] = self.fit((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, r[3] - r[1], a)
        self.put(p); self.redraw()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--start", type=int, default=0); ap.add_argument("--cameras", action="store_true"); a = ap.parse_args()
    root = tk.Tk()
    try:
        root.state("zoomed")                                         # starts maximized; the preview follows the window
    except tk.TclError:
        pass
    App(root, a.start); root.mainloop()
