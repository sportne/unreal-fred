"""Independent offline C3 perimeter audit. Run with Python 3.12 -B and a staged build name.

Local review only. Keep Overture comparison separate from the VGIN/NARN probe set.
Area connectivity is an upper bound on walking access, ignoring slopes and buildings.
"""
import argparse
import json
from collections import Counter

from common import BASE, ROOT, np, read_json, sha256
import shapely as sh
from shapely.ops import substring
import boundary
import layers
from c1_check import read as records

BD = BASE / 'builds/geo_b4/boundary'
RADIUS = .35
FORK = (353546,737152,353673,737158,737154,353678)
OPEN = (353409,353562,353560,625846,353674,353559,353558,353092,353110,
        650643,737165,650644,650641,650476,823755)


def dump(path, value):
    path.write_text(json.dumps(value, indent=1, allow_nan=False)+'\n', encoding='utf8')


def coords(g):
    return sh.get_coordinates(g).round(4).tolist()


def sweep(pt, direction):
    axis = direction / np.linalg.norm(direction)
    center = np.array(pt.coords[0])
    return np.array([center-2*axis,center+2*axis]).round(4).tolist()


def ue_checks(probes,walls):
    """Isolate full-height perimeter/exit collision above the roads. Also check below water."""
    result = []
    def add(k,xy,h,expect='hit'):
        a,b = xy
        result.append(dict(id=k,start=[*a,h],end=[*b,h],expect=expect))
    for n,r in enumerate(probes['crossings']):
        add(f"crossing/{r['id']}/{n}",r['sweep'],90)
    for k,pts in probes['open'].items():
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            add(f'open/{k}/{i}',[a,b],90,'clear')
    for k,(kind,g,t) in walls.items():
        segments = sh.get_parts(g)
        if kind=='edge_wall':
            segments = [max(segments,key=lambda s:s.length)]
        for i,seg in enumerate(segments):
            a,b = np.array(seg.coords)[[0,-1]]
            if np.linalg.norm(b-a)<.001:
                continue
            n = (b-a)[::-1]*[1,-1]
            h = 90
            if kind in ('rail_bridge_blocker','under_deck_wall'):
                h = round(float((t[:,:,2].max()+t[:,:,2].min())/2),3)
            stations = [.5] if kind=='edge_wall' else [.02,.5,.98]
            for j,s in enumerate(stations):
                xy = sweep(seg.interpolate(s,normalized=True),n)
                add(f'{k}/{i}/{j}',xy,h)
                if kind=='edge_wall':
                    add(f'low/{k}/{i}/{j}',xy,-3)
    return result


def stops(source):
    manifest = read_json(source/'manifest.json')
    ring = BASE/'c2/geo/final/tiles/T_C2.json'
    assert sha256(ring)==manifest['ring_sha256']
    files = [ring]
    for name,item in manifest['tiles'].items():
        if any('barrier' in mesh.lower() for mesh in item['meshes']):
            path = source/'tiles'/name
            assert sha256(path)==item['sha256']
            files.append(path)
    barriers = {}
    for path in files:
        for mesh,o,t in records(path):
            if mesh['kind']!='barrier' or o['kind']=='deck_parapet':
                continue
            assert mesh['collision'] and not mesh['visible']
            g = sh.union_all(sh.linestrings(t[:,:,:2]))
            assert o['id'] not in barriers
            barriers[o['id']] = (o['kind'],g,t)
    return barriers


def enclosure(walls):
    # Reconstruct the effective perimeter independently from the exported triangles.
    # Shared edges need identical XY, not just a small distance to a centerline.
    edges = []
    bottoms, tops = [], []
    for k,(kind,g,t) in walls.items():
        if kind!='edge_wall':
            continue
        z = np.unique(t[:,:,2])
        # Clip planes can add vertices halfway up an otherwise full wall.
        a = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        assert np.isclose(np.linalg.norm(a,axis=1).sum()/2,g.length*(z[-1]-z[0]),atol=.001),k
        bottoms.append(float(z[0]))
        tops.append(float(z[-1]))
        for tri in t:
            low = tri[tri[:,2]==z[0],:2]
            assert len(np.unique(tri[:,:2],axis=0))==2,k
            if len(low)==2:
                edges.append(sh.LineString(low))
    network = sh.union_all(edges)
    rings = sorted(sh.get_parts(sh.line_merge(network)),key=lambda x:-x.length)
    if not all(x.is_ring for x in rings):
        raise ValueError(['Open or intersecting perimeter', [coords(x)[::max(1,len(x.coords)-1)] for x in rings if not x.is_ring][:20]])
    area = sh.Polygon(rings[0],rings[1:])
    assert area.is_valid and area.contains(sh.Point(0,0))
    return area,dict(perimeter_m=network.length,rings=len(rings),bottom=max(bottoms),
                     top=min(tops),segments=len(edges),
                     repeated_m=sum(x.length for x in edges)-network.length)


