"""Run once on disposable data. The trial never edits existing scenes or the original library."""
import argparse
import math
import shutil
import sys
from pathlib import Path
from time import perf_counter

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import (FROZEN, LIBRARY, ROOT, WORK, check_link, digits, extract, object_in,
                      read, reopen, require, save, seed, sha, stamp, write_new)

TILES = ('-04_+00', '-03_+00', '-03_+03')
TESTS = (('VGIN:2310788', 'C0_W1', 35.60), ('VGIN:2310846', 'C0_W2', 31.35))
PART = 'SM_SixLight'
VARIANT = 'SM_C0_SixLight_W1'
IO = []


def protected():
    require(sha(FROZEN/'protect/hashes.json') == sha(ROOT/'Saved/phase4c/protect/hashes.json'),
            'Protection manifests disagree')
    known = read(FROZEN/'protect/hashes.json')['files']
    hashes = {name: sha(ROOT/name) for name in known}
    require(len(known) >= 748 and 'Config/DefaultEngine.ini' in known and
            'Art/Library/Architecture.blend' in known, 'Incomplete protected list')
    require(all(digest == known[name]['sha256'] for name, digest in hashes.items()),
            [name for name, digest in hashes.items() if digest != known[name]['sha256']])
    return hashes


def open_wall(body, z):
    """Replace one measured wall quad with four patches and returns, keeping its original outward winding."""
    mesh = body.data
    points = [v.co.copy() for v in mesh.vertices]
    faces = [tuple(f.vertices) for f in mesh.polygons]
    require(faces[:2] == [(0, 1, 2), (0, 2, 3)], body.name)
    a, b, c, d = points[:4]
    u = (b-a).normalized()
    depth = Vector((-u.y, u.x, 0))
    high = Vector((0, 0, .762))
    corner = (a+b)*.5 - .762*u
    corner.z = z - body.parent.location.z
    require((b-a).length > 2 and a.z < corner.z < d.z-1, body.name)
    i = len(points)
    front = [corner, corner+1.524*u, corner+1.524*u+high, corner+high]
    points.extend(front + [v+.10*depth for v in front])
    faces = faces[2:]
    for j in range(4):
        k = (j+1) % 4
        faces.append((j, k, i+k, i+j))
        # The stone sill and brick head already span the recess. Add only the two jamb returns.
        if j in (1, 3):
            faces.append((i+j, i+k, i+k+4, i+j+4))
    mesh.clear_geometry()
    mesh.from_pydata(points, [], faces)
    mesh.update()
    require(not mesh.validate() and len(mesh.materials) == 1, body.name)
    return corner, math.atan2(u.y, u.x)


def add_window(path, library, test):
    oid, pid, z = test
    reopen(path, IO)
    root = bpy.data.objects[oid]
    corner, yaw = open_wall(root.children[0], z)
    with bpy.data.libraries.load(str(library), link=True, relative=True) as (_, target):
        target.meshes = [PART]
    window = object_in(root.users_collection[0], pid, target.meshes[0])
    window.parent = root
    window.location = corner
    window.rotation_euler.z = yaw
    window['placement_id'] = pid
    window['window'] = True
    save(path, IO)


def change_roof(path):
    reopen(path, IO)
    root = bpy.data.objects[TESTS[0][0]]
    body = next(obj for obj in root.children if not obj.get('window'))
    top = max(v.co.z for v in body.data.vertices)
    for v in body.data.vertices:
        if abs(v.co.z-top) < 1e-5:
            v.co.z += 1.25
    body.data.update()
    root.name = 'Renamed cross-tile trial'
    save(path, IO)


def extend(mesh, current, amount=.10):
    vertices = [v for v in mesh.vertices if abs(v.co.y + current) < 1e-5]
    require(len(vertices) == 4, (mesh.name, len(vertices)))
    for v in vertices:
        v.co.y -= amount
    mesh.update()


