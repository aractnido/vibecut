"""Song 13: the Christmas bulbs, ray traced once (band leader 12-02: "a prerendering in 3d of the bulbs", "we have rtx, so you can
do raytracing", "you can make the bulb larger ... like those that you use outside a home"). Blender (Cycles, OptiX on the RTX 4090),
headless:   C:\\tools\\blender\\blender-5.2.5-windows-x64\\blender.exe --background --python setup/render_bulbs.py
One outdoor C9 bulb per colour: a thin-walled glass teardrop hanging from a ribbed socket, a filament inside; orthographic camera
looking up 12 degrees (the bulb is a solid of revolution, so one view serves the three cameras). Per colour, linear float16 .npy in
setup/layers/assets_13/bulbs (no EXR reader is needed in the render environment):
  <c>_off_top   RGBA  the unlit bulb under a WHITE light from above-front (the stage fixture over it)
  <c>_off_room  RGBA  ... under white light from all around (the room)
  <c>_off_back  RGBA  ... under a white light from behind and above (the haze, the rim)
  <c>_emit      RGBA  no light but its own: the filament through the coloured glass
  <c>_spill     RGB   the light the lit bulb throws on a pale wall behind it (no bulb in the picture), a wider view
The layer multiplies the three "off" passes by colours read from the video (the real fixture over each bulb, the room), adds
emit x intensity, in linear light. Sprite geometry is written to bulbs.json."""
import json, math, os
import bpy, numpy as np
OUT = r"$VIBECUT_SHOW_ROOT\setup\layers\assets_13\bulbs"; os.makedirs(OUT, exist_ok=True)
COLS = dict(red=(255, 70, 60), amber=(255, 190, 40), green=(70, 200, 90), blue=(70, 130, 255), pink=(255, 110, 200), orange=(255, 150, 40))
LB, RM, RS, HS = 1.5, 0.40, 0.25, 0.46                      # glass length, glass max radius, socket radius, socket height (1 unit = 5 cm)
W, H, ORTHO = 360, 600, 2.75; SW, SPILL_ORTHO = 512, 20.0   # sprite pixels; the bulb view spans ORTHO units in height
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "CYCLES"
pf = bpy.context.preferences.addons["cycles"].preferences; pf.compute_device_type = "OPTIX"; pf.get_devices()
for d in pf.devices:
    d.use = d.type == "OPTIX"
sc.cycles.device = "GPU"; sc.cycles.samples = 512; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPTIX"; sc.cycles.max_bounces = 16
sc.cycles.transmission_bounces = 12; sc.cycles.glossy_bounces = 8; sc.cycles.caustics_refractive = True; sc.cycles.caustics_reflective = True
sc.render.film_transparent = True; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "32"
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; BG = sc.world.node_tree.nodes["Background"]


def revolve(name, prof, segs=96):
    """prof: [(radius, z)] from top to bottom -> a mesh of revolution around Z"""
    vs = [(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z) for r, z in prof for k in range(segs)]; fs = []
    for j in range(len(prof) - 1):
        for k in range(segs):
            a = j * segs + k; b = j * segs + (k + 1) % segs; fs.append((a, b, b + segs, a + segs))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update(); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob


def mat(name, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    for k, v in kw.items():
        for nm in (k, k.replace("Transmission Weight", "Transmission").replace("Emission Color", "Emission")):
            if nm in b.inputs:
                b.inputs[nm].default_value = v; break
    return m, b


ss = np.linspace(0.0, 1.0, 90); glass_prof = [(max(1e-4, RM * math.sin(math.pi * max(s, 1e-4) ** 0.62) ** 0.85 if s > 0 else RS * 0.9), -LB * s) for s in ss]
glass_prof[0] = (RS * 0.92, 0.0); glass = revolve("glass", glass_prof); so = glass.modifiers.new("wall", "SOLIDIFY"); so.thickness = 0.035; so.offset = -1
zs = np.linspace(HS, -0.06, 60); sock = revolve("socket", [(1e-4, HS + 0.05)] + [(RS + 0.022 * math.sin((z / HS) * math.pi * 9) + (0.03 if z < 0.05 else 0), z) for z in zs] + [(RS * 0.9, -0.08)])
bpy.ops.mesh.primitive_torus_add(major_radius=0.085, minor_radius=0.012, location=(0, 0, -0.55), rotation=(math.radians(90), 0, 0)); fil = bpy.context.object; fil.name = "filament"
bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.5, location=(0, 0, -0.25)); stem = bpy.context.object                      # the glass stem that carries the filament
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 8.0, -1.0), rotation=(math.radians(90), 0, 0)); wall = bpy.context.object
m_sock, _ = mat("socket", **{"Base Color": (0.015, 0.075, 0.03, 1), "Roughness": 0.38}); sock.data.materials.append(m_sock)
m_fil, b_fil = mat("filament", **{"Base Color": (0, 0, 0, 1), "Emission Color": (1.0, 0.72, 0.38, 1), "Emission Strength": 0.0}); fil.data.materials.append(m_fil)
m_stem, _ = mat("stem", **{"Base Color": (0.9, 0.9, 0.9, 1), "Roughness": 0.1, "Transmission Weight": 1.0, "IOR": 1.5}); stem.data.materials.append(m_stem)
m_wall, _ = mat("wall", **{"Base Color": (0.8, 0.8, 0.8, 1), "Roughness": 0.9}); wall.data.materials.append(m_wall)
m_glass, b_glass = mat("glass", **{"Roughness": 0.16, "Transmission Weight": 1.0, "IOR": 1.5}); glass.data.materials.append(m_glass)


