"""Seed the L02 roadway light set only if the editable scene is absent.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/roadway.py -- --seed

Original geometry. WP06 (Famartin 2016, Wiley 2018), WC08 (Crown Jewelers,
undated), GP03/18 (DHR 2017, Farragutful 2021, DHR 2022), AG06 (owner,
December 2026 receipt) are private visual guides only. All sizes estimated.
"""
from math import sin, cos, pi, atan2, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / "Art/Library/Streetscape/Roadway.blend"


def paint(name, rgb, rough, metal, glow=0):
    m = bpy.data.materials.new("M_Fred_Roadway" + name)
    m.diffuse_color = (*rgb, 1)
    m.use_nodes = True
    pins = m.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = (*rgb, 1)
    pins["Roughness"].default_value = rough
    pins["Metallic"].default_value = metal
    if glow:
        m["fred_emission"] = glow
        pins["Emission Color"].default_value = (*rgb, 1)
        pins["Emission Strength"].default_value = glow
    return m


class Lamp(Casting):
    def build(self, name, description, at, palette, collision="none"):
        mesh = bpy.data.meshes.new("SM_Fred_" + name)
        mesh.from_pydata(self.xyz, [], self.faces)
        for mat in palette:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(38))
        mesh.update()
        assert not mesh.validate()
        ob = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(ob)
        stops = [*self.groups.values(), len(self.xyz)]
        for i, name in enumerate(self.groups):
            ob.vertex_groups.new(name=name).add(list(range(stops[i], stops[i+1])), 1, "REPLACE")
        ob.location = at
        ob["fred_collision"] = collision
        ob.asset_mark()
        ob.asset_data.description = description
        ob.asset_data.author = "Fredericksburg"
        for tag in ("Streetscape", "Lighting", "L02"):
            ob.asset_data.tags.new(tag)
        return ob

    def sweep(self, path, slot=0, n=20):
        # Centreline distance toward the road, elevation, radius.
        loops = []
        for i, (d,z,r) in enumerate(path):
            a, b = path[max(i-1,0)], path[min(i+1,len(path)-1)]
            theta = atan2(b[1]-a[1], b[0]-a[0])
            loops.append([(r*cos(t), -d+r*sin(t)*sin(theta), z+r*sin(t)*cos(theta))
                          for t in (2*pi*j/n for j in range(n))])
        self.loft(loops, slot)


def pole(plain, palette):
    p = Lamp()
    p.part("Foot")
    if plain:
        p.square([(.268,0),(.268,.094),(.253,.11)],1)
        p.turn([(.233,.107),(.233,.132),(.222,.139),(.170,.14),
                (.163,.169),(.1601,.199)],32)
        base, start, top, end, mount = .16, .198, .082, 8.91, 8.05
    else:
        p.turn([(.17,0),(.17,.018),(.166,.026),(.146,.033),(.127,.035),
                (.109,.055),(.107,.082),(.115,.089),(.115,.099),
                (.11,.105),(.098,.109),(.0961,.135)])
        base, start, top, end, mount = .096,.134,.047,7.61,7.05
    p.part("Anchor bolts")
    r = .142 if plain else .097
    z = .139 if plain else .034
    for x in (-r,r):
        for y in (-r,r):
            p.turn([(.017,z-.005),(.017,z+.004),(.014,z+.006)],16,x,y)
            p.turn([(.013,z+.005),(.013,z+.02),(.011,z+.022)],6,x,y)
    p.part("Taper")
    p.turn([(base,start),(top,end)])
    p.part("Cap" if plain else "Spear finial")
    if plain:
        p.turn([(.081,8.905),(.085,8.912),(.085,8.945),(.08,8.95)])
    else:
        p.turn([(.046,7.608),(.061,7.615),(.061,7.656),(.057,7.666),
                (.034,7.675),(.026,7.69),(.026,7.725),(.037,7.732),
                (.037,7.744),(.03,7.748)])
        p.turn([(.032,7.74),(.041,7.753),(.003,7.85)],8)
    name = "RoadwayPostPlain" if plain else "RoadwayPost"
    desc = "Flat top on a concrete plinth, George" if plain else "William finial pole"
    ob = p.build(name, desc + " • see arm_offset_m", (1.7 if plain else 0,0,0), palette, "complex")
    ob["arm_offset_m"] = [0, -.090 if plain else -.052, mount]


