"""Song 13: the whole light string ray traced in one scene (after an outside review, 2026-12-02): the cable, the seven outdoor bulbs in
their real places on the string, and a matte white surface right behind them that stands for whatever is painted there (the letters).
Blender 5.2 Cycles, OptiX on the RTX 4090, headless:
    C:\\tools\\blender\\blender-5.2.5-windows-x64\\blender.exe --background --python setup/render_string.py
The camera is orthographic and square to the string, at the layer's canvas resolution, so a render IS the canvas
(setup/layers/assets_13/string_layout.json: bulb positions, cable path, pixels per unit). Linear float16 .npy in assets_13/string:
  env_top / env_room / env_back   RGBA premultiplied   the unlit string under a white strip light above-front / white light from all
                                                       around / a white strip light behind-above (the layer colours them from the video)
  emit_<slot>                     RGB                  ONLY that bulb's filament on: the bulb, and its light on the cable, the sockets and
                                                       its neighbours. High dynamic range (the core is several times over white).
  wall_<slot>                     RGB, half size       ONLY that bulb on: the light arriving on the white surface behind (string hidden).
                                                       Multiplied by a letter's paint it lights any word without re-rendering.
Each bulb is its own light layer, so the layer scales every bulb by its brightness of that instant."""
import json, math, os
import bpy, numpy as np
A = r"$VIBECUT_SHOW_ROOT\setup\layers\assets_13"; OUT = os.path.join(A, os.environ.get("STRING_OUT", "string")); os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(os.path.join(A, os.environ.get("STRING_LAYOUT", "string_layout.json"))))    # STRING_LAYOUT / STRING_OUT / STRING_SAMPLES pick another string
CW, CH = LAY["canvas"]; PPU = LAY["px_per_unit"]; LB, RM, RS, HS = 1.5, 0.40, 0.25, 0.46
X = lambda x: (x - CW / 2) / PPU; Z = lambda y: -(y - CH / 2) / PPU
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"
pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "OPTIX"; pf.get_devices()
for d in pf.devices:
    d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = int(os.environ.get("STRING_SAMPLES", "256")); sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPTIX"; sc.cycles.max_bounces = 14
sc.cycles.transmission_bounces = 12; sc.cycles.glossy_bounces = 8
sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "32"
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; BG = sc.world.node_tree.nodes["Background"]; BG.inputs["Color"].default_value = (1, 1, 1, 1)


def setin(b, **kw):
    for k, v in kw.items():
        for nm in (k, k.replace("Transmission Weight", "Transmission").replace("Emission Color", "Emission").replace("Coat Weight", "Coat")):
            if nm in b.inputs:
                b.inputs[nm].default_value = v; break


def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; setin(b, **kw); return m, b


def revolve(name, prof, segs=72):
    vs = [(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z) for r, z in prof for k in range(segs)]; fs = []
    for j in range(len(prof) - 1):
        for k in range(segs):
            a = j * segs + k; b = j * segs + (k + 1) % segs; fs.append((a, b, b + segs, a + segs))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); return me


ss = np.linspace(0.0, 1.0, 80); gp = [(max(1e-4, RM * math.sin(math.pi * max(s, 1e-4) ** 0.62) ** 0.85), -LB * s) for s in ss]; gp[0] = (RS * 0.92, 0.0)
zs = np.linspace(HS, -0.06, 54); ME_G = revolve("glass", gp)
ME_S = revolve("socket", [(1e-4, HS + 0.05)] + [(RS + 0.022 * math.sin((z / HS) * math.pi * 9) + (0.03 if z < 0.05 else 0), z) for z in zs] + [(RS * 0.9, -0.08)])
m_sock, _ = mat("socket", **{"Base Color": (0.015, 0.075, 0.03, 1), "Roughness": 0.36}); m_cab, _ = mat("cable", **{"Base Color": (0.012, 0.06, 0.025, 1), "Roughness": 0.42})
m_stem, _ = mat("stem", **{"Base Color": (0.9, 0.9, 0.9, 1), "Roughness": 0.08, "Transmission Weight": 1.0, "IOR": 1.5})
m_wall, _ = mat("wall", **{"Base Color": (1, 1, 1, 1), "Roughness": 0.85, "Specular IOR Level": 0.0})
STRING = []; BULB = {}
for s in LAY["slots"]:
    x, y = LAY["pos"][str(s)]; ox, oz = X(x), Z(y + LAY["socket_top_dy"]) - (HS + 0.05); c = [(v / 255) ** 2.2 for v in LAY["rgb"][LAY["color"][str(s)]]]
    g = bpy.data.objects.new(f"glass{s}", ME_G); sc.collection.objects.link(g); g.location = (ox, 0, oz); so = g.modifiers.new("wall", "SOLIDIFY"); so.thickness = 0.035; so.offset = -1
    mg, bg = mat(f"glass{s}", **{"Base Color": (*c, 1), "Roughness": 0.11, "Transmission Weight": 1.0, "IOR": 1.5, "Coat Weight": 1.0, "Coat Roughness": 0.02, "Emission Color": (*c, 1), "Emission Strength": 0.0})
    g.data = ME_G.copy(); g.data.materials.append(mg)
    k = bpy.data.objects.new(f"socket{s}", ME_S); sc.collection.objects.link(k); k.location = (ox, 0, oz); k.data = ME_S.copy(); k.data.materials.append(m_sock)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.013, location=(ox, 0, oz - 0.70), rotation=(math.radians(90), 0, 0)); f = bpy.context.object; f.scale = (1.0, 1.5, 1.0)   # lower and taller (outside review 12-02): the light fills the middle and the tip, not the shoulders
    mf, bf = mat(f"fil{s}", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.74, 0.40, 1), "Emission Strength": 0.0}); f.data.materials.append(mf)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.62, location=(ox, 0, oz - 0.31)); st = bpy.context.object; st.data.materials.append(m_stem)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=abs(LAY["drop"][1] - LAY["drop"][0]) / PPU + 0.1, location=(ox, 0, Z(y + (LAY["drop"][0] + LAY["drop"][1]) / 2))); dr = bpy.context.object; dr.data.materials.append(m_cab)
    STRING += [g, k, f, st, dr]; BULB[s] = (bg, bf)
