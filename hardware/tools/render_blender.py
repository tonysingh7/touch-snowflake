"""Photoreal renders and the touch animation, in Blender (Eevee).

    blender -b -P tools/render_blender.py -- <shot> [--test]

Shots: hero (LEDs lit, dark room), studio (LEDs off, light backdrop), macro (touch electrode close-up),
back (coin-cell side), video (8 s touch-and-fade animation, PNG frames for ffmpeg).
The board comes from KiCad's GLB export; the LED timing follows sim/touch.cir:
about 0.2 s to full brightness after the touch, about 1.2 s to fade after release.
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.dirname(HERE)
ROOT = os.path.dirname(HW)
GLB = os.path.join(os.environ.get("SNOWFLAKE_TMP", "/tmp"), "touch-snowflake.glb")
OUT = os.path.join(ROOT, "docs", "img")

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SHOT = argv[0] if argv else "hero"
TEST = "--test" in argv
FPS = 30
T_TOUCH, T_RELEASE, T_END = 2.0, 4.6, 8.0
VIDEO_SAMPLES = int(os.environ.get("VIDEO_SAMPLES", "24"))
LED_EMIT, LED_W = 3.0, 0.012   # lens glow (emission strength) and light cast on the board (W)


# ------------------------------------------------------------------ helpers
def principled(name, color, rough=0.5, metal=0.0, coat=0.0, alpha=1.0, transmission=0.0, sss=0.0, sss_radius=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Transmission Weight"].default_value = transmission
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = sss_radius or (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.004
    return m


def set_mats(obj, mapping):
    for slot in obj.material_slots:
        if slot.material and slot.material.name in mapping:
            slot.material = mapping[slot.material.name]


def stretch_z(obj, k):
    """Scale a two-sided layer's thickness about its own middle, in world space."""
    mw = obj.matrix_world
    inv = mw.inverted()
    zs = [(mw @ v.co).z for v in obj.data.vertices]
    mid = (min(zs) + max(zs)) / 2
    for v in obj.data.vertices:
        w = mw @ v.co
        w.z = mid + (w.z - mid) * k
        v.co = inv @ w


def world_bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


