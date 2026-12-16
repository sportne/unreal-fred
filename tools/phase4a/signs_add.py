"""Seed the editable companion for one new street. See signs.md."""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signs import ROOT, check_atlas, sheet_files


def seed(key, trial):
    if not bpy.app.background or not key:
        raise ValueError('Supply a new street ID in Blender background mode')
    files = sheet_files(key, trial)
    if files.scene.exists():
        raise FileExistsError(f'Preserving the edited scene {files.scene}')
    check_atlas(files.png)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'

    # Append into an entirely new scene, keeping the authored geometry,
    # vertex groups and UVs. Never open the source as a save target.
    prefix = 'SM_Fred_Street'
    with bpy.data.libraries.load(str(sheet_files().scene), link=False) as (_, load):
        load.objects = [prefix + 'William', prefix + 'WilliamOverhead']
    local, overhead = load.objects
    material, = local.data.materials
    assert tuple(overhead.data.materials) == (material,)
    texture, = [n for n in material.node_tree.nodes if n.type == 'TEX_IMAGE']
    texture.image = bpy.data.images.load(str(files.png))
    texture.image.filepath = '//' + files.png.name
    material.name = 'M_Fred_StreetNames_' + key
    material['fred_texture'] = files.png.relative_to(ROOT).as_posix()
    for obj, suffix, z in [(local, '', .27), (overhead, 'Overhead', -.14)]:
        obj.name = obj.data.name = prefix + key + suffix
        obj.location = (0, 0, z)
        obj['legend_slot'] = key
        obj['artwork'] = files.config.relative_to(ROOT).as_posix()
        bpy.context.scene.collection.objects.link(obj)
        if not obj.asset_data:
            obj.asset_mark()
        obj.asset_data.description = 'Double-sided street name • ' + key + ' ' + suffix
        obj.asset_data.author = 'Fredericksburg'
        for label in ('N01', 'Streetscape', 'Signs', suffix or 'Local'):
            if label not in obj.asset_data.tags:
                obj.asset_data.tags.new(label)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_distance = 2.2
            view.region_3d.view_rotation = Vector((0,1,0)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(files.scene), compress=True, relative_remap=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('street')
    parser.add_argument('--trial', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    seed(args.street, args.trial)
