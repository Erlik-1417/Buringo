"""Read-only signature of a .blend (never saves). Run inside Blender:

    blender -b FILE.blend --factory-startup --python tools/blend_signature.py -- OUT.json

Records per object: type, parent, collections, world matrix, materials, modifiers, visibility; mesh vertex / topology /
material-index / UV hashes + counts + bbox; curve spline points and bevel; text body/size; camera lens/clip; light
type/energy/colour/angle. Also materials (node types, links and input values), worlds, collections and render
settings. Compare two signatures with tools/compare_blend_signatures.py.
"""
import hashlib
import json
import struct
import sys

import bpy


def h(b):
    return hashlib.md5(b).hexdigest()[:16]


def fl(vals, nd=5):
    vals = [round(v, nd) for v in vals]
    return h(struct.pack(f"{len(vals)}d", *vals))


def mesh_sig(me):
    co = [0.0] * (len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    idx = [i for p in me.polygons for i in p.vertices]
    mi = [p.material_index for p in me.polygons]
    d = dict(v=len(me.vertices), f=len(me.polygons), co=fl(co), topo=h(struct.pack(f"{len(idx)}i", *idx)) if idx else "",
             mi=h(struct.pack(f"{len(mi)}i", *mi)) if mi else "")
    if me.vertices:
        d["bbox"] = [round(f(co[k::3]), 4) for f in (min, max) for k in range(3)]
    if me.uv_layers:
        u = [0.0] * (len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", u)
        d["uv"] = fl(u)
    return d


def sock_val(s):
    if not hasattr(s, "default_value"):
        return None
    try:
        v = s.default_value
        return [round(x, 5) for x in v] if hasattr(v, "__len__") and not isinstance(v, str) else (round(v, 5) if isinstance(v, float) else v)
    except Exception:
        return None


def tree_sig(nt):
    if not nt:
        return None
    nodes = sorted([n.bl_idname, n.name, [sock_val(i) for i in n.inputs], getattr(n, "operation", None), getattr(n, "data_type", None),
                    round(getattr(n, "offset", 0) or 0, 4), n.image.filepath if getattr(n, "image", None) else None] for n in nt.nodes)
    links = sorted([l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier] for l in nt.links)
    return h(json.dumps([nodes, links], default=str).encode())


out = sys.argv[sys.argv.index("--") + 1]
objs = {}
for o in bpy.data.objects:
    d = dict(type=o.type, parent=o.parent.name if o.parent else None, colls=sorted(c.name for c in o.users_collection),
             mw=[round(x, 5) for r in o.matrix_world for x in r], mats=[s.material.name if s.material else None for s in o.material_slots],
             mods=[(m.type, m.name) for m in o.modifiers], hide_render=o.hide_render, data=o.data.name if o.data else None)
    if o.type == "MESH":
        d["mesh"] = mesh_sig(o.data)
    elif o.type == "CURVE":
        cu = o.data
        pts = [round(c, 5) for sp in cu.splines for p in sp.points for c in p.co]
        d["curve"] = dict(splines=len(cu.splines), pts=fl(pts) if pts else "", bevel=round(cu.bevel_depth, 5), dims=cu.dimensions)
    elif o.type == "FONT":
        d["text"] = dict(body=o.data.body, size=round(o.data.size, 4), extrude=round(o.data.extrude, 4))
    elif o.type == "CAMERA":
        d["camera"] = dict(lens=round(o.data.lens, 4), clip_end=o.data.clip_end, type=o.data.type)
    elif o.type == "LIGHT":
        d["light"] = dict(type=o.data.type, energy=round(o.data.energy, 4), color=[round(c, 4) for c in o.data.color],
                          angle=round(getattr(o.data, "angle", 0.0), 5))
    objs[o.name] = d
mats = {m.name: dict(users=m.users, nodes=tree_sig(m.node_tree), diffuse=[round(c, 4) for c in m.diffuse_color]) for m in bpy.data.materials}
worlds = {w.name: tree_sig(w.node_tree) for w in bpy.data.worlds}
sc = bpy.context.scene
info = dict(scene=sc.name, world=sc.world.name if sc.world else None, engine=sc.render.engine,
            res=[sc.render.resolution_x, sc.render.resolution_y], view=sc.view_settings.view_transform, look=sc.view_settings.look,
            samples=getattr(sc.eevee, "taa_render_samples", None),
            collections={c.name: sorted(o.name for o in c.objects) for c in bpy.data.collections},
            coll_children={c.name: sorted(ch.name for ch in c.children) for c in bpy.data.collections},
            counts={k: len(getattr(bpy.data, k)) for k in ("objects", "meshes", "curves", "materials", "images", "collections", "cameras", "lights", "worlds")})
json.dump(dict(info=info, objects=objs, materials=mats, worlds=worlds), open(out, "w"), indent=0)
print("SIGNATURE", out, len(objs), "objects")
