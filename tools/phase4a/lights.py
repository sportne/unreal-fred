"""Initial L01 library seed. Edit Lantern.blend directly once established.

blender -b --factory-startup --python-exit-code 1 -P tools/phase4a/lights.py -- --seed

Adapted from tools/phase3i/iron.py, keeping that lantern's height, cast
palette, glazed head and opal bulb. Curb proportions estimated from W02,
W08, C12 and south passage P08 (owner images received December 2026,
capture dates unknown), CG06 (Apartment List, undated), WP13 (UMW, 2018).
Local references only. No image data is included. P08's rounded museum
lamp is a separate observation. P23's base remains hidden.
"""
from math import cos, sin, pi, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / "Art/Library/Streetscape/Lantern.blend"
NAME = "SM_Fred_CurbLantern"


def finish(name, color, rough, metal, opacity=1., emission=0.):
    mat = bpy.data.materials.new("M_Fred_Lantern" + name)
    mat.diffuse_color = (*color, opacity)
    mat.use_nodes = True
    inputs = mat.node_tree.nodes["Principled BSDF"].inputs
    inputs["Base Color"].default_value = (*color, 1)
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = rough
    if opacity < 1:
        mat["fred_opacity"] = opacity
        mat["fred_two_sided"] = True
        inputs["Alpha"].default_value = opacity
    if emission:
        mat["fred_emission"] = emission
        inputs["Emission Color"].default_value = (*color, 1)
        inputs["Emission Strength"].default_value = emission
    return mat


class Casting:
    """Keep component loops and named selections editable."""
    def __init__(self):
        self.xyz, self.faces, self.slots, self.groups = [], [], [], {}

    def part(self, name):
        self.groups[name] = len(self.xyz)

    def loft(self, loops, slot=0, caps=True):
        n = len(loops[0])
        start = len(self.xyz)
        for loop in loops:
            assert len(loop) == n
            self.xyz.extend(loop)
        if caps:
            self.faces.append(tuple(reversed(range(start, start+n))))
        for row in range(start, len(self.xyz)-n, n):
            for i in range(n):
                a, b = row+i, row+(i+1)%n
                self.faces.append((a, b, b+n, a+n))
        if caps:
            self.faces.append(tuple(range(len(self.xyz)-n, len(self.xyz))))
        self.slots.extend([slot]*(len(self.faces)-len(self.slots)))

    def turn(self, profile, n=32, x=0., y=0., slot=0):
        angles = [pi*(2*i+1)/n for i in range(n)]
        self.loft([[(x+r*cos(a), y+r*sin(a), z) for a in angles]
                   for r, z in profile], slot)

    def square(self, profile, slot=0, caps=True):
        self.loft([[(s*r, t*r, z) for s, t in corners]
                   for r, z in profile], slot, caps)

    def publish(self):
        mesh = bpy.data.meshes.new(NAME)
        mesh.from_pydata(self.xyz, [], self.faces)
        mesh.materials.append(finish("Cast", (.023,.028,.035), .365, .28))
        mesh.materials.append(finish("Glass", (.22,.253,.263), .16, .04, opacity=.20))
        mesh.materials.append(finish("Opal", (.78,.705,.54), .38, .04, emission=.32))
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(36))
        mesh.update()
        assert not mesh.validate()
        ob = bpy.data.objects.new(NAME, mesh)
        bpy.context.scene.collection.objects.link(ob)
        bounds = [*self.groups.values(), len(self.xyz)]
        for i, group in enumerate(self.groups):
            ob.vertex_groups.new(name=group).add(list(range(bounds[i], bounds[i+1])), 1., "REPLACE")
        ob["fred_collision"] = "complex"
        ob["fred_id"] = "L01"
        ob["shaft_diameter_m"] = .088
        ob["shaft_clear_z_m"] = [1.045, 2.565]
        ob["sign_clamps_z_m"] = [2.10, 2.445]
        ob["staff_clamps_z_m"] = [2.47, 2.535]
        ob.asset_mark()
        ob.asset_data.description = "L01 • William and Caroline curb lantern, ladder bar along X. Mount optional straps on the 88 mm shaft."
        ob.asset_data.author = "Fredericksburg"
        for tag in ("Streetscape", "Lighting", "L01"):
            ob.asset_data.tags.new(tag)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.region_3d.view_location = (0, 0, 1.83)
                view.region_3d.view_distance = 6.
                view.region_3d.view_rotation = Vector((-.45, 1, -.14)).to_track_quat("-Z","Y")
                view.shading.color_type = "MATERIAL"
                view.overlay.show_overlays = False


corners = ((1,1), (-1,1), (-1,-1), (1,-1))