for path in LAY["cable"]:                                    # the cable: a round green lead along the layer's own path
    cu = bpy.data.curves.new("cable", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.05; cu.bevel_resolution = 6; sp = cu.splines.new("POLY"); sp.points.add(len(path) - 1)
    for p_, (px, py) in zip(sp.points, path):
        p_.co = (X(px), 0.0, Z(py), 1.0)
    o = bpy.data.objects.new("cable", cu); sc.collection.objects.link(o); cu.materials.append(m_cab); STRING.append(o)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.90, 0), rotation=(math.radians(90), 0, 0)); wall = bpy.context.object; wall.scale = (CW / PPU * 1.2, CH / PPU * 1.6, 1); wall.data.materials.append(m_wall)


def strip(name, loc, energy):
    L = bpy.data.lights.new(name, "AREA"); L.shape = "RECTANGLE"; L.size = CW / PPU * 1.1; L.size_y = 0.7; L.energy = energy
    o = bpy.data.objects.new(name, L); o.location = loc; sc.collection.objects.link(o); d = -np.array(loc, float); d[0] = 0; d /= np.linalg.norm(d)
    o.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]) * (1 if d[1] > 0 else -1), 0, 0); return o


top = strip("top", (0, -2.2, CH / PPU / 2 + 2.2), 0.0); back = strip("back", (0, 3.4, CH / PPU / 2 + 2.6), 0.0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = CW / PPU
cam.rotation_euler = (math.radians(90), 0, 0); cam.location = (0, -30, 0); cam.data.clip_end = 200


def render(name, w, h, rgb_only, region=None):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.use_border = region is not None; sc.render.use_crop_to_border = False
    if region:
        sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = max(0.0, region[0]), min(1.0, region[1]), 0.0, 1.0
    sc.render.filepath = os.path.join(OUT, "_tmp.exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]; bpy.data.images.remove(im)
    np.save(os.path.join(OUT, name + ".npy"), (a[..., :3] if rgb_only else a).astype(np.float16)); print("rendered", name, float(a[..., :3].max()), flush=True)


def state(top_e=0.0, room=0.0, back_e=0.0, lit=None, wall_on=False, string_cam=True, transparent=True):
    top.data.energy = top_e; back.data.energy = back_e; BG.inputs["Strength"].default_value = room; sc.render.film_transparent = transparent; wall.hide_render = not wall_on
    for s, (bg, bf) in BULB.items():
        bf.inputs["Emission Strength"].default_value = 300.0 if s == lit else 0.0; bg.inputs["Emission Strength"].default_value = float(os.environ.get("STRING_BODY", "0.9")) if s == lit else 0.0   # the glass' own glow (lower = darker rim, a small hot core)
    for o in STRING:
        o.visible_camera = string_cam


E = 900.0 * (CW / PPU * 1.1 * 0.7) / 9.0                       # the strip's power, so a bulb gets about what the single-bulb test got
state(top_e=E); render("env_top", CW, CH, False); state(room=1.0); render("env_room", CW, CH, False); state(back_e=E * 0.8); render("env_back", CW, CH, False)
for s in LAY["slots"]:
    u = LAY["pos"][str(s)][0] / CW; rw = LAY.get("region", 0.22); reg = (u - rw, u + rw)
    state(lit=s); render(f"emit_{s}", CW, CH, True, reg)
    state(lit=s, wall_on=True, string_cam=False, transparent=False); render(f"wall_{s}", CW // 2, CH // 2, True, reg)
os.remove(os.path.join(OUT, "_tmp.exr")); print("ok")
