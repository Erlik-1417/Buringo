"""Pass B: apply the approved Pass A stylized-realism standard to houses 2-4 (and the passages).

Non-destructive: opens the approved Pass A file and saves a NEW versioned file.

    blender --background --python-exit-code 1 --python src/lookdev_pass_b.py -- \
        --base favela_stage1_v3_passA.blend --out favela_stage1_v4_passB.blend --textures textures \
        [--render previews/passB] [--rigs warm,neutral] [--cams CAM_A,CAM_B] [--force]

Pipeline (reusable for future houses):
  * Wall faces and openings are RECORDED from src/build_stage1.py (build_house_N run against a recording stub),
    never retyped. The recorder is cross-checked against the hand-copied hero list used in Pass A.
  * Windows: pass-3 'Interior_Dark' panels (placed outside the wall) are removed; room boxes, curtain cards,
    sash frames and non-metallic glass are added, exactly as for the hero.
  * Decals are placed by rules from the recorded faces (ground grime, sill runoff, drips under slab/roof edges,
    terrace splash, peeled paint on painted walls, rising damp, a crack from a window corner) + passage floor dirt.
  * Every remaining pass-3 material is remapped to the M_* library, so one manifest covers the whole file.
Houses' geometry is not changed.
"""
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import bpy

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
import build_stage1 as bs  # noqa: E402
import lookdev_pass_a as la  # noqa: E402

SEED = 20261116
HOUSES = ["BLD_Residential_002", "BLD_Residential_003", "BLD_Residential_004"]
BUILDERS = {"BLD_Residential_001": bs.build_hero_house, "BLD_Residential_002": bs.build_house_2,
            "BLD_Residential_003": bs.build_house_3, "BLD_Residential_004": bs.build_house_4}

# palette additions (sRGB) for houses 2-4, from docs/ART_DIRECTION.md: dusty ochre, muted coral, faded blue
PALETTE_B = {
    # review 1: first tints (#D3AE6A / #CB8D7C / #8FA8BF) read too saturated in sky-lit shade
    "ochre_dusty": "#CBAC76",
    "coral_muted": "#C99A8C",
    "blue_faded": "#A6B4BF",
    "sign_red": "#B5574A",
}
TEXTURED_B = {
    "M_Paint_Ochre": ("PlasterPaint", "ochre_dusty", 1.0),
    "M_Paint_Coral": ("PlasterPaint", "coral_muted", 1.0),
    "M_Paint_BlueFaded": ("PlasterPaint", "blue_faded", 1.0),
    "M_Metal_Painted_Red": ("MetalPainted", "sign_red", 1.0),
}
FLAT_B = {  # name: (sRGB hex, roughness)
    "M_Plastic_Blue": ("#3D6A97", 0.45),
    "M_Plastic_Red": ("#A8392F", 0.45),
    "M_Rubber_Black": ("#1E1C1A", 0.8),
    "M_Cable_Black": ("#141312", 0.55),
    "M_Fabric_Red": ("#A2443A", 0.95),
    "M_Fabric_Blue": ("#45618A", 0.95),
    "M_Fabric_Yellow": ("#C9A447", 0.95),
    "M_Sign_Text_Cream": ("#EFE7D3", 0.5),
    "M_Sign_Text_Dark": ("#1F1B17", 0.6),
}
# every pass-3 material -> M_* (applies to all objects that still use it, i.e. houses 2-4, passages, cables, signs)
REMAP_ALL = {
    "Brick_Red": "M_Brick_Ceramic", "Concrete_Gray": "M_Concrete_Cast", "Corrugated_Metal": "M_Metal_Galvanized",
    "Galvanized_Steel": "M_Metal_Galvanized", "Glass_Dark": "M_Glass_Window", "Plaster_Old_White": "M_Paint_OffWhite",
    "Paint_Turquoise": "M_Paint_Turquoise", "Paint_Yellow_Dirty": "M_Paint_Ochre",
    "Paint_Pink_Weathered": "M_Paint_Coral", "Paint_Blue_Faded": "M_Paint_BlueFaded",
    "Plastic_White": "M_Plastic_OffWhite", "Plastic_Blue": "M_Plastic_Blue", "Rust_Metal": "M_Metal_Rust",
    "Sign_Board_Blue": "M_Metal_Painted_Blue", "Sign_Board_Red": "M_Metal_Painted_Red",
    "Steel_Door_Blue": "M_Metal_Painted_Blue", "Wood_Weathered": "M_Wood_Weathered",
    "Pavement_Worn": "M_Concrete_Ground", "Dirt_Ground": "M_Dirt_Ground", "Tire_Rubber": "M_Rubber_Black",
    "Chair_Plastic_Red": "M_Plastic_Red", "Cable_Black": "M_Cable_Black", "Fabric_Red": "M_Fabric_Red",
    "Fabric_Blue": "M_Fabric_Blue", "Fabric_Yellow": "M_Fabric_Yellow", "Sign_Text_Cream": "M_Sign_Text_Cream",
    "Sign_Text_Dark": "M_Sign_Text_Dark",
}
PAINTED_KEYS = {"Paint_Turquoise", "Paint_Yellow_Dirty", "Paint_Pink_Weathered", "Paint_Blue_Faded",
                "Plaster_Old_White"}
