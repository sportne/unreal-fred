"""N02 hardware seed. Edit SignHardware.blend after the initial save.

Blender 5.2 background mode, -- --seed. Estimated fittings from WC10 (Crown
Jewelers, undated), WP13 (Wiley, 2018), W09 and C13 (owner, received 12 Dec
2026). Private visual references only. No sign legends or source imagery.

Use one BladeBands pair at the RoadwayPost axis 2.67 m above the foot.
Place both BladeGrip objects at that origin, each facing along its own +X.
N01 blade centers lie 116 mm plus half a blade width along that axis. The
longer BladeGripTab supports both William and the District rider.
PostBracket and LanternBracket face -Y. Place Blank at plate_offset_m.
"""
from math import cos, pi, sin, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import Casting, ROOT

FILE = ROOT / 'Art/Library/Streetscape/SignHardware.blend'


def finish(key, color, rough, metal):
    mat = bpy.data.materials.new('M_Fred_Sign' + key)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF'].inputs
    shader['Base Color'].default_value = (*color, 1)
    shader['Roughness'].default_value = rough
    shader['Metallic'].default_value = metal
    return mat


class Mount(Casting):
    def publish(self, name, location, description, materials, **properties):
        mesh = bpy.data.meshes.new('SM_Fred_Sign' + name)
        mesh.from_pydata(self.xyz, [], self.faces)
        for mat in materials:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set('material_index', self.slots)
        mesh.shade_smooth()
        mesh.set_sharp_from_angle(angle=radians(35))
        mesh.update()
        assert not mesh.validate()
        obj = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        stops = [*self.groups.values(), len(self.xyz)]
        for i, label in enumerate(self.groups):
            obj.vertex_groups.new(name=label).add(list(range(stops[i], stops[i+1])), 1, 'REPLACE')
        obj.location = location
        obj['fred_id'] = 'N02'
        obj['fred_collision'] = 'none'
        for key, value in properties.items():
            obj[key] = value
        obj.asset_mark()
        obj.asset_data.description = description
        obj.asset_data.author = 'Fredericksburg'
        for label in ('Streetscape', 'N02', 'Signs'):
            obj.asset_data.tags.new(label)

    def pin(self, x, z, profile, n=12, slot=1):
        # Y-axis fasteners. Profile in ascending Y.
        self.loft([[(x+r*cos(t), y, z-r*sin(t)) for t in (2*pi*i/n for i in range(n))]
                   for y,r in profile], slot)

    def strap(self, radius, z, half, n, slot, taper=0):
        # Rolled steel strip. Slight seating allowance at the inner surface.
        start = len(self.xyz)
        section = [(-.0006,-half),(.0026,-half),(.0035,-half+.0009),
                   (.0035,half-.0009),(.0026,half),(-.0006,half)]
        loops = []
        for dr, dz in section:
            r = radius + dr - taper*(z+dz)
            loops.append([(r*cos(t), r*sin(t), z+dz) for t in (pi*(2*i+1)/n for i in range(n))])
        self.loft(loops, slot, caps=False)
        top = len(self.xyz)-n
        for i in range(n):
            j = (i+1)%n
            self.faces.append((top+i, top+j, start+j, start+i))
            self.slots.append(slot)


def bands(palette):
    mount = Mount()
    taper = (.096-.047)/(7.61-.134)
    r = .096 - taper*(2.67-.134)
    for z, side in [(-.048, 'Lower'), (.048, 'Upper')]:
        mount.part(side + ' band')
        mount.strap(r, z, .012, 32, 0, taper)
        mount.part(side + ' tension buckle')
        x = -r + z*taper
        mount.loft([[(x+u, v*w, z+h) for u,v in [(-.016,-1),(-.001,-1),(-.001,1),(-.016,1)]]
                    for h,w in [(-.011,.009),(-.008,.012),(.008,.012),(.011,.009)]])
        mount.pin(x-.009, z, [(-.017,.004),(-.016,.005),(.016,.005),(.017,.004)], 6)
    mount.publish('BladeBands', (-.32,0,.35), 'One shared pair per pole • buckle at -X',
                  palette, host_radius_m=r, mount_above_base_m=2.67)


