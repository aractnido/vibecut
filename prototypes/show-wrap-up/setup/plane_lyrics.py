"""Stage-plane lyrics for 12 Rock You Like A Hurricane (director 2026-11-29: "the problem with 12 was that you didn't use
our yaw/tilt information"). The lines live on the stage plane he calibrated in his tool (metadata/planes/12.json:
x, y, width, yaw, pitch, roll, focal on the Nikon's full 4K frame); every output frame maps the line through the shot's
crop with one homography (vibecut stage_text.py: H(f) = S(crop) . Hs), so the words stay on the stage through pushes
and drifts. Shots on cameras without a plane (GoPro1/2 here: their planes were measured on other files), verticals and
panels fall back to the lower-third look of the song's style (StyleLayer).
Events: {"plane": "metadata/planes/12.json", "plane_name": "here_i_am", "style": "impact", "lines": [...]}"""
import json, math, sys
import numpy as np, torch
sys.path.insert(0, r"$VIBECUT_REPO\scripts")
import stage_text as STX
import lyric_styles as LS

dev = "cuda"


def ss(a, b, x):
    t = min(max((x - a) / max(b - a, 1e-6), 0.0), 1.0); return t * t * (3 - 2 * t)


class PlaneLayer(LS.StyleLayer):
    def __init__(self, ev, W=2560, H=1440):
        super().__init__(ev, W, H)
        P = json.load(open(r"$VIBECUT_SHOW_ROOT\\" + ev["plane"].replace("/", "\\"), encoding="utf-8"))["planes"]
        pl = next(p for p in P if p["name"] == ev.get("plane_name", "here_i_am"))
        self.pp = pl["params"]; self.size = pl["size"]
        self.cam = {"W": self.size[0], "H": self.size[1], "f": float(self.pp["focal"]), "yaw": float(self.pp["yaw"]),
                    "pitch": float(self.pp["pitch"]), "roll": float(self.pp["roll"])}
        self.plane_cams = {"Nikon"}
        self.psprites = {}

    def psprite(self, i):
        """The line as a sprite (premultiplied RGBA on the GPU) + its homography onto the plane (full-frame px)."""
        if i not in self.psprites:
            l = self.lines[i]; key = [k.lower().strip(",.?!'\"") for k in l.get("key", [])]
            img = LS.impact_line(l["words"], key) if self.style == "impact" else LS.neon_line(l["words"], key, l.get("voice", "her"))
            rgba = np.asarray(img); sh, sw = rgba.shape[:2]
            hp = self.pp["width"] * self.pp["aspect"]                               # the plane's text height (his calibration)
            width = min(hp * sw / sh, self.pp["width"] * 1.25)
            quad = STX.plane_quad(self.cam, self.pp["x"], self.pp["y"], width, sh / sw)
            Hs = STX.sprite_homography(quad, sw, sh)
            S = torch.from_numpy(np.ascontiguousarray(rgba)).to(dev).permute(2, 0, 1)[None].float() / 255
            S[:, :3] *= S[:, 3:4]
            self.psprites[i] = (S, sw, sh, Hs)
        return self.psprites[i]

    def apply_plane(self, frame, t, cam, crop, PW, xoff):
        x0, y0, w = crop
        off = set()                                  # lines whose plane position is off this shot's crop -> lower third
        for i, l in enumerate(self.lines):
            t0, t1 = l["t0"], l["t1"]
            if not (t0 - 0.15 <= t < t1 + 0.3):
                continue
            al = ss(t0 - 0.12, t0 + 0.06, t) * (1 - ss(t1, t1 + 0.28, t))
            if self.style == "impact":
                al *= 1.0                                                           # the slam lives in the lower-third look only
            S, sw, sh, Hs = self.psprite(i)
            Sm = STX.crop_matrices([(x0, y0, w)], PW)[0]
            Hf = np.array([[1, 0, xoff], [0, 1, 0], [0, 0, 1]], np.float64) @ Sm @ Hs
            c = Hf @ np.float64([[0, sw, sw, 0], [0, 0, sh, sh], [1, 1, 1, 1]])
            if np.any(c[2] <= 0):
                off.add(i); continue
            xs_, ys_ = c[0] / c[2], c[1] / c[2]
            full = max((xs_.max() - xs_.min()) * (ys_.max() - ys_.min()), 1.0)
            bx0, bx1 = max(int(math.floor(xs_.min())), 0), min(int(math.ceil(xs_.max())) + 1, self.W)
            by0, by1 = max(int(math.floor(ys_.min())), 0), min(int(math.ceil(ys_.max())) + 1, self.H)
            vis = max(bx1 - bx0, 0) * max(by1 - by0, 0) / full
            if vis < 0.92 or (ys_.max() - ys_.min()) > 0.4 * self.H:   # cut off by a tight crop, or huge in a push-in
                off.add(i); continue
            Hi = torch.from_numpy(np.linalg.inv(Hf)).to(dev)
            yy, xx = torch.meshgrid(torch.arange(by0, by1, device=dev, dtype=torch.float64) + 0.5,
                                    torch.arange(bx0, bx1, device=dev, dtype=torch.float64) + 0.5, indexing="ij")
            q = torch.stack([xx, yy, torch.ones_like(xx)], -1) @ Hi.T
            g = torch.stack([q[..., 0] / q[..., 2] / sw * 2 - 1, q[..., 1] / q[..., 2] / sh * 2 - 1], -1)
            fg = torch.nn.functional.grid_sample(S, g[None].float(), mode="bilinear", padding_mode="zeros", align_corners=False)[0] * al
            roi = frame[:, by0:by1, bx0:bx1]
            frame[:, by0:by1, bx0:bx1] = roi * (1 - fg[3:4]) + fg[:3]
        if off:
            frame = LS.StyleLayer.apply(self, frame, t, only=off)
        return frame