def lantern():
    p = Casting()
    p.part("Anchor plate")
    p.square([(.141,0),(.146,.005),(.146,.028),(.14,.034)])
    for s,t in corners:
        x, y = s*.116, t*.116
        p.turn([(.017,.033),(.017,.037),(.015,.039)],12,x,y)
        p.turn([(.013,.038),(.013,.051),(.011,.053)],6,x,y)
        p.turn([(.007,.052),(.007,.057),(.006,.058)],10,x,y)
    p.part("Pedestal")
    p.turn([(.134,.032),(.138,.038),(.138,.053),(.136,.057),
            (.131,.060),(.129,.120),(.131,.127),(.131,.139),(.125,.145),
            (.117,.149),(.116,.157)])
    # Recessed flutes blend back into the crown and foot.
    angles = [2*pi*i/96 for i in range(96)]
    inset = (0, 0, .005, .0075, .005, 0)
    p.loft([[((r-depth*inset[i%6])*cos(a), (r-depth*inset[i%6])*sin(a), z)
             for i,a in enumerate(angles)] for r,z,depth in [
                 (.116,.155,0),(.116,.167,0),(.116,.174,.65),(.115,.181,1),
                 (.107,.395,1),(.107,.406,.65),(.107,.413,0),(.107,.421,0)]])
    p.turn([(.106,.419),(.114,.426),(.116,.431),(.116,.444),(.113,.448),
            (.103,.451),(.099,.455),(.098,.469),(.102,.474),(.103,.482),
            (.100,.488),(.089,.493),(.080,.501),(.072,.513),(.066,.533),
            (.064,.548),(.064,.568),(.060,.572)])
    p.part("Lower shaft and rings")
    p.turn([(.060,.57),(.056,.949),(.060,.956),(.071,.96),(.073,.965),
            (.073,.975),(.071,.980),(.061,.983),(.061,.991),(.066,.995),
            (.066,1.003),(.062,1.008),(.054,1.012),(.048,1.019),
            (.045,1.033),(.044,1.045)])
    p.part("Shaft")
    p.turn([(.044,1.043),(.044,2.734),(.049,2.745),(.061,2.749),
            (.064,2.754),(.064,2.769),(.060,2.774),(.060,2.786),
            (.073,2.815),(.080,2.838),(.095,2.844),(.097,2.849),(.097,2.88)])
    p.part("Ladder bar")
    p.turn([(.044,2.573),(.050,2.58),(.050,2.625),(.044,2.632)])
    half = [(.041,.017),(.058,.017),(.061,.012),(.149,.012),
            (.153,.015),(.167,.015),(.172,.011),(.173,.006)]
    p.loft([[(x, r*cos(i*pi/8), 2.603+r*sin(i*pi/8)) for i in range(16)]
            for x,r in [*[(-x,r) for x,r in reversed(half)],*half]])
    p.part("Glazing")
    p.square([(.096,2.886),(.205,3.253)],1,False)
    p.part("Glazing bars and tray")
    p.square([(.102,2.868),(.111,2.875),(.111,2.891),(.106,2.897)])
    for s,t in corners:
        # Folded corner returns capture each adjacent glass panel.
        section = ((-21,-1),(-6,-1),(-6,-6),(-1,-6),(-1,-21),(7,-21),(7,7),(-21,7))
        if s*t < 0:
            section = section[::-1]
        p.loft([[(s*(w+a*.001),t*(w+b*.001),z) for a,b in section]
                for w,z in ((.096,2.886),(.205,3.253))])
    p.part("Socket")
    p.turn([(.071,2.895),(.071,2.917),(.05,2.93),(.041,2.936),
            (.041,2.981),(.045,2.986),(.045,3.001),(.035,3.008)],20)
    p.part("Opal bulb")
    p.turn([(.024,3.004),(.024,3.025),(.032,3.049),(.052,3.084),
            (.059,3.108),(.058,3.128),(.05,3.145),(.036,3.159),
            (.019,3.167),(.006,3.169)],24,slot=2)
    p.part("Hipped cap")
    p.square([(.212,3.242),(.224,3.25),(.224,3.265),(.219,3.269),
              (.211,3.270),(.210,3.281),(.078,3.44),(.078,3.45),(.073,3.456)])
    p.part("Vent")
    p.turn([(.068,3.455),(.068,3.49),(.085,3.502),(.096,3.506),(.096,3.519),
            (.088,3.523),(.078,3.534),(.048,3.551),(.038,3.554),
            (.034,3.567),(.044,3.574),(.044,3.584),(.036,3.587)])
    p.part("Finial")
    p.turn([(.027,3.584),(.021,3.611),(.008,3.650)],16)
    for s,t in corners:
        p.loft([[(s*offset+a*r,t*offset+b*r,z) for a,b in corners] for offset,r,z in
                ((.014,.01,3.58),(.018,.014,3.598),(.029,.015,3.62),
                 (.033,.011,3.642),(.034,.002,3.659))])
    p.publish()


if __name__ == "__main__":
    if "--seed" not in sys.argv or not bpy.app.background:
        raise SystemExit("Seed only in Blender background mode with -- --seed")
    if FILE.exists():
        raise FileExistsError(f"Preserving the editable library at {FILE}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    lantern()
    FILE.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
