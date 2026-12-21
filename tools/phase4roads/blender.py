"""One-time, offline street seed and shape/UV handback. See blender.md."""
import argparse
from collections import Counter, defaultdict
from functools import partial
import hashlib
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Vector


WORK = Path(__file__).resolve().parents[2] / 'Saved/roads'
COLORS = {
    'Asphalt': (.085, .085, .09), 'Curb': (.59, .54, .48),
    'Gutter': (.28, .26, .235), 'Concrete': (.45, .415, .36),
    'SiteSlab': (.52, .475, .42), 'Stripe': (.84, .815, .75),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, record):
    encoded = json.dumps(record, allow_nan=False, separators=(',', ':'))
    with path.open('x', encoding='utf8') as out:
        out.write(encoded)


def groups(new):
    by_id = defaultdict(list)
    for i, (oid, tri) in enumerate(zip(new['ids'], new['tri'], strict=True)):
        require(isinstance(oid, str) and oid and len(tri) == 16 and tri[0] in COLORS, (oid, tri))
        by_id[oid].append(i)
    require(by_id, 'No street geometry')
    return by_id


def layout(rows):
    """Weld exact positions within an ID. UVs remain per face corner."""
    vertices, faces, uvs = {}, [], []
    for row in rows:
        face = []
        for j in (1, 6, 11):
            face.append(vertices.setdefault(tuple(row[j:j+3]), len(vertices)))
            uvs.append(row[j+3:j+5])
        faces.append(tuple(face))
    pivot = tuple(round((min(axis) + max(axis)) / 2) for axis in zip(*vertices))
    return list(vertices), faces, uvs, pivot


def save(path):
    require(not path.exists() and path.resolve() == path, path)
    require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(path)), path)


def seed(folder, site, *, work=WORK):
    # Reserve the entire directory before touching Blender. A moved .blend
    # or interrupted seed cannot silently turn into a new artist source.
    folder.mkdir(parents=True, exist_ok=False)
    source = (work / 'geo' / (site + '.json')).read_bytes()
    new = json.loads(source)['meshes']['New']
    write(folder / 'registry.json', dict(site=site, source_sha256=hashlib.sha256(source).hexdigest(),
                                         script_sha256=digest(Path(__file__)), new=new))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = site
    scene['registry_sha256'] = digest(folder / 'registry.json')
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    mats, layers = {}, {}
    all_points = []
    for oid, indices in groups(new).items():
        rows = [new['tri'][i] for i in indices]
        points, faces, uvs, pivot = layout(rows)
        all_points.extend(points)
        mesh = bpy.data.meshes.new(oid)
        mesh['project_id'] = oid
        mesh.from_pydata([tuple(a-b for a, b in zip(p, pivot)) for p in points], [], faces)
        mesh.update()
        require(not mesh.validate(), 'Invalid source topology ' + oid)
        layer = mesh.uv_layers.new(name='UVMap')
        for corner, uv in zip(layer.uv, uvs, strict=True):
            corner.vector = uv
        for poly, row in zip(mesh.polygons, rows, strict=True):
            name = row[0]
            if name not in mats:
                mats[name] = bpy.data.materials.new(name)
                mats[name].diffuse_color = (*COLORS[name], 1)
            if name not in mesh.materials:
                mesh.materials.append(mats[name])
            poly.material_index = mesh.materials.find(name)
        obj = bpy.data.objects.new(oid, mesh)
        obj['project_id'] = oid
        obj.location = pivot
        layer_name = oid.rsplit('/', 1)[0]
        if layer_name not in layers:
            layers[layer_name] = bpy.data.collections.new(layer_name)
            scene.collection.children.link(layers[layer_name])
        layers[layer_name].objects.link(obj)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.region_3d.view_location = [(min(c)+max(c))/2 for c in zip(*all_points)]
            view.region_3d.view_distance = max(max(c)-min(c) for c in zip(*all_points))
            view.clip_end = 5000
    bpy.context.view_layer.update()
    save(folder / (site + '.blend'))


def boundary(rows):
    edges = Counter()
    for row in rows:
        a, b, c = [tuple(row[j:j+3]) for j in (1, 6, 11)]
        edges.update(tuple(sorted(e)) for e in ((a, b), (b, c), (c, a)))
    return {edge: n for edge, n in edges.items() if n != 2}


def normal(row):
    a, b, c = [row[j:j+3] for j in (1, 6, 11)]
    # Subtract in double precision before converting to Blender vectors.
    return Vector([x-y for x, y in zip(b, a)]).cross(Vector([x-y for x, y in zip(c, a)]))


