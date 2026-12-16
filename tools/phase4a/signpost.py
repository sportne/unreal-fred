"""N13 standalone round post. Seed only an absent editable SignPost.blend.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/signpost.py -- --seed

Original geometry. C13 and P02 (owner, received December 2026),
AC06 (Jan 2026 ARB packet) and P21 (August 2026 St. George's brochure)
are private visual references. All dimensions and finish estimated.
Use N02 SignPostBracket and SignBlank separately. No graphics embedded.
"""
from math import cos, sin, pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT
from signs_mount import finish

FILE = ROOT / "Art/Library/Streetscape/SignPost.blend"
NAME = "SM_Fred_SignPost"


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    # Plain curb-set shaft with a narrow ground sleeve and rounded end plug.
    # Keep uninterrupted 60 mm diameter through the two rolled N02 straps.
    sections = {
        "Ground sleeve": [(.032,0),(.032,.082),(.0315,.0835),(.030,.084)],
        "Post": [(.030,.092),(.030,2.095),(.030,2.536)],
        "Top plug": [(.030,2.541),(.0295,2.542),(.031,2.543),
                     (.031,2.552),(.030,2.555),(.026,2.558),(.017,2.56)],
    }
    post = Casting()
    n = 32
    profile = [point for section in sections.values() for point in section]
    post.loft([[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for i in range(n)]
               for r,z in profile])
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(post.xyz, [], post.faces)
    mesh.materials.append(finish("PostGreen",(.012,.041,.032),.405,.285))
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(38))
    mesh.update()
    assert not mesh.validate()
    ob = bpy.data.objects.new(NAME,mesh)
    bpy.context.scene.collection.objects.link(ob)
    index = 0
    for label,section in sections.items():
        stop = index + n*len(section)
        ob.vertex_groups.new(name=label).add(list(range(index,stop)),1,"REPLACE")
        index = stop
    ob["fred_id"] = "N13"
    ob["fred_collision"] = "complex"
    ob["shaft_diameter_m"] = .060
    ob["bracket_offset_m"] = [0,0,2.32]
    ob["blank_offset_m"] = [0,-.052,2.32]
    ob.asset_mark()
    ob.asset_data.author = "Fredericksburg"
    ob.asset_data.description = "N13 • 60 mm painted round post. Fit SignPostBracket at 2.32 m and blank 52 mm toward −Y."
    for tag in ("Streetscape","Signs","N13"):
        ob.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,0,1.28)
            view.region_3d.view_distance = 4.25
            view.region_3d.view_rotation = Vector((-.4,1,-.12)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    FILE.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