def scan(area, exits, roads, rails):
    edge = area.boundary
    samples, private = [], []
    for source,rows in [('VGIN_RCL',roads),('NTAD_NARN',rails)]:
        for r in rows:
            line = r['geom']
            if not edge.intersects(line):
                continue
            for hit in sh.get_parts(line.intersection(edge)):
                pt = hit.centroid
                s = line.project(pt)
                a,b = [line.interpolate(min(line.length,max(0,s+d))) for d in (-1,1)]
                key = (source,str(r['id']))
                samples.append(dict(source=source,id=r['id'],name=r.get('name','rail'),
                    mtfcc=r.get('mtfcc'),route=r.get('route'),group=exits.get(key),
                    xy=coords(pt)[0],sweep=sweep(pt,np.subtract(b.coords[0],a.coords[0])),
                    in_m=round(line.intersection(area).length,3),
                    out_m=round(line.difference(area).length,3),
                    hole=any(h.distance(pt)<.001 for h in area.interiors),
                    shared_m=round(hit.length,4)))
    for r in boundary.overture_paths(edge):
        private.append(dict(id=r['sid'],kind=r['mtfcc'],xy=coords(r['pt'])[0],
            hole=any(h.distance(r['pt'])<.001 for h in area.interiors),
            group=exits.get((r['src'],r['sid']))))
    return samples,private


