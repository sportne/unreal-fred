"""Measure actual exported sides and installed road footprints against the VGIN alignments."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math

import regional_plan as rp
from geometry import ROOT, read, save
import numpy as np
import shapely as sh

OUT = rp.OUT
GEO = OUT.parent/'geo'


def merged(pairs):
    """Union overlapping station ranges. Never bridge a visible gap."""
    result = []
    for a, b in sorted(pairs):
        if b - a <= 1.e-8:
            continue
        if result and a <= result[-1][1] + 1.e-7:
            result[-1][1] = max(b, result[-1][1])
        else:
            result.append([a, b])
    return result


def ranges(line, polygon):
    """Intersect at each straight section so a closed link returns to its last station."""
    coords = sh.get_coordinates(line)
    lengths = np.linalg.norm(np.diff(coords, axis=0), axis=1)
    legs = sh.linestrings(np.stack([coords[:-1], coords[1:]], axis=1))
    parts, indices = sh.get_parts(sh.intersection(legs, polygon), return_index=True)
    keep = sh.length(parts) > 1.e-8
    indices, parts = indices[keep], parts[keep]
    offsets = np.r_[0., np.cumsum(lengths)][indices]
    a = offsets + sh.line_locate_point(legs[indices], sh.get_point(parts, 0))
    b = offsets + sh.line_locate_point(legs[indices], sh.get_point(parts, -1))
    return merged(zip(np.minimum(a, b).tolist(), np.maximum(a, b).tolist()))


def footprint(triangles):
    parts = sh.polygons(triangles)
    parts = parts[sh.area(parts) > 0]
    # Fast path for a triangulation with shared edges. Overlapping bridge faces need union.
    poly = sh.coverage_union_all(parts)
    if not poly.is_valid:
        poly = sh.union_all(parts)
    if not poly.is_valid:
        raise ValueError('Invalid road footprint')
    return poly


def base_area(key, area, links):
    """Cache the real pavement outlines and same-ID station coverage by source hash."""
    blob = (ROOT/area['input']).read_bytes()
    if hashlib.sha256(blob).hexdigest() != area['sha256']:
        raise ValueError(('Changed transfer', key))
    cache = OUT/'footprints'/f'{key}.json'
    # An edited alignment can change station measurements even when the
    # published pavement remains byte-identical.
    axes = {i: links[i]['xy'] for i in area['ids']}
    policy = 'v2-' + hashlib.sha256(json.dumps(axes, sort_keys=True).encode()).hexdigest()
    if cache.exists():
        existing = read(cache)
        if existing['policy'] == policy and existing['sha256'] == area['sha256']:
            return existing['pieces']
    data = json.loads(blob)
    pivots = {o['mesh']: o['position'] for o in data['instances']}
    pieces = {}
    for mesh in data['meshes']:
        if mesh['kind'] != 'road':
            continue
        xy = (np.array(mesh['vertices']) + pivots[mesh['name']])[:, :2]
        faces = np.array(mesh['faces'])
        for obj in mesh['objects']:
            i = obj.get('origin_id', obj['id']).split(':')[1]
            if i in pieces:
                raise ValueError(('Ambiguous owner in one transfer', key, i))
            start = obj['start']
            poly = footprint(xy[faces[start:start+obj['count']]])
            line = sh.LineString(links[i]['xy'])
            rings = [np.round(sh.get_coordinates(r), 2).tolist()
                     for p in sh.get_parts(poly.simplify(.03)) for r in sh.get_rings(p)]
            pieces[i] = dict(area_m2=poly.area, spans=ranges(line, poly), rings=rings)
    cache.parent.mkdir(parents=True, exist_ok=True)
    save(cache, dict(pieces=pieces, policy=policy, sha256=area['sha256']))
    return pieces


def footprints(plan):
    by_area = {}
    for key, area in plan['areas'].items():
        pieces = base_area(key, area, plan['links'])
        if sorted(pieces) != area['ids']:
            raise ValueError(('Road IDs changed', key))
        by_area[key] = pieces
    return by_area


def output(scope, plan):
    """Verify each published object's road material, including every protected face."""
    folder = GEO/scope
    result = defaultdict(list)
    manifest = read(folder/'manifest.json')
    if sorted(entry['area'] for entry in manifest) != sorted(plan['areas']):
        raise ValueError('Incomplete export')
    for entry in manifest:
        key = entry['area']
        blob = (folder/f'{key}.json').read_bytes()
        if hashlib.sha256(blob).hexdigest() != entry['sha256']:
            raise ValueError(('Output changed', key))
        road = json.loads(blob)['road']
        segs = read(folder/f'{key}_segments.json')
        n = 0
        for i in plan['areas'][key]['ids']:
            rec = plan['links'][i]
            owner, = [o for o in rec['owners'] if o['area'] == key]
            n += owner['count']
            materials = set(road['material'][owner['start']:owner['start']+owner['count']])
            expected = 'Road' if rec['treatment'] == 'original' else 'Asphalt'
            if materials != {expected}:
                raise ValueError(('Unexpected treatment', key, i, materials, expected))
        if n != len(road['faces']) or n != len(road['material']):
            raise ValueError(('Face count changed', key))
        length = 0
        for i, sides in segs.items():
            if i not in plan['areas'][key]['ids']:
                raise ValueError(('Unknown roadside', key, i))
            for e in sides.get('full', []):
                if plan['links'][i]['treatment'] != 'full':
                    raise ValueError(('Walk outside plan', key, i))
                length += math.dist(e[:2], e[2:])
                result[i].append(e)
        if abs(length - entry['full_m']) > .001:
            raise ValueError(('Side length mismatch', key, length, entry['full_m']))
    return manifest, result


