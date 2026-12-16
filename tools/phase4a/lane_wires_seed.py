"""One-time Blender 5.2 seed for LaneWires.blend in background with -- --seed.

Original geometry and finishes. See lane_wires.py for the AG05 interpretation.
Edit the saved scene after seeding. Do not regenerate over manual work.
"""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import ROOT
from guy import Hardware
from wires_seed import sweep
from lane_wires import RUNS, contacts

FILE = ROOT / "Art/Library/Streetscape/LaneWires.blend"


def finish(suffix,rgb,rough,metallic):
    mat = bpy.data.materials.new("M_Fred_LaneWire"+suffix)
    mat.diffuse_color = (*rgb,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Roughness"].default_value = rough
    pins["Metallic"].default_value = metallic
    return mat


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    p = Hardware()
    for i,(h,v,z,sag,r) in enumerate(RUNS,1):
        pole,wall = map(Vector,contacts(h,v,z))
        outward = Vector((pole.x,pole.y,0)).normalized()
        normal = Vector((1,.00804,0)).normalized()
        # Small paired sockets keep both ends visible. Their inboard
        # shoulders intersect the irregular wood and the fitted wall.
        for label,point,axis in (("Pole",pole,outward),("Wall",wall,normal)):
            p.part(f"{label} {i}")
            p.spindle(point,axis,[(-.013,.041),(.007,.041),(.011,.037),
                      (.011,.024),(.017,.021),(.046,.021),(.051,.018)],1,16)
            p.spindle(point,axis,[(.041,.022),(.046,.025),(.067,.025),
                      (.072,.022),(.074,.014)],0,16)
        p.part(f"Run {i}")
        start = pole+.056*outward
        end = wall+.056*normal
        # Parabolic approximation for the short, lightly sagging spans.
        # Ease away from both sockets before joining the free span.
        ts = [0,.004,.009,.016]+[j/32 for j in range(1,32)]+[.984,.991,.996,1]
        path = []
        for t in ts:
            a = start.lerp(end,t)-Vector((0,0,4*sag*t*(1-t)))
            if t < .016:
                a = (start+outward*(t*3)).lerp(a,t/.016)
            if t > .984:
                a = (end+normal*((1-t)*3)).lerp(a,(1-t)/.016)
            path.append(a)
        sweep(p,path,[r]*len(path),0,10)

    mesh = bpy.data.meshes.new("SM_Fred_LaneWires")
    mesh.from_pydata(p.xyz,[],p.faces)
    mesh.materials.append(finish("Jacket",(.016,.018,.019),.53,.08))
    mesh.materials.append(finish("Iron",(.118,.119,.117),.50,.55))
    mesh.polygons.foreach_set("material_index",p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(41))
    mesh.update()
    assert not mesh.validate()
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    stops = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])),1.,"REPLACE")
    obj["fred_collision"] = "none"
    obj["fred_id"] = "U01"
    obj["reference"] = "AG05 AG06"
    obj["shaft_offset_m"] = [0.,0.,4.4]
    obj["wall"] = "SM_3L_George_Service"
    obj.asset_mark()
    obj.asset_data.description = "U01 • George lane, fits the inner timber and limewash return. Terminations inferred."
    obj.asset_data.author = "Fredericksburg"
    for tag in ("Streetscape","Utilities","U01"):
        obj.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (-1.36,-2.3,.62)
            view.region_3d.view_distance = 6.3
            view.region_3d.view_rotation = Vector((.93,-.63,.07)).to_track_quat("-Z","Y")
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
