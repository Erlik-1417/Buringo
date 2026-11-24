"""Favela - integrated neighbourhood composition test v2 (iteration on the user-approved v1 direction).

    blender -b --factory-startup --python-exit-code 1 --python src/build_composition_test_v2.py -- \
        --out favela_neighborhood_composition_test_v2.blend --render previews/composition_test_v2

v2 changes vs v1 (same plots, same protected core, same cameras): W2 lowered from 3 to 2 storeys (no skinny tower on the
4.4 m deep strip); roof access varied (hatches on W1/S1, stair rooms only on W2/E1); rougher D-type character (uneven
unfinished parapets, crisper exposed-plaster patches, mismatched window sizes, corrugated door awnings, tanks on steel
stands/tower, laundry lines, service cables from the reproduced v3 poles); measured heights in the report.

What it does
  1. Opens the AUTHORITATIVE approved Stage-1 file favela_stage1_v10_home.blend (V10.1 player home + houses 2-4) and
     records a signature of every object (mesh vertices/topology/UVs, materials, transform).
  2. Moves that block exactly as Stage A v3 did (all root objects parented to BLOCK_Existing_Root at (22, 14, 2.4));
     no mesh, material, dimension or interior of the block is edited.
  3. Appends, unchanged, the approved Stage A v3 urban layout objects from the historical v3 file (read-only):
     terrain/street surface, exterior stairs, retaining walls, Mercadinho market shell + its pt-BR signs, plaza props,
     utility poles. The v3 residential massing (D60_04_Buildings) is NOT used.
  4. Adds 7 new residential units (W1 W2 S1 S2 S3 E1 E2) built with src/residential_kit_v1.py from the approved
     archetype C logic (flat lajes, exposed frame/brick upper phases, terraces, tanks) and the B / D attached logic.
     Parcels were checked against the v3 street field (src/neighborhood_layout_v3.py is used ONLY for streets,
     terrain height and protected cells, never for its building specs).
  5. Validates, saves a NEW file (refuses to overwrite), renders EEVEE previews and a Workbench protected-vs-new map.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import residential_kit_v1 as K  # noqa: E402
from residential_kit_v1 import MB, CLEAR, SLAB, OPEN  # noqa: E402
import neighborhood_layout_v3 as L  # noqa: E402   (street field / terrain / protected cells only)

AUTH_HOME = ROOT / "favela_stage1_v10_home.blend"
AUTH_MD5 = "e4e82b802c729d761a9648562bb64483"
V3_FILE = ROOT / "favela_neighborhood_60x60_stageA_v3.blend"
V3_OBJECTS = ["TERRAIN_District_Zones", "STAIR_District_Platforms", "WALL_District_Retaining_Rails", "BLD_M1_Mercadinho_Shell",
              "SIGN_M1_AguaGelada", "SIGN_M1_Mercadinho", "PROP_Plaza_TreeBench", "UTIL_District_Poles"]
H = CLEAR + SLAB                      # 2.95 m floor to floor
COMP = ("Structure", "Walls", "Openings", "Roof", "Details")
OPEN["roll"] = dict(w=2.20, sill=0.0, head=2.30, kind="door")     # steel roll-up shutter of a small bar
OPEN["win_xs"] = dict(w=0.60, sill=1.25, head=2.00, kind="win")   # small, later-added openings (mismatched sizes)
OPEN["win_hi"] = dict(w=0.80, sill=1.55, head=2.05, kind="win")   # high kitchen / service window
OPEN["win_sq"] = dict(w=1.00, sill=1.00, head=2.00, kind="win")
TEST_AREA = (13.0, 0.0, 53.0, 37.0)

# ----------------------------------------------------------------------------------------------- materials
# name: (base colour, roughness, metallic, kind)  kind: plain | plaster | plaster_inc | brick | concrete | worn
MATS = {
    "Brick": ((0.47, 0.21, 0.12), 0.9, 0, "brick"),
    "Concrete": ((0.52, 0.51, 0.49), 0.92, 0, "concrete"),
    "Concrete_Old": ((0.44, 0.43, 0.41), 0.95, 0, "concrete"),
    "Concrete_Sill": ((0.60, 0.59, 0.56), 0.9, 0, "concrete"),
    "Plinth": ((0.30, 0.29, 0.27), 0.95, 0, "concrete"),
    "Paving": ((0.48, 0.47, 0.44), 0.95, 0, "concrete"),
    "PlasterOld_Ochre": ((0.74, 0.60, 0.38), 0.9, 0, "plaster"),
    "PlasterOld_Coral": ((0.70, 0.47, 0.40), 0.9, 0, "plaster"),
    "PlasterOld_Turq": ((0.45, 0.60, 0.57), 0.9, 0, "plaster"),
    "PlasterOld_Blue": ((0.52, 0.60, 0.66), 0.9, 0, "plaster"),
    "PlasterOld_White": ((0.76, 0.74, 0.68), 0.9, 0, "plaster"),
    "PlasterInc_Sage": ((0.58, 0.62, 0.50), 0.9, 0, "plaster_inc"),
    "PlasterInc_Ochre": ((0.74, 0.60, 0.38), 0.9, 0, "plaster_inc"),
    "PlasterInc_Coral": ((0.70, 0.47, 0.40), 0.9, 0, "plaster_inc"),
    "PlasterInc_Blue": ((0.52, 0.60, 0.66), 0.9, 0, "plaster_inc"),
    "PlasterInc_Turq": ((0.45, 0.60, 0.57), 0.9, 0, "plaster_inc"),
    "PlasterInc_Pink": ((0.70, 0.56, 0.56), 0.9, 0, "plaster_inc"),
    "PlasterInc_Grey": ((0.62, 0.62, 0.60), 0.9, 0, "plaster_inc"),
    "Glass": ((0.06, 0.07, 0.08), 0.15, 0, "plain"),
    "Frame_White": ((0.74, 0.73, 0.70), 0.6, 0, "worn"), "Frame_Alu": ((0.62, 0.63, 0.63), 0.45, 0.6, "worn"),
    "Frame_Wood": ((0.30, 0.20, 0.12), 0.75, 0, "worn"),
    "Door_Wood": ((0.34, 0.22, 0.13), 0.8, 0, "worn"), "Door_Metal_Green": ((0.22, 0.33, 0.27), 0.6, 0.3, "worn"),
    "Door_Metal_Grey": ((0.40, 0.41, 0.42), 0.6, 0.3, "worn"), "Door_Metal_Maroon": ((0.36, 0.15, 0.13), 0.6, 0.3, "worn"),
    "Door_Metal_Blue": ((0.20, 0.30, 0.42), 0.6, 0.3, "worn"), "Shutter_Steel": ((0.46, 0.46, 0.45), 0.55, 0.5, "worn"),
    "Grille": ((0.08, 0.08, 0.08), 0.6, 0.5, "plain"), "Metal_Dark": ((0.10, 0.10, 0.10), 0.6, 0.5, "plain"),
    "Rebar": ((0.28, 0.14, 0.07), 0.8, 0.6, "plain"), "Fibrocement": ((0.62, 0.62, 0.59), 0.9, 0, "worn"),
    "Corrugated": ((0.52, 0.50, 0.47), 0.55, 0.6, "worn"),
    "Tank_Blue": ((0.12, 0.28, 0.52), 0.45, 0, "plain"), "PVC": ((0.70, 0.70, 0.68), 0.6, 0, "plain"),
    "Meter": ((0.55, 0.56, 0.55), 0.6, 0.3, "plain"), "Wood": ((0.32, 0.22, 0.14), 0.85, 0, "plain"),
    "Sign_Board": ((0.82, 0.70, 0.22), 0.7, 0, "worn"), "Sign_Text": ((0.12, 0.10, 0.09), 0.7, 0, "plain"),
    "Fig_Skin": ((0.55, 0.36, 0.25), 0.6, 0, "plain"), "Fig_Shirt": ((0.80, 0.25, 0.12), 0.7, 0, "plain"),
    "Fig_Pants": ((0.13, 0.17, 0.28), 0.8, 0, "plain"), "Fig_Shoes": ((0.05, 0.05, 0.05), 0.8, 0, "plain"),
    "Fig_Hair": ((0.04, 0.03, 0.03), 0.8, 0, "plain"),
    "Cloth_Red": ((0.62, 0.12, 0.10), 0.9, 0, "plain"), "Cloth_Blue": ((0.14, 0.24, 0.50), 0.9, 0, "plain"),
    "Cloth_Yellow": ((0.80, 0.66, 0.20), 0.9, 0, "plain"), "Cloth_White": ((0.80, 0.80, 0.77), 0.9, 0, "plain"),
    "Cable": ((0.03, 0.03, 0.03), 0.6, 0, "plain"),
}


def make_materials(bpy):
    lib = {}
    for name, (col, rough, metal, kind) in MATS.items():
        m = bpy.data.materials.new("NEW_" + name)
        m.use_nodes = True
        nt = m.node_tree
        N, Lk = nt.nodes, nt.links
        b = N.get("Principled BSDF")
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        m.diffuse_color = (*col, 1)
        dark = (col[0] * 0.72, col[1] * 0.70, col[2] * 0.68, 1)
        if kind == "plain":
            b.inputs["Base Color"].default_value = (*col, 1)
            lib[name] = m
            continue
        tc = N.new("ShaderNodeTexCoord")
        nz = N.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 0.9 if kind != "worn" else 3.0
        nz.inputs["Detail"].default_value = 4.0
        Lk.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.35
        mr.inputs["From Max"].default_value = 0.70
        Lk.new(nz.outputs["Fac"], mr.inputs["Value"])
        if kind == "brick":
            base = brick_color(N, Lk, col)
        else:
            base = None
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        Lk.new(mr.outputs["Result"], mx.inputs[0])
        if base is not None:
            Lk.new(base, mx.inputs[6])
            mx.inputs[7].default_value = dark
            mx.inputs[0].default_value = 0.0
            fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"; fac.inputs[1].default_value = 0.35
            Lk.new(mr.outputs["Result"], fac.inputs[0])
            Lk.new(fac.outputs[0], mx.inputs[0])
        else:
            mx.inputs[6].default_value = (*col, 1)
            mx.inputs[7].default_value = dark if kind != "plaster" else (col[0] * 0.86, col[1] * 0.85, col[2] * 0.82, 1)
        out = mx.outputs[2]
        if kind == "plaster_inc":              # render applied in patches: fair-faced brick shows through
            n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 0.55; n2.inputs["Detail"].default_value = 10.0; n2.inputs["Roughness"].default_value = 0.65
            Lk.new(tc.outputs["Object"], n2.inputs["Vector"])
            th = N.new("ShaderNodeMapRange")
            th.inputs["From Min"].default_value = 0.565; th.inputs["From Max"].default_value = 0.572
            Lk.new(n2.outputs["Fac"], th.inputs["Value"])
            mb = N.new("ShaderNodeMix"); mb.data_type = "RGBA"
            Lk.new(th.outputs["Result"], mb.inputs[0])
            Lk.new(out, mb.inputs[6])
            Lk.new(brick_color(N, Lk, MATS["Brick"][0]), mb.inputs[7])
            out = mb.outputs[2]
        if kind in ("plaster", "plaster_inc", "concrete", "brick"):   # grime / rising damp near the floor (object z)
            sz = N.new("ShaderNodeSeparateXYZ")
            Lk.new(tc.outputs["Object"], sz.inputs[0])
            gr = N.new("ShaderNodeMapRange")
            gr.inputs["From Min"].default_value = -0.3; gr.inputs["From Max"].default_value = 0.9
            gr.inputs["To Min"].default_value = 0.45; gr.inputs["To Max"].default_value = 0.0
            Lk.new(sz.outputs["Z"], gr.inputs["Value"])
            mg = N.new("ShaderNodeMix"); mg.data_type = "RGBA"
            Lk.new(gr.outputs["Result"], mg.inputs[0])
            Lk.new(out, mg.inputs[6])
            mg.inputs[7].default_value = (0.20, 0.17, 0.14, 1)
            out = mg.outputs[2]
        Lk.new(out, b.inputs["Base Color"])
        lib[name] = m
    return lib


def brick_color(N, Lk, col):
    """World-space 29 x 19 cm ceramic block pattern on axis-aligned walls (blockout evaluation only)."""
    geo = N.new("ShaderNodeNewGeometry")
    sp, sn = N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
    Lk.new(geo.outputs["Position"], sp.inputs[0]); Lk.new(geo.outputs["Normal"], sn.inputs[0])
    outs = []
    for a in ("X", "Y"):
        cb = N.new("ShaderNodeCombineXYZ")
        Lk.new(sp.outputs[a], cb.inputs["X"]); Lk.new(sp.outputs["Z"], cb.inputs["Y"])
        b = N.new("ShaderNodeTexBrick")
        Lk.new(cb.outputs[0], b.inputs["Vector"])
        b.inputs["Scale"].default_value = 1.0
        b.inputs["Mortar Size"].default_value = 0.011
        b.inputs["Brick Width"].default_value = 0.29
        b.inputs["Row Height"].default_value = 0.19
        b.inputs["Color1"].default_value = (*col, 1)
        b.inputs["Color2"].default_value = (col[0] * 0.80, col[1] * 0.78, col[2] * 0.78, 1)
        b.inputs["Mortar"].default_value = (0.55, 0.50, 0.44, 1)
        b.offset = 0.5
        outs.append(b)
    ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; Lk.new(sn.outputs["X"], ab.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; Lk.new(ab.outputs[0], gt.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    Lk.new(gt.outputs[0], mx.inputs[0]); Lk.new(outs[0].outputs["Color"], mx.inputs[6]); Lk.new(outs[1].outputs["Color"], mx.inputs[7])
    return mx.outputs[2]


# ----------------------------------------------------------------------------------------------- unit specs
# Local frame per unit: x = along the street front (0..W), y = away from the street (0..D), z = 0 at ground FFL.
# 'party' sides are blank brick (neighbour wall). Opening u = distance from the wall start (x0 for front/back,
# y0 for left/right of that floor's rect). Every unit owns its four walls (two 15 cm walls meet at party lines).
def fl(mats, ops, rect=None, frame=False, style=None):
    return dict(mats=mats, ops=ops, rect=rect, frame=frame, style=style or {})


def M(front, left, right, back):
    return dict(front=front, left=left, right=right, back=back)


UNITS = [
    dict(id="W1", label="Two-storey attached house facing Rua da Volta; rough brick upper floor, roof hatch, laundry + tank on a steel stand",
         origin=(16.9, 25.0), theta=-90, W=6.0, D=4.3, party=("left",),
         logic="D-type, rougher: plaster only on the ground floor, mismatched window sizes, uneven unfinished parapet; the roof is a working laundry terrace reached by a hatch (no stair room)",
         floors=[fl(M("PlasterInc_Sage", "Brick", "PlasterInc_Sage", "Brick"),
                    dict(front=[(0.4, "door"), (1.8, "win"), (3.9, "win_hi")], right=[(1.6, "win_s")], back=[(1.0, "bath"), (3.4, "win_hi")]),
                    style=dict(frame="Frame_Alu", door="Door_Metal_Green", grille=True)),
                 fl(M("Brick", "Brick", "Brick", "Brick"),
                    dict(front=[(0.7, "win_sq"), (3.4, "win")], right=[(2.0, "win_xs")], back=[(1.2, "win_s"), (3.6, "bath")]),
                    style=dict(frame="Frame_Alu", lintel=True))],
         roof=dict(parapet=("Brick", 0.95, False), rough=True, hatch=(4.7, 2.4), tank_stand=(1.1, 2.9, 1.0), laundry=(2.2, 0.7, 4.2, 3.5)),
         extras=dict(meter=1.6, downpipe="right", awning=True)),
    dict(id="W2", label="Two-storey older house at the bend: front balcony, corner stair room, corrugated laundry roof",
         origin=(16.8, 31.0), theta=-90, W=6.0, D=4.4, party=("right",),
         logic="v1's three-storey version was too tall for a 4.4 m deep plot; now two full storeys of an older, more finished house (plastered, capped parapet) with a small corner stair room",
         floors=[fl(M("PlasterOld_Ochre", "PlasterOld_Ochre", "Brick", "PlasterInc_Ochre"),
                    dict(front=[(0.5, "door"), (1.9, "win"), (4.0, "win_s")], left=[(1.7, "win_s")], back=[(1.2, "win_s"), (2.9, "door80")]),
                    style=dict(frame="Frame_Wood", door="Door_Wood", grille=True)),
                 fl(M("PlasterInc_Ochre", "PlasterInc_Ochre", "Brick", "Brick"),
                    dict(front=[(0.8, "door80"), (3.4, "win")], left=[(1.8, "win_hi")], back=[(1.2, "win_s"), (3.6, "win_xs")]),
                    style=dict(frame="Frame_Wood", door="Door_Metal_Grey"))],
         balcony=dict(floor=1, x0=0.45, x1=2.35, depth=0.80),
         roof=dict(parapet=("PlasterInc_Ochre", 1.0, True), stairhouse=dict(rect=(0.0, 1.7, 1.5, 4.4), door=("right", 0.5), mat="PlasterInc_Ochre"),
                   tank=("stairhouse",), lean_to=(1.5, 2.4, 3.6, 4.4)),
         extras=dict(meter=0.2, downpipe="left", awning=False)),
    dict(id="S1", label="Two-storey house by the Escada Sul: raw brick upper floor, small balcony, laundry roof with hatch and tank stand",
         origin=(25.1, 7.0), theta=180, W=5.7, D=6.4, party=("right",),
         logic="D-type rougher: the stair room of v1 replaced by a roof hatch; the corrugated lean-to is the only roof structure",
         floors=[fl(M("PlasterInc_Coral", "PlasterOld_Coral", "Brick", "Brick"),
                    dict(front=[(0.4, "door"), (1.8, "win"), (3.9, "win_hi")], left=[(1.5, "win_s"), (4.2, "bath")], back=[(2.0, "win_s")]),
                    style=dict(frame="Frame_White", door="Door_Metal_Blue", grille=True)),
                 fl(M("Brick", "Brick", "Brick", "Brick"),
                    dict(front=[(0.6, "door80"), (2.9, "win_sq"), (4.6, "win_xs")], left=[(2.0, "win_s"), (4.4, "win_xs")], back=[(1.0, "win_s"), (3.6, "win_s")]),
                    style=dict(frame="Frame_Alu", door="Door_Metal_Blue", lintel=True))],
         balcony=dict(floor=1, x0=0.35, x1=2.05, depth=0.70),
         roof=dict(parapet=("Brick", 1.0, False), rough=True, hatch=(4.7, 1.2), lean_to=(2.0, 4.2, 4.4, 6.4), tank_stand=(0.9, 5.3, 0.9),
                   laundry=(2.2, 4.4, 4.2, 6.2)),
         extras=dict(meter=4.9, downpipe="left", awning=False)),
    dict(id="S2", label="Single-storey bar + home with an unfinished roof terrace (starter columns), side stair, laundry",
         origin=(19.4, 7.6), theta=180, W=5.4, D=6.5, party=("left",),
         logic="Unchanged role from v1 (approved): the low unit that keeps the street front varied; rougher parapet and a laundry line added",
         floors=[fl(M("PlasterOld_White", "Brick", "PlasterInc_Grey", "Brick"),
                    dict(front=[(0.4, "roll"), (3.4, "door")], right=[(2.2, "win_s")], back=[(1.6, "win_s"), (3.6, "bath")]),
                    style=dict(frame="Frame_White", door="Door_Wood", grille=True))],
         roof=dict(parapet=("Brick", 0.55, False), rough=True, rebar=True, tank=(4.2, 5.2), rebar_cols=True, laundry=(1.0, 2.2, 3.4, 4.6)),
         ext_stair=dict(side="right", y_land=(4.9, 6.35), width=0.85, down_dir=-1, to_floor=1),
         sign=dict(text="BAR DA TIA", x=1.5, z=2.55), extras=dict(meter=2.9, downpipe=None, awning=False)),
    dict(id="S3", label="Three-storey expanded house (approved archetype C logic): separate upper flat by external stair, rear frame + brick third floor, front terrace",
         origin=(35.0, 7.7), theta=180, W=6.2, D=6.5, party=(),
         logic="Kept from v1 as the C reference; rougher terrace parapet, door awning, laundry on the terrace",
         floors=[fl(M("PlasterOld_Blue", "PlasterOld_Blue", "PlasterOld_Blue", "PlasterInc_Blue"),
                    dict(front=[(0.6, "door"), (2.2, "win"), (4.4, "win_s")], right=[(2.0, "win_s"), (4.3, "bath")], left=[(1.0, "win_s")], back=[(2.6, "win_s")]),
                    style=dict(frame="Frame_Wood", door="Door_Wood", grille=True)),
                 fl(M("PlasterInc_Blue", "Brick", "Brick", "Brick"),
                    dict(front=[(0.8, "win"), (3.6, "win_sq")], left=[(4.9, "door80")], right=[(2.0, "win_s")], back=[(1.0, "win_s"), (3.8, "win_hi")]),
                    style=dict(frame="Frame_Alu", door="Door_Metal_Maroon", lintel=True)),
                 fl(M("Brick", "Brick", "Brick", "Brick"),
                    dict(front=[(1.0, "door80"), (3.6, "win")], back=[(1.2, "win_s"), (4.0, "win_xs")], right=[(1.0, "win_s")]),
                    rect=(0.0, 3.0, 6.2, 6.5), frame=True, style=dict(frame="Frame_Alu", door="Door_Metal_Grey", lintel=True))],
         roof=dict(parapet=None, rebar=True, tank=(4.6, 5.2), laundry_level=(2, 2.6, 1.0, 5.6, 2.6)),
         terrace=dict(kind="brick", h=0.9, rough=True),
         ext_stair=dict(side="left", y_land=(4.6, 6.4), width=0.9, down_dir=-1, to_floor=1),
         extras=dict(meter=0.15, downpipe="right", awning=True)),
    dict(id="S4", label="Two-storey house: plastered ground floor, newest brick room upstairs under corrugated sheet, water tank on a steel tower",
         origin=(41.45, 6.9), theta=180, W=5.4, D=5.6, party=("right",),
         logic="Cheap first stage before a laje: upper room roofed with corrugated sheet, so the tank stands on its own steel tower beside the house",
         floors=[fl(M("PlasterOld_White", "PlasterInc_Grey", "Brick", "Brick"),
                    dict(front=[(0.5, "door"), (2.0, "win"), (3.8, "bath")], left=[(1.6, "win_s"), (3.8, "win_s")], back=[(2.0, "win_s")]),
                    style=dict(frame="Frame_Wood", door="Door_Metal_Green", grille=True)),
                 dict(fl(M("Brick", "Brick", "Brick", "Brick"),
                         dict(front=[(0.7, "win"), (3.3, "win_xs")], left=[(2.2, "win_s")], back=[(1.5, "win_s")]),
                         style=dict(frame="Frame_Alu", lintel=True)), sheet=True)],
         roof=dict(), extras=dict(meter=4.6, downpipe=None, awning=True, tank_tower=(-0.95, 4.6, 3.6))),
    dict(id="E1", label="Two-storey house on Beco do Mercado: patched plaster, small stair/laundry room on the roof",
         origin=(40.8, 25.8), theta=-90, W=5.1, D=4.8, party=("right", "back"),
         logic="D-type attached unit back-to-back with E2; varied window sizes, rough parapet, stair room kept small in the party corner",
         floors=[fl(M("PlasterOld_Turq", "PlasterInc_Turq", "Brick", "Brick"),
                    dict(front=[(0.5, "door"), (1.9, "win"), (3.8, "win_hi")], left=[(1.4, "win_s"), (3.4, "bath")]),
                    style=dict(frame="Frame_White", door="Door_Metal_Green", grille=True)),
                 fl(M("PlasterInc_Grey", "Brick", "Brick", "Brick"),
                    dict(front=[(0.7, "win_xs"), (2.4, "win")], left=[(1.6, "win_sq")]),
                    style=dict(frame="Frame_Alu", lintel=True))],
         roof=dict(parapet=("Brick", 1.0, False), rough=True, stairhouse=dict(rect=(3.5, 2.6, 5.1, 4.8), door=("left", 0.4), mat="Brick"),
                   tank=("stairhouse",)),
         extras=dict(meter=4.4, downpipe="left", awning=True)),
    dict(id="E2", label="Expanded house facing the ring road: rear brick room upstairs, front terrace with laundry, external stair",
         origin=(50.6, 20.7), theta=90, W=5.3, D=5.0, party=("left", "back"),
         logic="Archetype C at small scale (kept from v1); laundry and awning added",
         floors=[fl(M("PlasterInc_Pink", "Brick", "PlasterInc_Pink", "Brick"),
                    dict(front=[(0.6, "door"), (2.3, "win")], right=[(1.5, "win_s")]),
                    style=dict(frame="Frame_Wood", door="Door_Metal_Maroon", grille=True)),
                 fl(M("Brick", "Brick", "Brick", "Brick"),
                    dict(front=[(0.7, "door80"), (2.8, "win_s")], right=[(1.0, "win_s")]),
                    rect=(0.0, 2.0, 5.3, 5.0), frame=True, style=dict(frame="Frame_Alu", door="Door_Metal_Grey", lintel=True))],
         roof=dict(parapet=None, rebar=True, tank=(3.9, 3.9), laundry_level=(1, 1.8, 0.3, 4.6, 1.7)), terrace=dict(kind="rail", h=1.0),
         ext_stair=dict(side="right", y_land=(0.25, 1.85), width=0.9, down_dir=+1, to_floor=1),
         extras=dict(meter=0.2, downpipe=None, awning=True)),
]


# ----------------------------------------------------------------------------------------------- geometry
def comps():
    return {c: MB() for c in COMP}


def frame_floor(S, Wm, O, rect, z0, ops, st, rec):
    """Concrete frame (0.20 m columns, 0.30 m ring beam) + brick infill 0.14 m inset 3 cm, real openings."""
    x0, y0, x1, y1 = rect
    cz = z0 + CLEAR - 0.30
    side_defs = {"front": ("x", x0, x1, y0, -1), "back": ("x", x0, x1, y1 - 0.2, +1),
                 "left": ("y", y0, y1, x0, -1), "right": ("y", y0, y1, x1 - 0.2, +1)}
    cols = set()
    for side, (axis, a0, a1, c0, out) in side_defs.items():
        start = x0 if axis == "x" else y0
        holes = [(start + u, start + u + OPEN[k]["w"]) for u, k in ops.get(side, [])]
        pos = [a0, a1 - 0.2]
        span = a1 - a0
        if span > 4.3:
            want = a0 + span / 2 - 0.1
            cands = [want + d * 0.05 for d in range(-30, 31)]
            ok = [c for c in cands if a0 + 1.0 < c < a1 - 1.2 and all(c + 0.2 < h0 - 0.12 or c > h1 + 0.12 for h0, h1 in holes)]
            if ok:
                pos.append(min(ok, key=lambda c: abs(c - want)))
        pos = sorted(pos)
        for p in pos:
            cols.add((p, c0) if axis == "x" else (c0, p))
        for pa, pb in zip(pos, pos[1:]):
            lo, hi = pa + 0.2, pb
            hs = [(h0, h1) for h0, h1 in holes if h0 >= lo - 1e-6 and h1 <= hi + 1e-6]
            sub = [(u, k) for u, k in ops.get(side, []) if lo - 1e-6 <= start + u and start + u + OPEN[k]["w"] <= hi + 1e-6]
            holes_z = []
            for u, k in sub:
                o = OPEN[k]
                holes_z.append((start + u, start + u + o["w"], z0 + o["sill"], z0 + o["head"]))
                K.fill(O, axis, start + u, start + u + o["w"], c0 + 0.03, c0 + 0.17, out, z0 + o["sill"], z0 + o["head"], o["kind"], st)
                rec.append(dict(side=side, key=k, w=o["w"], h=round(o["head"] - o["sill"], 2), floor_z=round(z0, 2), frame=True))
            K.wall(Wm, axis, lo, hi, c0 + 0.03, c0 + 0.17, z0, cz, "Brick", holes_z)
            assert len(hs) == len(sub)
    for cx, cy in cols:
        S.box(cx, cy, z0, cx + 0.2, cy + 0.2, cz, "Concrete")
    S.box(x0, y0, cz, x1, y0 + 0.2, z0 + CLEAR, "Concrete"); S.box(x0, y1 - 0.2, cz, x1, y1, z0 + CLEAR, "Concrete")
    S.box(x0, y0 + 0.2, cz, x0 + 0.2, y1 - 0.2, z0 + CLEAR, "Concrete"); S.box(x1 - 0.2, y0 + 0.2, cz, x1, y1 - 0.2, z0 + CLEAR, "Concrete")
    return sorted(cols)


def exposed_edges(lo, up):
    """Edges of slab rect `lo` not carrying the walls of the upper rect `up` -> [(side, a0, a1)]."""
    X0, Y0, X1, Y1 = lo
    out = []
    for side, cov_on, a0, a1, c in (("front", abs(up[1] - Y0) < 1e-6 if up else False, X0, X1, (up[0], up[2]) if up else None),
                                    ("back", abs(up[3] - Y1) < 1e-6 if up else False, X0, X1, (up[0], up[2]) if up else None),
                                    ("left", abs(up[0] - X0) < 1e-6 if up else False, Y0, Y1, (up[1], up[3]) if up else None),
                                    ("right", abs(up[2] - X1) < 1e-6 if up else False, Y0, Y1, (up[1], up[3]) if up else None)):
        segs = [(a0, a1)]
        if up and cov_on:
            segs = [(a0, c[0]), (c[1], a1)]
        out += [(side, s0, s1) for s0, s1 in segs if s1 - s0 > 0.05]
    return out


def edge_guard(R, Dt, lo, side, a0, a1, z, kind, h, mat="Brick", cap=False, rough=False):
    X0, Y0, X1, Y1 = lo
    t = 0.12
    if side in ("left", "right"):
        a0, a1 = max(a0, Y0 + t), min(a1, Y1 - t)
    if a1 - a0 < 0.05:
        return
    if rough and kind == "brick" and h > 0.4:      # unfinished parapet: courses stop at different heights
        axis = "x" if side in ("front", "back") else "y"
        c0 = {"front": Y0, "back": Y1 - t, "left": X0, "right": X1 - t}[side]
        lens = [1.9, 1.4, 2.3, 1.7, 2.6]
        drops = [0.0, 0.0, -0.19, 0.0, -0.38, 0.0, -0.19]
        off = int(abs(a0) * 3 + len(side))
        x, k = a0, 0
        while x < a1 - 1e-6:
            x2 = min(a1, x + lens[(k + off) % len(lens)])
            if a1 - x2 < 0.6:
                x2 = a1
            K.wall(R, axis, x, x2, c0, c0 + t, z, z + max(0.2, h + drops[(k + off) % len(drops)]), mat)
            x, k = x2, k + 1
        return
    if kind == "rail":
        c = {"front": Y0 + 0.05, "back": Y1 - 0.05, "left": X0 + 0.05, "right": X1 - 0.05}[side]
        K.railing(Dt, "x" if side in ("front", "back") else "y", a0, a1, c, z, h)
        return
    axis = "x" if side in ("front", "back") else "y"
    c0 = {"front": Y0, "back": Y1 - t, "left": X0, "right": X1 - t}[side]
    K.wall(R, axis, a0, a1, c0, c0 + t, z, z + h, mat)
    if cap:
        K._B(R, axis, a0, a1, c0 - 0.025, c0 + t + 0.025, z + h, z + h + 0.05, "Concrete_Sill")


def stair_room(c, rect, z0, door, mat, rec):
    """Rooftop stair room: walls 2.30 m, real door, corrugated mono-pitch roof falling to the back."""
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    x0, y0, x1, y1 = rect
    side, u = door
    rec += K.storey_walls(Wm, O, x0, y0, x1, y1, z0, z0 + 2.30, {s: mat for s in ("front", "back", "left", "right")},
                          {side: [(u, "door80")]}, z0, dict(frame="Frame_Alu", door="Door_Metal_Grey"))
    S.box(x0, y0, z0 + 2.30, x1, y1, z0 + 2.40, "Concrete")
    R.slope(x0 - 0.15, x1 + 0.15, y0 - 0.25, z0 + 2.62, y1 + 0.10, z0 + 2.44, 0.03, "Corrugated")
    x = x0 - 0.15
    while x < x1 + 0.1:
        R.slope(x, x + 0.05, y0 - 0.25, z0 + 2.645, y1 + 0.10, z0 + 2.465, 0.03, "Corrugated")
        x += 0.16
    return z0 + 2.40


def ext_stair(S, Dt, xs0, xs1, yl0, yl1, z_land, down_dir, gz):
    """External concrete stair along local y on the strip xs0..xs1: landing yl0..yl1 at z_land, flight descending
    in down_dir (+1/-1 along y) to the ground (gz(x, y) = local ground height). Returns (foot_y, risers, riser)."""
    S.box(xs0, yl0, z_land - 0.15, xs1, yl1, z_land, "Concrete")
    for yy in (yl0, yl1 - 0.2):
        S.box(xs1 - 0.2 if xs1 > 0 else xs0, yy, min(gz(xs0, yy), z_land) - 0.3, (xs1 if xs1 > 0 else xs0 + 0.2), yy + 0.2, z_land - 0.15, "Concrete")
    ystart = yl0 if down_dir < 0 else yl1
    g = gz((xs0 + xs1) / 2, ystart + down_dir * 2.5)
    n = max(3, int(math.ceil((z_land - g) / 0.185)))
    r = (z_land - g) / n
    tread = 0.27
    for i in range(1, n):
        zt = z_land - i * r
        ya = ystart + down_dir * (i - 1) * tread
        yb = ya + down_dir * tread
        S.box(xs0, min(ya, yb), min(zt - r - 0.14, gz(xs0, ya) - 0.1), xs1, max(ya, yb), zt, "Concrete")
    foot = ystart + down_dir * (n - 1) * tread
    xr = xs1 - 0.04 if xs1 > 0 else xs0 + 0.0
    xo = (xs1 - 0.05, xs1) if xs1 > 0 and xs0 >= 0 else (xs0, xs0 + 0.05)
    Dt.slope(xo[0], xo[1], ystart, z_land + 0.95, foot, z_land - (n - 1) * r + 0.95, 0.04, "Metal_Dark")
    for i in range(1, n, 4):
        y = ystart + down_dir * (i - 0.5) * tread
        zt = z_land - i * r
        Dt.box(xo[0], y - 0.02, zt, xo[1], y + 0.02, zt + 0.95, "Metal_Dark")
    return foot, n, r


CLOTHES = ["Cloth_Red", "Cloth_White", "Cloth_Blue", "Cloth_Yellow", "Cloth_White", "Cloth_Blue"]


def laundry(Dt, x0, y0, x1, y1, z):
    """Two T-posts and three clothes lines along x with a few hanging pieces (deterministic)."""
    ym = (y0 + y1) / 2
    for x in (x0, x1):
        Dt.box(x - 0.03, ym - 0.03, z, x + 0.03, ym + 0.03, z + 1.80, "Metal_Dark")
        Dt.box(x - 0.03, y0, z + 1.75, x + 0.03, y1, z + 1.80, "Metal_Dark")
    k = 0
    for y in (y0 + 0.08, ym, y1 - 0.08):
        Dt.box(x0, y - 0.004, z + 1.75, x1, y + 0.004, z + 1.758, "Metal_Dark")
        x = x0 + 0.25 + 0.2 * (k % 2)
        while x < x1 - 0.5:
            h = 0.45 + 0.25 * ((k * 7) % 3) / 2
            Dt.box(x, y - 0.006, z + 1.75 - h, x + 0.42, y + 0.006, z + 1.75, CLOTHES[k % len(CLOTHES)])
            x += 0.62
            k += 1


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


def build_unit(u, gz):
    c = comps()
    S, Wm, O, R, Dt = (c[k] for k in COMP)
    W, D = u["W"], u["D"]
    rec = []
    full = (0.0, 0.0, W, D)
    gmin = min(gz(x * W / 6, y * D / 6) for x in range(7) for y in range(7))
    S.box(-0.02, -0.02, gmin - 0.30, W + 0.02, D + 0.02, 0.0, "Plinth")
    rects, info = [], dict(floors=len(u["floors"]))
    for i, f in enumerate(u["floors"]):
        z0 = i * H
        rect = f["rect"] or full
        mats = dict(f["mats"])
        on_edge = dict(front=abs(rect[1]) < 1e-6, back=abs(rect[3] - D) < 1e-6, left=abs(rect[0]) < 1e-6, right=abs(rect[2] - W) < 1e-6)
        party_here = [p for p in u["party"] if on_edge[p]]          # a party side only where this floor reaches the lot line
        ops = {k: v for k, v in f["ops"].items() if k not in party_here}
        for p in party_here:
            mats[p] = "Brick"
        if f["frame"]:
            frame_floor(S, Wm, O, rect, z0, ops, f["style"], rec)
        else:
            rec += K.storey_walls(Wm, O, rect[0], rect[1], rect[2], rect[3], z0, z0 + CLEAR, mats, ops, z0, f["style"])
        if f.get("sheet") and i == len(u["floors"]) - 1:
            # light roof: front wall raised 0.40 m, gable fills, corrugated sheet falling to the back on timber purlins
            x0, y0, x1, y1 = rect
            zf, zb = z0 + CLEAR + 0.40, z0 + CLEAR
            Wm.box(x0, y0, z0 + CLEAR, x1, y0 + 0.15, zf, mats["front"])
            for xa, xb in ((x0, x0 + 0.15), (x1 - 0.15, x1)):
                Wm.prism_x(xa, xb, [(y0 + 0.15, zb), (y1, zb), (y0 + 0.15, zf - 0.15 * (zf - zb) / (y1 - y0))], "Brick")
            k_ = (zf - zb) / (y1 - y0)
            zr = lambda y: zf - (y - y0) * k_ + 0.05  # noqa: E731
            for yy in (y0 + 1.2, y0 + 2.6, y0 + 4.0):
                if yy < y1 - 0.3:
                    R.box(x0, yy, zr(yy) - 0.16, x1, yy + 0.08, zr(yy) - 0.04, "Wood")
            R.slope(x0 - 0.12, x1 + 0.12, y0 - 0.30, zr(y0 - 0.30), y1 + 0.25, zr(y1 + 0.25), 0.03, "Corrugated")
            x = x0 - 0.12
            while x < x1 + 0.1:
                R.slope(x, x + 0.05, y0 - 0.30, zr(y0 - 0.30) + 0.025, y1 + 0.25, zr(y1 + 0.25) + 0.025, 0.03, "Corrugated")
                x += 0.15
            rects.append(rect)
            info["sheet_roof"] = True
            continue
        S.box(rect[0] - 0.02, rect[1] - 0.02, z0 + CLEAR, rect[2] + 0.02, rect[3] + 0.02, z0 + H, "Concrete")
        rects.append(rect)
        if i > 0:
            lo = rects[i - 1]
            assert lo[0] <= rect[0] + 1e-6 and lo[1] <= rect[1] + 1e-6 and rect[2] <= lo[2] + 1e-6 and rect[3] <= lo[3] + 1e-6, (u["id"], "floor outside the floor below")
    es = u.get("ext_stair")
    gap = (es["side"], es["y_land"][0] + 0.05, es["y_land"][1] - 0.05, es["to_floor"]) if es else None

    def cut(side, a0, a1, level):
        if gap and gap[0] == side and gap[3] == level:
            return [(s0, s1) for s0, s1 in ((a0, min(a1, gap[1])), (max(a0, gap[2]), a1)) if s1 - s0 > 0.05]
        return [(a0, a1)]
    # terraces on partially covered slabs
    for i in range(len(rects) - 1):
        if rects[i + 1] != rects[i]:
            tk = u.get("terrace", dict(kind="brick", h=0.9))
            for side, a0, a1 in exposed_edges(rects[i], rects[i + 1]):
                for s0, s1 in cut(side, a0, a1, i + 1):
                    edge_guard(R, Dt, rects[i], side, s0, s1, (i + 1) * H, tk["kind"], tk["h"], rough=tk.get("rough", False))
    # top roof
    top = len(rects) * H
    rf = u["roof"]
    rt = rects[-1]
    if rf.get("parapet"):
        mat, h, cap = rf["parapet"]
        for side, a0, a1 in exposed_edges(rt, None):
            for s0, s1 in cut(side, a0, a1, len(rects)):
                edge_guard(R, Dt, rt, side, s0, s1, top, "brick", h, mat=mat, cap=cap and not rf.get("rough"), rough=rf.get("rough", False))
    sh = rf.get("stairhouse")
    tank_z = top
    if sh:
        tank_z = stair_room(c, sh["rect"], top, sh["door"], sh["mat"], rec)
    if rf.get("lean_to"):
        x0, y0, x1, y1 = rf["lean_to"]
        for x, y in ((x0, y0), (x1 - 0.06, y0)):
            Dt.box(x, y, top, x + 0.06, y + 0.06, top + 2.25, "Metal_Dark")
        R.slope(x0 - 0.1, x1, y0 - 0.2, top + 2.32, y1, top + 2.12, 0.03, "Corrugated")
        for k in range(3):
            Dt.box(x0 + 0.1, y0 + 0.6 + 0.5 * k, top + 1.85, x1 - 0.1, y0 + 0.606 + 0.5 * k, top + 1.856, "Metal_Dark")
    if rf.get("tank"):
        if rf["tank"][0] == "stairhouse":
            x0, y0, x1, y1 = sh["rect"]
            K.tank(Dt, (x0 + x1) / 2, (y0 + y1) / 2 + 0.25, tank_z, r=0.55)
        else:
            K.tank(Dt, rf["tank"][0], rf["tank"][1], top, r=0.55)
    if rf.get("rebar"):
        x0, y0, x1, y1 = rt
        pts = [(x0 + 0.1, y0 + 0.1), (x1 - 0.1, y0 + 0.1), (x0 + 0.1, y1 - 0.1), (x1 - 0.1, y1 - 0.1)]
        if rf.get("rebar_cols"):          # exposed column stubs where the next floor will stand
            for x, y in pts:
                S.box(x - 0.1, y - 0.1, top, x + 0.1, y + 0.1, top + 0.35, "Concrete")
            pts_z = top + 0.35
        else:
            pts_z = top
        for x, y in pts:
            K.rebar(Dt, x, y, pts_z, 0.6)
    if rf.get("hatch"):                    # roof hatch over an internal stair: concrete curb + steel lid
        x, y = rf["hatch"]
        S.box(x - 0.45, y - 0.60, top, x + 0.45, y + 0.60, top + 0.22, "Concrete")
        Dt.box(x - 0.47, y - 0.62, top + 0.22, x + 0.47, y + 0.62, top + 0.26, "Metal_Dark")
    if rf.get("tank_stand"):
        x, y, hs = rf["tank_stand"]
        for dx in (-0.55, 0.50):
            for dy in (-0.55, 0.50):
                Dt.box(x + dx, y + dy, top, x + dx + 0.05, y + dy + 0.05, top + hs, "Metal_Dark")
        Dt.box(x - 0.62, y - 0.62, top + hs - 0.06, x + 0.62, y + 0.62, top + hs, "Metal_Dark")
        K.tank(Dt, x, y, top + hs - 0.15, r=0.55)
    if rf.get("laundry"):
        laundry(Dt, *rf["laundry"], top)
    if rf.get("laundry_level"):
        lv, x0, y0, x1, y1 = rf["laundry_level"]
        laundry(Dt, x0, y0, x1, y1, lv * H)
    # balcony
    if u.get("balcony"):
        b = u["balcony"]
        z = b["floor"] * H
        S.box(b["x0"], -b["depth"], z - 0.14, b["x1"], 0.0, z, "Concrete")
        K.railing(Dt, "x", b["x0"], b["x1"], -b["depth"] + 0.025, z, 1.0)
        for x in (b["x0"] + 0.025, b["x1"] - 0.025):
            K.railing(Dt, "y", -b["depth"], -0.02, x, z, 1.0)
    # external stair
    if u.get("ext_stair"):
        es = u["ext_stair"]
        w = es["width"]
        xs0, xs1 = (W + 0.05, W + 0.05 + w) if es["side"] == "right" else (-0.05 - w, -0.05)
        foot, n, r = ext_stair(S, Dt, xs0, xs1, es["y_land"][0], es["y_land"][1], es["to_floor"] * H, es["down_dir"], gz)
        xo = xs1 - 0.025 if es["side"] == "right" else xs0 + 0.025
        K.railing(Dt, "y", es["y_land"][0], es["y_land"][1], xo, es["to_floor"] * H, 0.95)
        yend = es["y_land"][1] - 0.025 if es["down_dir"] < 0 else es["y_land"][0] + 0.025
        K.railing(Dt, "x", xs0, xs1, yend, es["to_floor"] * H, 0.95)
        info["ext_stair"] = dict(side=es["side"], risers=n, riser_m=round(r, 3), tread_m=0.27, width_m=w, foot_y_local=round(foot, 2))
        info["ext_stair_strip"] = (xs0, min(foot, es["y_land"][0]), xs1, max(foot, es["y_land"][1]))
    # front door steps down to the street ground (risers <= 0.18 m)
    steps = []
    for uu, k in u["floors"][0]["ops"].get("front", []):
        if OPEN[k]["kind"] != "door":
            continue
        g = gz(uu + OPEN[k]["w"] / 2, -0.6)
        if g < -0.04:
            n = int(math.ceil(-g / 0.18))
            r = -g / n
            for i in range(n):
                S.box(uu - 0.1, -0.30 * (i + 1), g - 0.15, uu + OPEN[k]["w"] + 0.1, -0.30 * i, -i * r, "Concrete")
            steps.append(dict(door=k, risers=n, riser_m=round(r, 3), depth_m=round(0.30 * n, 2)))
        else:
            S.box(uu - 0.1, -0.30, min(g, 0) - 0.15, uu + OPEN[k]["w"] + 0.1, 0, 0.0, "Concrete")
            steps.append(dict(door=k, risers=0, depth_m=0.30))
    info["door_steps"] = steps
    # services: meter box + PVC conduit, downpipe, sign
    ex = u.get("extras", {})
    if ex.get("meter") is not None:
        mx = ex["meter"]
        Dt.box(mx, -0.10, 1.10, mx + 0.38, 0.0, 1.60, "Meter")
        Dt.box(mx + 0.17, -0.07, 1.60, mx + 0.21, -0.03, CLEAR - 0.05, "PVC")
        Dt.box(mx + 0.17, -0.07, CLEAR - 0.09, min(W - 0.3, mx + 2.2), -0.03, CLEAR - 0.05, "PVC")
    if ex.get("meter") is not None:
        info["bracket_local"] = (ex["meter"] + 0.19, -0.06, CLEAR + 0.10)
    if ex.get("awning"):                  # corrugated awning on two steel brackets over the main door
        for uu, k in u["floors"][0]["ops"].get("front", []):
            if OPEN[k]["kind"] == "door" and OPEN[k]["w"] < 1.8:
                w = OPEN[k]["w"]
                R.slope(uu - 0.25, uu + w + 0.25, -0.85, 2.58, 0.02, 2.76, 0.025, "Corrugated")
                for xb in (uu - 0.18, uu + w + 0.15):
                    Dt.box(xb, -0.80, 2.50, xb + 0.03, 0.0, 2.55, "Metal_Dark")
                break
    if ex.get("tank_tower"):              # steel tower for the tank where the roof is only corrugated sheet
        x, y, ht = ex["tank_tower"]
        g0 = gz(x, y)
        for dx in (-0.45, 0.40):
            for dy in (-0.45, 0.40):
                Dt.box(x + dx, y + dy, g0 - 0.2, x + dx + 0.06, y + dy + 0.06, ht, "Metal_Dark")
        for zz in (g0 + 1.2, g0 + 2.4):
            Dt.box(x - 0.45, y - 0.45, zz, x + 0.46, y + 0.46, zz + 0.04, "Metal_Dark")
        Dt.box(x - 0.6, y - 0.6, ht - 0.06, x + 0.6, y + 0.6, ht, "Metal_Dark")
        K.tank(Dt, x, y, ht - 0.15, r=0.55)
        info["tank_tower_local"] = (x, y)
    if ex.get("downpipe"):
        xd = 0.12 if ex["downpipe"] == "left" else W - 0.12
        K.downpipe(Dt, xd, -0.06, gz(xd, -0.3), len(u["floors"]) * H + 0.2)
    if u.get("sign"):
        sg = u["sign"]
        Dt.box(sg["x"] - 0.05, -0.08, sg["z"] - 0.05, sg["x"] + 2.25, -0.02, sg["z"] + 0.40, "Sign_Board")
    info["rects"] = rects
    info["openings"] = rec
    info["gmin_local"] = round(gmin, 2)
    return c, info


# ----------------------------------------------------------------------------------------------- helpers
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


# ----------------------------------------------------------------------------------------------- build
def main():
    import bpy
    import hashlib
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

    def arg(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default
    out = Path(arg("--out", str(ROOT / "favela_neighborhood_composition_test_v2.blend"))).resolve()
    if out.exists() and "--overwrite" not in argv:
        raise SystemExit(f"refusing to overwrite existing {out}")
    if out.resolve() in (AUTH_HOME.resolve(), V3_FILE.resolve()) or out.name.startswith(("favela_stage1", "favela_neighborhood_60x60")):
        raise SystemExit("refusing to write over an approved or historical file name")
    assert hashlib.md5(AUTH_HOME.read_bytes()).hexdigest() == AUTH_MD5, "authoritative V10.1 home file checksum mismatch"
    bpy.ops.wm.open_mainfile(filepath=str(AUTH_HOME))
    sc = bpy.context.scene
    report = dict(version="composition_test_v2", previous="favela_neighborhood_composition_test_v1.blend", source_home=str(AUTH_HOME), source_home_md5=AUTH_MD5, source_layout=str(V3_FILE),
                  test_area_xy=TEST_AREA, units={}, checks=[])
    src = {ob.name: obj_sig(ob) for ob in bpy.data.objects}
    src_mesh_names = [n for n, s in src.items() if s["type"] == "MESH"]
    # ---- protected block: same transform as Stage A v3 (parent to the root only)
    blk_coll = bpy.data.collections.new("PROTECTED_Stage1_Block_Root")
    sc.collection.children.link(blk_coll)
    root = bpy.data.objects.new("BLOCK_Existing_Root", None)
    root.empty_display_type = "ARROWS"
    root.location = L.BLOCK_OFFSET
    root["note"] = "Approved V10.1 home + houses 2-4, moved as in Stage A v3; mesh data untouched."
    blk_coll.objects.link(root)
    for ob in list(bpy.data.objects):
        if ob is root or ob.type == "CAMERA" or ob.name.startswith(("SUN_", "FX_Haze")):
            continue
        if ob.parent is None:
            ob.parent = root
    for ob in bpy.data.objects:
        if ob.name.startswith(("FX_Haze", "FX_HomeBulb")) or ob.type == "LIGHT":
            ob.hide_render = True
    # ---- approved v3 urban layout objects (appended unchanged)
    lay = bpy.data.collections.new("PROTECTED_StageA_v3_Layout")
    sc.collection.children.link(lay)
    with bpy.data.libraries.load(str(V3_FILE), link=False) as (dsrc, ddst):
        missing = [n for n in V3_OBJECTS if n not in dsrc.objects]
        ddst.objects = [n for n in V3_OBJECTS if n in dsrc.objects]
    assert not missing, missing
    v3objs = []
    for ob in ddst.objects:
        lay.objects.link(ob)
        v3objs.append(ob.name)
    report["v3_layout_objects"] = {n: obj_sig(bpy.data.objects[n]) for n in v3objs}
    # ---- new residential units
    lib = make_materials(bpy)
    newc = bpy.data.collections.new("NEW_Residential_Units_v2")
    sc.collection.children.link(newc)
    figc = bpy.data.collections.new("REF_Human_Scale_175")
    sc.collection.children.link(figc)
    footprints = {}
    infos, roots = {}, {}
    for u in UNITS:
        ffl = unit_ffl(u)
        gz = lambda x, y, u=u, ffl=ffl: L.ground_z(*to_world(u, x, y)) - ffl  # noqa: E731
        c, info = build_unit(u, gz)
        cc = bpy.data.collections.new(f"NEW_{u['id']}")
        newc.children.link(cc)
        r = bpy.data.objects.new(f"NEW_{u['id']}_Root", None)
        r.location = (u["origin"][0], u["origin"][1], ffl)
        r.rotation_euler = (0, 0, math.radians(u["theta"]))
        cc.objects.link(r)
        for comp in COMP:
            ob = c[comp].to_object(f"NEW_{u['id']}_{comp}", cc, lib)
            if ob:
                ob.parent = r
                ob.location = (0, 0, 0)
        if u.get("sign"):
            sg = u["sign"]
            cu = bpy.data.curves.new(f"SIGN_{u['id']}", "FONT")
            cu.body = sg["text"]
            cu.size = 0.26
            cu.extrude = 0.01
            to = bpy.data.objects.new(f"NEW_{u['id']}_Sign_PTBR", cu)
            to.data.materials.append(lib["Sign_Text"])
            cc.objects.link(to)
            to.parent = r
            to.location = (sg["x"] + 0.08, -0.09, sg["z"] + 0.07)
            to.rotation_euler = (math.radians(90), 0, 0)
        top = len(u["floors"]) * H
        infos[u["id"]], roots[u["id"]] = info, r
        footprints[u["id"]] = world_rect(u, (0, 0, u["W"], u["D"]))
        report["units"][u["id"]] = dict(label=u["label"], logic=u["logic"], width_m=u["W"], depth_m=u["D"], storeys=len(u["floors"]),
                                         ground_floor_m2=round(u["W"] * u["D"], 1),
                                         gross_floor_m2=round(sum((r_[2] - r_[0]) * (r_[3] - r_[1]) for r_ in info["rects"]), 1),
                                         ffl_world_m=ffl, roof_top_m=round(top, 2), 
                                         party_sides=list(u["party"]), floor_rects=info["rects"], ext_stair=info.get("ext_stair"),
                                         door_steps=info["door_steps"], openings=len(info["openings"]),
                                         ext_stair_world=world_rect(u, info["ext_stair_strip"]) if "ext_stair_strip" in info else None)
    # reference figures (1.75 m)
    figs = {"FIG_FrontDoor": (24.3, 17.15), "FIG_RuaPrincipal": (27.6, 11.6), "FIG_S_Cluster": (18.6, 8.3), "FIG_West_Strip": (16.2, 21.6),
            "FIG_Beco_Mercado": (39.7, 23.4), "FIG_Ring_Road": (51.4, 24.6), "FIG_Escada": (26.9, 4.5), "FIG_Terrace_S3": (34.0, 6.5)}
    for name, (x, y) in figs.items():
        mb = MB()
        K.human(mb, 0, 0)
        z = L.ground_z(x, y)
        if name == "FIG_FrontDoor":
            z = 2.43
        if name == "FIG_Terrace_S3":
            z = report["units"]["S3"]["ffl_world_m"] + 2 * H
        o = mb.to_object(name, figc, lib, origin=(x, y, z))
        o.rotation_euler = (0, 0, math.radians(180 if name in ("FIG_FrontDoor",) else 0))
    # measured heights (actual meshes) and tank-tower clearance
    bpy.context.view_layer.update()
    from mathutils import Vector
    for u in UNITS:
        cc = bpy.data.collections[f"NEW_{u['id']}"]
        zmax = max((ob.matrix_world @ Vector(cn)).z for ob in cc.objects if ob.type in ("MESH", "FONT") for cn in ob.bound_box)
        rep = report["units"][u["id"]]
        rep["measured_max_height_above_ffl_m"] = round(zmax - rep["ffl_world_m"], 2)
        if "tank_tower_local" in infos[u["id"]]:
            rep["tank_tower_world"] = [round(v, 2) for v in to_world(u, *infos[u["id"]]["tank_tower_local"])]
    # service cables: pole-to-pole along the v3 poles in/near the test area, pole (or neighbour) to each new meter bracket
    cab = bpy.data.collections.new("NEW_Service_Cables")
    newc.children.link(cab)
    poles = [p_ for p_ in v3_poles() if TEST_AREA[0] - 6 <= p_[1] <= TEST_AREA[2] + 6 and TEST_AREA[1] - 6 <= p_[2] <= TEST_AREA[3] + 6]
    util = bpy.data.objects["UTIL_District_Poles"]
    uv = [util.matrix_world @ v.co for v in util.data.vertices]
    found = sum(1 for _, px, py, _z in poles if any(abs(v.x - px) < 0.15 and abs(v.y - py) < 0.15 for v in uv))
    report["v3_poles_reproduced"] = dict(in_area=len(poles), matched_to_v3_mesh=found)
    ncab = 0
    for sid in ("P", "S1"):
        seq = [p_ for p_ in poles if p_[0] == sid]
        for a, b in zip(seq, seq[1:]):
            if math.dist(a[1:3], b[1:3]) < 20:
                cable(bpy, cab, f"CABLE_Pole_{sid}_{ncab}", (a[1], a[2], a[3]), (b[1], b[2], b[3]), lib["Cable"])
                ncab += 1
    obst = []                                      # (polygon, top z) for cable clearance
    for u in UNITS:
        rep = report["units"][u["id"]]
        obst.append((u["id"], footprints[u["id"]], rep["ffl_world_m"] + rep["measured_max_height_above_ffl_m"]))
    for hid, e in L.EXISTING.items():
        x0, y0, x1, y1 = e["rect"]
        obst.append((hid, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], L.BLOCK_OFFSET[2] + 10.0))
    mx0, my0, mx1, my1 = L.MARKET["rect"]
    obst.append(("M1", [(mx0, my0), (mx1, my0), (mx1, my1), (mx0, my1)], 5.0))

    def clear(a, b, own):
        d = math.dist(a[:2], b[:2])
        sag = 0.25 + 0.025 * d
        for i in range(1, 40):
            t = i / 40
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            z = a[2] + (b[2] - a[2]) * t - 4 * sag * t * (1 - t)
            for oid, poly, ztop in obst:
                if oid == own and math.dist((x, y), b[:2]) < 0.6:
                    continue
                if L.pip(x, y, poly) and z < ztop + 0.3:
                    return False
        return True
    brackets = {}
    for u in UNITS:
        info = infos[u["id"]]
        if "bracket_local" in info:
            bx, by = to_world(u, info["bracket_local"][0], info["bracket_local"][1])
            brackets[u["id"]] = (bx, by, report["units"][u["id"]]["ffl_world_m"] + info["bracket_local"][2])
    order = sorted(brackets, key=lambda k: min(math.dist(p_[1:3], brackets[k][:2]) for p_ in poles))
    fed = {}
    for uid in order:
        b = brackets[uid]
        cands = [("pole " + p_[0], (p_[1], p_[2], p_[3] - 0.25)) for p_ in poles] + [("house " + k, brackets[k]) for k in fed]
        cands.sort(key=lambda c_: math.dist(c_[1][:2], b[:2]))
        for src_name, a in cands:
            if math.dist(a[:2], b[:2]) < 22 and clear(a, b, uid):
                cable(bpy, cab, f"CABLE_{uid}_Service", a, b, lib["Cable"])
                fed[uid] = src_name
                ncab += 1
                break
        report["units"][uid]["service_cable"] = fed.get(uid, "none (no clear route)")
    report["service_cables"] = ncab
    # ---------------------------------------------------------------- validation
    bpy.context.view_layer.update()
    inv = root.matrix_world.inverted()
    same = diff = 0
    diffs = []
    for n in src_mesh_names:
        ob = bpy.data.objects.get(n)
        s = src[n]
        if ob is None:
            diffs.append((n, "missing")); diff += 1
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
    for u in UNITS:
        uid = u["id"]
        rep = report["units"][uid]
        rects = rep["floor_rects"]
        # wedding cake: each upper floor must keep >= 2 wall lines of the ground floor and at most one floor may set back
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
        report["checks"].append(dict(name=f"{uid} credible dimensions (min side >= 4.3 m, ground floor >= 24 m2)", ok=mn >= 4.3 and u["W"] * u["D"] >= 24, value=[u["W"], u["D"]]))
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
    # density inside the test area: built cells / non-street cells
    built = tot = 0
    allpolys = list(footprints.values()) + [[(e["rect"][0], e["rect"][1]), (e["rect"][2], e["rect"][1]), (e["rect"][2], e["rect"][3]), (e["rect"][0], e["rect"][3])] for e in L.EXISTING.values()] + [mpoly]
    x = TEST_AREA[0]
    while x < TEST_AREA[2]:
        y = TEST_AREA[1]
        while y < TEST_AREA[3]:
            if L.street_val(x, y)[0] > 0 and not L.pip(x, y, L.PLAZA):
                tot += 1
                built += any(L.pip(x, y, p) for p in allpolys)
            y += 0.5
        x += 0.5
    report["density"] = dict(built_share_of_non_street_ground=round(built / tot, 3), note="test area x 13-53, y 0-37; v3 had ~29.8 % of the whole 60x60 incl. streets")
    report["passed"] = all(c_["ok"] for c_ in report["checks"])
    # ---------------------------------------------------------------- cameras + save + renders
    shots = setup_cameras(bpy, report)
    sc.render.film_transparent = False
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    out.with_suffix(".report.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    print("SAVED", out, "passed", report["passed"])
    rdir = arg("--render")
    if rdir:
        rd = Path(rdir).resolve()
        rd.mkdir(parents=True, exist_ok=True)
        only = arg("--only")
        for co, fname in shots:
            if only and only not in fname:
                continue
            sc.camera = co
            sc.render.filepath = str(rd / fname)
            bpy.ops.render.render(write_still=True)
            print("RENDER", fname)
        if not only or "06" in only:
            comparison_render(bpy, rd, root, lay, newc, figc)
    if not report["passed"]:
        print("FAILED CHECKS", [c_ for c_ in report["checks"] if not c_["ok"]])


def setup_cameras(bpy, report):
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

    def gz(x, y):
        return L.ground_z(x, y)

    def cam(name, loc, tgt, lens=24):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 400
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        cl.objects.link(co)
        return co
    shots = [
        (cam("CAM_01_Aerial_Overview", (20.0, -9.0, 27.0), (32.5, 17.0, 1.5), lens=22), "comp_v2_01_aerial_overview.png"),
        (cam("CAM_02_Street_Home_And_New", (32.6, 8.7, gz(32.6, 8.7) + 1.65), (23.0, 13.0, 3.6), lens=18), "comp_v2_02_street_home_and_new.png"),
        (cam("CAM_03_Street_Attached_Clusters", (12.6, 10.2, gz(12.6, 10.2) + 1.65), (24.0, 4.0, 3.0), lens=20), "comp_v2_03_street_attached_S_cluster.png"),
        (cam("CAM_04_Rooftop_Level", (11.0, 1.5, 10.5), (34.0, 13.0, 3.5), lens=20), "comp_v2_04_rooftop_density.png"),
        (cam("CAM_05_From_Player_Front_Door", (25.45, 17.45, 2.43 + 1.65), (24.5, 3.0, 4.4), lens=20), "comp_v2_05_from_player_front_door.png"),
        (cam("CAM_07_West_Strip_Rua_da_Volta", (15.4, 16.0, gz(15.4, 16.0) + 1.65), (19.5, 27.0, 4.0), lens=20), "comp_v2_07_street_west_strip.png"),
        (cam("CAM_08_Beco_do_Mercado", (38.6, 18.6, gz(38.6, 18.6) + 1.65), (41.6, 26.8, 3.4), lens=18), "comp_v2_08_street_beco_do_mercado.png"),
        (cam("CAM_09_Aerial_East_Pocket", (58.0, 12.0, 20.0), (44.0, 23.0, 2.5), lens=26), "comp_v2_09_aerial_east_and_market.png"),
    ]
    report["cameras"] = [s[0].name for s in shots]
    return shots


def comparison_render(bpy, rd, root, lay, newc, figc):
    """Workbench object-colour map rendered AFTER the file was saved (colours are never saved)."""
    sc = bpy.context.scene
    from mathutils import Vector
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
    sc.camera = bpy.data.objects["CAM_01_Aerial_Overview"]
    sc.render.filepath = str(rd / "comp_v2_06_protected_vs_new.png")
    bpy.ops.render.render(write_still=True)
    print("RENDER comp_v2_06_protected_vs_new.png")


if __name__ == "__main__":
    main()
