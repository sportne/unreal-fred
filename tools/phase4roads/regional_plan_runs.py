"""Compare two street trials over identical pavement edges and inspect real sidewalk meshes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import math

from regional_plan import ROOT, OUT, read, save
import numpy as np
import shapely as sh


def mesh_components(faces):
    """Count walk surfaces joined by a complete shared XYZ edge, excluding point contacts."""
    xyz = np.concatenate(faces)
    _, corners = np.unique(xyz.reshape(-1, 3), axis=0, return_inverse=True)
    corners = corners.reshape(-1, 3)
    a, b = corners.ravel(), np.roll(corners, 1, axis=1).ravel()
    keys = np.minimum(a,b).astype('int64') * (int(corners.max())+1) + np.maximum(a,b)
    order = np.argsort(keys)
    paired = np.flatnonzero(np.diff(keys[order]) == 0)
    u, v = order[paired]//3, order[paired+1]//3
    # Merge all triangles with paired edges, then compress paths.
    root = np.arange(len(xyz))
    while len(u):
        x, y = root[u], root[v]
        np.minimum.at(root, np.maximum(x,y), np.minimum(x,y))
        while np.any(root[root] != root):
            root = root[root]
        mask = root[u] != root[v]
        u, v = u[mask], v[mask]
    areas = np.abs(np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])[:,2]) / 2
    parts = np.bincount(root, weights=areas)
    parts = parts[parts>0]
    return dict(components=len(parts), area_m2=float(parts.sum()), median_m2=float(np.median(parts)),
                largest_m2=float(parts.max()), area_in_100m2_runs=float(parts[parts>=100].sum()))


def sampled_finish(polys, labels, styles):
    """Inspect actual paving 1 m into the terrain along every accepted edge."""
    raw = [(e,k) for row in styles.values() for k,edges in row.items() for e in edges]
    if not raw:
        return Counter()
    lines = np.array([x for x,_ in raw]).reshape(-1,2,2)
    tangents = lines[:,1]-lines[:,0]
    lengths = np.linalg.norm(tangents,axis=1)
    n = np.maximum(1,np.ceil(lengths/.5).astype(int))
    ids = np.repeat(np.arange(len(n)),n)
    distance = (np.arange(len(ids))-np.repeat(np.cumsum(n)-n,n)+.5)/n[ids]
    targets = lines[ids,0]+tangents[ids]*distance[:,None]
    targets += tangents[ids,::-1]*[-1.,1.]/lengths[ids,None]
    actual = np.full(len(ids),'unknown',dtype='U10')
    a,b = sh.STRtree(sh.polygons(polys[:,:,:2])).query(sh.points(targets),predicate='intersects')
    actual[a] = labels[b]
    expected = np.array(['SiteBrick' if s=='brick' else 'SiteSlab' for _,s in raw])[ids]
    return Counter(samples=len(ids), matched=int(np.sum(actual==expected)),
                   outside=int(np.sum(actual=='unknown')),
                   different=int(np.sum((actual!=expected)&(actual!='unknown'))))


def collect(work, scope):
    folder = ROOT/'Saved'/work
    geo = folder/'geo'/scope
    plan = read(folder/'plan'/f'{scope}.json')
    coverage = read(folder/'plan'/f'{scope}_coverage.json')
    if read(geo/'manifest.json') != coverage['manifest']:
        raise ValueError(('Stale coverage',work,scope))
    edges = {}
    candidates = set()
    faces = []
    samples = Counter()
    for row in coverage['manifest']:
        key = row['area']
        path = geo/f'{key}.json'
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(('Changed mesh',path))
        if 'terrain' not in row['faces']:
            continue
        mesh = read(path)['terrain']
        slab = np.isin(mesh['material'],['SiteSlab','SiteBrick'])
        faces.append(np.array(mesh['vertices'])[np.array(mesh['faces'])[slab]])
        segments = read(geo/f'{key}_segments.json')
        styles = {} if work=='roads3' else read(geo/f'{key}_styles.json')
        if styles:
            samples.update(sampled_finish(faces[-1],np.array(mesh['material'])[slab],styles))
        for i, sets in segments.items():
            lookup = {tuple(e):style for style,lines in styles.get(i,{}).items() for e in lines}
            for status, lines in sets.items():
                for e in lines:
                    token = (i, *e)
                    link = plan['links'][i]
                    if link['treatment']=='full':
                        if link.get('outer_side'):
                            from regional_geo import side_of
                            if side_of(link,(e[:2],e[2:]))!=link['outer_side']:
                                if status=='full':
                                    raise ValueError(('Median sidewalk',i))
                                continue
                        candidates.add(token)
                    if status == 'full':
                        if token in edges:
                            raise ValueError(('Duplicate walk',token))
                        edges[token] = 'concrete' if work=='roads3' else lookup.pop(tuple(e))
            if lookup:
                raise ValueError(('Unexpected style edges',key,i))
    if abs(sum(size(e) for e in edges)-coverage['totals']['side_m'])>.001:
        raise ValueError(('Inconsistent walk total',work))
    return plan,coverage,edges,candidates,dict(**mesh_components(faces),finish_checks=samples)


def size(e):
    return math.dist(e[1:3],e[3:])


def merged_lines(edges):
    if not edges:
        return []
    xy = np.array([e[1:] for e in sorted(edges)]).reshape(-1,2,2)
    return sh.get_parts(sh.line_merge(sh.multilinestrings(sh.linestrings(xy))))


def runs(edges, domain, opposite, trace=None):
    """Length of consecutive treated curb edges and breaks between them on a fixed domain."""
    spans = merged_lines(edges)
    lengths = sh.length(spans)
    ends = {tuple(p) for line in spans for p in (line.coords[0],line.coords[-1])}
    gaps = []
    new = {tuple(sorted((e[1:3],e[3:]))) for e in opposite}
    incident = defaultdict(set)
    for e in edges:
        pair = tuple(sorted((e[1:3],e[3:])))
        for vertex in pair:
            incident[vertex].add(pair)
    for line in merged_lines(domain-edges.keys()):
        if line.is_ring or line.coords[0] not in ends or line.coords[-1] not in ends:
            continue
        chain = list(line.coords)
        missing = {tuple(sorted(pair)) for pair in zip(chain,chain[1:])}
        # Both ends must remain on treated edges as well as filling the entire break.
        near = incident[chain[0]] | incident[chain[-1]]
        if trace is not None:
            trace.append((line, missing, near))
        gaps.append(dict(m=line.length,closed=missing|near <= new,
                         xy=list(line.interpolate(.5,normalized=True).coords[0])))
    gaps.sort(key=lambda x:-x['m'])
    return dict(runs=len(lengths), median_m=float(np.median(lengths)), longest_m=float(lengths.max()),
                edge_in_100m_runs=float(lengths[lengths>=100].sum()), rings=sum(map(int,sh.is_ring(spans))),
                internal_gaps=len(gaps),gap_m=sum(g['m'] for g in gaps),
                gaps_10m_or_less=sum(g['m']<=10 for g in gaps),longest_gaps=gaps[:5],
                closed_in_other_run=sum(g['closed'] for g in gaps),
                closed_m=sum(g['m'] for g in gaps if g['closed']))


def compare_sides(plan, before, after, edges0, edges1, scope):
    """Is there at least one metre of usable alignment on this side in this scope?"""
    from regional_plan import SIDES, catalog
    from regional_plan_coverage import ranges
    from regional_geo import sidewalk_hold
    if scope == 'pilot':
        mask = sh.box(-500,-500,500,500).difference(sh.box(-250,-250,250,250))
    else:
        mask, = [sh.geometry.shape(f['geometry']) for f in read(
            catalog.B4/'boundary/boundary_local.geojson')['features']
            if f['properties']['name'] == 'playable_draft']
    # Exclude scenery on long cross-boundary IDs. This counts generated coverage
    # on our own road axes. Market Square and other protected routes remain separate.
    sh.prepare(mask)
    records = {}
    counts, reasons, edge_m = defaultdict(Counter), defaultdict(Counter), Counter()
    for i,row in after['links'].items():
        src = plan['links'][i]
        if 'evidence' not in src:
            continue
        in_scope = ranges(sh.LineString(src['xy']),mask)
        if not in_scope:
            continue
        records[i] = {}
        for j,side in enumerate(SIDES):
            state = src['evidence'][side]
            policy = src.get('side_policy',{}).get(side,src['reason'])
            def length(r):
                return sum(max(0.,min(b,v)-max(a,u)) for a,b in r['sides'][j] for u,v in in_scope)
            old, new = length(before['links'][i]), length(row)
            if src['treatment'] == 'original':
                outcome = 'protected'
            elif new >= 1.:
                outcome = 'kept' if old >= 1. else 'added'
            elif old >= 1.:
                outcome = 'lost'
            else:
                outcome = 'held' if src['treatment']!='full' or policy=='retain asphalt' else 'no fit'
            counts[state][outcome] += 1
            reasons[outcome][policy] += 1
            records[i][side] = dict(state=state, policy=policy, outcome=outcome,
                                    old_m=round(old,3), new_m=round(new,3))
    for token in edges0.keys()-edges1.keys():
        i = token[0]
        why = sidewalk_hold(i,plan['links'][i],(token[1:3],token[3:]))
        edge_m[why or 'changed fit'] += size(token)
    for token in edges1:
        i = token[0]
        if sidewalk_hold(i,plan['links'][i],(token[1:3],token[3:])):
            raise ValueError(('Built over hold',i))
    if len(records) != sum(after['totals']['play_counts'].values()):
        raise ValueError('Incomplete side comparison')
    return dict(counts=counts,reasons=reasons,lost_edge_m=edge_m,records=records)


def gap_ledger(folder,scope,e0,e1,d0,d1,plan):
    """Track every baseline gap independently of changes to the candidate streets."""
    def pair(e):
        return tuple(sorted((e[-4:-2],e[-2:])))
    def total(pairs):
        return sum(math.dist(a,b) for a,b in sorted(pairs))
    def point(line):
        return list(line.interpolate(.5,normalized=True).coords[0])
    old, new = {pair(e) for e in e0}, {pair(e) for e in e1}
    identifiers = {pair(e):e[0] for e in d0|d1}
    prior, current = [], []
    before = runs(e0,d0,e1,prior)
    # Exclude all newly eligible corridors from this fixed-domain after count.
    after = runs({e:k for e,k in e1.items() if e in d0},d0,e0)
    runs(e1,d0|d1,e0,current)
    published = read(ROOT/'Saved/roads5/plan'/f'{scope}_continuity.json')['after']['edges']
    if before['gaps_10m_or_less'] != published['gaps_10m_or_less']:
        raise ValueError('Different baseline for the gap audit')
    reasons = {}
    for path in (folder.parent/'geo'/scope).glob('*_gaps.json'):
        for row in read(path):
            for e in row['edges']:
                reasons[pair(tuple(e))] = row['reason']
    records = []
    state = Counter()
    causes = Counter()
    short, long = set(), set()
    for line,missing,near in prior:
        if line.length>10.:
            long.update(missing)
            continue
        short.update(missing)
        left = missing-new
        result = ('regressed' if near-new else 'closed' if not left else
                  'partial' if missing & new else 'unchanged')
        why = sorted({reasons.get(e,'outside local gap pass') for e in left})
        state[result] += 1
        if left:
            causes[' / '.join(why)] += 1
        records.append(dict(xy=point(line),m=line.length,remaining_m=total(left),
                            ids=sorted({identifiers[p] for p in missing}),status=result,reasons=why))
    breakdown = Counter()
    for line,missing,near in current:
        if line.length<=10.:
            category = ('previously paved' if missing & old else 'prior short' if missing & short
                        else 'shortened long' if missing & long else 'newly bounded')
            breakdown[category] += 1
    return dict(fixed_before=before,fixed_after=after,baseline=state,unclosed=causes,
                short_m=sum(r['m'] for r in records),remaining_m=sum(r['remaining_m'] for r in records),
                current_breakdown=breakdown,lost_edges_m=total(old-new),records=records)


def compare(scope,city=False,roads6=False):
    previous,current = (('roads5','roads6') if roads6 else ('roads4','roads5')
                        if city else ('roads3','roads4'))
    p0,c0,e0,d0,f0 = collect(previous,scope)
    p1,c1,e1,d1,f1 = collect(current,scope)
    if p0['areas']!=p1['areas'] or c0['links'].keys()!=c1['links'].keys():
        raise ValueError('Changed footprint owners or comparison area')
    domain = d0 | d1
    changes = defaultdict(Counter)
    summary = Counter()
    for token in sorted(e0.keys() | e1.keys()):
        i = token[0]
        n = size(token)
        field = 'lost' if token not in e1 else 'retained' if token in e0 else 'added'
        changes[i][field] += n
        summary[field] += n
        if token in e1:
            summary[e1[token]] += n
            changes[i][e1[token]] += n
        elif p1['links'][i]['treatment'] != 'full':
            reason = p1['links'][i]['reason']
            summary['deck_exclusion' if reason=='adjacent Cambridge Street deck' else 'held_for_review'] += n
    old = {tuple(j['arms']):j['sides'] for j in c0['junctions']}
    new = {tuple(j['arms']):j['sides'] for j in c1['junctions']}
    common = old.keys() & new.keys()
    def joints(counts):
        return dict(arms=sum(all(counts[k]) for k in common), both=sum(min(counts[k])==2 for k in common))
    report = dict(scope=scope,changes_m=summary,links=changes,common_four_way=len(common),
                  before=dict(mesh=f0,edges=runs(e0,domain,e1),junctions=joints(old)),
                  after=dict(mesh=f1,edges=runs(e1,domain,e0),junctions=joints(new)))
    folder = ROOT/'Saved'/current/'plan'
    if roads6:
        ledger = gap_ledger(folder,scope,e0,e1,d0,d1,p1)
        save(folder/f'{scope}_gaps.json',ledger)
        print({k:v for k,v in ledger.items() if k not in ('records','fixed_before','fixed_after')})
    if city or roads6:
        sides = compare_sides(p1,c0,c1,e0,e1,scope)
        save(folder/f'{scope}_sides.json',sides)
        print({k:v for k,v in sides.items() if k!='records'})
    save(folder/f'{scope}_continuity.json',report)
    print({k:v for k,v in report.items() if k!='links'})
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=('pilot','region'))
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--city-sides', action='store_true')
    group.add_argument('--roads6', action='store_true')
    args = parser.parse_args()
    compare(args.scope,args.city_sides,args.roads6)
