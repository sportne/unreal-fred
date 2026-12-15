"""Independent source-to-transfer checks. Run with desktop Python from any directory."""
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Saved/phase4c/c0/v2'
SOURCE = ROOT/'Saved/phase4c/builds/iso_a/greybox/tiles'


def read(path):
    return json.loads(path.read_bytes())


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def point_data(doc):
    lookup = {}
    actors = {i['mesh']: i for i in doc['instances'] if 'parent' not in i}
    for m in doc['meshes']:
        check(len(m['slots']) == len(m['faces']), m['name'])
        check(set(m['slots']) == set(range(len(m['materials']))), m['name'])
        if m['kind'] == 'window':
            continue
        actor = actors[m['name']]
        check(actor['yaw'] == 0, actor)
        pos = actor['position']
        cursor = 0
        for obj in m['objects']:
            start = obj['start']
            check(start == cursor and obj['id'] not in lookup, obj)
            cursor += obj['count']
            points = [tuple(v+p for v,p in zip(m['vertices'][i], pos))
                      for face in m['faces'][start:cursor] for i in face]
            lookup[obj['id']] = (m, obj, points)
        check(cursor == len(m['faces']), m['name'])
    return lookup


def window_fits(doc):
    walls = point_data(doc)
    result = {}
    for actor in doc['instances']:
        if 'parent' not in actor:
            continue
        pid = actor['id']
        mesh = next(m for m in doc['meshes'] if m['name'] == actor['mesh'])
        check(mesh['collision'], pid)
        material_z = {}
        for material in ('Stone','Steel','Brick0'):
            material_z[material] = [mesh['vertices'][i][2] for f,s in zip(mesh['faces'],mesh['slots'])
                                    if mesh['materials'][s] == material for i in f]
        bottom = min(material_z['Steel'])-max(material_z['Stone'])
        top = min(material_z['Brick0'])-max(material_z['Steel'])
        check(bottom == top == 0, pid)
        xyz = walls[actor['parent']][2]
        local = []
        angle = math.radians(actor['yaw'])
        for p in xyz:
            x,y,z = (u-v for u,v in zip(p,actor['position']))
            local.append((x*math.cos(angle)+y*math.sin(angle), y*math.cos(angle)-x*math.sin(angle), z))
        tris = [local[i:i+3] for i in range(0,len(local),3)]
        for elevation in (0,.762):
            check(not any(all(abs(p[2]-elevation)<.0001 for p in tri) for tri in tris),
                  'Wall overlaps sill or head '+pid)
        errors = [min(math.dist(p,(x,y,z)) for p in local)
                  for x in (0,1.524) for y in (0,.1) for z in (0,.762)]
        check(max(errors)<.0001, pid)
        result[pid] = dict(jamb_corner_max_error_mm=max(errors)*1000, sill_gap_mm=bottom,
                           head_gap_mm=top, coplanar_wall_faces=0, collision=mesh['collision'])
    check(set(result)=={'C0_W1','C0_W2'}, 'Missing windows')
    return result


def audit():
    doc = read(OUT/'export/seed.json')
    entries = point_data(doc)
    excluded = {o['id']: o for o in doc['missing']}
    crosswalk = {}
    counts = Counter()
    max_error = 0
    bounds = {}
    for key, digest in doc['inputs'].items():
        path = SOURCE/f'T_{key}.json'
        check(hashlib.sha256(path.read_bytes()).hexdigest() == digest, path)
        for m in read(path)['meshes']:
            for original in m['objects']:
                oid = original['id']
                check(oid not in crosswalk, oid)
                building = m['kind'].startswith('building')
                collision = original['zone'] == 'play' if building else m['collision']
                n, start = original['face_count'], original['face_start']
                if n == 0:
                    check(oid in excluded and oid not in entries and excluded[oid]['collision'] == collision, oid)
                    crosswalk[oid] = dict(tile=key, excluded=True)
                    counts['excluded'] += 1
                    counts['excluded_flag_changes'] += collision != m['collision']
                    continue
                batch, info, points = entries[oid]
                check(batch['tile'] == key and batch['kind'] == m['kind'] and batch['visible'] == m['visible']
                      and batch['collision'] == collision and info['source_id'] == oid
                      and info['source_start'] == start and info['count'] == info['source_count'] == n, oid)
                for attr in original.keys() - {'face_start', 'face_count'}:
                    check(original[attr] == info[attr], (oid, attr))
                source = [m['vertices'][idx] for face in m['faces'][start:start+n] for idx in face]
                error = max(math.dist(p,q) for p,q in zip(points, source, strict=True))
                check(error < .0001, (oid, error))
                max_error = max(max_error, error)
                crosswalk[oid] = dict(tile=key, collision=collision, original=m['name'], source_start=start,
                                      mesh=batch['name'], start=info['start'], count=n)
                counts['triangles'] += n
                counts['buildings' if building else 'site'] += 1
                if m['collision'] != collision:
                    counts['corrected_'+key] += 1
                if building and key in ('-04_+00','-03_+00'):
                    x = [v[0] for v in points]
                    if min(x) < -1500 < max(x):
                        bounds[oid] = [round(min(x),3), round(max(x),3)]
                if 'ODbL' in original.get('height_src',''):
                    counts['ODbL_reference_only'] += 1
    check(set(entries).union(excluded) == set(crosswalk), 'Extra output IDs')
    check('VGIN:2310788' in bounds, 'Edge example missing')
    before = point_data(read(OUT/'export/base.json'))
    after = point_data(read(OUT/'export/variant.json'))
    witness = 'VGIN:2310788'
    for oid in entries:
        a,b = before[oid][2], after[oid][2]
        if oid == witness:
            for (x,y,z), (X,Y,Z) in zip(a,b,strict=True):
                check(x == X and y == Y and abs(Z-z-(1.25 if z > 48 else 0)) < .00001, oid)
        else:
            check(a == b, oid)
    report = dict(counts=counts, cross_tile_x_m=bounds, max_seed_error_mm=max_error*1000,
                  fits=window_fits(read(OUT/'export/finish.json')),
                  roof_before_after_m=[max(p[2] for p in table[witness][2]) for table in (before,after)])
    print(json.dumps(report, indent=2))
    (OUT/'audit.json').write_text(json.dumps(report, indent=2))
    (OUT/'seed_crosswalk.json').write_text(json.dumps(crosswalk, sort_keys=True, indent=2))


if __name__ == '__main__':
    audit()
