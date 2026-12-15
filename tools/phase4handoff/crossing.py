"""C0 isolated crossing. Desktop Python handles selection and independent probe generation."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys

from audit import check, read, point_data, ROOT

def crossing_paths(args):
    world = 'geo_b4' if '--b4' in args else 'geo_b3'
    folder = 'crossing_b4' if '--b4' in args else 'crossing'
    return ROOT/'Saved/phase4c/builds'/world, ROOT/'Saved/phase4c/c0'/folder


WORLD, RUN = crossing_paths(sys.argv[1:])
ISO = ROOT/'Saved/phase4c/builds/iso_a'
FROZEN = ('-04_+00', '-03_+00', '-03_+03')
PAIRS = [('VGIN_RCL:650646','VGIN_RCL:625846'), ('VGIN_RCL:650648','VGIN_RCL:625846')]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(name, obj):
    check(RUN.resolve() == RUN, RUN)
    RUN.mkdir(exist_ok=True)
    with (RUN/name).open('x',encoding='utf-8') as out:
        json.dump(obj,out,sort_keys=True,indent=1,allow_nan=False)


def tile_file(world,key):
    return world/'greybox/tiles'/f'T_{key}.json'


def object_points(m,obj):
    start = obj['face_start']
    return [m['vertices'][i] for f in m['faces'][start:start+obj['face_count']] for i in f]


def choose(world):
    """Select whole objects from every owner, including road and rail features spanning tile edges."""
    result = {}
    groups = Counter()
    inputs = {}
    supports = {}
    for name, meta in sorted(read(world/'greybox/manifest.json')['tiles'].items()):
        if name == 'T_backdrop.json':
            continue
        path = world/'greybox/tiles'/name
        tile = read(path)
        ids = []
        for m in tile['meshes']:
            if m['kind'] not in ('road','rail','bridge_structure','barrier') and tile['tile'] not in (
                    '-05_-02','-04_-02','-05_-03','-04_-03'):
                continue
            for obj in m['objects']:
                oid = obj['id']
                pts = object_points(m,obj)
                if not pts:
                    continue
                x, y, _ = zip(*pts)
                if min(x)>-1950 or max(x)<-2260 or min(y)>-765 or max(y)<-1020:
                    continue
                if oid.startswith('pier:'):
                    if obj.get('deck') not in {p[0] for p in PAIRS}:
                        continue
                    supports[oid] = (obj.get('deck'), obj.get('lower'))
                ids.append(oid)
                groups[m['kind']] += 1
        if ids:
            check(sha(path) == meta['sha256'], name)
            result[tile['tile']] = sorted(ids)
            inputs[tile['tile']] = sha(path)
    return dict(selection=result, inputs=inputs, counts=groups, supports=supports)


def records(world,key):
    info = {}
    for m in read(tile_file(world,key))['meshes']:
        for obj in m['objects']:
            oid = obj['id']
            check(oid not in info, oid)
            pts = object_points(m,obj)
            info[oid] = dict(kind=m['kind'], geometry=hashlib.sha256(json.dumps(pts).encode()).hexdigest(),
                             count=obj['face_count'], collision=m['collision'])
    return info


def reconcile(diag):
    """Compare to V2's unedited seed by original ID, independent of batching or polygon numbering."""
    old_lookup = read(RUN.parent/'v2/seed_crosswalk.json')
    frozen = read(RUN.parent/'v2/export/seed.json')['inputs']
    corrected = read(WORLD/'greybox/manifest.json')['tiles']
    removed = {o['id']:o for o in diag['excluded_small_footprints'] if o['tile'] in FROZEN}
    report = {}
    for key in FROZEN:
        current = tile_file(WORLD,key)
        check(sha(tile_file(ISO,key)) == frozen[key] and
              sha(current) == corrected[current.name]['sha256'], key)
        a,b = records(ISO,key),records(WORLD,key)
        check(set(a) == {i for i,r in old_lookup.items() if r['tile'] == key}, key)
        empty = {k for k,r in a.items() if not r['count']}
        check(empty == {k for k,r in old_lookup.items() if r.get('excluded') and r['tile'] == key}, key)
        common = a.keys() & b.keys()
        report[key] = dict(old_count=len(a), new_count=len(b), retained=len(common),
            old_sha256=frozen[key], new_sha256=sha(current),
            same_geometry=sum(a[i]['geometry']==b[i]['geometry'] for i in common),
            changed_geometry=sorted(k for k in common if a[k]['geometry']!=b[k]['geometry']),
            added=sorted(b.keys()-a.keys()), dropped=sorted(a.keys()-b.keys()-empty),
            formerly_empty=sorted(empty), newly_resolved=sorted(empty & b.keys()),
            explicitly_excluded=sorted(empty & removed.keys()), unaccounted=sorted(empty-b.keys()-removed.keys()),
            collision_difference_vs_v2=sorted(k for k in common-empty if old_lookup[k]['collision']!=b[k]['collision']))
        check(not report[key]['unaccounted'], report[key])
        check(not (report[key]['dropped'] or report[key]['collision_difference_vs_v2']), report[key])
    return dict(tiles=report, excluded=removed)