def light(name, loc, size, energy):
    L = bpy.data.lights.new(name, "AREA"); L.size = size; L.energy = energy; o = bpy.data.objects.new(name, L); o.location = loc; sc.collection.objects.link(o)
    d = -np.array(loc, float) + np.array([0, 0, -0.6]); d /= np.linalg.norm(d); o.rotation_euler = (math.acos(-d[2]), 0, math.atan2(d[0], -d[1])); return o


top = light("top", (0.6, -2.6, 4.2), 3.0, 900.0); back = light("back", (-1.2, 4.0, 3.2), 4.0, 700.0)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
e = math.radians(12.0); cz = (HS - LB) / 2; cam.rotation_euler = (math.radians(90) + e, 0, 0); cam.location = (0, -12 * math.cos(e), cz - 12 * math.sin(e))


def render(path, w, h, ortho, rgb_only=False):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; cam.data.ortho_scale = ortho
    sc.render.filepath = os.path.join(OUT, "_tmp.exr"); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath); a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]; bpy.data.images.remove(im)
    np.save(path, (a[..., :3] if rgb_only else a).astype(np.float16))


def setup(top_e=0.0, room=0.0, back_e=0.0, fil_e=0.0, body=0.0, wall_on=False, bulb_cam=True):
    top.data.energy = top_e; back.data.energy = back_e; BG.inputs["Color"].default_value = (1, 1, 1, 1); BG.inputs["Strength"].default_value = room
    b_fil.inputs["Emission Strength"].default_value = fil_e
    for nm in ("Emission Strength",):
        b_glass.inputs[nm].default_value = body
    wall.hide_render = not wall_on
    for o in (glass, sock, fil, stem):
        o.visible_camera = bulb_cam


for name, col in COLS.items():
    c = [(v / 255) ** 2.2 for v in col]; b_glass.inputs["Base Color"].default_value = (*c, 1)
    for nm in ("Emission Color", "Emission"):
        if nm in b_glass.inputs:
            b_glass.inputs[nm].default_value = (*c, 1); break
    sc.render.film_transparent = True
    setup(top_e=900.0); render(os.path.join(OUT, f"{name}_off_top.npy"), W, H, ORTHO)
    setup(room=1.0); render(os.path.join(OUT, f"{name}_off_room.npy"), W, H, ORTHO)
    setup(back_e=700.0); render(os.path.join(OUT, f"{name}_off_back.npy"), W, H, ORTHO)
    setup(fil_e=260.0, body=1.6); render(os.path.join(OUT, f"{name}_emit.npy"), W, H, ORTHO)
    sc.render.film_transparent = False; BG.inputs["Strength"].default_value = 0.0
    setup(fil_e=0.0, body=22.0, wall_on=True, bulb_cam=False); cam.location = (0, -12 * math.cos(e), -1.0 - 12 * math.sin(e))
    render(os.path.join(OUT, f"{name}_spill.npy"), SW, SW, SPILL_ORTHO, rgb_only=True); cam.location = (0, -12 * math.cos(e), cz - 12 * math.sin(e))
    print("rendered", name, flush=True)
os.remove(os.path.join(OUT, "_tmp.exr"))
json.dump(dict(colors=COLS, sprite=[W, H], ortho=ORTHO, units_per_px=ORTHO / H, socket_top_px=round((0.5 - (HS + 0.05 - cz) * math.cos(e) / ORTHO) * H, 1),
               glass_len_units=LB, spill=[SW, SW], spill_ortho=SPILL_ORTHO, note="linear float16; RGBA straight alpha as Blender writes it (premultiplied colour)"),
          open(os.path.join(OUT, "bulbs.json"), "w"), indent=1); print("ok")