# extra areas decals must avoid (sign boards, awnings, meter boxes): house -> list of (axis, c, u0, u1, z0, z1)
AVOID = {
    "BLD_Residential_002": [("y", 3.6, 10.9, 13.1, 2.3, 2.8), ("y", 3.6, 13.2, 14.6, 1.9, 2.8),
                            ("y", 3.6, 13.0, 13.5, 1.25, 1.75), ("y", 3.6, 10.6, 11.0, 5.1, 5.5)],
    "BLD_Residential_003": [("y", 11.6, 2.4, 3.8, 2.15, 2.55), ("y", 11.6, 7.55, 7.95, 2.25, 2.65)],
    "BLD_Residential_004": [("y", 10.6, 10.5, 12.4, 2.7, 4.1), ("y", 10.6, 11.65, 12.05, 1.25, 1.75)],
}
RENDER_CAMERAS = ["CAM_Street_Facade", "CAM_Eye_Alley_East", "CAM_Eye_Alley_Long", "CAM_Elevated_3Q",
                  "CAM_Eye_House2", "CAM_Eye_House4", "CAM_Eye_Side_Passage", "CAM_Eye_Back_Passage",
                  "CAM_Block_Overview", "CAM_Block_Overview_NE"]


def log(msg):
    print(f"[passB] {msg}")


# ---------------------------------------------------------------- recorder

class _StubBundle:
    def __init__(self, prefix, collection):
        self.prefix = prefix

    def add(self, key, item):
        pass

    def flush(self):
        return []


def record_faces():
    """Run the pass-3 house builders against stubs and return {prefix: [face dicts]}."""
    faces = defaultdict(list)
    saved = (bs.Bundle, bs.face, bs.text_obj)

    def rec_face(b, key, axis, c, o, u0, u1, z0, z1, openings=()):
        faces[b.prefix].append(dict(key=key, axis=axis, c=c, o=o, u0=u0, u1=u1, z0=z0, z1=z1,
                                    openings=[tuple(op) for op in openings]))

    bs.Bundle, bs.face, bs.text_obj = _StubBundle, rec_face, (lambda *a, **k: None)
    try:
        cols = defaultdict(lambda: None)
        for prefix, fn in BUILDERS.items():
            fn(cols)
    finally:
        bs.Bundle, bs.face, bs.text_obj = saved
    hero = sorted((f["axis"], f["c"], f["o"], k, ua, ub, za, zb)
                  for f in faces["BLD_Residential_001"] for k, ua, ub, za, zb in f["openings"])
    assert hero == sorted(la.HERO_OPENINGS), "recorder disagrees with Pass A hero openings"
    return faces


def storey_bounds(faces, za):
    """Footprint (x0, x1, y0, y1) and (z0, z1) of the storey band containing height za."""
    band = [f for f in faces if f["z0"] - 0.01 <= za < f["z1"]]
    assert band, f"no wall band at z={za}"
    xs, ys = [], []
    for f in band:
        if f["axis"] == "y":
            xs += [f["u0"], f["u1"]]
            ys.append(f["c"])
        else:
            ys += [f["u0"], f["u1"]]
            xs.append(f["c"])
    z0 = max(f["z0"] for f in band)
    z1 = min(f["z1"] for f in band)
    return (min(xs), max(xs), min(ys), max(ys)), (z0, z1)