# ------------------------------------------------------------------ scene
def build(dark):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=GLB)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    roots = [o for o in bpy.data.objects if o.parent is None]
    body = max((o for o in meshes if o.parent and o.parent.name == "Node_0"), key=lambda o: o.dimensions.z * o.dimensions.x)
    lo, hi = world_bbox([body])
    centre = (lo + hi) / 2
    for r in roots:
        r.location -= Vector((centre.x, centre.y, lo.z))
    bpy.context.view_layer.update()

    # materials: ENIG, glossy white mask, black silk, FR-4 edge, parts
    gold = principled("ENIG", (1.0, 0.66, 0.22), rough=0.32, metal=1.0)
    mask = principled("Mask", (0.93, 0.93, 0.91), rough=0.32, coat=0.6, alpha=0.975)
    mask.surface_render_method = "BLENDED"
    silk = principled("Silk", (0.03, 0.03, 0.035), rough=0.55)
    fr4 = principled("FR4", (0.78, 0.72, 0.52), rough=0.6, sss=0.3, sss_radius=(1.0, 0.8, 0.4))
    leg = principled("Tinned leg", (0.8, 0.8, 0.82), rough=0.25, metal=1.0)
    res = principled("Resistor body", (0.86, 0.72, 0.52), rough=0.45, coat=0.4)
    black = principled("TO-92", (0.025, 0.025, 0.028), rough=0.45)
    cap = principled("Ceramic", (0.78, 0.36, 0.08), rough=0.4, coat=0.3)
    holder = principled("Holder", (0.02, 0.02, 0.025), rough=0.5)
    cell = principled("CR2032", (0.72, 0.73, 0.76), rough=0.22, metal=1.0)

    led_mats = []
    for o in meshes:
        names = [s.material.name for s in o.material_slots if s.material]
        par = o.parent.name if o.parent else ""
        if par == "Node_0":
            n = names[0] if names else ""
            if n == "mat_8":
                o.material_slots[0].material = gold
                stretch_z(o, 1.012)   # KiCad puts the plating 1 to 5 um under the copper; lift it on top
            elif n == "mat_9":   # exposed copper is ENIG; under the mask it barely shows
                o.material_slots[0].material = gold
            elif n in ("mat_10", "mat_11"):
                o.material_slots[0].material = silk
                o.location.z += 0.00002 if n == "mat_10" else -0.00002
            elif n in ("mat_12", "mat_13"):
                o.material_slots[0].material = mask
            elif n == "mat_14":
                o.material_slots[0].material = fr4
        elif par.startswith("D"):
            lens = led_lens(par)
            set_mats(o, {"mat_2": lens, "mat_1": leg})
            led_mats.append((par, o, lens))
        elif par.startswith("R"):
            set_mats(o, {"mat_0": res, "mat_1": leg})
        elif par.startswith("Q"):
            set_mats(o, {"mat_3": black, "mat_1": leg})
        elif par == "C1":
            set_mats(o, {"mat_4": cap, "mat_1": leg})
        elif par == "BT1":
            set_mats(o, {"mat_5": holder, "mat_6": cell, "mat_7": cell})

    # one small light inside each LED so the glow lands on the board
    leds = []
    for par, o, lens in sorted(led_mats):
        lo_, hi_ = world_bbox([o])
        p = Vector(((lo_.x + hi_.x) / 2, (lo_.y + hi_.y) / 2, lo_.z + (hi_.z - lo_.z) * 0.72))
        ld = bpy.data.lights.new(par + " light", "POINT")
        ld.color = (0.86, 0.92, 1.0)
        ld.shadow_soft_size = 0.0022
        ld.energy = 0.0
        lo_obj = bpy.data.objects.new(par + " light", ld)
        lo_obj.location = p
        sc.collection.objects.link(lo_obj)
        leds.append((lens, ld))

    # floor / backdrop
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0, 0, -0.00002))
    floor = bpy.context.object
    if dark:
        fm = principled("Floor", (0.012, 0.011, 0.010), rough=0.42)
    else:
        fm = principled("Floor", (0.80, 0.82, 0.86), rough=0.55)
    floor.data.materials.append(fm)

    # world + lights
    w = bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    bg.inputs["Color"].default_value = (0.006, 0.007, 0.012, 1) if dark else (0.20, 0.21, 0.23, 1)
    # metals need something to reflect: a studio HDRI that the camera itself never sees
    hdri = nt.nodes.new("ShaderNodeTexEnvironment")
    hdri.image = bpy.data.images.load(os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world",
                                                   "interior.exr" if dark else "studio.exr"))
    env = nt.nodes.new("ShaderNodeBackground")
    env.inputs["Strength"].default_value = 0.6 if dark else 0.35
    nt.links.new(hdri.outputs["Color"], env.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(env.outputs[0], mix.inputs[1])
    nt.links.new(bg.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs["Surface"])

    def area(name, loc, size, energy, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.size = size
        ld.energy = energy
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        ob.location = loc
        sc.collection.objects.link(ob)
        d = Vector((0, 0, 0.01)) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob

    if dark:
        area("Key", (0.18, -0.22, 0.30), 0.30, 0.6, (1.0, 0.93, 0.85))      # warm, low: room light
        area("Rim", (-0.25, 0.28, 0.16), 0.20, 0.18, (0.75, 0.85, 1.0))      # cool edge light
        bokeh_lights(sc)
    else:
        area("Key", (0.20, -0.25, 0.42), 0.45, 2.2)
        area("Fill", (-0.32, -0.12, 0.30), 0.55, 0.9, (0.92, 0.95, 1.0))
        area("Rim", (-0.05, 0.40, 0.25), 0.35, 1.2)

    eevee(sc)
    return sc, leds


def led_lens(name):
    """Diffused white lens; its emission strength is what gets animated."""
    m = principled(name + " lens", (0.93, 0.93, 0.92), rough=0.35, transmission=0.55, coat=0.5)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (0.86, 0.92, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.0
    return m


def bokeh_lights(sc):
    """Out-of-focus warm string lights far behind the board."""
    import random
    random.seed(7)
    em = bpy.data.materials.new("Fairy light")
    em.use_nodes = True
    nt = em.node_tree
    nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (1.0, 0.62, 0.25, 1)
    e.inputs["Strength"].default_value = 30.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(e.outputs[0], out.inputs[0])
    for i in range(46):
        x = random.uniform(-0.9, 0.9)
        y = random.uniform(0.55, 1.1)
        z = 0.05 + 0.22 * math.sin(x * 2.3 + 0.6) + random.uniform(-0.03, 0.03) + 0.15
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.004, location=(x, y, z), segments=12, ring_count=6)
        bpy.context.object.data.materials.append(em)


def eevee(sc):
    sc.render.engine = "BLENDER_EEVEE"
    e = sc.eevee
    for attr, val in (("use_raytracing", True), ("use_shadows", True), ("taa_render_samples", 16 if TEST else (VIDEO_SAMPLES if SHOT == "video" else 64)),
                      ("use_gtao", True), ("ray_tracing_method", "SCREEN"), ("use_fast_gi", True)):
        if hasattr(e, attr):
            setattr(e, attr, val)
    if hasattr(e, "ray_tracing_options"):
        e.ray_tracing_options.resolution_scale = "1"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.film_transparent = False
    bloom(sc)


def bloom(sc):
    """Compositor glare so the lit LEDs bloom like they do on a camera."""
    if hasattr(sc, "compositing_node_group"):
        ng = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
        sc.compositing_node_group = ng
        rl = ng.nodes.new("CompositorNodeRLayers")
        g = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("NodeGroupOutput")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    else:
        sc.use_nodes = True
        ng = sc.node_tree
        ng.nodes.clear()
        rl = ng.nodes.new("CompositorNodeRLayers")
        g = ng.nodes.new("CompositorNodeGlare")
        out = ng.nodes.new("CompositorNodeComposite")
    for sock, val in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.0), ("Strength", 0.35), ("Size", 0.55)):
        if sock in g.inputs:
            g.inputs[sock].default_value = val
    ng.links.new(rl.outputs["Image"], g.inputs["Image"])
    ng.links.new(g.outputs[0], out.inputs[0])