def extract(obj, rows):
    mesh = obj.data
    points, faces, uvs, pivot = layout(rows)
    require(not obj.modifiers and not mesh.shape_keys and not obj.parent and not obj.constraints
            and not obj.animation_data and not mesh.animation_data, 'Static meshes only ' + obj.name)
    require(len(mesh.vertices) == len(points) and len(mesh.uv_layers) == 1 and
            [tuple(p.vertices) for p in mesh.polygons] == faces, 'Topology or UV layer changed ' + obj.name)
    # Blender stores float32. Keep the exact source digits for untouched
    # components so unchanged seams and UVs survive even far from the origin.
    require(obj.matrix_world == Matrix.Translation(pivot),
            'Edit vertices in Edit Mode, leave the object transform fixed ' + obj.name)
    xyz = []
    for vertex, point in zip(mesh.vertices, points):
        base = Vector([a-b for a, b in zip(point, pivot)])
        xyz.append([p if v == orig else round(v + offset, 6)
                    for p, v, orig, offset in zip(point, vertex.co, base, pivot)])
    uv = [[p if v == orig else round(v, 6) for p, v, orig in zip(pair, corner.vector, Vector(pair))]
          for pair, corner in zip(uvs, mesh.uv_layers[0].uv, strict=True)]
    for poly, src in zip(mesh.polygons, rows):
        require(obj.material_slots[poly.material_index].material.name == src[0],
                'Material binding changed ' + obj.name)
        row = [src[0]]
        for vid, lid in zip(poly.vertices, poly.loop_indices):
            row.extend(xyz[vid] + uv[lid])
        require(normal(row).dot(normal(src)) > 0, 'Collapsed or reversed face ' + obj.name)
        yield row


def carry_forward(base, edited, changed, target):
    """Replay artist changes only where every part of their original patch is intact."""
    old, new = groups(base), groups(target)
    affected = {oid.split('/')[0] for oid in changed}
    require({oid.split('/')[0] for oid in old} == {oid.split('/')[0] for oid in new},
            'Different pilot patch inventory')
    for oid in old.keys() | new.keys():
        if oid.split('/')[0] in affected:
            require(oid in old and oid in new and
                    [base['tri'][i] for i in old[oid]] == [target['tri'][i] for i in new[oid]],
                    'Competing edit on ' + oid)
    before = boundary(target['tri'])
    for oid in changed:
        for i, j in zip(old[oid], new[oid], strict=True):
            target['tri'][j] = edited['tri'][i]
    require(before == boundary(target['tri']), 'New transfer seam mismatch')
    return target


def export(path, onto=None, *, work=WORK):
    before = digest(path)
    require('FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False), path)
    scene = bpy.context.scene
    if bpy.context.mode == 'EDIT_MESH':
        bpy.ops.object.mode_set(mode='OBJECT')
    registry = path.with_name('registry.json')
    require(scene['registry_sha256'] == digest(registry), 'Registry mismatch')
    record = json.loads(registry.read_bytes())
    require(scene.unit_settings.system == 'METRIC' and scene.unit_settings.scale_length == 1, 'Expected metres')
    new = record['new']
    by_id = groups(new)
    objects = {}
    for obj in scene.objects:
        oid = obj.get('project_id')
        require(obj.type == 'MESH' and oid in by_id and oid == obj.data.get('project_id')
                and oid not in objects, 'Unknown, mismatched or duplicate project_id on ' + obj.name)
        objects[oid] = obj
    require(objects.keys() == by_id.keys(), 'Missing street ID')
    original = boundary(new['tri'])
    changed = []
    for oid, indices in by_id.items():
        rows = [new['tri'][i] for i in indices]
        edited = list(extract(objects[oid], rows))
        if edited != rows:
            changed.append(oid)
            for i, row in zip(indices, edited, strict=True):
                new['tri'][i] = row
    require(original == boundary(new['tri']), 'Moved boundary or opened seam')
    require(digest(path) == before, 'Scene changed while exporting')
    result = dict(site=record['site'], source_sha256=record['source_sha256'], scene_sha256=before,
                  changed_ids=changed, meshes={'New': new})
    if onto:
        require(onto.stem == record['site'] and onto.resolve().is_relative_to(work), onto)
        source = onto.read_bytes()
        target = json.loads(source)['meshes']['New']
        result['meshes']['New'] = carry_forward(json.loads(registry.read_bytes())['new'], new, changed, target)
        result['seed_source_sha256'] = record['source_sha256']
        result['source_sha256'] = hashlib.sha256(source).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['seed', 'export', 'check'])
    parser.add_argument('label')
    parser.add_argument('site', choices=['Germania', 'William'])
    parser.add_argument('version', nargs='?')
    parser.add_argument('--work', default='roads', help='Name of the trial directory under Saved')
    parser.add_argument('--onto', type=Path, help='Carry edits onto a newer area transfer in this trial')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    require(re.fullmatch('[a-zA-Z0-9_-]+', args.label), 'Use a simple trial label')
    require(re.fullmatch('[a-zA-Z0-9_-]+', args.work), 'Use a simple trial directory name')
    work = WORK.parent / args.work
    folder = work / 'blender' / args.label / args.site
    require(folder.resolve() == folder, folder)
    path = folder / (args.site + '.blend')
    if args.action == 'seed':
        require(not args.version and not args.onto, 'No version or transfer on seed')
        seed(folder, args.site, work=work)
        require(not export(path, work=work)['changed_ids'], 'Seed roundtrip mismatch')
        print('Verified seed', path)
    elif args.action == 'export':
        require(re.fullmatch('[a-zA-Z0-9_-]+', args.version or ''), 'Supply a new export name')
        data = export(path, args.onto, work=work)
        target = folder / (args.version + '.json')
        write(target, data)
        print('Exported', target, 'changed IDs', data['changed_ids'])
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from blender_check import check
        check(path, partial(seed, work=work), partial(export, work=work), save, args.onto)


if __name__ == '__main__':
    main()