# ---------------------------------------------------------------- windows (generalized Pass A build_windows)

def build_house_windows(prefix, faces, mats, coll, rng):
    sash, interior = la.QuadMesh(), la.QuadMesh()
    P, _sz, W = la.P, la._sz, la.WALL_T
    n = 0
    for f in faces:
        axis, c, o = f["axis"], f["c"], f["o"]
        for kind, ua, ub, za, zb in f["openings"]:
            if kind != "win":
                continue
            n += 1
            w, h = ub - ua, zb - za
            uc, zc = 0.5 * (ua + ub), 0.5 * (za + zb)
            d = c - o * W / 2 + o * 0.012
            sash.box(P(axis, ua + 0.085, d, zc), _sz(axis, 0.03, 0.035, h - 0.14))
            sash.box(P(axis, ub - 0.085, d, zc), _sz(axis, 0.03, 0.035, h - 0.14))
            sash.box(P(axis, uc, d, zb - 0.085), _sz(axis, w - 0.14, 0.035, 0.03))
            sash.box(P(axis, uc, d, za + 0.085), _sz(axis, w - 0.14, 0.035, 0.03))
            if w >= 0.75:
                sash.box(P(axis, uc, d, zc), _sz(axis, 0.045, 0.045, h - 0.14))
            if h >= 1.5:
                sash.box(P(axis, uc, d, zb - 0.5), _sz(axis, w - 0.14, 0.04, 0.04))

            (x0, x1, y0, y1), (z0f, z1f) = storey_bounds(faces, za)
            lo, hi = (x0, x1) if axis == "y" else (y0, y1)
            lo, hi = lo + W + 0.01, hi - W - 0.01
            depth = min(1.0, (y1 - y0 if axis == "y" else x1 - x0) - 2 * W - 0.05)
            r_u0, r_u1 = max(lo, ua - 0.35), min(hi, ub + 0.35)
            r_z0, r_z1 = max(z0f + 0.01, za - 0.6), min(z1f - 0.01, zb + 0.4)
            d_in, d_back = c - o * (W - 0.02), c - o * (W + depth)
            cx, cy = [(0, 0), (1, 0)][rng.randrange(2)]
            inset = 0.01
            back_uv = [(cx * 0.5 + 0.03, cy * 0.5 + inset), ((cx + 1) * 0.5 - inset, cy * 0.5 + inset),
                       ((cx + 1) * 0.5 - inset, (cy + 1) * 0.5 - inset), (cx * 0.5 + 0.03, (cy + 1) * 0.5 - inset)]
            dark_uv = [(cx * 0.5 + 0.008, cy * 0.5 + 0.25)] * 4
            toward = la.out_vec(axis, o)
            interior.quad([P(axis, r_u0, d_back, r_z0), P(axis, r_u1, d_back, r_z0),
                           P(axis, r_u1, d_back, r_z1), P(axis, r_u0, d_back, r_z1)], back_uv, toward)
            for uu, sign in ((r_u0, 1), (r_u1, -1)):
                interior.quad([P(axis, uu, d_in, r_z0), P(axis, uu, d_back, r_z0),
                               P(axis, uu, d_back, r_z1), P(axis, uu, d_in, r_z1)], dark_uv,
                              (sign, 0, 0) if axis == "y" else (0, sign, 0))
            for zz, sign in ((r_z0, 1), (r_z1, -1)):
                interior.quad([P(axis, r_u0, d_in, zz), P(axis, r_u1, d_in, zz),
                               P(axis, r_u1, d_back, zz), P(axis, r_u0, d_back, zz)], dark_uv, (0, 0, sign))
            cur = [(0, 1), (1, 1), None][rng.randrange(3)]
            if cur is not None:
                ccx, ccy = cur
                d_c = c - o * 0.155
                interior.quad([P(axis, ua - 0.02, d_c, za - 0.02), P(axis, ub + 0.02, d_c, za - 0.02),
                               P(axis, ub + 0.02, d_c, zb + 0.02), P(axis, ua - 0.02, d_c, zb + 0.02)],
                              [(ccx * 0.5 + inset, ccy * 0.5 + inset), ((ccx + 1) * 0.5 - inset, ccy * 0.5 + inset),
                               ((ccx + 1) * 0.5 - inset, (ccy + 1) * 0.5 - inset), (ccx * 0.5 + inset, (ccy + 1) * 0.5 - inset)],
                              toward)
    if n == 0:
        return 0
    sash.build(f"{prefix}_Window_Sash", coll, mats["M_Metal_Painted_Frame"])
    interior.build(f"{prefix}_Interior_Cards", coll, mats["M_Interior_Atlas"], cast_shadow=False)
    return n