def camera(sc, loc, target, lens=60, fstop=2.8, focus=None):
    cd = bpy.data.cameras.new("Camera")
    cd.lens = lens
    cd.clip_start = 0.005
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new("Camera", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = focus or d.length
    return cam


def light_leds(leds, level):
    for lens, ld in leds:
        b = lens.node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Strength"].default_value = LED_EMIT * level
        ld.energy = LED_W * level


def key_leds(leds, frame, level):
    for lens, ld in leds:
        b = lens.node_tree.nodes["Principled BSDF"]
        s = b.inputs["Emission Strength"]
        s.default_value = LED_EMIT * level
        s.keyframe_insert("default_value", frame=frame)
        ld.energy = LED_W * level
        ld.keyframe_insert("energy", frame=frame)


def finger(sc):
    """A fingertip: rounded capsule with a nail, skin with subsurface scattering."""
    skin = principled("Skin", (0.80, 0.56, 0.45), rough=0.45, sss=0.6, sss_radius=(1.0, 0.4, 0.25))
    nail = principled("Nail", (0.88, 0.62, 0.56), rough=0.3, coat=0.25, sss=0.4)
    r = 0.0078
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(0, 0, 0), segments=48, ring_count=24)
    tip = bpy.context.object
    tip.scale = (1.0, 1.12, 0.78)
    tip.data.materials.append(skin)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.09, location=(0, 0.045, 0), vertices=48)
    shaft = bpy.context.object
    shaft.rotation_euler = (math.radians(90), 0, 0)
    shaft.scale = (1.0, 0.78, 1.0)
    shaft.data.materials.append(skin)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0062, location=(0, 0.006, 0.0052), segments=32, ring_count=16)
    nl = bpy.context.object
    nl.scale = (0.95, 1.35, 0.22)
    nl.data.materials.append(nail)
    piv = bpy.data.objects.new("Finger", None)
    sc.collection.objects.link(piv)
    for o in (tip, shaft, nl):
        o.parent = piv
        for m in o.data.polygons:
            m.use_smooth = True
    return piv


