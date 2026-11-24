"""Weathered blockout materials (plaster, partly-plastered brick, brick, concrete, worn metal).

Code below the marker is copied verbatim from the frozen src/build_composition_test_v2.py (lines 51-190).
"""


# ---- verbatim from build_composition_test_v2.py ----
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
