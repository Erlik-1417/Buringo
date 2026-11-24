"""Composition validation (same checks as build_composition_test_v2.py, plus the family rule check).
User refinement R1: the 4.3 m / 24 m2 dimension minimum is an error only for independent family homes
(use == "home"); shops, utility structures and attached extensions get a warning instead."""
from .core import L
from .site import mesh_sig, rect_samples
from .families import check_unit


def protected_block(bpy, root, src, src_mesh_names, report):
    inv = root.matrix_world.inverted()
    same = diff = 0
    diffs = []
    for n in src_mesh_names:
        ob = bpy.data.objects.get(n)
        s = src[n]
        if ob is None:
            diffs.append((n, "missing"))
            diff += 1
            continue
        rel = inv @ ob.matrix_world if ob.parent is not None else ob.matrix_world
        relr = [round(x, 5) for row in rel for x in row]
        ok = mesh_sig(ob) == s["mesh"] and [sl.material.name if sl.material else None for sl in ob.material_slots] == s["mats"] \
            and all(abs(a - b) < 1e-4 for a, b in zip(relr, s["mw"]))
        same += ok
        if not ok:
            diff += 1
            diffs.append(n)
    report["checks"].append(dict(name="protected Stage-1 meshes identical to V10.1 source (mesh, materials, transform relative to block root)",
                                 ok=diff == 0, value=f"{same}/{len(src_mesh_names)}", diffs=diffs[:10]))
    home_objs = [n for n in src_mesh_names if n.startswith("BLD_Residential_001")]
    report["checks"].append(dict(name="player home objects present and identical", ok=all(n not in diffs for n in home_objs), value=len(home_objs)))


def bad_cells(poly, margin=0.2, allow_street=False):
    hits = dict(street=0, obs=0, edge=0)
    for x, y in rect_samples(poly):
        if not L.pip(x, y, poly) and not any(abs(x - p[0]) < 1e-6 or abs(y - p[1]) < 1e-6 for p in poly):
            continue
        sv = L.street_val(x, y)[0]
        i, j = int(min(max(x / L.G, 0), L.NG - 1)), int(min(max(y / L.G, 0), L.NG - 1))
        if sv < margin and not allow_street:
            hits["street"] += 1
        if L.OBS[i][j]:
            hits["obs"] += 1
        if L.EDGE[i][j]:
            hits["edge"] += 1
    return hits