def arm(lane, palette):
    p = Lamp()
    p.part("Mounting plate")
    # Recess the back of the narrow plate into round host poles.
    p.loft([[(x*w,-d,z) for x,d in [(-1,-.014),(-1,.019),(1,.019),(1,-.014)]]
            for w,z in [(.025,-.131),(.035,-.12),(.035,.12),(.025,.131)]],1)
    for z in (-.098,.098):
        p.sweep([(.016,z,.014),(.028,z,.014),(.031,z,.012)],0,6)
    p.part("Sleeve")
    p.sweep([(.002,0,.062),(.044,.019,.062),(.055,.024,.055),
             (.102,.045,.055),(.109,.048,.05)],1)
    p.part("Bent taper")
    rise, tail = (.40,1.02) if lane else (.74,1.44)
    if lane:
        path = [(.55,.245,.032),(.70,.32,.029),(.78,.357,.027),
                (.85,.382,.026),(.91,.394,.025),(.97,.4,.025)]
    else:
        path = [(.34,.172,.044),(1.085,.61,.029),(1.17,.66,.027),
                (1.23,.69,.026),(1.29,.715,.025),(1.35,.733,.025),(1.4,.739,.025)]
    p.sweep([(.061,.026,.049),(.12,.053,.048),*path,(tail+.03,rise,.025)])
    p.sweep([(tail-.026,rise,.029),(tail-.02,rise,.034),
             (tail+.037,rise,.034),(tail+.05,rise,.03)],1)

    # The broad nose is slightly deeper than the slipfitter end.
    length = .62 if lane else .80
    def hood(steps, slot):
        p.loft([[(w*cos(t), -tail-length*f, rise+z+h*sin(t))
                 for t in (j*pi/16 for j in range(32))] for f,w,h,z in steps],slot)

    p.part("Aluminium housing")
    hood([(0,.052,.041,0),(.055,.091,.059,.007),(.17,.111,.070,.009),
          (.31,.133,.08,.016),(.51,.163,.089,.026),(.67,.176,.093,.036),
          (.80,.166,.088,.043),(.9,.137,.072,.046),(.967,.09,.047,.045),
          (.994,.043,.024,.045),(1,.012,.008,.045)],0)
    p.part("Dusk sensor")
    y = -tail-length*.221
    p.turn([(.043,rise+.065),(.043,rise+.085),(.038,rise+.091),
            (.034,rise+.093),(.034,rise+.132),(.029,rise+.137)],20,0,y,1)

    # Section loops around the oval door, gasket and prismatic diffuser.
    def oval(steps, slot, ribs=False):
        n = 96 if ribs else 40
        loops = []
        for size,z in steps:
            loop = []
            for j in range(n):
                t = 2*pi*j/n
                factor = size * (1.006 if ribs and j%2 else 1)
                u = .335*length*cos(t)*factor
                loop.append((-.171*sin(t)*factor, -tail-.646*length+u, rise+z-.157*u))
            loops.append(loop)
        p.loft(loops,slot)

    p.part("Door rim")
    oval([(.911,-.068),(.974,-.059),(.986,-.049),(.958,-.04),(.94,-.034)],1)
    oval([(.97,-.045),(1,-.037),(1.008,-.018),(.964,.008),(.94,.029)],0)
    p.part("Refractor")
    depth = .069 if lane else .149
    oval([(r,-.061-depth*h) for r,h in [(.09,1),(.32,.966),(.58,.842),
          (.739,.666),(.836,.46),(.872,.32),(.888,.13),(.888,0)]],2,True)
    name = "LaneArm" if lane else "RoadwayArm"
    at = (-1.7,0,5.5) if lane else (0,-.052,7.05)
    desc = "George lane shallow lens" if lane else "William swept arm and drop lens"
    p.build(name, desc + " • pivot on pole surface, projects toward -Y", at, palette)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    black = paint("Black",(.018,.022,.028),.405,.27)
    silver = paint("Enamel",(.43,.49,.53),.36,.41)
    lens = paint("Lens",(.54,.55,.495),.235,.12,.065)
    steel = paint("Steel",(.083,.098,.114),.425,.5)
    concrete = paint("Pad",(.38,.30,.22),.83,0)
    pole(False,[black])
    pole(True,[steel,concrete])
    arm(False,[silver,black,lens])
    arm(True,[silver,black,lens])
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,-1,4.5)
            view.region_3d.view_distance = 14
            view.region_3d.view_rotation = Vector((-.81,1,-.13)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