def prepare():
    check(not (RUN/'plan.json').exists(), 'Crossing already prepared')
    report = choose(WORLD)
    diag = read(WORLD/'greybox/diagnostics.json')
    check(report['supports'] and report['counts']['barrier'], report['counts'])
    check(set(PAIRS)==set(report['supports'].values()),report['supports'])
    crossing, crossing2 = [next(c for c in diag['grade_separations']['crossings']
                                 if (c.get('upper'),c.get('lower')) == pair) for pair in PAIRS]
    stage = read(WORLD/'.pipeline/greybox.json')
    check(stage['outputs']['greybox/manifest.json']==sha(WORLD/'greybox/manifest.json') and
          stage['outputs']['greybox/diagnostics.json']==sha(WORLD/'greybox/diagnostics.json'),
          'Build stamp does not match corrected source')
    report.update(world=WORLD.name, revision=stage['fingerprint'], manifest=sha(WORLD/'greybox/manifest.json'),
                  diagnostics=sha(WORLD/'greybox/diagnostics.json'), crossing=crossing, crossing2=crossing2,
                  selection_script=sha(Path(__file__)))
    write('reconciliation.json',reconcile(diag))
    write('plan.json',report)
    print(report['counts'], report['crossing'], report['supports'])


def height(tris, x,y):
    hits = []
    for (a,b,c),(d,e,g),(h,i,j) in zip(*[iter(tris)]*3):
        det=(d-a)*(i-b)-(e-b)*(h-a)
        if abs(det)<1e-9:
            continue
        u=((x-a)*(i-b)-(y-b)*(h-a))/det
        v=((y-b)*(d-a)-(x-a)*(e-b))/det
        if min(u,v,1-u-v)>=-1e-7:
            hits.append(c+u*(g-c)+v*(j-c))
    check(hits and max(hits)-min(hits)<.001, (x,y,hits))
    return hits[0]


