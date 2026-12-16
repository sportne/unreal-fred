"""S06 • one-time seed via Blender 5.2 background mode with -- --seed.

WP02, Lakelyn R. Wiley 2018. Private visual guide only. Original geometry.
The single visible zero is a static study. Dimensions and joining plates
are estimates. Edit Countdown.blend after the first save.
"""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from signal_posts import ROOT, asset, enamel
from signal_heads import light
from signal_arms import plate
from signs_mount import Mount
from walk import blank, lamps

FILE = ROOT / "Art/Library/Streetscape/Countdown.blend"
HALF = .111


def case(p):
    # Match the S05 outer and inner profiles across the split.
    p.part("Case")
    blank(p,[(-.084,.032),(-.080,.036),(.059,.036),(.081,.032),
             (.098,.024),(.107,.011)],half=HALF)
    p.part("Door")
    blank(p,[(-.104,.030),(-.101,.036),(-.087,.036),(-.083,.032)],1,HALF)
    p.part("Recessed screen")
    blank(p,[(-.109,.014),(-.107,.019),(-.103,.021)],2,HALF)
    p.part("Return lip")
    ends = []
    for depth,r,top in [(-.102,.035,0),(-.118,.035,.034),
                        (-.121,.032,.034),(-.121,.021,.034),
                        (-.117,.018,.034),(-.102,.018,0)]:
        ends.append([(sx*(HALF-.036)+r*cos(t),depth-top*(sz+1)/2,
                      sz*.184-r*sin(t))
                     for i,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
                     for t in (pi/2*(i+j/6) for j in range(7))])
    start = len(p.xyz)
    p.loft(ends[::-1],0,False)
    for i in range(28):
        j = (i+1)%28
        p.faces.append((start+140+i,start+140+j,start+j,start+i))
        p.slots.append(0)
    p.part("Side gasket")
    plate(p,-.113,0,.008,.354,.002,[(-.077,.001),(-.073,0),(.062,0)])
    p.part("Rear splices")
    for z in (-.123,.123):
        plate(p,-.113,z,.111,.042,.005,[(.104,.002),(.106,0),
                                         (.116,0),(.118,.002)])
        for x in (-.150,-.076):
            p.pin(x,z,[(.117,.009),(.120,.009),(.121,.008)],16,1)
            p.pin(x,z,[(.120,.007),(.126,.007),(.127,.006)],6,0)


def segments(p):
    # One material assignment per vertex group controls each segment.
    # Lit end points wrap around each corner on the same LED pitch as S05.
    bars = [("A top",range(1,8),range(2)),
            ("B upper right",range(7,9),range(2,9)),
            ("C lower right",range(7,9),range(9,16)),
            ("D bottom",range(1,8),range(16,18)),
            ("E lower left",range(2),range(9,16)),
            ("F upper left",range(2),range(2,9)),
            ("G middle",range(2,7),range(8,10))]
    for label,xs,ys in bars:
        p.part(label)
        rows = ["".join("#" if x in xs and y in ys else "." for x in range(9))
                for y in range(18)]
        lamps(p,rows,2 if label.startswith("G") else 3)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    p = Mount()
    case(p)
    segments(p)
    palette = [enamel("TimerBlack",(.014,.018,.022),.415,.22),
               enamel("TimerTrim",(.054,.062,.073),.395,.42),
               enamel("TimerPanel",(.004,.005,.007),.47,.06),
               light("TimerOrange",(.92,.084,.002),3.35)]
    ob = asset(p,"Countdown","WP02 • mount 315 mm right of WalkHead. Static zero.",
               palette,0,"S06","none")
    for face in ob.data.polygons:
        if len(face.vertices) == 28:
            face.use_smooth = False
    ob["head_offset_m"] = [.315,0.,0.]
    ob["digit_guide"] = "Assign TimerOrange to lit groups, TimerPanel to unlit."
    ob["lit_groups_0_to_9"] = "ABCDEF BC ABDEG ABCDG BCFG ACDFG ACDEFG ABC ABCDEFG ABCDFG"
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (0,0,0)
            view.region_3d.view_distance = 1.
            view.region_3d.view_rotation = Vector((-.22,1,.10)).to_track_quat("-Z","Y")
            view.shading.color_type = "MATERIAL"
            view.overlay.show_overlays = False


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Use -- --seed in Blender background mode only")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE),compress=True)