def project(line, edges):
    """Measure the covered side of the line at each exported road edge."""
    left, right = [], []
    if edges:
        xy = np.array(edges).reshape(-1, 2, 2)
        st = np.sort(sh.line_locate_point(line, sh.points(xy)), axis=1)
        pts = st.mean(axis=1)
        a = sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(pts-.01, 0)))
        b = sh.get_coordinates(sh.line_interpolate_point(line, pts+.01))
        v, w = b-a, xy.mean(axis=1)-a
        signs = v[:, 0]*w[:, 1] - v[:, 1]*w[:, 0]
        for s, (x, y), (start, end) in zip(signs, xy, st.tolist()):
            # Reject a switch between distant limbs of a looping centreline.
            if end - start <= math.dist(x, y)*2 + .05:
                (left if s > 0 else right).append((start, end))
    return merged(left), merged(right)


def contains(intervals, p):
    return any(a <= p < b for a, b in intervals)


def measure(line, spans, sides, mask, base):
    """Partition the alignment once, separating shared junctions from same-ID pavement."""
    stations = {0., line.length}
    for pairs in [spans, mask, *sides]:
        stations.update(x for pair in pairs for x in pair)
    stations = sorted(stations)
    totals = Counter()
    for a, b in zip(stations, stations[1:]):
        mid = (a + b)/2
        if not contains(mask, mid):
            continue
        if base == 'perimeter':
            kind = base
        elif not contains(spans, mid):
            kind = 'unassigned'
        elif base == 'asphalt':
            kind = ('asphalt', 'one', 'both')[sum(contains(side, mid) for side in sides)]
        else:
            kind = base
        totals[kind] += b-a
    return totals


def four_way(plan, links):
    """Arms with at least a metre of coverage in the first 20 m. No crossing implied."""
    result = []
    for node in plan['four_way']:
        counts = []
        for i in node['arms']:
            rec = plan['links'][i]
            first = math.dist(rec['xy'][0], node['xy']) < 1.e-4
            s = 0 if first else rec['length_m']
            counts.append(sum(sum(max(0., min(b,s+20)-max(a,s-20)) for a,b in side) >= 1.
                              for side in links[i]['sides']))
        result.append(dict(**node, sides=counts))
    return result


