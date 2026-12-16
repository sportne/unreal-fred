"""S05 • Blender 5.2 -b --factory-startup -P this_file -- --seed once.

WC07, Crown Jewelers undated. CG01, Apartment List undated and June
2026 ARB packet. WP02, Lakelyn R. Wiley 2018. Local visual guides only.
Original models and pictograms. Assumed dimensions and hidden fittings.
Edit Walk.blend directly after initial save.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signal_posts import ROOT, asset, enamel
from signal_heads import light
from signs_mount import Mount

FILE = ROOT / "Art/Library/Streetscape/Walk.blend"
HAND = (
    "......##.......",
    "...##.##.##....",
    "...##.##.##....",
    "##.##.##.##....",
    "##.##.##.##....",
    "##.##.##.##....",
    "##.##.##.##..##",
    "##.##.##.##.###",
    "###########.###",
    "##############.",
    "##############.",
    "#############..",
    ".###########...",
    ".##########....",
    "..########.....",
    "..#######......",
    "...######......",
    "...######......",
    "...######......",
    "..########.....",
)
WALK = (
    ".......###.....",
    "......#####....",
    "......#####....",
    ".......###.....",
    ".....####......",
    "....######.....",
    "...#########...",
    "...##.###.###..",
    "...##.###...###",
    "..##.####....##",
    ".....####......",
    "....######.....",
    "....##..###....",
    "...###...##....",
    "...##....###...",
    "..###.....##...",
    "..##......###..",
    ".###.......##..",
    ".##........###.",
    "####........###",
)


def blank(p, profile, slot=0, half=.20):
    # Common rounded case and fascia section. Flat vertical side for S06.
    p.loft([[(sx*(half-.036)+r*cos(t),y,sz*.184-r*sin(t))
             for i,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
             for t in (pi/2*(i+j/6) for j in range(7))]
            for y,r in profile],slot)


def lamps(p, pattern, slot):
    # Individual rounded lamps with broad lit centres survive oblique views.
    for j,row in enumerate(pattern):
        for i,v in enumerate(row):
            if v == "#":
                x = (i-(len(row)-1)/2)*.0146
                z = ((len(pattern)-1)/2-j)*.0146
                p.pin(x,z,[(-.114,.0058),(-.113,.0071),(-.1086,.0071)],8,slot)


def housing(palette):
    p = Mount()
    p.part("Weatherproof case")
    blank(p,[(-.084,.032),(-.080,.036),(.059,.036),(.081,.032),
             (.098,.024),(.107,.011)])
    p.part("Door and shadow line")
    blank(p,[(-.104,.030),(-.101,.036),(-.087,.036),(-.083,.032)],1)
    p.part("Recessed screen")
    blank(p,[(-.109,.014),(-.107,.019),(-.103,.021)],2)
    p.part("Brow and return lip")
    # Open frame with a deeper lip at the head and a shallow lower sill.
    ends = []
    for depth,rad,top in [(-.102,.035,0),(-.118,.035,.034),
                          (-.121,.032,.034),(-.121,.021,.034),
                          (-.117,.018,.034),(-.102,.018,0)]:
        ends.append([(sx*.164+rad*cos(t),depth-top*(sz+1)/2,
                      sz*.184-rad*sin(t))
                     for i,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
                     for t in (pi/2*(i+j/6) for j in range(7))])
    start = len(p.xyz)
    p.loft(ends[::-1],0,False)
    for i in range(28):
        j = (i+1)%28
        p.faces.append((start+140+i,start+140+j,start+j,start+i))
        p.slots.append(0)
    p.part("Hinge barrels")
    for side in (-1,1):
        h = .134*side
        p.turn([(.009,h-.029),(.012,h-.026),(.012,h+.026),
                (.009,h+.029)],12,-.198,-.082,1)
    p.part("Swivel seats")
    for side in (-1,1):
        h = side*.223
        p.turn([(.034,h-.011),(.038,h-.008),(.038,h+.008),
                (.034,h+.011)],20,0,0,1)
    p.part("Hand LEDs")
    lamps(p,HAND,3)
    ob = asset(p,"WalkHead","S05 • clearance hand. -Y toward crossing.",
               palette,.40,"S05","none")
    # Keep the wide screen and door panels planar under side lighting.
    for face in ob.data.polygons:
        if len(face.vertices) == 28:
            face.use_smooth = False
    ob["timer_contact_x_m"] = .20
    ob["screen_y_m"] = -.109
    # An unmarked alternative symbol remains available for later states.
    alt = Mount()
    alt.part("Walking figure LEDs")
    lamps(alt,WALK,0)
    walk = asset(alt,"WalkAlternative","Blender-only walking figure.",
                 [light("WalkWhite",(.88,.93,1.),2.9)],.40,"S05","none")
    walk.asset_clear()
    walk.hide_set(True)
    walk.hide_render = True


def stub(p, radius, z, turn):
    start = len(p.xyz)
    # Along +X, including a round seat and socket at the pole end.
    p.loft([[(x,r*cos(i*pi/10),z+r*sin(i*pi/10)) for i in range(20)]
            for x,r in [(radius-.013,.043),(radius+.009,.044),
                        (radius+.023,.041),(radius+.029,.029),
                        (radius+.052,.027),(radius+.058,.021),
                        (.369,.021),(.377,.026),(.405,.026)]])
    p.turn([(.025,z-.035),(.031,z-.031),(.031,z+.031),
            (.025,z+.035)],20,.40,0)
    p.turn([(.017,z-.040),(.021,z-.036),(.021,z+.036),
            (.017,z+.040)],6,.40,0,1)
    if turn:
        for i in range(start,len(p.xyz)):
            x,y,h = p.xyz[i]
            p.xyz[i] = -y,x,h


def bracket(suffix, radius, taper, location, palette):
    p = Mount()
    paired = suffix == "Twin"
    for side in (-1,1):
        z = side*.263
        p.part("Upper straps" if side > 0 else "Lower straps")
        for level in (z-.048,z+.048):
            p.strap(radius,level,.008,32,1,taper)
        p.turn([(radius-taper*h+d,h) for h,d in
                [(z-.058,-.004),(z-.056,.001),(z+.056,.001),
                 (z+.058,-.004)]],32)
        p.part("Upper stub" if side > 0 else "Lower stub")
        stub(p,radius-z*taper,z,False)
        if paired:
            p.part("Upper return" if side > 0 else "Lower return")
            stub(p,radius-z*taper,z,True)
    ob = asset(p,"WalkBracket"+suffix,"S05 • pole axis. +X to box.",
               palette,location,"S05","none")
    ob["head_offset_m"] = [.40,0.,0.]
    ob["post_radius_m"] = radius
    if paired:
        ob["second_head_m"] = [0.,.40,0.]
        ob["second_yaw_deg"] = -90.


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    palette = [enamel("WalkBlack",(.014,.018,.022),.415,.22),
               enamel("WalkTrim",(.054,.062,.073),.395,.42)]
    housing([*palette,enamel("WalkPanel",(.004,.005,.007),.47,.06),
             light("WalkOrange",(.92,.084,.002),3.35)])
    bracket("",.125-.006*2.72,.006,0,palette)
    taper = (.096-.047)/(7.61-.134)
    bracket("Twin",.096-taper*(3.44-.134),taper,-.88,palette)
    bracket("Mast",.149-.006*2.84,.006,.90,palette)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (.16,0,0)
            view.region_3d.view_distance = 2.26
            view.region_3d.view_rotation = Vector((-.20,1,.16)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Use -- --seed in Blender background mode only")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
