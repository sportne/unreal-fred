"""Build a separate, editable Caroline 922 texture study with Blender 5.2."""
from pathlib import Path
from math import degrees
import json
import sys
import time

import bpy
import bmesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import brick_maps as maps

ROOT = HERE.parents[1]
OUT = ROOT/'Art/Phase3B'
SAVED = ROOT/'Saved/phase3b/blender'
MATERIAL = 'BrickField'
SOURCE = ROOT/'Art/Caroline922.blend'
TARGET = OUT/SOURCE.name
WALLS = ('AlleyShell', 'SquareElevation', 'InfillUpper', 'InfillLoading')
# Keep the inferred horizontal module at corners, plus a repeat offset
# inside the infills to suggest later patched brick of the same size.
REAR_PHASE = 30*maps.DX + .105 - 6.26


def make_material():
    m = bpy.data.materials.new(MATERIAL)
    tree = m.node_tree
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = (.265,.09,.06,1)
    shader.inputs['Roughness'].default_value = .92
    m.diffuse_color = (.265,.09,.06,1)
    def node(kind, x, y):
        n = tree.nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n
    def texture(name, y, space):
        tex = node('TexImage', -1180, y)
        tex.image = bpy.data.images.load(str(OUT/name))
        tex.image.filepath = bpy.path.relpath(str(OUT/name))
        tex.image.colorspace_settings.name = space
        tex.image.alpha_mode = 'CHANNEL_PACKED'
        return tex
    color = texture(maps.COLORMAP, 380, 'sRGB')
    dx = texture(maps.NORMALMAP, -30, 'Non-Color')
    tree.links.new(color.outputs['Color'], shader.inputs['Base Color'])
    tree.links.new(color.outputs['Alpha'], shader.inputs['Roughness'])
    flip = node('VectorMath', -830, -30)
    flip.operation = 'MULTIPLY_ADD'
    flip.inputs[1].default_value = (1,-1,1)
    flip.inputs[2].default_value = (0,1,0)
    flip.label = 'DirectX to OpenGL'
    normal = node('NormalMap', -560, -30)
    tree.links.new(dx.outputs['Color'], flip.inputs[0])
    tree.links.new(flip.outputs[0], normal.inputs['Color'])
    tree.links.new(normal.outputs[0], shader.inputs['Normal'])
    return m


def map_wall(ob, mat):
    mesh = ob.data
    assert not mesh.library and mesh.users == 1
    bm = bmesh.new()
    bm.from_mesh(mesh)
    # Delete only the old overlay quads (disconnected from each substrate).
    overlays = [v for f in bm.faces if mesh.materials[f.material_index].name.startswith('Brick')
                for v in f.verts]
    if overlays:
        bmesh.ops.delete(bm, geom=overlays, context='VERTS')
    is_alley = ob.name == 'AlleyShell'
    is_patch = ob.name.startswith('Infill')
    z_min = 0 if is_alley else 1.386
    # Perpendicular walls end on the old rear mortar plane. Restore the
    # original exterior at -8 mm so those returns don't z-fight the finish.
    if ob.name == 'SquareElevation':
        for f in bm.faces:
            if mesh.materials[f.material_index].name == 'Mortar' and f.normal.y < -.999:
                for v in f.verts:
                    v.co.y = -.008
    # Keep the existing blank skirt below the fields. The cut carries only a
    # material transition and does not change the profile or surface depth.
    if not is_patch:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                               dist=1e-6, plane_co=(0,0,z_min), plane_no=(0,0,1))
    bm.normal_update()
    uv = bm.loops.layers.uv.new('UVMap')
    slots = []
    count = 0
    for f in bm.faces:
        key = mesh.materials[f.material_index]
        if (key.name in {'Mortar','Infill'} and f.normal.y < -.999
                and f.calc_center_median().z >= z_min):
            key = mat
            count += 1
        if key not in slots:
            slots.append(key)
        f.material_index = slots.index(key)
        for loop in f.loops:
            x, y, z = loop.vert.co
            u = y if abs(f.normal.x) > .99 else x
            v = y if abs(f.normal.z) > .99 else z
            if key == mat and not is_alley:
                u += REAR_PHASE
                if is_patch:
                    u += 6.26 - ob.location.x + 5*maps.DX
                    v += 8*maps.DZ
            loop[uv].uv = (u/maps.WIDTH, v/maps.HEIGHT)
    assert count, ob.name
    mesh.materials.clear()
    for key in slots:
        mesh.materials.append(key)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert not mesh.validate(verbose=True), ob.name
    return count