def site_and_units(units, footprints, report, area):
    for uid, poly in footprints.items():
        h = bad_cells(poly)
        report["checks"].append(dict(name=f"{uid} footprint clear of streets (>=0.2 m), stairs/plaza/block keep-out, platform edges", ok=sum(h.values()) == 0, value=h))
        es = report["units"][uid]["ext_stair_world"]
        if es:
            h2 = bad_cells(es, margin=0.0)
            report["checks"].append(dict(name=f"{uid} external stair clear of streets and protected cells", ok=sum(h2.values()) == 0, value=h2))
    ids = list(footprints)
    ov = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if L.sat_pen(footprints[ids[i]], footprints[ids[j]]) > 0.02:
                ov.append((ids[i], ids[j]))
    report["checks"].append(dict(name="new units do not overlap each other", ok=not ov, value=ov))
    for hid, e in L.EXISTING.items():
        x0, y0, x1, y1 = e["rect"]
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        bad = [uid for uid, fp in footprints.items() if L.poly_dist(fp, p) < 1.0]
        report["checks"].append(dict(name=f"{hid} keeps >= 1.0 m clearance to every new unit", ok=not bad, value=bad))
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    mpoly = [(mx0, my0), (mx1, my0), (mx1, my1), (mx0, my1)]
    report["checks"].append(dict(name="market keeps >= 0.6 m clearance to new units", ok=all(L.poly_dist(fp, mpoly) >= 0.6 for fp in footprints.values()),
                                 value={u: round(L.poly_dist(fp, mpoly), 2) for u, fp in footprints.items() if L.poly_dist(fp, mpoly) < 3}))
    acc = []
    for hid, e in L.EXISTING.items():
        if e["door_access"]:
            d = min(L.poly_dist(fp, [e["door_access"]] * 3) for fp in footprints.values())
            acc.append((hid, round(d, 2)))
    report["checks"].append(dict(name="existing entrances (H1 player home, H2) not obstructed (>= 2 m to new units)", ok=all(d >= 2.0 for _, d in acc), value=acc))
    for u in units:
        uid = u["id"]
        rep = report["units"][uid]
        rects = rep["floor_rects"]
        base = rects[0]
        lines = []
        setbacks = 0
        for i, r_ in enumerate(rects[1:], 1):
            keep = sum([abs(r_[0] - base[0]) < 1e-6, abs(r_[1] - base[1]) < 1e-6, abs(r_[2] - base[2]) < 1e-6, abs(r_[3] - base[3]) < 1e-6])
            lines.append(keep)
            setbacks += r_ != rects[i - 1]
        ok_cake = all(k >= 3 for k in lines) and setbacks <= 1
        report["checks"].append(dict(name=f"{uid} no wedding-cake massing (upper floors keep >= 3 ground-floor wall lines, <= 1 setback)", ok=ok_cake, value=dict(kept_lines=lines, setbacks=setbacks)))
        mn = min(u["W"], u["D"])
        dims_ok = mn >= 4.3 and u["W"] * u["D"] >= 24
        use = u.get("use", "home")
        report["checks"].append(dict(name=f"{uid} credible dimensions (guideline for family homes: min side >= 4.3 m, ground floor >= 24 m2; R1)",
                                     ok=dims_ok or use != "home", value=[u["W"], u["D"]], use=use, warning=(not dims_ok and use != "home")))
        st = rep["ext_stair"]
        if st:
            report["checks"].append(dict(name=f"{uid} external stair risers <= 0.19 m", ok=st["riser_m"] <= 0.19, value=st))
        for s in rep["door_steps"]:
            report["checks"].append(dict(name=f"{uid} door steps risers <= 0.18 m, depth <= front apron", ok=s.get("riser_m", 0) <= 0.18 and s["depth_m"] <= 1.6, value=s))
        sh = u["roof"].get("stairhouse")
        if sh:
            x0, y0, x1, y1 = sh["rect"]
            rt = rects[-1]
            touch = sum([abs(x0 - rt[0]) < 1e-6, abs(y0 - rt[1]) < 1e-6, abs(x1 - rt[2]) < 1e-6, abs(y1 - rt[3]) < 1e-6])
            a = (x1 - x0) * (y1 - y0) / ((rt[2] - rt[0]) * (rt[3] - rt[1]))
            report["checks"].append(dict(name=f"{uid} roof stair room is functional-size, on two outer walls (supported), <= 25 % of roof", ok=touch >= 2 and a <= 0.25 and (x1 - x0) >= 1.4, value=dict(touch=touch, share=round(a, 2))))
        fam = check_unit(u)
        report["checks"].append(dict(name=f"{uid} family rules (families.check_unit)", ok=not fam["errors"], value=fam))
    # density inside the area: built cells / non-street cells (guideline only, R2)
    built = tot = 0
    allpolys = list(footprints.values()) + [[(e["rect"][0], e["rect"][1]), (e["rect"][2], e["rect"][1]), (e["rect"][2], e["rect"][3]), (e["rect"][0], e["rect"][3])] for e in L.EXISTING.values()] + [mpoly]
    x = area[0]
    while x < area[2]:
        y = area[1]
        while y < area[3]:
            if L.street_val(x, y)[0] > 0 and not L.pip(x, y, L.PLAZA):
                tot += 1
                built += any(L.pip(x, y, p) for p in allpolys)
            y += 0.5
        x += 0.5
    report["density"] = dict(built_share_of_non_street_ground=round(built / tot, 3), note="planning guideline only (R2)")