def audit(build):
    geo = BASE/'c3/geo'/build
    out = BASE/'c3/exits'/build
    out.mkdir(parents=True,exist_ok=True)
    features = {f['properties']['name']:sh.geometry.shape(f['geometry'])
                for f in read_json(BD/'boundary_local.geojson')['features']}
    old = features['playable_draft']
    groups = read_json(BD/'exits.json')
    exits = {(g['source'],s):g['id'] for g in groups for s in g['source_ids']}
    walls = stops(geo)
    area,metrics = enclosure(walls)
    roads,rails = layers.roads(),layers.rail()
    routes = {r['id']:r['geom'] for r in roads}
    baseline,ref = scan(old,exits,roads,rails)
    now,comparison = scan(area,exits,roads,rails)
    dump(out/'private_trails.json',dict(source='Overture ODbL local comparison only',baseline=ref,current=comparison))
    dump(out/'baseline.json',baseline)
    # All 2D paths from the inside to the outside must cross a closed wall.
    # Also test whether the walls isolate parts of the accessible road network.
    blockers = {k:g for k,(kind,g,t) in walls.items() if kind=='exit_blocker'}
    all_stops = sh.union_all(list(blockers.values()))
    fixed = sh.union_all([area.boundary,all_stops])
    clear = area.difference(fixed.buffer(RADIUS))
    reachable = next(q for q in sh.get_parts(clear) if q.contains(sh.Point(0,0)))
    probes = dict(crossings=now,open={},stops={},under=[],perimeter=[])
    conflicts = {}
    for i in (*OPEN,353557,650646,650648,757386,757387,354605,354691):
        g = routes[i]
        if i not in OPEN:
            # Last 1 m is a contact zone for the actual closure.
            g = g.intersection(area)
            if area.boundary.distance(sh.Point(g.coords[0]))<.01:
                g = sh.reverse(g)
            g = substring(g,0,g.length-1)
        probes['open'][i] = coords(sh.segmentize(g,2))
        conflicts[i] = dict(outside_m=g.difference(area).length,
            lost_m=g.difference(reachable).length,min_clearance_m=g.distance(fixed),
            blockers=[k for k,b in blockers.items() if b.distance(g)<RADIUS])
    for k,(kind,g,t) in walls.items():
        if kind=='edge_wall':
            # One normal per 10/25 m wall and all its joints, including the hole.
            for segment in sh.get_parts(g):
                if segment.length<.001:
                    continue
                a,b=np.array(segment.coords)[[0,-1]]
                n=(b-a)[::-1]*[1,-1]
                for pt in [sh.Point(a),segment.interpolate(.5,normalized=True),sh.Point(b)]:
                    probes['perimeter'].append([k,sweep(pt,n)])
        else:
            ends = coords(sh.boundary(g))
            detail = dict(kind=kind,ends=ends,segments=[coords(x) for x in sh.get_parts(g)],
                z_range=[float(t[:,:,2].min()),float(t[:,:,2].max())],
                edge_distance_m=[area.boundary.distance(sh.Point(x)) for x in ends])
            if kind=='under_deck_wall':
                probes['under'].append(dict(id=k,**detail))
            else:
                probes['stops'][k]=detail
    under = sh.union_all([g for kind,g,t in walls.values() if kind=='under_deck_wall'])
    ground = area.difference(sh.union_all([fixed,under]).buffer(RADIUS))
    main = next(g for g in sh.get_parts(ground) if g.contains(sh.Point(0,0)))
    spaces = [dict(bounds=q.bounds,total_m2=q.area,connected_m2=q.intersection(main).area,
                   dry_connected_m2=q.intersection(main).difference(features['river_nhd']).area)
              for q in sh.get_parts(features['under_deck_ground'])]
    ramps = {}
    for i in FORK:
        g = routes[i]
        k = 'X-RAMP-VGIN-'+str(i)
        start = next(sh.Point(g.coords[j]) for j in (0,-1) if area.contains(sh.Point(g.coords[j])))
        bound = g.intersection(area.boundary)
        hits = g.intersection(blockers[k]) if k in blockers else sh.Point()
        approach = g.intersection(area)
        if sh.Point(approach.coords[0]).distance(start)>.01:
            approach=sh.reverse(approach)
        # Any centerline after the first stop still in the origin's free-space
        # component has a potential off-pavement detour. No claim on slopes.
        behind = 0.
        if hits.geom_type=='Point' and not hits.is_empty:
            back=substring(approach,approach.project(hits),approach.length)
            behind=back.intersection(reachable).length
        ramps[i] = dict(node=coords(start)[0],boundary=coords(bound),hit=coords(hits),
            reachable_after_stop_m=behind,stop_inside=None if hits.is_empty else area.covers(hits),
            node_distance=None if hits.is_empty else start.distance(hits),
            separation_m=None if k not in blockers else min(blockers[k].distance(routes[j])
                for j in (353557,625846,353560,353559,353674,353558,650646,650648,353092,353110)))
    # Find secondary clashes on *any* road. Ignore centerlines already truncated at the edge.
    internal = []
    for r in roads+rails:
        line = r['geom']
        if area.contains(line) and line.distance(fixed)<RADIUS:
            internal.append(dict(id=r['id'],name=r.get('name','rail'),lost_m=line.difference(reachable).length,
                                 stops=[k for k,g in blockers.items() if g.distance(line)<RADIUS]))
    metrics.update(build=build,manifest=sha256(geo/'manifest.json'),script=sha256(ROOT/'tools/phase4c/c3_exits.py'),
        road_count=len(roads),rail_count=len(rails),baseline_groups=len(groups),
        crossings=len(now),original_crossings=len(baseline),trails=len(comparison),
        original_trails=len(ref),hole_hits=sum(r['hole'] for r in now),
        removed_m2=old.difference(area).area,added_m2=area.difference(old).area,
        unmatched=sorted(set(x['id'] for x in now if not x['group'])),
        active_ramps=ramps,through=conflicts,interior_conflicts=internal,
        underdeck=spaces,wall_kinds=dict(Counter(v[0] for v in walls.values())),
        islands_connected=[main.contains(q) for q in sh.get_parts(features['islands'])])
    dump(out/'ue.json',ue_checks(probes,walls))
    dump(out/'probes.json',probes)
    dump(out/'report.json',metrics)
    print(json.dumps(metrics))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build')
    arg=parser.parse_args()
    if not arg.build.isalnum() or not __debug__:
        raise ValueError('Use an alphanumeric build name and assertions')
    audit(arg.build)
