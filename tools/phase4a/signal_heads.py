"""S04 • Blender 5.2 background mode with -- --seed once.

Original geometry. WP01/03/04, Famartin 24 July 2016 and Lakelyn R.
Wiley 2018, local visual guides only. All sizes and hidden fittings
estimated. Edit SignalHeads.blend directly after the first save.
"""
from math import cos, pi, sin, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signal_posts import ROOT, asset, enamel
from signal_arms import plate
from signs_mount import Mount

FILE = ROOT / "Art/Library/Streetscape/SignalHeads.blend"
STOPS = {"Red": .18, "Amber": -.20, "Green": -.58}


def visor(p, z):
    # Keep the sides deep across the intersecting approach. Ease back the
    # rolled lower edge for a view up toward the lens from street level.
    loops = []
    for i in range(49):
        t = 2*i/48 - 1
        angle = 179*t
        a = radians(angle)
        u = max(0., min(1., (abs(angle)-129)/45))
        lip = .618 - .044*(1-cos(pi*u))
        section = [(.391,.173),(.408,.173),(.415,.170),(lip-.008,.170),
                   (lip-.002,.171),(lip,.169),(lip,.165),(lip-.003,.163),
                   (.415,.163),(.393,.165)]
        loops.append([(r*sin(a), -d, z+r*cos(a)) for d,r in section])
    p.loft(loops)


def box(p, key, z, slot):
    p.part(key + " • case")
    plate(p,0,z,.358,.378,.017,
          [(-.360,.004),(-.354,0),(-.313,0),(-.223,.012),
           (-.209,.019),(-.201,.034),(-.197,.048)])
    plate(p,0,z,.364,.372,.015,[(-.376,.003),(-.372,0),(-.359,0),(-.357,.003)],1)
    p.part(key + " • hinge barrels and catches")
    for sign in (-1,1):
        at = z+sign*.133
        plate(p,-.177,at,.035,.039,.004,[(-.369,.002),(-.365,0),(-.339,0)])
        p.turn([(.009,at-.024),(.012,at-.021),(.012,at+.021),
                (.009,at+.024)],14,-.192,-.357,1)
        plate(p,.179,at,.032,.044,.005,[(-.375,.003),(-.372,0),(-.338,0)])
        p.pin(.184,at,[(-.383,.007),(-.381,.009),(-.374,.009)],6,1)
    p.part(key + " • bezel")
    p.pin(0,z,[(-.401,.165),(-.396,.175),(-.382,.177),(-.374,.181)],48,0)
    p.pin(0,z,[(-.406,.154),(-.403,.161),(-.398,.163)],48,1)
    p.part(key + " • cutaway visor")
    visor(p,z)
    p.part(key + " • dark lens")
    p.pin(0,z,[(-.419,.040),(-.418,.072),(-.415,.108),(-.411,.142),
               (-.409,.150),(-.404,.152)],48,slot)


def bracket(p):
    # The single lug seats into the arm at any of the three proposed
    # stations. Two tabs at the ends tie the housings to the vertical tube.
    p.part("Swivel and mast shoe")
    plate(p,0,0,.126,.246,.019,
          [(-.134,.014),(-.121,0),(-.082,0),(-.067,.010)])
    p.pin(0,0,[(-.145,.049),(-.122,.057),(-.088,.057),(-.039,.045)],24,0)
    for z in (-.091,.091):
        p.pin(0,z,[(-.071,.019),(-.060,.019),(-.058,.016)],16,1)
        p.pin(0,z,[(-.059,.014),(-.043,.014),(-.041,.012)],6,0)
    p.part("Rear spine")
    p.turn([(.022,-.814),(.029,-.804),(.029,.407),(.024,.415)],20,0,-.149)
    for z in STOPS.values():
        plate(p,0,z,.107,.128,.012,[(-.211,0),(-.181,0),(-.158,.017)])
    p.part("Yoke shoes")
    for side in (-1,1):
        h = -.2+.591*side
        plate(p,0,h,.081,.054,.009,[(-.301,.006),(-.285,0),
                                    (-.143,0),(-.124,.009)])
        p.turn([(.036,h-.033),(.040,h-.027),(.040,h+.027),
                (.036,h+.033)],24,0,-.274,1)


def head():
    p = Mount()
    bracket(p)
    for i,(key,z) in enumerate(STOPS.items()):
        box(p,key,z,i+2)
    palette = [enamel("Case",(.012,.015,.019),.42,.19),
               enamel("Rim",(.029,.035,.042),.335,.32),
               enamel("RedGlass",(.077,.006,.006),.26,.07),
               enamel("AmberGlass",(.077,.036,.005),.26,.07),
               enamel("GreenGlass",(.003,.055,.037),.26,.07)]
    ob = asset(p,"SignalHead","WP01 • arm axis pivot. Fit one lit lens at its offset.",
               palette,0,"S04","none")
    for key,z in STOPS.items():
        ob[key.lower()+"_offset_m"] = [0.,-.410,z]
    return ob


def light(name, rgb, intensity):
    mat = enamel(name,rgb,.29,.03)
    mat["fred_emission"] = intensity
    pins = mat.node_tree.nodes["Principled BSDF"].inputs
    pins["Emission Color"].default_value = (*rgb,1)
    pins["Emission Strength"].default_value = intensity
    return mat


def lit(key, rgb):
    p = Mount()
    p.part("Prismatic diffuser")
    # The lens fits over the dark glass. The concentric facets share a
    # single shell and the light falls off at the retaining ring.
    profile = [(-.017,.032),(-.016,.062),(-.0165,.065),(-.015,.084),
               (-.0155,.087),(-.013,.108),(-.0135,.111),(-.011,.127),
               (-.0115,.130),(-.008,.140),(-.006,.146),(-.003,.149),
               (.002,.149)]
    p.pin(0,0,profile,56,0)
    for i in (1,3,5,7,9,10,11):
        p.slots[1+i*56:1+(i+1)*56] = [1]*56
    palette = [light(key+"Light",rgb,3.6),light(key+"Edge",rgb,1.45)]
    ob = asset(p,"Signal"+key,"WP01 • "+key+" insert. See head_offset_m.",
               palette,0,"S04","none")
    ob["head_offset_m"] = [0.,-.410,STOPS[key]]
    ob.location = ob["head_offset_m"]
    if key == "Amber":
        # Kept for manual alternate studies, excluded from the transfer.
        ob.asset_clear()
        ob.hide_render = True
        ob.hide_set(True)
    return ob


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    head()
    lit("Green",(.003,.53,.215))
    red = lit("Red",(.92,.004,.014))
    red.location.x = .60
    bpy.context.view_layer.update()
    lit("Amber",(.97,.355,.008))
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (.16,-.33,-.2)
            view.region_3d.view_distance = 2.2
            view.region_3d.view_rotation = Vector((-.45,1,.25)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Use -- --seed in Blender background mode only")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
