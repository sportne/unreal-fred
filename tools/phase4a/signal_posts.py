"""S01 • seed once with Blender 5.2 -b --factory-startup -P this_file -- --seed.

Original geometry. WP01–04 (Famartin 2016, Lakelyn R. Wiley 2018),
CG01/16 (Apartment List, undated, June 2026 ARB packet, photo undated).
Private visual study only. All dimensions, fittings and the cropped CG
top are estimates. Crown WC07/08 uses the existing L02 post. No new GP
support inferred from the conflicting views. Edit SignalPosts.blend directly.
"""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import ROOT, corners
from roadway import Lamp

FILE = ROOT / "Art/Library/Streetscape/SignalPosts.blend"


def enamel(name, color, rough, metal):
    mat = bpy.data.materials.new("M_Fred_Signal" + name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = (*color, 1)
    pins["Roughness"].default_value = rough
    pins["Metallic"].default_value = metal
    return mat


def asset(p, name, desc, palette, x, code="S01", collision="complex"):
    mesh = bpy.data.meshes.new("SM_Fred_" + name)
    mesh.from_pydata(p.xyz, [], p.faces)
    for material in palette:
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(37))
    mesh.update()
    assert not mesh.validate()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    ends = [*p.groups.values(), len(p.xyz)]
    for i, group in enumerate(p.groups):
        obj.vertex_groups.new(name=group).add(list(range(ends[i], ends[i+1])), 1., "REPLACE")
    obj.location.x = x
    obj["fred_collision"] = collision
    obj["fred_id"] = code
    obj.asset_mark()
    obj.asset_data.description = desc
    obj.asset_data.author = "Fredericksburg"
    for tag in ("Streetscape", "Signals", code):
        obj.asset_data.tags.new(tag)
    return obj


def clipped_square(p, profile, slot):
    p.loft([[(x*s, y*t, z) for s, t in corners
             for x, y in ([(w,w-cut),(w-cut,w)] if s*t > 0 else [(w-cut,w),(w,w-cut)])]
            for w, cut, z in profile], slot)


def footing(p, mast):
    # Skirt below local paving accommodates slight crossfall. The datum
    # remains the sidewalk centre, with only a shallow concrete lip visible.
    w, a, b = (.310, .242, .168) if mast else (.230, .200, .149)
    p.part("Concrete footing")
    clipped_square(p, [(w,.024,-.045),(w,.024,.016),(w-.009,.019,.025)], 2)
    p.part("Anchor plate and shoulder")
    clipped_square(p, [(a-.005,.048,.023),(a,.051,.028),
                       (a,.051,.057),(a-.005,.048,.062)], 0)
    r = .149 if mast else .125
    p.turn([(r+.052,.060),(r+.052,.068),(r+.047,.074),(r+.032,.076),
            (r+.020,.082),(r+.011,.094),(r+.006,.110),(r+.005,.124),
            (r-.001,.130)], 40)
    p.part("Washers, nuts and studs")
    for s, t in corners:
        x, y = s*b, t*b
        p.turn([(.028,.061),(.028,.067),(.026,.069)],20,x,y,1)
        p.turn([(.021,.068),(.023,.071),(.023,.093),(.020,.096)],6,x,y)
        p.turn([(.012,.095),(.012,.103),(.010,.105)],16,x,y,1)


def post(mast, palette):
    p = Lamp()
    footing(p, mast)
    base, top = (.149, 8.75) if mast else (.125, 7.35)
    def radius(z):
        return base - .006*z
    p.part("Taper")
    p.turn([(radius(z),z) for z in (.119,top-.031)], 40)
    p.part("Rain cap")
    r = radius(top)
    p.turn([(r-.002,top-.043),(r+.009,top-.039),(r+.010,top-.016),
            (r+.006,top-.010),(r*.74,top-.005),(r*.32,top)],40)
    if mast:
        p.part("High cable inlet")
        # Small hood on the arm side of each post. Leave wire routing separate.
        z = 8.14
        p.sweep([(.085,z,.041),(.132,z,.041),(.148,z,.039),
                 (.159,z,.034)], 1)
        p.sweep([(.141,z,.055),(.166,z-.004,.061),(.192,z-.013,.065),
                 (.213,z-.030,.068),(.226,z-.049,.069),
                 (.235,z-.070,.068),(.237,z-.078,.064)], 0, 28)
        name = "SignalMast"
        desc = "WP01 • Turn -Y along cantilever. Root on axis at 5.95 m."
    else:
        p.part("Wire clamp")
        z = 5.82
        r = radius(z)
        p.turn([(r-.002,z-.031),(r+.009,z-.028),(r+.012,z-.024),
                (r+.012,z+.024),(r+.009,z+.028),(r-.002,z+.031)], 32, slot=1)
        p.sweep([(.093,z,.025),(.142,z,.025),(.149,z,.021)],0,8)
        name = "PedestrianPost"
        desc = "CG01 • Tall post by 900 Caroline. -Y toward street. Top estimated."
    obj = asset(p, name, desc, palette, 0 if mast else 1.65)
    obj["shaft_radius_at_grade_m"] = base
    obj["shaft_radius_loss_per_m"] = .006
    obj["proxy_m"] = [.220 if mast else .165, 2.1]
    obj["reference"] = "WP01 WP03 WP04" if mast else "CG01 CG16"
    if mast:
        obj["arm_offset_m"] = [0.,0.,5.95]
    else:
        obj["clamp_offset_m"] = [0.,-.149,5.82]


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    palette = [enamel("Graphite", (.018,.022,.028),.405,.27),
               enamel("Gunmetal", (.066,.078,.093),.405,.52),
               enamel("Footing", (.33,.276,.213),.84,0.)]
    post(True, palette)
    post(False, palette)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (.825,0,4.3)
            view.region_3d.view_distance = 13.7
            view.region_3d.view_rotation = Vector((-.39,1,-.07)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Use -- --seed in Blender background mode only")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