def grip(palette, rider):
    mount = Mount()
    bottom = -.164 if rider else -.073
    mount.part('Slotted casting')
    # The 6 mm throat rests against both faces of the blade. The slot ends
    # a millimetre behind its near edge. Chamfer the projecting corners.
    def channel(z, tip):
        outline = [(.081,-.012),(.091,-.016),(.099,-.016),(.112,-.012),
                   (tip-.003,-.012),(tip,-.009),(tip,-.003),(.115,-.003),
                   (.115,.003),(tip,.003),(tip,.009),(tip-.003,.012),
                   (.112,.012),(.099,.016),(.091,.016),(.081,.012)]
        return [(x,y,z) for x,y in outline]
    mount.loft([channel(bottom,.142), channel(bottom+.008,.150),
                channel(.065,.150), channel(.073,.142)])
    for z in ([-.136] if rider else []) + [-.048,.048]:
        mount.part('Clamp bolt ' + str(round(z*1000)) + ' mm')
        # Domed carriage head with washer on the reverse and hex nut.
        mount.pin(.133, z, [(-.018,.004),(-.016,.008),(-.014,.009),(-.0118,.009)])
        mount.pin(.133, z, [(.0118,.01),(.0136,.01),(.014,.0095)])
        mount.pin(.133, z, [(.0139,.0078),(.019,.0078),(.020,.0065)], 6)
        mount.pin(.133, z, [(.0199,.004),(.022,.004),(.0225,.0035)], 10, 0)
    name = 'BladeGripTab' if rider else 'BladeGrip'
    desc = '6 mm blade along +X' + (' and blue rider' if rider else '')
    mount.publish(name, (-.32,0,.35) if rider else (-.32,0,.05), desc, palette,
                  blade_edge_m=.116, mount_above_base_m=2.67, supports_tab=rider)


def bracket(palette, lantern):
    mount = Mount()
    radius = .044 if lantern else .030
    for z, side in [(-.1725,'Lower'), (.1725,'Upper')]:
        mount.part(side + ' strap')
        mount.strap(radius, z, .009, 28, 1)
        mount.part(side + ' saddle')
        mount.loft([[(x*w, -radius-y, z+h) for x,y in [(-1,.012),(1,.012),(1,.001),(-1,.001)]]
                    for h,w in [(-.015,.012),(-.011,.016),(.011,.016),(.015,.012)]])
    mount.part('Backing rail')
    mount.loft([[(x*w, -radius-y, z) for x,y in [(-1,.020),(1,.020),(1,.0115),(-1,.0115)]]
                for z,w in [(-.2,.012),(-.195,.017),(.195,.017),(.2,.012)]], 1)
    name = 'LanternBracket' if lantern else 'PostBracket'
    mount.publish(name, (.41,0,.21) if lantern else (.035,0,.21),
                  'Rear rail and straps for ' + ('L01' if lantern else 'N13'), palette,
                  plate_offset_m=[0,-radius-.022,0], host_radius_m=radius,
                  mount_above_base_m=2.2725 if lantern else 2.32)


def blank(palette):
    mount = Mount()
    mount.part('Bare aluminum blank')
    def corners(depth, radius):
        return [(sx*.1325+radius*cos(t), depth, sz*.2085-radius*sin(t))
                for q,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
                for t in (pi/2*(q+j/5) for j in range(6))]
    mount.loft([corners(y,r) for y,r in [(-.002,.0193),(-.0013,.02),(.0013,.02),(.002,.0193)]])
    mount.slots[0] = 1
    mount.part('Button heads')
    for z in (-.1725,.1725):
        mount.pin(0,z,[(-.007,.003),(-.006,.006),(-.004,.008),(-.0019,.008)], slot=0)
    mount.publish('Blank', (.035,-.052,.21), '305 × 457 mm blank • no verified copy', palette,
                  plate_size_m=[.305,.004,.457], bolt_spacing_m=.345)


def seed():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    palette = [finish('Iron', (.031,.035,.038), .385, .425),
               finish('Zinc', (.34,.36,.37), .42, .63)]
    bands(palette)
    for extended in (False, True):
        grip(palette, extended)
        bracket(palette, extended)
    blank([palette[1], finish('Primer', (.69,.69,.64), .52, .065)])
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0,0,.22)
            view.region_3d.view_distance = 1.32
            view.region_3d.view_rotation = Vector((-.35,1,-.28)).to_track_quat('-Z','Y')
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_overlays = False


if __name__ == '__main__':
    if '--seed' not in sys.argv or not bpy.app.background:
        raise SystemExit('Seed only in Blender background mode with -- --seed')
    if FILE.exists():
        raise FileExistsError(f'Preserving {FILE}')
    seed()
    bpy.ops.wm.save_as_mainfile(filepath=str(FILE), compress=True)
