"""Render setup (Rio daylight, sun from the north), cameras from data specs, and the protected-vs-new Workbench map.
Camera, light and world values are identical to build_composition_test_v2.py."""
import math

from .core import L


def setup_render(bpy):
    from mathutils import Vector
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except TypeError:
            pass
    sc.eevee.taa_render_samples = 48
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.render.image_settings.file_format = "PNG"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            sc.view_settings.view_transform = "AgX"
            sc.view_settings.look = look
            break
        except TypeError:
            pass
    w = bpy.data.worlds.new("WORLD_Composition_Daylight")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.60, 0.68, 0.80, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sc.world = w
    cl = bpy.data.collections.new("CAMERAS_LIGHTS_Composition")
    sc.collection.children.link(cl)
    sd = bpy.data.lights.new("SUN_Composition_North", "SUN")      # Rio: the sun stands to the north
    sd.energy = 4.2
    sd.color = (1.0, 0.93, 0.84)
    sd.angle = math.radians(1.5)
    so = bpy.data.objects.new("SUN_Composition_North", sd)
    so.rotation_euler = Vector((0.42, -0.62, -0.66)).to_track_quat("-Z", "Y").to_euler()
    cl.objects.link(so)
    return cl


def make_cameras(bpy, cl, specs, report):
    """specs: [(name, (x, y, z | "eye"), (tx, ty, tz), lens, filename)]; z == "eye" -> v3 ground + 1.65 m."""
    from mathutils import Vector
    shots = []
    for name, loc, tgt, lens, fname in specs:
        x, y, z = loc
        if z == "eye":
            z = L.ground_z(x, y) + 1.65
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 400
        co = bpy.data.objects.new(name, cd)
        co.location = (x, y, z)
        co.rotation_euler = (Vector(tgt) - Vector((x, y, z))).to_track_quat("-Z", "Y").to_euler()
        cl.objects.link(co)
        shots.append((co, fname))
    report["cameras"] = [s[0].name for s in shots]
    return shots


def comparison_render(bpy, rd, root, lay, newc, figc, camera, fname):
    """Workbench object-colour map rendered AFTER the file was saved (colours are never saved).
    blue = protected Stage-1 block, teal = protected v3 layout objects, grey = terrain, orange = new."""
    sc = bpy.context.scene
    prot = set()
    for ob in bpy.data.objects:
        p = ob
        while p.parent is not None:
            p = p.parent
        if p is root:
            prot.add(ob.name)
    layo = set(o.name for o in lay.objects)
    newo = set(o.name for o in newc.all_objects)
    for ob in bpy.data.objects:
        if ob.name in prot:
            ob.color = (0.20, 0.42, 0.90, 1)
        elif ob.name == "TERRAIN_District_Zones":
            ob.color = (0.78, 0.76, 0.72, 1)
        elif ob.name in layo:
            ob.color = (0.25, 0.70, 0.66, 1)
        elif ob.name in newo:
            ob.color = (0.96, 0.52, 0.12, 1)
        else:
            ob.color = (0.9, 0.9, 0.9, 1)
    for o in figc.objects:
        o.hide_render = True
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "OBJECT"
    sh.show_shadows = True
    sh.show_cavity = True
    sc.display.shading.show_object_outline = True
    sc.camera = bpy.data.objects[camera]
    sc.render.filepath = str(rd / fname)
    bpy.ops.render.render(write_still=True)
    print("RENDER", fname)
