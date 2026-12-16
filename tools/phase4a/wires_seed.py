"""One-time U01 seed for Blender 5.2 background mode with -- --seed.

Original geometry and finishes. See wires.py for evidence and estimates.
Preserve Wires.blend and edit it directly after initial creation.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lights import Casting, ROOT
from wires import RADIUS, SAG, SEAT, SPANS, STEPS, catenary

FILE = ROOT / "Art/Library/Streetscape/Wires.blend"


def finish(suffix, color, roughness, metallic):
    mat = bpy.data.materials.new("M_Fred_Wire"+suffix)
    mat.diffuse_color = (*color,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Roughness"].default_value = roughness
    pins["Metallic"].default_value = metallic
    return mat


def sweep(p, path, radii, slot, n=12):
    rings = []
    for i,(point,r) in enumerate(zip(path,radii,strict=True)):
        tangent = (path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        u = Vector((-tangent.y,tangent.x,0)).normalized()
        v = tangent.cross(u)
        rings.append([tuple(point+r*(u*cos(2*pi*j/n)+v*sin(2*pi*j/n))) for j in range(n)])
    p.loft(rings,slot)


def span(suffix, palette):
    side,start,end = SPANS[suffix]
    length,point = catenary(start,end)
    p = Casting()

    def seat(t):
        # Turn around the back of the groove, then bring the short tail
        # parallel to the span. Both ends stop inside their ferrules.
        sign = 1-2*t
        origin = Vector(point(t))
        path = []
        for i in range(1,17):
            a = i*pi/16
            path.append(origin + SEAT*Vector((-sign*sin(a),side*(cos(a)-1),0)))
        for i in range(1,17):
            f = i/16
            blend = f*f*(3-2*f)
            x,y,z = Vector(point(t+sign*.204*f/length))-origin
            path.append(origin+Vector((x,y*blend-side*(.08-.06*blend),z*blend)))
        path.append(Vector(point(t+sign*.276/length))-Vector((0,side*.020,0)))
        return path

    def tangent(t):
        # Ease the conductor out of the horizontal groove before loading
        # the incline. Follow the catenary fully after the first 80 mm.
        start = Vector(point(t))
        path = []
        for i in range(9):
            f = i/8
            k = f*f*(3-2*f)
            x,y,z = Vector(point(t+(1-2*t)*.080*f/length))-start
            path.append(start+Vector((x,y*k,z*k)))
        return path

    middle = [Vector(point(i/STEPS)) for i in range(1,STEPS)]
    main = tangent(0)+middle+tangent(1)[::-1]
    tail = seat(0)[::-1]
    path = tail+main+seat(1)
    p.part("Conductor")
    sweep(p,path,[RADIUS]*len(path),0)
    for t,name in enumerate(("Downhill","Uphill")):
        p.part(name+" ferrule")
        profile = [(.208,.020),(.211,.022),(.218,.022),(.220,.020),(.234,.020),
                   (.237,.0215),(.249,.0215),(.252,.020),(.276,.020),(.279,.022),
                   (.285,.022),(.288,.020)]
        path = [Vector(point(t+(1-2*t)*d/length))-Vector((0,side*.010,0)) for d,r in profile]
        sweep(p,path,[r for d,r in profile],1)

    mesh = bpy.data.meshes.new("SM_Fred_WireGeorge"+suffix)
    mesh.from_pydata(p.xyz,[],p.faces)
    for mat in palette:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set("material_index",p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(42))
    mesh.update()
    assert not mesh.validate()
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    stops = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        obj.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])),1.,"REPLACE")
    # Named ring selections make the two ends and true midpoint easy to edit.
    for i,name in [(0,"Downhill seat"),(len(main)//2,"Midspan"),(len(main)-1,"Uphill seat")]:
        first = 12*(len(tail)+i)
        obj.vertex_groups.new(name=name).add(list(range(first,first+12)),1.,"REPLACE")
    obj.location = Vector(start)-Vector(SPANS['A'][1])
    obj["fred_collision"] = "none"
    obj["fred_id"] = "U01"
    obj["reference"] = "G07 AG03 AG05"
    obj["start_street_m"] = list(start)
    obj["end_street_m"] = list(end)
    obj["sag_m"] = SAG
    obj.asset_mark()
    obj.asset_data.description = "U01 • George high span "+suffix+" • downhill groove pivot, yaw 0"
    obj.asset_data.author = "Fredericksburg"
    for tag in ("Streetscape","Utilities","U01"):
        obj.asset_data.tags.new(tag)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    mats = [finish("Jacket",(.016,.018,.019),.57,.08),
            finish("Swage",(.164,.166,.154),.48,.62)]
    for suffix in SPANS:
        span(suffix,mats)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (11.5,1.16,1.5)
            view.region_3d.view_distance = 22
            view.region_3d.view_rotation = Vector((-.18,1,-.45)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving editable scene at {FILE}")
    FILE.parent.mkdir(parents=True,exist_ok=True)
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
