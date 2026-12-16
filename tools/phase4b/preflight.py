"""Read-only WilliamPilot context audit. Run in background Blender 5.2, see README."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from art_stage import WORK, bodies, copy_scene, hashes, intersections, pilot
from assembly import BUILDINGS, read, require, sha, stamp
from trial import changed, signatures

CROWN_GRADE = '92d2eaedcd89cfa609eda0bbede39dac2997df769adf22c31b23d3ee37496c5d'


def source_warnings(report):
    """A later save need not invalidate an intentionally frozen preview."""
    warnings = {}
    for rel, record in report['sources'].items():
        path = WORK/rel/pilot.SCENE
        require(path.is_relative_to(WORK) and path.resolve()==path, 'Invalid author path '+rel)
        if not path.is_file():
            warnings[rel] = 'Listed working scene unavailable'
        elif sha(path)!=record['scene']:
            warnings[rel] = 'Working scene differs from frozen preview input'
    if report['script']!=sha(HERE/'art_stage.py'):
        warnings['art_stage.py'] = 'Staging script differs from recorded version'
    return warnings


def source_flags(owners):
    """Blender polygon information is lost in the triangulated transfer."""
    flags = {}
    for pid, obj in bodies().items():
        if obj.parent['project_id'] not in owners:
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        rows = []
        for i, tri in enumerate(mesh.loop_triangles):
            dot = tri.normal.dot(mesh.polygons[tri.polygon_index].normal)
            if dot < 0 or tri.area < 1e-7:
                rows.append(dict(triangle=i, polygon=tri.polygon_index, dot=round(dot, 6),
                                 area_m2=tri.area))
        if rows:
            flags[pid] = rows
    return flags


def normal(vertices, face):
    # Work in integer micrometres. Float32 cross products at map coordinates
    # can flatten small but nonzero slivers in the six-decimal export.
    a, b, c = (vertices[i] for i in face)
    x, y, z = (u-v for u, v in zip(b, a))
    X, Y, Z = (u-v for u, v in zip(c, a))
    return Vector((y*Z-z*Y, z*X-x*Z, x*Y-y*X)).normalized()


def topology(vertices, faces, grounds, oid, errors, ray_top):
    points = {i: tuple(round(c*1e6) for c in vertices[i]) for f in faces for i in f}
    normals = [normal(points, f) for f in faces]
    edges = defaultdict(list)
    for i, f in enumerate(faces):
        for a, b in zip(f, f[1:]+f[:1]):
            edges[min(a,b), max(a,b)].append((a,b,i))
    folds, depths = [], []
    for uses in edges.values():
        a, b, i = uses[0]
        if len(uses) > 1:
            if len(uses) != 2 or uses[1][:2] != (b,a):
                errors.append((oid, 'Nonmanifold or inconsistent winding', uses))
            elif normals[i].dot(normals[uses[1][2]]) < -.99999:
                folds.append([i, uses[1][2]])
            continue
        # Keep the original quarter points, subdividing long edges to <=0.5 m.
        steps = 4*max(1, math.ceil(math.dist(vertices[a], vertices[b])/2))
        for step in range(steps+1):
            t = step/steps
            x, y, z = (u*(1-t)+v*t for u,v in zip(vertices[a], vertices[b]))
            hits = [tree.ray_cast((x,y,ray_top), (0,0,-1))[0] for tree in grounds.values()]
            depth = max((p.z-z for p in hits if p is not None), default=None)
            if depth is None or depth <= 0:
                errors.append((oid, 'Unverified or exposed boundary', a, b, t, depth))
                break
            depths.append(depth)
    return dict(folds=folds, collinear=[i for i,n in enumerate(normals) if not n.length],
                boundary_edges=sum(len(u)==1 for u in edges.values()),
                min_burial_m=round(min(depths), 4) if depths else None)


def tree(mesh, faces):
    # Compact each parent's indices before constructing all neighbor trees.
    indices = {}
    local = [[indices.setdefault(i, len(indices)) for i in face] for face in faces]
    return BVHTree.FromPolygons([mesh['vertices'][i] for i in indices], local, all_triangles=True)


def building_trees(data):
    return {o['id']:tree(m, m['faces'][o['start']:o['start']+o['count']])
            for m in data['meshes'] if m['kind'] in BUILDINGS for o in m['objects']}


def contacts(blocks, owners):
    require(owners <= blocks.keys(), owners-blocks.keys())
    pairs = {}
    for a in sorted(owners):
        for b in blocks:
            if a==b or (b in owners and b<a):
                continue
            hits = blocks[a].overlap(blocks[b])
            if hits:
                pairs[f'{a} {b}'] = len(hits)
    return pairs


def audit(data, owners, grade, expect_grade=None):
    require(all(i['position']==[0,0,0] and i['yaw']==0 for i in data['instances']), 'Expected C1 world coordinates')
    layers = {m['name']:m for m in data['meshes'] if m['kind'] in ('terrain','road')}
    grade_sha = None
    require(grade or expect_grade is None, '--expect-grade requires --grade')
    if grade:
        expected = set(layers) | {'M_Ground','M_Junction','M_Road','M_Sidewalk','SM_RoadExtension'}
        require(grade.is_file(), f'Missing reviewed grade snapshot {grade}')
        grade_sha = sha(grade)
        expected_sha = CROWN_GRADE if expect_grade is None else expect_grade.lower()
        require(grade_sha==expected_sha, f'Grade SHA-256 mismatch. Expected {expected_sha}, got {grade_sha}')
        layers = read(grade)
        require(sha(grade)==grade_sha and set(layers)==expected and all(
            m['vertices'] and m['faces'] for m in layers.values()), 'Expected seven intact Context grade layers')
    grounds = {k:tree(m,m['faces']) for k,m in layers.items()}
    ray_top = max(v[2] for m in layers.values() for v in m['vertices'])+1
    blocks = building_trees(data)
    errors, checks, slots = [], {}, {}
    for m in data['meshes']:
        if m['kind'] not in BUILDINGS:
            continue
        used = set(m['slots'])
        slots[m['name']] = len(m['materials'])
        unused = [name for i,name in enumerate(m['materials']) if i not in used]
        if unused:
            errors.append((m['name'], 'Unused batch slots', unused))
        for obj in m['objects']:
            oid = obj['id']
            if oid not in owners:
                continue
            faces = m['faces'][obj['start']:obj['start']+obj['count']]
            checks[oid] = topology(m['vertices'], faces, grounds, oid, errors, ray_top)
            for k, ground in grounds.items():
                if k not in ('M_Ground','SM_WP_C1_terrain_block'):
                    hits = blocks[oid].overlap(ground)
                    if hits:
                        errors.append((oid, 'Street contact', k, len(hits), hits[:4]))
    pairs = contacts(blocks, owners)
    self_hits = intersections(data, owners)
    for k,v in self_hits.items():
        if v['intersections']:
            errors.append((k, 'Nonadjacent self-intersection', v))
    return dict(errors=errors, layers=sorted(layers), grade_sha256=grade_sha, batch_slots=slots, parents=len(owners),
                audited_parents=sorted(owners), triangles=sum(v['triangles'] for v in self_hits.values()), contacts=pairs,
                topology={k:v for k,v in checks.items() if any(v.values())})


def run(stage, grade, expect_grade=None):
    require(bpy.app.version[:2]==(5,2), 'Use Blender 5.2')
    registry = read(HERE/'ue_registry.json')
    owners = set(registry['changed'])
    require(owners and owners=={pid.split('/')[0] for pid in registry['parts']}, 'Context parent list mismatch')
    installed = pilot.WORK/'publish/current.json'
    require(installed.is_file(), f'Missing {installed}. For a fresh checkout run the normal Blender '
            'pilot export (-P tools/phase4handoff/pilot.py -- export) first. See tools/phase4handoff/README.md')
    require(sha(installed)==registry['source'], 'Published transfer differs from installed Context')
    path = installed
    if stage:
        require(stage.isalnum(), stage)
        folder = WORK/'artist'/stage
        report = read(folder/'report.json')
        path = folder/'current.json'
        require(report['baseline']==registry['source'] and report['export']==sha(path)
                and report['before']==hashes(pilot.SOURCE), 'Stale stage')
        with tempfile.TemporaryDirectory(dir=pilot.WORK) as tmp:
            scratch = Path(tmp)/'merged'
            copy_scene(folder/'merged', scratch)
            require(hashes(scratch)==report['merged'], 'Staged source changed')
            data = pilot.transfer(scratch)
        baseline = read(installed)
        require(stamp(baseline)==registry['source'], 'Published transfer changed during preflight')
        delta = changed(signatures(baseline), signatures(data))
        require(delta==report['changed']['objects'], 'Stage parent list changed')
        owners.update(delta)
    else:
        data = pilot.transfer(pilot.SOURCE)
    digest = stamp(data)
    require(digest==sha(path)==(report['export'] if stage else registry['source']),
            'Blender export differs from transfer or receipt')
    result = audit(data, owners, grade, expect_grade)
    result.update(transfer=digest, source_flags=source_flags(owners))
    if stage:
        # Include newly edited parents in both scans, even for their old contacts.
        prior = contacts(building_trees(baseline), owners)
        current = result['contacts']
        result.update(baseline=registry['source'], staged_parents=delta, source_warnings=source_warnings(report),
                      baseline_contacts=prior, changed_contacts=sorted(
                          k for k in current.keys() & prior.keys() if current[k]!=prior[k]),
                      added_contacts=sorted(current.keys()-prior.keys()),
                      lost_contacts=sorted(prior.keys()-current.keys()))
    print(json.dumps(result, indent=2, sort_keys=True))
    require(not result['errors'], 'Preflight failures above')
    print('Structural checks passed. Inspect source flags, topology and contacts before acceptance.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', help='Fresh art_stage label relative to Saved/phase4b/artist')
    parser.add_argument('--grade', type=Path, help='Seven-layer Context grade snapshot, local metres')
    parser.add_argument('--expect-grade', help='SHA-256 from a separately reviewed replacement grade snapshot')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    run(args.stage, args.grade, args.expect_grade)
