"""Run INSIDE Blender: blender -b scene.blend --python-exit-code 1 --python tools/validate_blend.py -- --stage stage1

Baseline structural checks only; visual approval and Unity testing are separate.
Reports JSON to console and, if possible, alongside the .blend file.
"""
import bpy
import json
import math
import sys
from pathlib import Path


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    stage = args[args.index('--stage') + 1] if '--stage' in args and len(args) > args.index('--stage') + 1 else 'stage1'
    failures = []
    warnings = []
    meshes = [obj for obj in bpy.data.objects if obj.type == 'MESH' and not obj.hide_render]
    if not bpy.data.filepath:
        failures.append('Scene has not been saved as a .blend file')
    if not meshes:
        failures.append('No visible mesh objects found')

    total_polys = 0
    material_names = set()
    bld_objects = []
    for obj in meshes:
        mesh = obj.data
        total_polys += len(mesh.polygons)
        if not mesh.polygons:
            warnings.append(f'{obj.name}: no polygons')
        if any(not math.isfinite(v) for row in obj.matrix_world for v in row):
            failures.append(f'{obj.name}: invalid transform matrix')
        if min(obj.dimensions) <= 0:
            warnings.append(f'{obj.name}: zero or negative dimension')
        if any(abs(v) < 1e-6 for v in obj.scale):
            failures.append(f'{obj.name}: near-zero scale')
        if not mesh.uv_layers:
            warnings.append(f'{obj.name}: no UV layer, needs checking before Unity export')
        for slot in obj.material_slots:
            if slot.material:
                material_names.add(slot.material.name)
        if obj.name.startswith('BLD_'):
            bld_objects.append(obj.name)

    if not material_names:
        failures.append('No Blender materials assigned to meshes')
    if stage == 'stage1' and len(bld_objects) < 3:
        warnings.append(f'Stage1: only {len(bld_objects)} BLD_* named building objects; target 3–4 distinct residences')
    if not any(o.type == 'CAMERA' for o in bpy.data.objects):
        warnings.append('No camera found for preview render')

    missing_images = []
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            try:
                path = Path(bpy.path.abspath(image.filepath))
                if image.filepath and not path.is_file():
                    missing_images.append(image.name)
            except (OSError, ValueError):
                missing_images.append(image.name)
    if missing_images:
        failures.append('Missing external texture images: ' + ', '.join(missing_images))

    result = {
        'stage': stage,
        'blend_file': bpy.data.filepath,
        'mesh_count': len(meshes),
        'polygon_count': total_polys,
        'material_count': len(material_names),
        'named_building_objects': len(bld_objects),
        'failures': failures,
        'warnings': warnings,
        'passed_structural_checks': not failures,
        'art_quality_approved': False,
        'unity_import_verified': False,
    }
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    print('FAVELA_VALIDATION_REPORT_BEGIN')
    print(payload)
    print('FAVELA_VALIDATION_REPORT_END')
    if bpy.data.filepath:
        try:
            out = Path(bpy.data.filepath).with_suffix('.validation.json')
            out.write_text(payload, encoding='utf-8')
            print('Wrote:', out)
        except OSError as exc:
            warnings.append(f'Cannot save validation report: {exc}')
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