# ------------------------------------------------------------------ shots
def render_still(sc, name, w, h):
    sc.render.resolution_x, sc.render.resolution_y = (w // 3, h // 3) if TEST else (w, h)
    sc.render.filepath = os.path.join(OUT, name + (".test.png" if TEST else ".png"))
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)


def main():
    os.makedirs(OUT, exist_ok=True)
    if SHOT == "hero":
        sc, leds = build(dark=True)
        light_leds(leds, 1.0)
        camera(sc, (0.115, -0.150, 0.105), (0.0, 0.002, 0.004), lens=68, fstop=16.0)
        render_still(sc, "blender_hero", 3840, 2560)
    elif SHOT == "studio":
        sc, leds = build(dark=False)
        camera(sc, (0.105, -0.155, 0.125), (0.0, 0.002, 0.004), lens=68, fstop=16.0)
        render_still(sc, "blender_studio", 3840, 2560)
    elif SHOT == "macro":
        sc, leds = build(dark=True)
        light_leds(leds, 1.0)
        camera(sc, (0.040, -0.062, 0.050), (0.0, 0.0, 0.0), lens=90, fstop=22.0)
        render_still(sc, "blender_macro", 3840, 2560)
    elif SHOT == "back":
        sc, leds = build(dark=False)
        flip = Matrix.Translation((0, 0, 0.0016)) @ Matrix.Rotation(math.pi, 4, "Y")
        for o in [o for o in bpy.data.objects if o.parent is None and o.type == "EMPTY"]:
            o.matrix_world = flip @ o.matrix_world
        camera(sc, (0.0, -0.10, 0.20), (0.0, 0.0, 0.0), lens=50, fstop=16.0)
        render_still(sc, "blender_back", 3840, 2560)
    elif SHOT == "video":
        sc, leds = build(dark=True)
        sc.render.fps = FPS
        f = lambda t: int(round(t * FPS)) + 1   # noqa: E731
        sc.frame_start, sc.frame_end = 1, f(T_END) - 1
        cam = camera(sc, (0.120, -0.165, 0.100), (0.0, 0.004, 0.006), lens=55, fstop=32.0)
        # slow push-in across the whole clip
        cam.keyframe_insert("location", frame=sc.frame_start)
        cam.location = (0.098, -0.135, 0.084)
        cam.keyframe_insert("location", frame=sc.frame_end)
        # fingertip comes in from the right, touches the electrode, lifts away
        fg = finger(sc)
        fg.rotation_euler = (math.radians(-28), 0, math.radians(-58))
        up = Vector((0.075, 0.040, 0.075))
        touch = Vector((0.0, 0.0, 0.0016 + 0.0078 * 0.78 - 0.0006))
        for t, p in ((0.0, up), (T_TOUCH - 0.9, up), (T_TOUCH, touch), (T_RELEASE, touch),
                     (T_RELEASE + 0.9, up), (T_END, up)):
            fg.location = p
            fg.keyframe_insert("location", frame=f(t))
        # LEDs: off, ~0.2 s rise on touch, hold, ~1.2 s fade after release (sim/touch.cir)
        key_leds(leds, f(0), 0.0)
        key_leds(leds, f(T_TOUCH), 0.0)
        key_leds(leds, f(T_TOUCH + 0.2), 1.0)
        key_leds(leds, f(T_RELEASE), 1.0)
        for k in range(1, 7):
            t = T_RELEASE + 0.2 * k
            key_leds(leds, f(t), math.exp(-0.2 * k / 0.35))
        key_leds(leds, f(T_RELEASE + 1.6), 0.0)
        frames = os.path.join(os.environ.get("SNOWFLAKE_TMP", "/tmp"), "frames")
        os.makedirs(frames, exist_ok=True)
        sc.render.resolution_x, sc.render.resolution_y = (640, 360) if TEST else (1280, 720)
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = os.path.join(frames, "f_")
        if TEST:
            sc.frame_step = 6
        if os.environ.get("ONE_FRAME"):
            sc.frame_start = sc.frame_end = int(os.environ["ONE_FRAME"])
        bpy.ops.render.render(animation=True)
        print("frames in", frames)


main()
