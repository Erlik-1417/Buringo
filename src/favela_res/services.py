"""Utilities: reproduction of the Stage A v3 pole positions and catenary cables.

Code below the marker is copied verbatim from the frozen src/build_composition_test_v2.py (lines 455-490).
"""
import math

from .core import L

# ---- verbatim from build_composition_test_v2.py ----
def v3_poles():
    """Re-derive the Stage A v3 utility pole positions exactly as build_neighborhood_stageA_v3.build_props places them."""
    out = []
    for sid, step, side in (("P", 11.0, -1), ("S1", 15.0, 1)):
        st = L.STREET[sid]
        s = 4.0
        while s < st.L - 2:
            x, y, tx_, ty_ = st.at(s)
            o = st.hw(s) + 0.2
            px, py = x - side * ty_ * o, y + side * tx_ * o
            i, j = int(min(max(px / L.G, 0), L.NG - 1)), int(min(max(py / L.G, 0), L.NG - 1))
            if 1 < px < 59 and 1 < py < 59 and not any(L.GEN.owner[a][b] for a in range(i - 2, i + 3) for b in range(j - 2, j + 3)
                                                      if 0 <= a < L.NG and 0 <= b < L.NG) and not L.OBS[i][j]:
                out.append((sid, round(px, 3), round(py, 3), round(L.ground_z(px, py) + 6.62, 3)))
            s += step
    return out


def cable(bpy, coll, name, a, b, mat, sag=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.011
    cu.bevel_resolution = 1
    sp = cu.splines.new("POLY")
    n = 10
    d = math.dist(a[:2], b[:2])
    sag = sag if sag is not None else 0.25 + 0.025 * d
    sp.points.add(n)
    for i in range(n + 1):
        t = i / n
        sp.points[i].co = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - 4 * sag * t * (1 - t), 1)
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    coll.objects.link(ob)
    return ob
