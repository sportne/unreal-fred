"""One-time regulatory sign seed. Edit the Blender file after its first save."""
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reg import ROOT, SHEETS, check_atlas, paths
from signs_mount import Mount


def finishes(sheet, png):
    materials = []
    for suffix, color, rough, metal in [('Face', (.17,.17,.16), .415, .05),
                                        ('Alloy', (.35,.38,.39), .475, .6)]:
        mat = bpy.data.materials.new('M_Fred_' + sheet + suffix)
        mat.use_nodes = True
        mat.diffuse_color = (*color, 1)
        pins = mat.node_tree.nodes['Principled BSDF'].inputs
        pins['Metallic'].default_value = metal
        pins['Roughness'].default_value = rough
        pins['Base Color'].default_value = (*color, 1)
        materials.append(mat)
    face = materials[0]
    face['fred_texture'] = png.relative_to(ROOT).as_posix()
    graph = face.node_tree
    tex = graph.nodes.new('ShaderNodeTexImage')
    tex.location = (-650, 245)
    tex.image = bpy.data.images.load(str(png))
    tex.image.filepath = '//' + png.name
    graph.nodes.active = tex
    graph.links.new(tex.outputs['Color'], graph.nodes['Principled BSDF'].inputs['Base Color'])
    return materials


def blank(mount, plate):
    mount.part('Aluminum sheet')
    w, h, r = plate.width, plate.height, plate.radius
    def ring(y, radius):
        return [(sx*(w/2-r)+radius*cos(t), y, plate.center+sz*(h/2-r)-radius*sin(t))
                for q,(sx,sz) in enumerate([(1,-1),(-1,-1),(-1,1),(1,1)])
                for t in (pi/2*(q+j/5) for j in range(6))]
    mount.loft([ring(y, r-inset) for y,inset in [
        (-.003,.0009), (-.0021,0), (.0021,0), (.003,.0009)]], 1)
    mount.slots[0] = 0  # Only the street-facing cap carries the artwork.


def hardware(mount, plate, key):
    if key in ('DoNotEnter','SidewalkNotice','NoBikeSidewalk'):
        # Flush to an independent post bracket, with screw heads clear of ink.
        mount.part('Center screws')
        for z in {'DoNotEnter': (-.300,.300), 'SidewalkNotice': (-.120,.120),
                  'NoBikeSidewalk': (-.220,.245)}[key]:
            mount.pin(0,z,[(-.009,.003),(-.007,.006),(-.005,.007),(-.0028,.007)])
        return
    half = plate.height/2
    center_fixing = key.startswith('PedYield')
    bolts = (0,) if center_fixing else (-half+.036,half-.036)
    if key == 'Business3':
        # One continuous rail spans the two blanks across a 6 mm gap.
        half = .4825
        bolts = (.286, -.120)
    if key == 'Business3ArrowLeft':
        bolts = (-.228,-.442)
    for x in plate.rails:
        side = f'{x*1000:+.0f} mm'
        mount.part('Rear rail ' + side)
        # Solid rolled profile, back flush with S02 standoff at Y +28 mm.
        section = [(-.019,.0028),(.019,.0028),(.019,.007),(.014,.010),
                   (.014,.026),(.012,.028),(-.012,.028),(-.014,.026),
                   (-.014,.010),(-.019,.007)]
        mount.loft([[(x+u,y,z) for u,y in section] for z in (-half,half)], 1)
    # The lower tab carries its own fasteners on the route shield's rail.
    for x in plate.rails or (0,):
        mount.part(f'Fasteners {x*1000:+.0f} mm')
        for z in bolts:
            mount.pin(x, z, [(-.009,.0038),(-.007,.007),(-.005,.008),(-.0028,.008)])
            if center_fixing:
                # Through the rail into the saddle. Keep the contact plane clear.
                continue
            mount.pin(x, z, [(.0278,.009),(.029,.009),(.030,.008)])
            mount.pin(x, z, [(.0298,.007),(.034,.007),(.035,.006)], 6)


def church_bracket(mount):
    # Match the tapered 32-sided plain L02 lamp shaft at 2.53 m.
    taper = (.160-.082)/(8.91-.198)
    radius = .160-taper*(2.53-.198)
    for z in (-.260,.240,.684):
        mount.part(f'Band {z:+.3f}')
        mount.strap(radius,z,.011,32,1,taper)
        mount.part(f'Saddle {z:+.3f}')
        reach = radius-z*taper+.0015
        mount.loft([[(x*w,-y,z+dz) for x,y in [
            (-1,.156),(1,.156),(1,reach),(-1,reach)]]
            for dz,w in [(-.023,.014),(-.019,.019),(.019,.019),(.023,.014)]],1)
    mount.part('Full height rail')
    section = [(-.020,-.1752),(.020,-.1752),(.020,-.170),(.015,-.167),
               (.015,-.156),(.013,-.154),(-.013,-.154),(-.015,-.156),
               (-.015,-.167),(-.020,-.170)]
    mount.loft([[(x,y,z) for x,y in section] for z in (-.34,.841)],1)


