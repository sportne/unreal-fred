"""Seed U11 once in Blender 5.2 background mode with -- --seed.

G07, AG03, AG05. Owner George and church views received December 2026
(capture dates unknown), Apartment List 900 Caroline listing undated.
Private local visual guides only. All geometry, material and grain original.
Dimensions, profile and fittings estimated. Edit Timber.blend after seeding.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT
from timber_grain import write_png

FILE = ROOT / "Art/Library/Streetscape/Timber.blend"
MAP = FILE.with_name("T_Fred_Timber.png")
ARM = 9.80
Y = -.149
PIN = (1.18, Y, .065)


def finish(name, color, roughness, metal=0.):
    mat = bpy.data.materials.new("M_Fred_Timber" + name)
    mat.diffuse_color = (*color, 1.)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = mat.diffuse_color
    pins["Roughness"].default_value = roughness
    pins["Metallic"].default_value = metal
    if name == "Grain":
        mat["fred_texture"] = MAP.relative_to(ROOT).as_posix()
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(MAP))
        tex.image.filepath = "//" + MAP.name
        tex.location = (-560, 340)
        mat.node_tree.links.new(tex.outputs["Color"], pins["Base Color"])
    return mat


class Timber(Casting):
    def build(self, name, palette, loc, desc, collision="none"):
        mesh = bpy.data.meshes.new("SM_Fred_Timber"+name)
        mesh.from_pydata(self.xyz, [], self.faces)
        for mat in palette:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(58 if name == "Insulator" else 37))
        mesh.update()
        assert not mesh.validate()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        ends = [*self.groups.values(), len(self.xyz)]
        for i, group in enumerate(self.groups):
            obj.vertex_groups.new(name=group).add(list(range(ends[i], ends[i+1])),1., "REPLACE")
        obj.location = loc
        obj["fred_collision"] = collision
        obj["fred_id"] = "U11"
        obj["reference"] = "G07 AG03 AG05"
        obj.asset_mark()
        obj.asset_data.description = desc
        obj.asset_data.author = "Fredericksburg"
        for tag in ("Streetscape", "Utilities", "U11"):
            obj.asset_data.tags.new(tag)
        return obj


def unwrap(obj, circum, longitudinal, cap):
    # First loft is the timber. Give each side of the seam a distinct U.
    uv = obj.data.uv_layers.new(name="Grain")
    n = len(circum)-1
    for face in obj.data.polygons:
        if face.material_index:
            continue
        for k in face.loop_indices:
            idx = obj.data.loops[k].vertex_index
            pt = obj.data.vertices[idx].co
            if len(face.vertices) == 4:
                i = idx % n
                if not i and face.vertices[0] % n == n-1:
                    i = n
                uv.data[k].uv = circum[i], longitudinal(pt)
            else:
                uv.data[k].uv = cap(pt)


def pole(grain):
    p = Timber()
    p.part("Weathered taper")
    n = 40
    loops = []
    for z in (-.09, .09, .38, 1.4, 2.5, 4., 5.5, 7., 8.5, ARM, 10.491, 10.5):
        ring = []
        for i in range(n):
            a = 2*pi*i/n
            r = (.165 - .006*z + .0012*cos(2*a+.14*z) + .001*sin(5*a-.21*z)
                 + .0007*cos(9*a+.3*z) - (.007 if z == 10.5 else 0))
            ring.append((r*cos(a),r*sin(a),z))
        loops.append(ring)
    p.loft(loops)
    obj = p.build("Pole",[grain],(0,0,0),"U11 • ground datum, 10.5 m exposed. Separate arm or L02.",
                  collision="complex")
    unwrap(obj, [i/n for i in range(n+1)], lambda pt:(pt.z+.12)/10.65,
           lambda pt:(.5+pt.x, .41+pt.y/10.65))
    obj["shaft_radius_at_grade_m"] = .165
    obj["shaft_radius_loss_per_m"] = .006
    obj["proxy_m"] = [.165, 2.2]
    obj["crossarm_offset_m"] = [0.,0.,ARM]
    obj["lane_arm_offset_m"] = [0.,-.132,5.5]


def crossarm(grain, steel):
    p = Timber()
    p.part("Chamfered beam")
    outline = [(-.05,-.059),(-.044,-.065),(.044,-.065),(.05,-.059),
               (.05,.059),(.044,.065),(-.044,.065),(-.05,.059)]
    p.loft([[(x,Y+a*k,b*k) for a,b in outline] for x,k in
            ((-1.32,.93),(-1.316,1.),(1.316,1.),(1.32,.93))])
    p.part("Through bolt and bearing plates")
    # Axis along -Y. A shallow overlap seats the arm in the irregular trunk.
    def bolt(profile,n=20):
        p.loft([[(r*cos(2*pi*i/n),-d,r*sin(2*pi*i/n)) for i in range(n)]
                for d,r in profile],1)
    bolt([(-.122,.012),(.236,.012),(.238,.010)])
    bolt([(-.119,.019),(-.115,.022),(-.108,.022)],6)
    bolt([(-.110,.037),(-.094,.037)])
    bolt([(.197,.039),(.206,.039),(.208,.036)])
    bolt([(.207,.020),(.210,.023),(.226,.023),(.228,.020)],6)
    obj = p.build("Crossarm",[grain,steel],(0,0,ARM),
                  "U11 • pivot on shaft axis. Fit insulators using pin offsets.")
    unwrap(obj,[.2 + x for x in (0,.0085,.0965,.105,.223,.2315,.3195,.328,.446)],
           lambda pt:.48+pt.x/10.65, lambda pt:(.61+pt.y,.24+pt.z/10.65))
    obj["pin_right_m"] = list(PIN)
    obj["pin_left_m"] = [-PIN[0],Y,PIN[2]]


def insulator(steel, porcelain):
    p = Timber()
    p.part("Pin and collar")
    p.turn([(.037,-.003),(.037,.008),(.034,.011),(.023,.011),(.021,.021),
            (.014,.026),(.014,.078),(.022,.082),(.022,.099)],24)
    p.part("Glazed skirts")
    p.turn([(.036,.081),(.053,.076),(.068,.066),(.074,.066),(.076,.071),
            (.075,.079),(.065,.087),(.040,.102),(.038,.115),
            (.050,.113),(.064,.105),(.069,.107),(.069,.116),
            (.063,.123),(.038,.136),(.037,.148),(.048,.146),
            (.056,.141),(.061,.143),(.061,.151),(.052,.160),
            (.037,.168),(.036,.181),(.045,.188),(.046,.197),
            (.044,.202),(.034,.206),(.031,.213),(.033,.219),
            (.042,.223),(.044,.231),(.042,.240),(.034,.246),(.022,.249)],24,slot=1)
    obj = p.build("Insulator",[steel,porcelain],(PIN[0],Y,ARM+PIN[2]),
                  "U11 • seat on top of beam. Cable groove 0.213 m above seat.")
    obj["groove_z_m"] = .213
    obj["groove_radius_m"] = .031
    # Assemble the second seat for the Blender view. Export one pin asset.
    other = obj.copy()
    other.asset_clear()
    other.name = "Left pin preview"
    other.location.x = -PIN[0]
    bpy.context.scene.collection.objects.link(other)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    write_png(MAP)
    grain = finish("Grain",(.123,.092,.055),.86)
    steel = finish("Iron",(.13,.138,.141),.50,.64)
    porcelain = finish("Glaze",(.037,.060,.058),.235)
    pole(grain)
    crossarm(grain,steel)
    insulator(steel,porcelain)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,0,5.25)
            view.region_3d.view_distance = 16
            view.region_3d.view_rotation = Vector((-.38,1,-.1)).to_track_quat("-Z","Y")
            view.shading.color_type = "TEXTURE"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    for file in (FILE, MAP):
        if file.exists():
            raise FileExistsError(f"Preserving editable source at {file}")
    FILE.parent.mkdir(parents=True, exist_ok=True)
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True, relative_remap=False)