def shared_change(library, paths, report, stage):
    for test, path in zip(TESTS, paths):
        reopen(path, IO)
        window = bpy.data.objects[test[1]]
        local = stage in ('shared2', 'finish') and test[1] == 'C0_W1'
        require(window.parent['project_id'] == test[0] and window.data.name == (VARIANT if local else PART), test)
        if not local:
            check_link(window.data, library)
        else:
            require(not window.data.library and window.data.users == 1, test)
        for block in window.data.materials:
            check_link(block, library)
        report['links'].setdefault(stage, {})[test[1]] = dict(
            mesh=window.data.name, library=None if local else window.data.library.filepath,
            finishes=[mat.name for mat in window.data.materials], finishes_library=str(library))
    require(not library.samefile(LIBRARY) and library.stat().st_nlink == 1, library)
    reopen(library, IO)
    require(not bpy.data.libraries and Path(bpy.data.filepath).resolve() == library, library)
    mesh = bpy.data.meshes[PART]
    if stage == 'fit':
        require(sha(library) == sha(LIBRARY), library)
        head = [v for v in mesh.vertices if abs(v.co.z-.763) < 1e-5]
        require(len(head) == 4, 'Unexpected head profile')
        for v in head:
            v.co.z = .762
        mesh.update()
    elif stage == 'shared':
        extend(mesh, .065)
    elif stage == 'shared2':
        extend(mesh, .165, .040)
    elif stage == 'finish':
        shader = bpy.data.materials['Steel'].node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = (.24, .065, .035, 1)
        bpy.data.materials['Steel'].diffuse_color = (.24, .065, .035, 1)
    save(library, IO)


def variant_change(path):
    reopen(path, IO)
    window = bpy.data.objects['C0_W1']
    window.data = window.data.copy()
    window.data.name = VARIANT
    extend(window.data, .025)
    save(path, IO)


def by_name(doc, key):
    return {o['name']: o for o in doc[key]}


def signatures(doc):
    """Per-ID identity independent of vertex numbers, actor pivot and batch boundaries."""
    result = {}
    instances = by_name(doc, 'instances')
    for m in doc['meshes']:
        for obj in m['objects']:
            pivot = instances[m['name']]['position']
            start, count = obj['start'], obj['count']
            world = [[digits(a+b for a, b in zip(m['vertices'][idx], pivot)) for idx in face]
                     for face in m['faces'][start:start+count]]
            materials = [m['materials'][slot] for slot in m['slots'][start:start+count]]
            result[obj['id']] = stamp([obj['pivot'], obj['yaw'], world, materials, m['collision'], m['visible']])
    return result


