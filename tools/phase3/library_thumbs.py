"""Render all catalog objects independently in an empty scene. --embed updates object previews."""
from mathutils import Vector
from pathlib import Path
import bpy
import runpy
import sys


config = runpy.run_path(str(Path(__file__).with_name("shared_lib.py")))
library = config["LIB"]
names = list(config["MESHES"])
thumbs = config["ROOT"] / "docs/library/thumbs"
thumbs.mkdir(parents=True, exist_ok=True)


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    with bpy.data.libraries.load(str(library), link=True, assets_only=True) as (src, dst):
        assert set(names) <= set(src.objects)
        dst.objects = names.copy()
    objs = []
    for asset in dst.objects:
        assert asset.asset_data and asset.library and asset.data.library and not asset.data.is_missing
        assert all(mat.library and mat.asset_data and not mat.is_missing for mat in asset.data.materials)
        # Use the shared data with a local transform, independent of the library's gallery.
        obj = bpy.data.objects.new(asset.name, asset.data)
        scene.collection.objects.link(obj)
        obj.hide_render = True
        objs.append(obj)
    print("Clean scene independently loaded", len(objs), "linked objects and all their materials")
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.resolution_x = scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.world = bpy.data.worlds.new('Studio')
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.72, .82, 1., 1.)
    bg.inputs['Strength'].default_value = .48
    cam = bpy.data.objects.new("Catalog", bpy.data.cameras.new("Catalog"))
    cam.data.type = 'ORTHO'
    scene.collection.objects.link(cam)
    scene.camera = cam
    direction = Vector((.39,-1,.215)).normalized()
    rotation = (-direction).to_track_quat('-Z','Y')
    cam.rotation_euler = rotation.to_euler()
    for label,position,power,size,tone in [
        ("Key", (-3,-4,5), 610, 3.0, (1.,.89,.74)),
        ("Fill", (4,-2,2), 295, 2.5, (.75,.86,1.)),
        ("Edge", (1,2,4), 740, 2.5, (1.,.92,.82)),
    ]:
        lamp = bpy.data.objects.new(label,bpy.data.lights.new(label,'AREA'))
        scene.collection.objects.link(lamp)
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, tone
        lamp.location = position
        lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
    for obj in objs:
        coords = [rotation.inverted() @ v.co for v in obj.data.vertices]
        bounds = [(min(axis),max(axis)) for axis in zip(*coords)]
        obj.location = -(rotation @ Vector([(a+b)/2 for a,b in bounds]))
        cam.location = direction * 8
        cam.data.ortho_scale = max(b-a for a,b in bounds[:2]) / .855
        obj.hide_render = False
        scene.render.filepath = str(thumbs / (obj.data.name + ".png"))
        bpy.ops.render.render(write_still=True)
        obj.hide_render = True


def embed():
    bpy.ops.wm.open_mainfile(filepath=str(library))
    for name in names:
        with bpy.context.temp_override(id=bpy.data.objects[name]):
            status = bpy.ops.ed.lib_id_load_custom_preview(filepath=str(thumbs / (name+".png")))
            assert status == {'FINISHED'}, name
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(library), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(library))
    assert all(bpy.data.objects[n].preview.is_image_custom for n in names)
    print("Verified", len(names), "embedded object previews")


if __name__ == "__main__":
    stage()
    if "--embed" in sys.argv:
        embed()