def clearances(index, crossing):
    """Intersect the actual visual beam bottom with the road's triangle edges in plan.

    The road elevation and the lower beam edge are affine within each interval,
    so their minimum difference occurs at an endpoint.
    """
    import shapely as sh
    lower = index[crossing['lower']][2]
    upper = index[crossing['upper']][2]
    deck = sh.union_all([sh.Polygon([p[:2] for p in tri]) for tri in zip(*[iter(upper)]*3)])
    road_tris = [sh.Polygon([p[:2] for p in tri]) for tri in zip(*[iter(lower)]*3)]
    road = sh.union_all(road_tris)
    vicinity = sh.Point(crossing['xy']).buffer(18)
    gaps = []
    supports = {}
    for oid, (m, obj, points) in index.items():
        if oid.startswith('pier:') and obj['deck']==crossing['upper'] and obj.get('lower')==crossing['lower']:
            outline = sh.MultiPoint([v[:2] for v in points]).convex_hull
            width = outline.distance(road)
            check(width > .99, ('Pier clearance', oid, width))
            supports[oid] = round(width,5)
        if not oid.startswith('fascia:'):
            continue
        lows = {}
        segments = set()
        for tri in zip(*[iter(points)]*3):
            for x,y,z in tri:
                lows[x,y] = min(lows.get((x,y),math.inf), z)
            edge = tuple(sorted(set(v[:2] for v in tri)))
            if len(edge)==2:
                segments.add(edge)
        for a,b in sorted(segments):
            edge = sh.LineString([a,b])
            if (not edge.intersects(vicinity) or not edge.intersects(road)
                    or edge.interpolate(.5,normalized=True).distance(deck.boundary) > .01):
                continue
            for tri in road_tris:
                for x,y in sh.get_coordinates(edge.intersection(tri)):
                    p = sh.Point(x,y)
                    if not vicinity.contains(p):
                        continue
                    u = edge.project(p, normalized=True)
                    beam_z = lows[a] + u*(lows[b]-lows[a])
                    road_z = height(lower, x, y)
                    gaps.append([float(v) for v in (beam_z-road_z,x,y,beam_z,road_z)])
    check(gaps and min(gaps)[0] > 2.05 and supports, ('Beam/road headroom', gaps[:3], supports))
    return dict(min_beam_clearance_m=round(min(gaps)[0],5),critical_xy_beam_road_m=min(gaps)[1:],
                checked_endpoints=len(gaps),support_road_distances_m=supports)


