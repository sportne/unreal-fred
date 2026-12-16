"""L02 • one-time 4A.4 PlazaShoe.blend seed, Blender 5.2 with -- --seed.

WP05/06/09, Famartin 24 July 2016 and Lakelyn R. Wiley 2018, local
visual comparison only. The compact dark base is visible. The separate
shoe is an original estimate fitted to the 3M4 concrete flare. Edit
PlazaShoe.blend directly. Keep the existing lamp and its bolts upright.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import ROOT
from roadway import Lamp

FILE = ROOT / "Art/Library/Streetscape/PlazaShoe.blend"
GRADE = (-.052037,.166537)
SEAT = .041


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    shoe = Lamp()
    shoe.part("Sloped sole")
    # +X follows u, +Y follows v. The first two loops meet the walk.
    # The remaining loops form a level rim under the post's circular foot.
    loops = []
    for r,z,slope in [(.187,-.006,1),(.187,.001,1),(.184,.035,0),
                      (.182,.0385,0),(.179,.0405,0),(.176,SEAT,0)]:
        ring = []
        for i in range(48):
            a = pi*(2*i+1)/48
            x,y = r*cos(a),r*sin(a)
            ring.append((x,y,z+slope*(GRADE[0]*x+GRADE[1]*y)))
        loops.append(ring)
    shoe.loft(loops)
    shoe.groups["Level rim"] = 2*48

    # Match Roadway.blend in local previews. Reuse its published finish.
    mat = bpy.data.materials.new("M_Fred_PlazaShoeBlack")
    mat["fred_ue"] = "/Game/Streetscape/M_Fred_RoadwayBlack"
    mat.diffuse_color = (.018,.022,.028,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Roughness"].default_value = .405
    pins["Metallic"].default_value = .27
    obj = shoe.build("PlazaShoe","WP09 • grade pivot. Yaw 0, level seat. Upright L02 post at +.040 m.",
                     (0,0,0),[mat],collision="none")
    obj["fred_id"] = "L02"
    obj["reference"] = "WP05 WP06 WP09"
    obj["grade_uv"] = list(GRADE)
    obj["seat_z_m"] = SEAT
    obj["post_offset_m"] = [0.,0.,.040]
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,0,.008)
            view.region_3d.view_distance = .57
            view.region_3d.view_rotation = Vector((-.46,1,-.36)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__=="__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving editable source at {FILE}")
    FILE.parent.mkdir(parents=True,exist_ok=True)
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