# ---------------------------------------------------------------- rule-based decals

def blocked(face, avoid, u0, u1, z0, z1, pad=0.05):
    rects = [(ua, ub, za, zb) for _, ua, ub, za, zb in face["openings"]]
    rects += [(a0, a1, b0, b1) for ax, c, a0, a1, b0, b1 in avoid if ax == face["axis"] and abs(c - face["c"]) < 1e-3]
    return any(u0 < ub + pad and u1 > ua - pad and z0 < zb + pad and z1 > za - pad for ua, ub, za, zb in rects)


def pick_u(rng, face, avoid, width, z0, z1, tries=40):
    for _ in range(tries):
        u = rng.uniform(face["u0"] + 0.3 + width / 2, face["u1"] - 0.3 - width / 2)
        if not blocked(face, avoid, u - width / 2, u + width / 2, z0, z1):
            return u
    return None


def build_house_decals(prefix, faces, rng):
    qm = la.QuadMesh()
    avoid = AVOID.get(prefix, [])
    drip_cell = "rust" if prefix == "BLD_Residential_003" else "runoff"  # corrugated eaves drip rust
    for f in faces:
        axis, c, o, u0, u1 = f["axis"], f["c"], f["o"], f["u0"], f["u1"]
        length = u1 - u0
        if length < 0.8:
            continue
        # ground contact grime / terrace splash at the bottom of each face
        floor_gaps = [(ua, ub) for k, ua, ub, za, zb in f["openings"] if za <= f["z0"] + 0.01]
        if f["z0"] < 0.01:
            la.wall_band(qm, axis, c, o, u0, u1, 0.0, 0.5, "band", gaps=floor_gaps)
        elif f["z0"] > 5.0:
            la.wall_band(qm, axis, c, o, u0, u1, f["z0"], f["z0"] + 0.3, "band", gaps=floor_gaps)
        # runoff under sills
        for kind, ua, ub, za, zb in f["openings"]:
            if kind != "win":
                continue
            L = min(0.95, za - 0.08 - f["z0"])
            if L < 0.25:
                continue
            wdt = ub - ua
            cell = "rust" if (f["key"] == "Brick_Red" and rng.random() < 0.5) else "runoff"
            la.wall_decal(qm, axis, c, o, ua + 0.08 * wdt, ub - 0.08 * wdt, za - 0.06 - L, za - 0.06, cell,
                          flip_u=rng.random() < 0.5)
        # drips under the slab / eave at the top of the face (not on low parapets)
        if f["z1"] - f["z0"] >= 2.0:
            for _ in range(max(1, int(length / 2.2))):
                L = rng.uniform(0.45, 0.8)
                u = pick_u(rng, f, avoid, 0.45, f["z1"] - L, f["z1"])
                if u is not None:
                    la.wall_decal(qm, axis, c, o, u - 0.22, u + 0.22, f["z1"] - L, f["z1"] - 0.02, drip_cell,
                                  flip_u=rng.random() < 0.5)
        # peeled paint on painted plaster, one patch per sizeable face
        if f["key"] in PAINTED_KEYS and length * (f["z1"] - f["z0"]) > 6.0:
            zc = rng.uniform(f["z0"] + 0.4, f["z1"] - 0.9)
            u = pick_u(rng, f, avoid, 0.65, zc, zc + 0.5)
            if u is not None:
                la.wall_decal(qm, axis, c, o, u - 0.32, u + 0.32, zc, zc + 0.5, "peel", flip_u=rng.random() < 0.5)
        # rising damp on ground-floor faces
        if f["z0"] < 0.01 and length > 2.5:
            u = pick_u(rng, f, avoid, 1.0, 0.0, 0.8)
            if u is not None:
                la.wall_decal(qm, axis, c, o, u - 0.5, u + 0.5, 0.0, 0.8, "damp")
        # settlement crack from the top corner of the first window on painted faces
        wins = [op for op in f["openings"] if op[0] == "win"]
        if f["key"] in PAINTED_KEYS and wins:
            _, ua, ub, za, zb = wins[0]
            if not blocked(f, avoid, ub - 0.02, ub + 0.36, zb - 0.02, zb + 0.22, pad=0.0) and zb + 0.25 < f["z1"]:
                la.wall_decal(qm, axis, c, o, ub - 0.05, ub + 0.33, zb - 0.05, zb + 0.2, "crack")
    return qm