def trace_points(index, crossing, crossing2):
    # Use the original projected linework only to choose XY probes.
    # Each elevation comes from barycentric interpolation of the exported Blender triangles.
    os.environ['PHASE4C_OUT'] = str(RUN)
    sys.path.insert(0,str(ROOT/'tools/phase4c'))
    import common
    import layers
    import shapely as sh
    lines = {f"VGIN_RCL:{r['id']}":r['geom'] for r in layers.roads()}
    lines.update({f"NTAD_NARN:{r['id']}":r['geom'] for r in layers.rail()})
    probes = dict(xy=crossing['xy'], xy2=crossing2['xy'], supports=[], barriers=[], neighbors=[])
    for side in ['upper','lower','upper2']:
        query = crossing2 if side=='upper2' else crossing
        oid = query['upper' if side=='upper2' else side]
        m, obj, points = index[oid]
        line = lines[oid]
        s = line.project(sh.Point(*query['xy']))
        samples = []
        span = 24 if side == 'lower' else 30
        check(span < s < line.length-span, (oid,s))
        for d in range(-span,span+1,2):
            pt = line.interpolate(s+d)
            samples.append([round(n,5) for n in (pt.x,pt.y,height(points,pt.x,pt.y))])
        width = 5+4*obj['tracks'] if m['kind']=='rail' else obj['width_m']
        probes[side] = dict(id=oid,tile=m['tile'],kind=m['kind'],width_m=width,samples=samples)
    for oid,(m,obj,points) in index.items():
        if oid.startswith('pier:'):
            check(m['visible'] and m['collision'], oid)
            probes['supports'].append(oid)
        elif m['kind']=='barrier':
            check(not m['visible'] and m['collision'], oid)
            probes['barriers'].append(oid)
        elif m['kind'] in ('road','rail') and m['tile']!='-05_-02':
            centers = [tuple(sum(row)/3 for row in zip(*tri)) for tri in zip(*[iter(points)]*3)]
            mid = min(centers,key=lambda p:math.dist(p[:2],crossing['xy']))
            probes['neighbors'].append(dict(id=oid,tile=m['tile'],kind=m['kind'],sample=list(mid)))
    lower = probes['lower']['samples']
    for suffix,entry in [('',crossing),('2',crossing2)]:
        gap = height(index[entry['upper']][2],*entry['xy'])-height(index[entry['lower']][2],*entry['xy'])
        check(gap>3.5 and probes['supports'] and probes['barriers'] and probes['neighbors'], gap)
        probes['surface_gap_m'+suffix] = round(gap,5)
        probes['clearances'+suffix] = clearances(index,entry)
    x,y,z = lower[len(lower)//2-2]
    probes['views'] = {}
    for k,E in [('approach',lower[0]), ('return',lower[-1])]:
        probes['views'][k] = dict(eye=[*E[:2],E[2]+1.68],target=[x,y,z+2.75],fov=65)
    probes['views']['oblique'] = dict(eye=[x-20,y+36,z+16],target=[x,y,z+3],fov=65)
    return probes


def fascia_joint(index):
    """At each global parapet endpoint compare beam, visible parapet, deck and blocker in world meters."""
    def heights(points):
        result = {}
        for x,y,z in points:
            result.setdefault((round(x,3), round(y,3)), set()).add(z)
        return result

    side = heights(p for k,v in index.items() if k.startswith('fascia:') for p in v[2])
    gaps, errors = [], []
    for upper,_ in PAIRS:
        deck = heights(index[upper][2])
        panels = heights(p for k,v in index.items() if k.startswith('parapet:'+upper+':') for p in v[2])
        check(panels and panels.keys() <= side.keys() & deck.keys(), upper)
        for xy, values in panels.items():
            z = sorted(side[xy])
            check(len(z) in (3,4) and len(deck[xy])==1, (upper,xy,z))
            gaps.append(z[-2]-z[1])
            offsets = [z[1], z[-2], min(deck[xy]), min(values)]
            errors.append(max(offsets)-min(offsets))
    return dict(endpoints=len(gaps), beam_parapet_max_gap_mm=round(max(gaps)*1000,4),
                max_vertical_spread_mm=round(max(errors)*1000,4))


def audit():
    plan = read(RUN/'plan.json')
    check(plan['manifest']==sha(WORLD/'greybox/manifest.json') and
          plan['diagnostics']==sha(WORLD/'greybox/diagnostics.json'), 'Build changed during trial')
    transfer = read(RUN/'export/base.json')
    index = point_data(transfer)
    crosswalk = {}
    error = 0
    for tile,ids in plan['selection'].items():
        src = tile_file(WORLD,tile)
        check(sha(src) == plan['inputs'][tile],tile)
        for m in read(src)['meshes']:
            for obj in m['objects']:
                oid = obj['id']
                if oid not in ids:
                    continue
                batch,info,points = index[oid]
                check(batch['kind']==m['kind'] and batch['tile']==tile and batch['collision']==m['collision']
                      and batch['visible']==m['visible'] and info['source_start']==obj['face_start']
                      and info['count']==obj['face_count'],oid)
                error = max(error,max(math.dist(a,b) for a,b in zip(points,object_points(m,obj),strict=True)))
                crosswalk[oid] = dict(tile=tile,collision=batch['collision'],original=m['name'],
                    source_start=obj['face_start'],mesh=batch['name'],start=info['start'],count=info['count'])
    check(set(crosswalk)==set(index) and error<.0001, error)
    probes = trace_points(index,plan['crossing'],plan['crossing2'])
    report = dict(counts=plan['counts'], max_seed_error_mm=error*1000, id_count=len(crosswalk),
                  clearances=probes['clearances'], clearances2=probes['clearances2'],
                  surface_gap_m2=probes['surface_gap_m2'], audit_sha256=sha(Path(__file__)),
                  supports=probes['supports'], barriers=len(probes['barriers']), surface_gap_m=probes['surface_gap_m'])
    if WORLD.name == 'geo_b4':
        previous = point_data(read(RUN.parent/'crossing/export/base.json'))
        changes = sorted(k for k in index if k in previous and previous[k][2]!=index[k][2])
        check(set(index)==set(previous), 'Crossing IDs changed')
        report['b3_to_b4'] = dict(before=fascia_joint(previous), after=fascia_joint(index),
                                 changed_geometry=changes)
        check(report['b3_to_b4']['after']['max_vertical_spread_mm'] < .1, report['b3_to_b4'])
    write('seed_crosswalk.json',crosswalk)
    write('probes.json',probes)
    write('audit.json',report)
    print(report)


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--b4',action='store_true',help='Use the separate geo_b4 build and crossing_b4 run')
    parser.add_argument('action',choices=['prepare','audit'])
    args=parser.parse_args()
    prepare() if args.action=='prepare' else audit()
