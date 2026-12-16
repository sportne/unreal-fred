"""U09, a single editable curb hydrant. Seed an absent library only.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/hydrant.py -- --seed

Original geometry. C01 (owner, received December 12 2026, capture date
unknown) guides paint and proportions. The older Poezy Picker's Supply
photograph (2014 upload path) supports chain routing, flange and cap shapes.
Both are private visual guides only. Lower foot and all dimensions estimated.
"""
from math import pi, cos, sin, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / "Art/Library/Streetscape/Hydrant.blend"
NAME = "SM_Fred_Hydrant"
SILVER, GREEN, RED, STEEL, SEAM = range(5)
PALETTE = [
    ("Silver",(.49,.535,.58),.42,.45),
    ("Green",(.021,.116,.087),.39,.22),
    ("Red",(.50,.023,.024),.36,.18),
    ("Steel",(.24,.232,.204),.39,.68),
    ("Gasket",(.016,.019,.022),.61,.03),
]


def material(name, rgb, rough, metal):
    mat = bpy.data.materials.new("M_Fred_Hydrant"+name)
    mat.diffuse_color = (*rgb,1)
    mat.use_nodes = True
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Base Color"].default_value = (*rgb,1)
    pins["Roughness"].default_value = rough
    pins["Metallic"].default_value = metal
    return mat


def barrel(p):
    p.part("Barrel and foot")
    p.turn([(.15,0),(.15,.026),(.147,.032),(.141,.035),(.122,.036),
            (.117,.041),(.113,.052),(.112,.28),(.115,.296),(.122,.3),
            (.123,.31),(.121,.317),(.112,.32),(.109,.333),(.109,.435),
            (.112,.457),(.115,.476),(.115,.636),(.112,.648),(.111,.697),
            (.115,.707),(.144,.708),(.153,.714),(.153,.722)],48)
    p.turn([(.152,.721),(.152,.726)],48,slot=SEAM)
    p.part("Bolted green flange")
    p.turn([(.151,.725),(.158,.727),(.162,.732),(.162,.75),
            (.159,.755),(.153,.758),(.118,.758),(.108,.765)],48,slot=GREEN)
    for i in range(8):
        a = (i+.5)*pi/4
        x,y = .136*cos(a), .136*sin(a)
        p.turn([(.011,.686),(.011,.707),(.01,.709)],6,x,y)
        p.turn([(.007,.681),(.007,.688)],10,x,y)
        p.turn([(.014,.757),(.014,.761),(.012,.764)],12,x,y,GREEN)
        p.turn([(.011,.762),(.011,.772),(.009,.774)],6,x,y,GREEN)

    p.part("Fluted bonnet")
    rib = (1,.68,.10,0,0,0,.10,.68)
    loops = []
    for radius,z,relief in [
            (.11,.756,0),(.108,.765,.003),(.107,.779,.006),(.106,.808,.006),
            (.103,.826,.006),(.097,.843,.006),(.088,.860,.006),
            (.074,.877,.005),(.058,.888,.003),(.045,.894,0),(.042,.897,0)]:
        loops.append([((radius+relief*rib[i%8])*cos(i*pi/48),
                       (radius+relief*rib[i%8])*sin(i*pi/48),z) for i in range(96)])
    p.loft(loops,GREEN)
    p.turn([(.041,.895),(.045,.898),(.045,.903),(.041,.907),(.028,.909),
            (.025,.914)],32,slot=GREEN)
    p.turn([(.022,.912),(.022,.937),(.019,.94)],5,slot=GREEN)


def outlet(p, direction, front):
    axis = Vector(direction)
    up = Vector((0,0,1))
    right = up.cross(axis)
    origin = Vector((0,0,.555))

    def turn(profile, slot=SILVER, n=32):
        p.loft([[origin+axis*d+right*(r*cos(a))+up*(r*sin(a))
                 for a in ((2*i+1)*pi/n for i in range(n))]
                for d,r in profile],slot)

    if front:
        turn([(.025,.112),(.052,.118),(.099,.118),(.116,.115),
              (.128,.109),(.138,.106),(.144,.102)])
        turn([(.142,.098),(.149,.098)],SEAM)
        turn([(.147,.096),(.151,.099),(.162,.099),(.18,.096),
              (.193,.088),(.198,.078),(.201,.053),(.204,.046),
              (.21,.042),(.212,.031)],RED)
        turn([(.21,.025),(.24,.025),(.244,.021)],RED,5)
        stem, width, color = .209,.041,RED
    else:
        turn([(.07,.089),(.105,.083),(.12,.076),(.133,.072),(.145,.072),(.15,.068)])
        turn([(.149,.067),(.157,.067)],SEAM)
        turn([(.155,.066),(.161,.067),(.189,.061),(.195,.057),(.197,.043),
              (.204,.039),(.21,.038),(.215,.035),(.216,.026)])
        turn([(.214,.022),(.247,.022),(.25,.019)],SILVER,5)
        stem, width, color = .205,.034,SILVER
    # Flat keeper below each cap.
    p.loft([[origin + axis*(stem+s*.005) + right*(t*w) + up*z
             for s,t in ((1,1),(-1,1),(-1,-1),(1,-1))]
            for z,w in [(-.102,.006),(-.098,.009),(-.071,.012),(-.027,width*.53)]],color)