def changed(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def validate(stage, old, doc):
    meshes = by_name(doc, 'meshes')
    actors = by_name(doc, 'instances')
    require(len(meshes) == len(doc['meshes']) and len(actors) == len(doc['instances']), stage)
    for pid in ['C0_W1', 'C0_W2']:
        window = meshes[actors[pid]['mesh']]
        lo = min(v[1] for v in window['vertices'])
        sill = .065 if stage in ('base', 'base_repeat', 'roof') else .165
        if stage in ('shared2', 'finish', 'regroup') and pid == 'C0_W2':
            sill = .205
        require(abs(lo + sill) < 1e-6, (pid, lo))
        require(min(v[2] for v in window['vertices'] if v[2] > .7 and v[1] < 0) == .762, pid)
        head = min(v[1] for v in window['vertices'] if v[2] > .7625)
        expected = .125 if pid == 'C0_W1' and stage in ('variant', 'shared2', 'finish', 'regroup') else .025
        require(abs(head+expected) < 1e-6, (pid, head))
    if not old:
        return {}
    changes = {key: changed(by_name(old, key), by_name(doc, key)) for key in ('meshes', 'instances')}
    changes['objects'] = changed(signatures(old), signatures(doc))
    changes['materials'] = changed(old['materials'], doc['materials'])
    require(changes['materials'] == (['Steel'] if stage == 'finish' else []) and
            old['missing'] == doc['missing'], stage)
    if stage == 'finish':
        require(doc['materials']['Steel'] == [.24,.065,.035,.37,.53], stage)
    require(changes['objects'] == ([TESTS[0][0]] if stage == 'roof' else []), changes)
    if stage == 'regroup':
        require(all(actors[t[1]] == by_name(old, 'instances')[t[1]] for t in TESTS), stage)
    else:
        require(changes['instances'] == (['C0_W1'] if stage == 'variant' else []), changes)
        expected = {'base_repeat': [], 'roof': ['SM_C0_n04_p00_building_block'],
                    'shared': [PART], 'variant': [VARIANT], 'shared2': [PART], 'finish': []}
        require(changes['meshes'] == expected[stage], changes)
    return changes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', default='')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out = WORK/'runs'/args.run if args.run else WORK
    require(not args.run or args.run.isalnum(), args.run)
    require(out.resolve() == out and not (out/'seed').exists() and not (out/'edit').exists()
            and not (out/'export').exists(), f'Use a fresh --run value. Existing trial at {out}')
    require(bpy.app.version[:2] == (5, 2), bpy.app.version)
    report = dict(blender=bpy.app.version_string, io=IO, links={}, stages={}, scripts={
        f.name:sha(f) for f in (Path(__file__), Path(__file__).with_name('assembly.py'))})
    baseline = protected()
    write_new(out/'protected_before.json', baseline)
    report['protected'] = dict(count=len(baseline), digest=stamp(baseline), library=sha(LIBRARY),
                               manifest_sha256=sha(FROZEN/'protect/hashes.json'))
    report['revision'] = read(FROZEN/'.pipeline/greybox.json')['fingerprint']
    report['omitted_graphs'] = ['Stone.Normal.BUMP', 'Brick0.Normal.BUMP']
    inputs = [FROZEN/'greybox/tiles'/f'T_{tile}.json' for tile in TILES]
    paths = [out/'edit'/f'T_{tile}.blend' for tile in TILES]
    library = out/'edit/Library/Architecture.blend'
    library.parent.mkdir(parents=True)
    shutil.copyfile(LIBRARY, library)
    for source, path in zip(inputs, paths):
        original = out/'seed'/path.name
        seed(source, original, IO, out)
        shutil.copyfile(original, path)
    seeds = {p.name:sha(p) for p in (out/'seed').glob('*.blend')}
    previous = extract(paths, library, IO)
    require(protected() == baseline, 'Protected content changed')
    write_new(out/'export/seed.json', previous)
    report['seed'] = dict(scenes=seeds, ids=len(signatures(previous)), missing=len(previous['missing']),
                          protected=stamp(baseline))
    for test, path in zip(TESTS, paths):
        add_window(path, library, test)
    write_new(out/'registry/placements.json', {tile:{pid:[oid, True]}
              for tile, (oid, pid, _) in zip(TILES, TESTS)})
    shared_change(library, paths, report, 'fit')
    report['fitted_library'] = sha(library)
    report['registry'] = {p.name:sha(p) for p in (out/'registry').glob('*.json')}
    old = None
    for stage in ['base', 'base_repeat', 'roof', 'shared', 'variant', 'shared2', 'finish', 'regroup']:
        if stage == 'roof':
            change_roof(paths[0])
            before = sha(paths[0])
            try:
                seed(inputs[0], paths[0], IO, out)
            except FileExistsError:
                require(sha(paths[0]) == before, 'Seed refusal altered edited bytes')
                report['seed_refused_on_edited_sha256'] = before
            else:
                raise RuntimeError('Reseed unexpectedly succeeded')
            renamed = paths[0].with_name('Renamed.blend')
            paths[0].rename(renamed)
            try:
                seed(inputs[0], paths[0], IO, out)
            except FileExistsError as exc:
                require('already registered' in str(exc) and not paths[0].exists() and
                        sha(renamed) == before, 'Registry refusal altered edited bytes')
                report['renamed_seed_refused'] = str(exc)
                renamed.rename(paths[0])
            else:
                raise RuntimeError('Reseed after rename unexpectedly succeeded')
        elif stage in ('shared', 'shared2', 'finish'):
            shared_change(library, paths, report, stage)
        elif stage == 'variant':
            variant_change(paths[0])
        start = perf_counter()
        doc = extract(paths, library, IO, regroup=stage == 'regroup')
        target = out/'export'/f'{stage}.json'
        write_new(target, doc)
        elapsed = perf_counter()-start
        delta = validate(stage, old, doc)
        states = {p.name:sha(p) for p in [*paths, library]}
        if old:
            writes = changed(report['stages'][prior]['files'], states)
            expected = {'roof': [paths[0].name], 'shared': [library.name], 'variant': [paths[0].name],
                        'shared2': [library.name], 'finish': [library.name]}
            require(writes == expected.get(stage, []), (stage, writes))
        else:
            require(changed(signatures(previous), signatures(doc)) == sorted(t[0] for t in TESTS), stage)
        require(protected() == baseline and all(sha(out/'seed'/f) == h for f,h in seeds.items()), stage)
        report['stages'][stage] = dict(seconds=elapsed, sha256=sha(target), files=states,
             protected=stamp(baseline), changes=delta, meshes=len(doc['meshes']), instances=len(doc['instances']),
             triangles=sum(len(m['faces']) for m in doc['meshes']))
        print(stage, elapsed, delta, flush=True)
        prior, old = stage, doc
    require(sha(out/'export/base.json') == sha(out/'export/base_repeat.json'), 'Unstable export')
    write_new(out/'blender.json', report)


if __name__ == '__main__':
    main()