def report(scope):
    plan = read(OUT/f'{scope}.json')
    manifest, edges = output(scope, plan)
    base = footprints(plan)
    play, = [sh.geometry.shape(f['geometry']) for f in read(
        rp.catalog.B4/'boundary/boundary_local.geojson')['features']
        if f['properties']['name'] == 'playable_draft']
    sh.prepare(play)
    ring = sh.box(-500,-500,500,500).difference(sh.box(-250,-250,250,250))
    pilot = scope == 'pilot'
    links = {}
    totals = {k: Counter() for k in ('planned_m', 'measured_m', 'all_m', 'area_m2', 'id_counts', 'play_counts')}
    for i, rec in plan['links'].items():
        protected = rec['reason'] == 'Market Square perimeter'
        if pilot and int(i) not in rp.PILOT:
            continue
        if not rec['owners'] and not protected:
            continue
        line = sh.LineString(rec['xy'])
        mask = ranges(line, ring) if pilot else ranges(line, play) if rec['playable_m'] else []
        if not pilot and abs(sum(b-a for a,b in mask)-rec['playable_m']) > 1.e-4:
            raise ValueError(('Playable length mismatch', i, mask, rec['playable_m']))
        pieces = [base[o['area']][i] for o in rec['owners']]
        spans = merged(pair for piece in pieces for pair in piece['spans'])
        area = sum(p['area_m2'] for p in pieces)
        sides = project(line, edges[i])
        kind = ('perimeter' if protected else 'protected' if rec['reason'].startswith('Market Square')
                else 'original' if rec['treatment']=='original' else 'asphalt')
        all_m = measure(line, spans, sides, [[0,line.length]], kind)
        measured = measure(line, spans, sides, mask, kind)
        length = sum(math.dist(e[:2], e[2:]) for e in edges[i])
        reason = rec['reason']
        if rec['treatment'] == 'full' and not length:
            reason = 'no accepted sidewalk edge'
        links[i] = dict(name=rec['name'], reason=reason, plan=rec['treatment'], kind=kind,
                        sides=sides, edge_m=length, area_m2=area, all_m=all_m, measured_m=measured)
        totals['all_m'].update(all_m)
        totals['measured_m'].update(measured)
        totals['planned_m'][rec['treatment']] += sum(measured.values())
        totals['area_m2'][kind] += area
        if not protected:
            totals['id_counts']['walk' if length else kind] += 1
        if mask:
            totals['play_counts']['walk' if measured['both']+measured['one'] > 0 else kind] += 1
    if not pilot:
        expected = {i for i, rec in plan['links'].items() if rec['playable_m']}
        missing = expected - links.keys()
        if missing or sum(totals['play_counts'].values()) != len(expected):
            raise ValueError(('Incomplete playable inventory', sorted(missing)))
    junctions = four_way(plan, links)
    totals.update(arms_near=Counter(sum(n>0 for n in node['sides']) for node in junctions),
                  both_near=sum(min(x['sides'])==2 for x in junctions),
                  side_m=sum(x['edge_m'] for x in links.values()),
                  candidate_m=sum(m['candidate_m'] for m in manifest),
                  holds=sum((Counter(m['holds']) for m in manifest), Counter()))
    result = dict(scope=scope, totals=totals, junctions=junctions, links=links, manifest=manifest)
    save(OUT/f'{scope}_coverage.json', result)
    print(json.dumps(totals, indent=2))
    return plan, base, result, edges


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=('pilot', 'region'))
    rp.work_options(parser)
    args = parser.parse_args()
    OUT = ROOT/'Saved'/args.work/'plan'
    GEO = OUT.parent/'geo'
    report(args.scope)