def link(p,center,long,short,a,b,thickness):
    # Closed oval of round wire. Neighbouring links lie in alternate planes.
    loops = []
    for j in range(12):
        angle = j*pi/6
        c,s = cos(angle),sin(angle)
        offset = long*a*c + short*b*s
        normal = (long*b*c + short*a*s).normalized()
        side = short.cross(long).normalized()
        loops.append([center+offset+thickness*(normal*cos(t)+side*sin(t))
                      for t in (i*pi/3 for i in range(6))])
    base = len(p.xyz)
    p.loft(loops, STEEL, caps=False)
    end = len(p.xyz)-6
    for i in range(6):
        j = (i+1)%6
        p.faces.append((end+i,end+j,base+j,base+i))
        p.slots.append(STEEL)


def chain(p, knots, cross):
    # Interpolate evenly by arc length to keep each link the same size.
    a,b,c,d = map(Vector,knots)
    def curve(t):
        return a*(1-t)**3 + 3*b*t*(1-t)**2 + 3*c*t*t*(1-t) + d*t**3
    points = [curve(i/128) for i in range(129)]
    lengths = [0.]
    for start,end in zip(points,points[1:]):
        lengths.append(lengths[-1]+(end-start).length)
    count = round(lengths[-1]/.021)
    pitch = lengths[-1]/count
    for i in range(count):
        distance = (i+.5)*pitch
        j = next(k for k,v in enumerate(lengths) if v>distance)
        t = (j-1+(distance-lengths[j-1])/(lengths[j]-lengths[j-1]))/128
        along = (curve(t+.005)-curve(t-.005)).normalized()
        across = along.cross(Vector(cross)).normalized()
        if i%2:
            across = along.cross(across)
        link(p,curve(t),along,across,pitch*.62,.0085,.00245)


def build():
    p = Casting()
    barrel(p)
    p.part("Red street cap")
    outlet(p,(0,-1,0),True)
    for side in (1,-1):
        p.part("Right fitting" if side==1 else "Left fitting")
        outlet(p,(side,0,0),False)
    p.part("Chain eyes")
    for x,y,z in [(.11,0,.317),(-.11,0,.317),(0,-.116,.312)]:
        radial = Vector((x,y,0)).normalized()
        link(p,Vector((x,y,z)),Vector((0,0,1)),radial,.016,.014,.004)
    p.part("Side chains")
    for side in (1,-1):
        chain(p,[(side*.205,0,.454),(side*.205,0,.389),
                 (side*.194,-.005,.317),(side*.124,0,.316)],(0,1,0))
    p.part("Street chain")
    chain(p,[(0,-.209,.454),(0,-.217,.241),
             (.01,-.16,.197),(0,-.13,.308)],(1,0,0))
    return p


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    p = build()
    mesh = bpy.data.meshes.new(NAME)
    mesh.from_pydata(p.xyz, [], p.faces)
    for values in PALETTE:
        mesh.materials.append(material(*values))
    mesh.polygons.foreach_set("material_index",p.slots)
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=radians(39))
    mesh.update()
    assert not mesh.validate()
    ob = bpy.data.objects.new(NAME,mesh)
    bpy.context.scene.collection.objects.link(ob)
    stops = [*p.groups.values(),len(p.xyz)]
    for i,name in enumerate(p.groups):
        ob.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])),1,"REPLACE")
    ob["fred_id"] = "U09"
    ob["fred_collision"] = "complex"
    ob.asset_mark()
    ob.asset_data.author = "Fredericksburg"
    ob.asset_data.description = "U09 • 902 Caroline. Red cap toward the street, −Y. Set base at pavement."
    for tag in ("Streetscape","Utilities","U09"):
        ob.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,0,.47)
            view.region_3d.view_distance = 1.85
            view.region_3d.view_rotation = Vector((-.51,1,-.3)).to_track_quat("-Z","Y")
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