def asset(sheet, key, plate, materials, center):
    mount = Mount()
    if key == 'RestrictionBracket':
        church_bracket(mount)
    else:
        blank(mount, plate)
        hardware(mount, plate, key)
    mesh = bpy.data.meshes.new('SM_Fred_' + key)
    mesh.from_pydata(mount.xyz, [], mount.faces)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.polygons.foreach_set('material_index', mount.slots)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name=sheet)
    w, h = SHEETS[sheet][0]
    if plate:
        x0, y0, tw, th = plate.rect
    for poly in mesh.polygons:
        axis = max(range(3), key=lambda i: abs(poly.normal[i]))
        for idx in poly.loop_indices:
            x,y,z = mount.xyz[mesh.loops[idx].vertex_index]
            if plate and poly.index == 0:
                uv.data[idx].uv = ((x0+tw*(.5+x/plate.width))/w,
                                   1-(y0+th*(.5-(z-plate.center)/plate.height))/h)
            else:
                # Simple box projection for the unpainted parts.
                a,b = [(y,z),(x,z),(x,y)][axis]
                scale = .55 if not plate else 1
                uv.data[idx].uv = .5+scale*a, .5+scale*b
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = center
    stops = [*mount.groups.values(), len(mount.xyz)]
    for i, name in enumerate(mount.groups):
        obj.vertex_groups.new(name=name).add(list(range(stops[i],stops[i+1])), 1, 'REPLACE')
    obj['fred_collision'] = 'none'
    catalog, description = {'OneWay': ('N03', 'One way'),
                            'PedYield': ('N04', 'Yield to pedestrian in crosswalk'),
                            'Business3': ('N05', 'Business 3 • shared pivot with arrow tab'),
                            'Restrictions': ('N07', 'Sidewalk and approach restrictions')}[sheet]
    obj['fred_id'] = catalog
    if plate:
        obj['artwork'] = paths(sheet)[0].relative_to(ROOT).as_posix()
        obj['legend_slot'] = key
    if sheet == 'Restrictions':
        if key == 'RestrictionBracket':
            obj['host'] = 'SM_Fred_RoadwayPostPlain'
            obj['mount_above_base_m'] = 2.53
            obj['plate_offset_m'] = [0,-.178,0]
        else:
            obj['rail_host'] = ('SM_Fred_ParkingPoleBracket' if key == 'NoBikeSidewalk'
                                else 'SM_Fred_RestrictionBracket')
        description += ' • pole mounted'
    else:
        if plate.rails:
            obj['rail_x_m'] = list(plate.rails)
        else:
            obj['rail_host'] = 'SM_Fred_Business3'
        obj['standoff_contact_y_m'] = .028
        description += ' • blank rear • S02 arm'
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = description
    for tag in ('Streetscape', 'Signs', 'Post' if sheet=='Restrictions' else 'Overhead', catalog):
        obj.asset_data.tags.new(tag)


def seed(sheet):
    _, _, png, scene = paths(sheet)
    if scene.exists():
        raise FileExistsError(f'Preserving {scene}')
    check_atlas(sheet)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    palette = finishes(sheet, png)
    for i,(key, plate) in enumerate(SHEETS[sheet][1].items()):
        center = {'OneWay': (0,0,.2-i*.4), 'PedYield': (.68*i-.34,0,0),
                  'Business3': (0,0,0),
                  'Restrictions': [(-.285,-.178,-.256),(-.285,-.178,.421),(.41,-.178,0)][i]}[sheet]
        asset(sheet, key, plate, palette, center)
    if sheet == 'Restrictions':
        asset(sheet, 'RestrictionBracket', None, palette, (-.285,0,-.256))
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_location = (0,0,0)
            view.region_3d.view_distance = {'PedYield': 1.8, 'Restrictions': 2.55}.get(sheet,1.42)
            view.region_3d.view_rotation = Vector((0,1,0)).to_track_quat('-Z','Y')
            view.shading.color_type = 'TEXTURE'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(scene), compress=True, relative_remap=False)


if __name__ == '__main__':
    if not bpy.app.background or sys.argv[-3:-1] != ['--','--seed']:
        raise SystemExit('Blender background mode only with -- --seed OneWay')
    seed(sys.argv[-1])