def floor_strip_y(qm, y0, y1, x_wall, x_far, z):
    """Dirt strip on the ground along a wall at x = x_wall, running in y; strongest at the wall."""
    cx, cy = la.CELL["floor"]
    n = max(1, math.ceil((y1 - y0) / 2.0))
    uv = [(cx / 4 + 0.002, cy / 2 + 0.004), ((cx + 1) / 4 - 0.002, cy / 2 + 0.004),
          ((cx + 1) / 4 - 0.002, (cy + 1) / 2 - 0.004), (cx / 4 + 0.002, (cy + 1) / 2 - 0.004)]
    for i in range(n):
        a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
        qm.quad([(x_wall, a, z), (x_wall, b, z), (x_far, b, z), (x_far, a, z)], uv, (0, 0, 1))


def build_passage_decals():
    """Dirt along the walls of the side passage (x 9.0-10.4), the back passage and in front of house 2."""
    qm = la.QuadMesh()
    la.floor_strip(qm, 10.4, 14.8, 3.6, 3.25, 0.034)               # in front of house 2 (main alley)
    floor_strip_y(qm, 3.6, 9.2, 10.4, 10.12, 0.028)                 # side passage, house 2 west wall
    la.floor_strip(qm, 2.0, 8.0, 10.0, 10.3, 0.028)                 # back passage, hero back wall
    la.floor_strip(qm, 2.0, 8.0, 11.6, 11.3, 0.028)                 # back passage, house 3 front wall
    la.floor_strip(qm, 10.4, 14.8, 10.6, 10.3, 0.028)               # house 4 front
    return qm


# ---------------------------------------------------------------- materials

def build_materials_b(tex_dir):
    la.PALETTE.update(PALETTE_B)
    mats = {m.name: m for m in bpy.data.materials if m.name.startswith("M_")}
    for name, (tex, tint, ns) in TEXTURED_B.items():
        mats[name] = la.make_textured(name, tex, tint, ns, tex_dir)
    for name, (hx, rough) in FLAT_B.items():
        mats[name] = la.make_flat(name, hx, rough)
    return mats


def remap_all(mats):
    n = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for i, m in enumerate(obj.data.materials):
            if m is not None and m.name in REMAP_ALL:
                obj.data.materials[i] = mats[REMAP_ALL[m.name]]
                n += 1
    leftovers = sorted({m.name for o in bpy.data.objects if o.type == "MESH"
                        for m in o.data.materials if m and not m.name.startswith(("M_", "FX_"))})
    assert not leftovers, f"unmapped pass-3 materials still in use: {leftovers}"
    return n


def write_manifest(tex_dir):
    old = json.loads((tex_dir / "material_manifest_passA.json").read_text(encoding="utf-8"))
    used = {m.name for o in bpy.data.objects if o.type == "MESH" for m in o.data.materials if m}
    mats = dict(old["materials"])
    mats.update(la.MANIFEST)
    mats = {k: v for k, v in sorted(mats.items()) if k in used}
    manifest = {"pass": "B", "palette_srgb": la.PALETTE, "materials": mats, "light_rigs": la.RIGS,
                "notes": old["notes"] + ["FX_Haze_Volume / FX_Haze_PreviewOnly are Blender-only; do not export."]}
    out = tex_dir / "material_manifest.json"
    out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return out, len(mats)


