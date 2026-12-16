"""S02 • one-time seed. Use Blender 5.2 background mode with -- --seed.

Original geometry based on WP01/03/04, Famartin (2016) and Lakelyn R.
Wiley (2018), for private visual comparison only. Hidden joints, dimensions
and heights are estimates. Edit SignalArms.blend directly after first save.
"""
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signal_posts import ROOT, asset, enamel
from signs_mount import Mount

FILE = ROOT / "Art/Library/Streetscape/SignalArms.blend"


def radius(station):
    return .099 - .005*station


def plate(p, x, z, w, h, bevel, profile, slot=0):
    # Chamfered plate, stacked in increasing Y.
    p.loft([[(x+sx*(w/2-dx-inset), y, z+sz*(h/2-dz-inset))
             for sx, sz in [(1,-1),(-1,-1),(-1,1),(1,1)]
             for dx, dz in ([(0,bevel),(bevel,0)] if sx*sz < 0
                            else [(bevel,0),(0,bevel)])]
            for y, inset in profile], slot)


def arm(palette):
    p = Mount()
    p.part("Pole saddle")
    # The saddle follows the taper on the 113 mm radius shaft at 5.95 m.
    p.turn([(.111,-.206),(.122,-.203),(.128,-.196),(.125,.196),
            (.119,.203),(.109,.206)],40)
    plate(p,0,0,.267,.424,.024,
          [(-.166,.003),(-.161,0),(-.061,0),(-.049,.012)])
    p.part("Flange joint")
    plate(p,0,0,.264,.422,.023,[(-.174,0),(-.165,0)],1)
    plate(p,0,0,.267,.424,.024,
          [(-.212,.004),(-.208,0),(-.178,0),(-.173,.004)])
    p.part("Anchor hardware")
    for x in (-.091,.091):
        for z in (-.162,.162):
            p.pin(x,z,[(-.220,.024),(-.218,.026),(-.211,.026)],20,1)
            p.pin(x,z,[(-.245,.017),(-.242,.021),(-.219,.021)],6,0)
            p.pin(x,z,[(-.253,.009),(-.251,.011),(-.244,.011)],12,1)
    p.part("Welded socket")
    p.pin(0,0,[(-.305,.097),(-.298,.104),(-.259,.106),
               (-.235,.111),(-.219,.125),(-.210,.127)],36,0)
    p.part("Tapered arm")
    p.pin(0,0,[(-s,radius(s)) for s in (10.376,.290)],36,0)
    p.part("End cap")
    p.pin(0,0,[(-10.4,.038),(-10.397,.046),(-10.391,.051),
               (-10.369,.051),(-10.365,.047)],36,0)
    ob = asset(p,"SignalArm","WP01 • -Y from mast axis, z +5.95 m. See taper.",
               palette[:2],0,"S02","none")
    ob["arm_length_m"] = 10.4
    ob["arm_radius_at_axis_m"] = radius(0)
    ob["arm_radius_loss_per_m"] = .005
    ob["post_offset_m"] = [0.,0.,5.95]


def collar(p, x, r):
    # Local +X toward the pole. Turn an actual strap with a small seat
    # into the arm to accommodate its subtly conical profile.
    if r is not None:
        start = len(p.xyz)
        p.strap(r,0,.022,32,0,taper=-.005)
        for i in range(start,len(p.xyz)):
            u,v,w = p.xyz[i]
            p.xyz[i] = x+w,u,v
    else:
        # A direct lug seats into the tube where other signs require
        # narrower rail spacing or a different station on the taper.
        r = .044
    plate(p,x,0,.046,.067,.007,
          [(-.158,.005),(-.150,0),(-r-.006,0),(-r+.006,.008)])
    plate(p,x,0,.051,.116,.007,
          [(-.1703,.002),(-.168,0),(-.154,0),(-.151,.002)],1)
    for z in (-.044,.044):
        p.pin(x,z,[(-.154,.008),(-.149,.008),(-.148,.007)],12,1)
        p.pin(x,z,[(-.149,.006),(-.144,.006),(-.143,.005)],6,0)


def backing(p):
    # Existing double-sided blades remain unedited. A fitted metal back
    # hides the reverse legend under the rails of this overhead fitting.
    p.part("Blank overhead backing")
    p.loft([[(sx*.7335+r*cos(t), y, sz*.1995-r*sin(t))
             for k,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
             for t in (pi/2*(k+j/4) for j in range(5))]
            for y,r in [(-.1952,.028),(-.1927,.028),(-.192,.0273)]],1)
    for x in (-.24,.24):
        p.part(f"Rail {x:+.2f}")
        section = [(-.019,-.1923),(.019,-.1923),(.019,-.191),(.014,-.188),
                   (.014,-.172),(.012,-.170),(-.012,-.170),(-.014,-.172),
                   (-.014,-.188),(-.019,-.191)]
        p.loft([[(x+u,y,z) for u,y in section] for z in (-.2285,.2285)],1)
        for z in (-.1925,.1925):
            p.pin(x,z,[(-.1703,.009),(-.169,.009),(-.168,.008)])
            p.pin(x,z,[(-.1682,.007),(-.164,.007),(-.163,.006)],6)


def mount(street, palette):
    p = Mount()
    station = 7.30 if street else 3.29
    for x in (-.24,.24):
        p.part(f"Band and standoff {x:+.2f}")
        collar(p,x,radius(station-x))
    if street:
        backing(p)
    name = "SignalSignMount" if street else "SignalSignClamp"
    desc = "Overhead N01 backing and rails" if street else "Standalone N03 standoffs"
    ob = asset(p,name,desc+" • pivot on arm. +X toward mast.",palette,
               1.3 if street else 2.75,"S02","none")
    ob["arm_station_m"] = station
    ob["plate_offset_m"] = [0.,-.198,0.]
    ob["rail_x_m"] = [-.24,.24]


def splice(palette):
    p = Mount()
    for x in (-.24,.24):
        p.part(f"Splice {x:+.2f}")
        # Reuse the two existing bolt heads on the adjoining rails.
        plate(p,x,0,.024,.114,.004,
              [(-.1702,0),(-.1658,0),(-.165,.0008)],0)
    ob = asset(p,"SignalSignSplice","WP03 • splice centered on N01/N03 seam.",
               palette[:1],3.65,"S02","none")
    ob["mount_offset_m"] = [0.,0.,-.2285]


def stud(palette):
    p = Mount()
    p.part("Direct lug and rail shoe")
    collar(p,0,None)
    ob = asset(p,"SignalSignStud","One direct lug per rail • pivot on axis.",
               palette,4.3,"S02","none")
    ob["rail_y_m"] = -.170
    ob["plate_y_m"] = -.198


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    arm([enamel("ArmBlack",(.018,.022,.028),.405,.27),
         enamel("ArmSteel",(.066,.078,.093),.405,.52)])
    palette = [enamel("BandSteel",(.131,.151,.164),.39,.59),
               enamel("RailAlloy",(.35,.38,.39),.475,.6)]
    mount(True,palette)
    mount(False,palette)
    splice(palette)
    stud(palette)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (.65,-3.5,0)
            view.region_3d.view_distance = 12
            view.region_3d.view_rotation = Vector((.92,1,-.7)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Use -- --seed in Blender background mode only")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
