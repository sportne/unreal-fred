"""Seed L03 once in Blender 5.2. Edit Banner.blend thereafter.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/banner.py -- --seed

W02/03/08/10 and C12/14 (owner, received 12 Dec 2026), CG06/07
(900 Caroline ARB packet 8 Jun 2026 and Apartment List, undated)
are local visual guides only. Original estimated hardware, no textiles.
The horizontal ladder rest belongs to L01 and remains in that asset.
"""
from math import radians, sin, cos, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / "Art/Library/Streetscape/Banner.blend"
NAME = "SM_Fred_BannerStaff"
HEIGHT = 2.5025


def material(name, color, metal, roughness):
    mat = bpy.data.materials.new("M_Fred_Banner" + name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"].inputs
    shader["Base Color"].default_value = (*color,1)
    shader["Metallic"].default_value = metal
    shader["Roughness"].default_value = roughness
    return mat


def collar(p, z):
    # Hollow strap around the 88 mm lantern shaft. The inner surface seats
    # half a millimetre into the cast finish to accommodate facet variation.
    profile = [(.0435,-.008),(.046,-.008),(.047,-.007),(.047,.007),
               (.046,.008),(.0435,.008)]
    start = len(p.xyz)
    n = 40
    p.loft([[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z+h) for i in range(n)]
            for r,h in profile], slot=1, caps=False)
    top = len(p.xyz)-n
    for i in range(n):
        j = (i+1)%n
        p.faces.append((top+i,top+j,start+j,start+i))
        p.slots.append(1)
    # Buckle and tensioner on the rear of the pole.
    p.loft([[(x,y,z+h) for x,y in [(-w,.042),(w,.042),(w,.053),(-w,.053)]]
            for w,h in [(.011,-.009),(.014,-.006),(.014,.006),(.011,.009)]],1)
    cross_pin(p,.053,z,.004,.018,1)


def cross_pin(p, y, z, r, half, slot):
    p.loft([[(x, y+radius*cos(t), z+radius*sin(t)) for t in (i*pi/3 for i in range(6))]
            for x,radius in [(-half,r*.88),(-half+.001,r),(half-.001,r),(half,r*.88)]],slot)


def hardware():
    p = Casting()
    p.part("Stainless straps")
    for z in (-.0325,.0325):
        collar(p,z)
    p.part("Mount")
    p.loft([[(x,y,z) for x,y in [(-w,-.057),(w,-.057),(w,-.0445),(-w,-.0445)]]
            for w,z in [(.016,-.048),(.023,-.041),(.023,.041),(.016,.048)]],1)
    # Triangular gusset. Its planar side runs from the saddle to the socket.
    p.loft([[(x,y,z) for y,z in [(-.056,-.027),(-.056,.037),
                                  (-.093,.037),(-.095,.03)]]
            for x in (-.009,.009)],1)

    tilt = radians(55)
    axis = Vector((0,-cos(tilt),sin(tilt)))
    transverse = Vector((0,sin(tilt),cos(tilt)))
    root = Vector((0,-.063,-.021))

    def along(profile, slot=0):
        p.loft([[root + axis*h + Vector((r*cos(t),0,0)) + transverse*(r*sin(t))
                 for t in (i*pi/10 for i in range(20))] for h,r in profile],slot)

    p.part("Socket and pin")
    along([(-.005,.017),(0,.02),(.078,.02),(.084,.022),
           (.092,.022),(.095,.019)],1)
    _,y,z = root + axis*.05
    cross_pin(p,y,z,.004,.027,0)
    p.part("Staff")
    along([(.092,.0125),(1.487,.0125)])
    p.part("Retainers and tip")
    for h in (.53,1.45):
        along([(h-.012,.013),(h-.009,.016),(h+.009,.016),(h+.012,.013)])
        _,y,z = root + axis*h
        cross_pin(p,y,z,.003,.02,1)
    along([(1.485,.013),(1.488,.016),(1.496,.016),(1.503,.012),
           (1.506,.005)],1)
    return p


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    p = hardware()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz, [], p.faces)
    mesh.materials.append(material("Enamel",(.018,.021,.029),.32,.31))
    mesh.materials.append(material("Stainless",(.42,.43,.44),.73,.33))
    mesh.polygons.foreach_set("material_index", p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(35))
    mesh.update()
    assert not mesh.validate()
    ob = bpy.data.objects.new(NAME,mesh)
    bpy.context.scene.collection.objects.link(ob)
    stops = [*p.groups.values(),len(p.xyz)]
    for i,part in enumerate(p.groups):
        ob.vertex_groups.new(name=part).add(list(range(stops[i],stops[i+1])),1,"REPLACE")
    ob["fred_id"] = "L03"
    ob["fred_collision"] = "none"
    ob["mount_above_base_m"] = HEIGHT
    ob.asset_mark()
    ob.asset_data.author = "Fredericksburg"
    ob.asset_data.description = "L03 • Mount on L01 centreline at 2.5025 m. Staff rises toward -Y. Stay 20 degrees clear of ladder bar."
    for tag in ("Streetscape","Lighting","L03"):
        ob.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,-.46,.6)
            view.region_3d.view_distance = 2.8
            view.region_3d.view_rotation = Vector((1,.3,-.1)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
