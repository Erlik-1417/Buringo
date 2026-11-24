"""Site helpers: local->world transforms, terrain-based floor level, object/mesh signatures.

Code below the marker is copied verbatim from the frozen src/build_composition_test_v2.py (lines 683-729).
"""
import math

from .core import L

# ---- verbatim from build_composition_test_v2.py ----
def to_world(u, lx, ly):
    a = math.radians(u["theta"])
    return u["origin"][0] + math.cos(a) * lx - math.sin(a) * ly, u["origin"][1] + math.sin(a) * lx + math.cos(a) * ly


def unit_ffl(u):
    W, D = u["W"], u["D"]
    front = [L.ground_z(*to_world(u, W * i / 8, -0.4)) for i in range(9)]
    allg = [L.ground_z(*to_world(u, W * i / 8, D * j / 8)) for i in range(9) for j in range(9)]
    return round(max(max(front) + 0.12, max(allg) - 0.45), 3)


def mesh_sig(ob):
    import hashlib
    me = ob.data
    co = [0.0] * (len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    h = hashlib.md5()
    h.update(str([round(v, 5) for v in co]).encode())
    h.update(str([tuple(p.vertices) for p in me.polygons]).encode())
    h.update(str([p.material_index for p in me.polygons]).encode())
    if me.uv_layers:
        uv = [0.0] * (len(me.loops) * 2)
        me.uv_layers[0].data.foreach_get("uv", uv)
        h.update(str([round(v, 5) for v in uv]).encode())
    return h.hexdigest()


def obj_sig(ob):
    return dict(type=ob.type, mesh=mesh_sig(ob) if ob.type == "MESH" else None, data=ob.data.name if ob.data else None,
                mats=[s.material.name if s.material else None for s in ob.material_slots],
                mw=[round(x, 5) for row in ob.matrix_world for x in row])


def rect_samples(poly, step=0.15):
    (x0, y0), (x1, y1) = (min(p[0] for p in poly), min(p[1] for p in poly)), (max(p[0] for p in poly), max(p[1] for p in poly))
    n, m = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
    for i in range(n + 1):
        for j in range(m + 1):
            yield x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * j / m


def world_rect(u, r):
    pts = [to_world(u, r[0], r[1]), to_world(u, r[2], r[1]), to_world(u, r[2], r[3]), to_world(u, r[0], r[3])]
    return pts
