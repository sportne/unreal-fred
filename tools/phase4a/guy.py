"""Seed U16 once with Blender 5.2 background mode and -- --seed.

AG03, private owner George lane photo received Dec 2026, date unknown.
Original geometry and finishes. Hardware and dimensions estimated. Anchor
fits the 3M4 paving plane. Preserve subsequent edits in Guy.blend.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / "Art/Library/Streetscape/Guy.blend"
FOOT = Vector((-.135,0,-.02482))
POLE = FOOT + Vector((.81,0,.13830))
MOUNT = 3.65


def metal(name, rgb, rough, metallic):
    mat = bpy.data.materials.new("M_Fred_Guy"+name)
    mat.diffuse_color = (*rgb,1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Metallic"].default_value = metallic
    pins["Roughness"].default_value = rough
    return mat


class Hardware(Casting):
    def build(self, suffix, materials, description, at):
        mesh = bpy.data.meshes.new("SM_Fred_Guy"+suffix)
        mesh.from_pydata(self.xyz, [], self.faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(43))
        mesh.update()
        assert not mesh.validate()
        obj = bpy.data.objects.new(mesh.name,mesh)
        bpy.context.scene.collection.objects.link(obj)
        ends = [*self.groups.values(),len(self.xyz)]
        for i,name in enumerate(self.groups):
            obj.vertex_groups.new(name=name).add(list(range(ends[i],ends[i+1])),1.,"REPLACE")
        obj.location = at
        obj["fred_collision"] = "none"
        obj["fred_id"] = "U16"
        obj["reference"] = "AG03"
        obj.asset_mark()
        obj.asset_data.author = "Fredericksburg"
        obj.asset_data.description = description
        for tag in ("Streetscape","Utilities","U16"):
            obj.asset_data.tags.new(tag)
        return obj

    def spindle(self, start, axis, profile, material, n=20):
        z = Vector(axis).normalized()
        x = z.orthogonal().normalized()
        y = z.cross(x)
        dirs = [x*cos(2*pi*i/n)+y*sin(2*pi*i/n) for i in range(n)]
        self.loft([[tuple(start+z*t+d*r) for d in dirs] for t,r in profile], material)

    def wrap(self, center, z, width, depth, material):
        # Follow the tapered, 1.15x instance height. A small overlap keeps
        # the folded edges seated even at high spots in the timber profile.
        r = .165 - .006*z/1.15
        h = width/2
        z += center.z
        self.turn([(r-.004,z-h),(r+depth-.001,z-h),
                   (r+depth,z-h+.002),(r+depth,z+h-.002),
                   (r+depth-.001,z+h),(r-.004,z+h)],40,center.x,center.y,material)


def stay(materials):
    p = Hardware()
    p.part("Grade fitted anchor plate")
    normal = Vector((-.18385,.0607,1.)).normalized()
    p.spindle(FOOT, normal, [(-.016,.11),(.004,.11),(.009,.106),
              (.009,.079),(.012,.075),(.012,.048),(.021,.041)],1,40)
    for i in range(4):
        x,y = .089*cos(i*pi/2+.45),.089*sin(i*pi/2+.45)
        base = FOOT + Vector((x,y,.18385*x-.0607*y))
        p.spindle(base,normal,[(.007,.009),(.012,.009),(.014,.007)],2,6)

    p.part("Stay and crimp")
    tip = POLE + Vector((-.194,0,MOUNT))
    line = tip-FOOT
    p.spindle(FOOT,line,[(.019,.0115),(line.length+.006,.0115)],0,14)
    p.spindle(FOOT,line,[(.014,.029),(.052,.029),(.062,.023)],2,8)
    p.spindle(FOOT,line,[(.306,.014),(.317,.017),(.376,.017),(.38,.014)],1)
    p.part("Protective boot and rolled lips")
    p.spindle(FOOT,line,[(.044,.034),(.048,.039),(.058,.041),(.066,.041),
              (.073,.038),(.282,.038),(.289,.041),(.300,.041),(.306,.037),
              (.314,.023),(.321,.021)],3,24)
    p.part("Pole strap and clevis")
    p.wrap(POLE,MOUNT,.065,.009,1)
    p.spindle(POLE+Vector((0,0,MOUNT)),(-1,0,0),
              [(.145,.028),(.16,.028),(.169,.022),(.195,.022),(.204,.019)],1)
    p.spindle(tip,(0,1,0),[(-.034,.014),(-.031,.017),(.031,.017),(.034,.014)],2,8)
    obj = p.build("Stay",materials,"AG03 • +X uphill, foot offset from low proxy. No slope transform.",
                  (0,0,0))
    obj["proxy_m"] = [.17,1.75]
    obj["foot_offset_m"] = list(FOOT)
    obj["shaft_offset_m"] = list(POLE)
    obj["grade_uv"] = [.18385,-.0607]
    obj["mount_above_pole_m"] = MOUNT


def bands(materials):
    p = Hardware()
    origin = Vector((0,0,0))
    for i,h in enumerate((1.49,1.68,1.89)):
        p.part("Band "+str(i+1))
        p.wrap(origin,h,.021,.005,1)
        r = .165 - .006*h/1.15
        # Curved metal tags and a faded orange field. No invented lettering.
        def tag(a,b,z,w,thick,slot):
            rings = []
            for j in range(13):
                t = a+(b-a)*j/12
                rings.append([(sin(t)*d,-cos(t)*d,z+dz) for d,dz in
                              ((r+.002,-w),(r+.002,w),(r+thick,w),(r+thick,-w))])
            p.loft(rings,slot)
        tag(-.52,.52,h,.025,.009,2)
        if i == 1:
            tag(-.32,.19,h,.019,.0105,3)
        for t in (-.418,.418):
            axis = Vector((sin(t),-cos(t),0))
            p.spindle(Vector((0,0,h)),axis,[(r+.007,.0055),(r+.011,.0055),(r+.013,.004)],1,10)

    p.part("Hanging loop")
    # Left side in the reference viewed from George. Push the ends into
    # the back of the pole. The narrow cable follows a slack oval in XZ.
    path = [Vector((-.137,.055,1.176)),Vector((-.194,.055,1.15))]
    for i in range(25):
        a = pi/2+1.68*pi*i/24
        path.append(Vector((-.237+.111*cos(a),.055,.954+.183*sin(a))))
    path.extend([Vector((-.165,.055,1.106)),Vector((-.137,.055,1.124))])
    rings = []
    for i,point in enumerate(path):
        tangent = (path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
        u = Vector((0,1,0))
        v = tangent.cross(u)
        rings.append([tuple(point+.008*(u*cos(j*pi/5)+v*sin(j*pi/5))) for j in range(10)])
    p.loft(rings,0)
    p.spindle(Vector((0,.055,1.15)),(-1,0,0),[(.137,.034),(.16,.034),(.17,.028)],1)
    p.spindle(Vector((0,.055,1.15)),(-1,0,0),[(.164,.012),(.18,.012)],2,6)
    obj = p.build("Bands",materials,"AG03 • grade datum on shaft axis. Tags toward -Y.",
                  POLE)
    obj["pole_z_scale"] = 1.15


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    cable = metal("Cable",(.018,.019,.020),.47,.32)
    iron = metal("Iron",(.102,.097,.083),.55,.58)
    zinc = metal("Zinc",(.39,.407,.395),.435,.51)
    boot = metal("Boot",(.063,.044,.031),.65,.15)
    amber = metal("Amber",(.53,.183,.038),.58,.16)
    stay([cable,iron,zinc,boot])
    bands([cable,iron,zinc,amber])
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (.27,0,1.85)
            view.region_3d.view_distance = 5.85
            view.region_3d.view_rotation = Vector((-.28,1,-.1)).to_track_quat("-Z","Y")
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