def rigs_from_file():
    """Pass A saved only the active world (WORLD_Neutral had 0 users and was dropped on save).
    Recreate missing worlds from the same RIGS data and pin both with a fake user so they persist."""
    rigs = {}
    for name in ("warm", "neutral"):
        world = bpy.data.worlds.get(f"WORLD_{name.capitalize()}")
        if world is None:
            world = la.world_for(name, la.RIGS[name])
            log(f"recreated missing WORLD_{name.capitalize()}")
        world.use_fake_user = True
        rigs[name] = {"sun": bpy.data.objects[f"SUN_{name.capitalize()}"], "world": world, "rig": la.RIGS[name]}
    rigs["_haze"] = bpy.data.objects["FX_Haze_PreviewOnly"]
    return rigs


def render(rigs, rig, out_dir, cams):
    scene = bpy.context.scene
    la.apply_rig(rigs, rig)
    out_dir.mkdir(parents=True, exist_ok=True)
    for cam in cams:
        scene.camera = bpy.data.objects[cam]
        scene.render.filepath = str((out_dir / f"passB_{rig}_{cam.replace('CAM_', '').lower()}.png").resolve())
        bpy.ops.render.render(write_still=True)
        log(f"rendered {scene.render.filepath}")


# ---------------------------------------------------------------- main

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    base = Path(arg("--base", "favela_stage1_v3_passA.blend")).resolve()
    out = Path(arg("--out", "favela_stage1_v4_passB.blend")).resolve()
    tex_dir = Path(arg("--textures", "textures")).resolve()
    render_dir = Path(arg("--render")).resolve() if arg("--render") else None
    assert base.is_file(), f"base not found: {base}"
    assert out != base, "refusing to overwrite the base file"
    assert "--force" in argv or not out.exists(), f"{out} exists; pass --force to replace this Pass B output"

    bpy.ops.wm.open_mainfile(filepath=str(base))
    log(f"opened {base}")
    faces = record_faces()
    log("recorded faces: " + ", ".join(f"{k[-3:]}={len(v)}" for k, v in faces.items()) + " (hero cross-check OK)")
    rng = random.Random(SEED)
    for prefix in HOUSES:  # pass-3 window panels that sat outside the wall; replaced below
        bugged = bpy.data.objects.get(f"{prefix}_Interior_Dark")
        assert bugged is not None, f"{prefix}_Interior_Dark missing"
        bpy.data.objects.remove(bugged)
    mats = build_materials_b(tex_dir)
    n_slots = remap_all(mats)
    log(f"remapped {n_slots} slots; no pass-3 materials remain")

    coll = bpy.data.collections["03_Residential_Buildings"]
    summary = {}
    for prefix in HOUSES:
        glass =bpy.data.objects.get(f"{prefix}_Glass_Dark")
        if glass is not None:
            glass.visible_shadow = False
        n_win = build_house_windows(prefix, faces[prefix], mats, coll, rng)
        dec = build_house_decals(prefix, faces[prefix], rng).build(f"{prefix}_Decals", coll, mats["M_Decal_Atlas"],
                                                                     cast_shadow=False)
        summary[prefix] = {"windows": n_win, "decal_quads": len(dec.data.polygons)}
        log(f"{prefix}: {summary[prefix]}")
    pas = build_passage_decals().build("ALLEY_Decals_002", bpy.data.collections["02_Alleyways"],
                                       mats["M_Decal_Atlas"], cast_shadow=False)
    summary["ALLEY_Decals_002"] = len(pas.data.polygons)

    rigs = rigs_from_file()
    la.apply_rig(rigs, "warm")
    bpy.context.scene.camera = bpy.data.objects["CAM_Street_Facade"]
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    man, n_m = write_manifest(tex_dir)
    log(f"saved {out}; manifest {man} ({n_m} materials)")

    if render_dir is not None:
        cams = arg("--cams").split(",") if arg("--cams") else RENDER_CAMERAS
        for rig in arg("--rigs", "warm,neutral").split(","):
            render(rigs, rig.strip(), render_dir, cams)
        la.apply_rig(rigs, "warm")
    print("PASS_B_DONE", json.dumps({"out": str(out), "slots_remapped": n_slots, "houses": summary}))


if __name__ == "__main__":
    main()