def export(scene):
    """Preserve baseline format. Split vertices at UV seams for the UE importer."""
    data = dict(materials={}, meshes=[], instances=[])
    seen = set()
    for ob in sorted(scene.objects, key=lambda a:a.name):
        if ob.type != 'MESH' or not ob.get('C922'):
            continue
        mesh = ob.data
        pos,rot,scale = ob.matrix_world.decompose()
        data['instances'].append(dict(name=ob.name, mesh=mesh.name,
            position=[round(x,6) for x in pos], yaw=round(degrees(rot.to_euler().z),4)))
        if mesh.name in seen:
            continue
        seen.add(mesh.name)
        for material in mesh.materials:
            inputs = material.node_tree.nodes['Principled BSDF'].inputs
            data['materials'][material.name] = [round(x,6) for x in (
                *inputs['Base Color'].default_value[:3], inputs['Roughness'].default_value,
                inputs['Metallic'].default_value)]
        mesh.calc_loop_triangles()
        record = dict(name=mesh.name, materials=[m.name for m in mesh.materials],
                      vertices=[], faces=[], slots=[t.material_index for t in mesh.loop_triangles])
        coords = [[round(c,6) for c in v.co] for v in mesh.vertices]
        if ob.name in WALLS:
            uv = mesh.uv_layers.active.uv
            record['uv0'] = []
            verts = {}
            for t in mesh.loop_triangles:
                face = []
                for i, corner in zip(t.vertices,t.loops):
                    u,v = uv[corner].vector
                    k = i, round(u,8), round(1-v,8)
                    if k not in verts:
                        verts[k] = len(verts)
                        record['vertices'].append(coords[i])
                        record['uv0'].append(k[1:])
                    face.append(verts[k])
                record['faces'].append(face)
        else:
            record['vertices'] = coords
            record['faces'] = [list(t.vertices) for t in mesh.loop_triangles]
        data['meshes'].append(record)
    return data


def stats(data):
    counts = {m['name']:len(m['faces']) for m in data['meshes']}
    return dict(meshes=len(counts), placements=len(data['instances']),
                unique_tris=sum(counts.values()),
                placed_tris=sum(counts[i['mesh']] for i in data['instances']))


def build():
    start = time.perf_counter()
    OUT.mkdir(exist_ok=True)
    SAVED.mkdir(parents=True, exist_ok=True)
    baseline = json.loads(SOURCE.with_suffix('.json').read_bytes())
    maps.generate(OUT)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    mat = make_material()
    overlay = bpy.data.objects['RunningBond']
    mesh = overlay.data
    bpy.data.objects.remove(overlay, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    fields = {name:map_wall(bpy.data.objects[name],mat) for name in WALLS}
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET), relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(TARGET))
    for name in (maps.COLORMAP, maps.NORMALMAP):
        img = bpy.data.images[name]
        assert img.filepath.startswith('//'), img.filepath
        assert Path(bpy.path.abspath(img.filepath)).resolve() == OUT/name
        assert img.size[:] == (maps.N,maps.N)
    for lib in bpy.data.libraries:
        assert lib.filepath.startswith('//'), lib.filepath
        assert Path(bpy.path.abspath(lib.filepath)).resolve() == ROOT/'Art/Library/Architecture.blend'
    for m in bpy.data.meshes:
        assert not m.is_missing, m.name
    data = export(bpy.context.scene)
    assert data['instances'] == [i for i in baseline['instances'] if i['name']!='RunningBond']
    for m in data['meshes']:
        if 'uv0' not in m:
            assert m in baseline['meshes'], m['name']
        else:
            assert MATERIAL in m['materials']
    TARGET.with_suffix('.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
    metrics = dict(before=stats(baseline), after=stats(data), fields=fields,
                   build_seconds=round(time.perf_counter()-start,2))
    print(json.dumps(metrics))
    (SAVED/'metrics.json').write_text(json.dumps(metrics,indent=2))


if __name__ == '__main__':
    build()
