"""Plan a disposable street pass from the published C1, C2 and C3 Blender transfers."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json

import catalog
import geometry
from geometry import ROOT, read, save, np
import shapely as sh

OUT = ROOT / 'Saved/roads4/plan'
BASE = ROOT / 'Saved/phase4c'
# Preview policy. MTFCC S1200 includes urban through streets. Restrict new
# candidates to known undivided two-lane links on this reviewed street list.
THROUGH_STREETS = {
    'Amelia St', 'Canal St', 'Caroline St', 'Charles St', 'Dixon St', 'Fall Hill Ave',
    'Herndon St', 'Kenmore Ave', 'Lafayette Blvd', 'Princess Anne St', 'Sophia St',
    'Washington Ave', 'William St',
}
# Estimates extrapolated from tools/phase3m/perimeter.json. George has a
# concrete middle and brick returns in the authored block. Leave that intact.
CORE_BRICK = {'William St': 500, 'Caroline St': 500, 'Princess Anne St': 380}
# City item 24005 (reference only) supports brick on parts of Caroline.
# VGIN ADD_LF/ADD_RT brackets 2–199 on 354533 and 500–799 on 353187,
# 353380 and 353357. Extending the finish to an entire link is an estimate.
# The 800 and 900 blocks and George at Princess Anne remain protected.
STYLE_OVERRIDES = {354533: 'brick', 353187: 'brick', 353380: 'brick', 353357: 'brick'}
SIDE_STYLES = {}  # e.g. {353187: {'left': 'concrete'}} relative to increasing station
# Area 5 in the city's comprehensive plan identifies gaps in these corridors.
# Hold the possible affected source links for field review, not a surveyed limit.
REVIEW_GAPS = {353071, 353599, 736063, 353080}
# King Street beside the Cambridge Street abutment. Projected slab checks
# hit the C320 and C326 protected decks despite an otherwise valid local fit.
BRIDGE_EDGES = {786391, 823835}
SIDES = ('left', 'right')
STATES = {'yes', 'partial', 'unknown', 'unobserved'}


def work_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--work', choices=('roads3','roads4'), default='roads4')
    group.add_argument('--city-sides', action='store_const', const='roads5', dest='work',
                       help='Use local sidewalk classifications in a separate Roads 05 preview.')
    group.add_argument('--roads6', action='store_const', const='roads6', dest='work',
                       help='Test outer verges on divided streets and close short gaps.')


def evidence(folder, links, sources):
    """Accept only side labels on our own playable IDs. Reject missing or unexpected fields."""
    source = ROOT/'Saved/roads5/evidence' if folder.parent.name=='roads6' else folder.parent/'evidence'
    report = read(source/'report.json')
    payload = (source/'sides.json').read_bytes()
    if report['rcl'] != sources['rcl'] or report['sides_sha256'] != hashlib.sha256(payload).hexdigest():
        raise ValueError('Classification or RCL pin changed. Repeat evidence checks.')
    packet = json.loads(payload)
    if set(packet) != {'schema', 'roads'} or packet['schema'] != 1:
        raise ValueError('Unknown side classification schema')
    rows = packet['roads']
    expected = {i for i, link in links.items() if link['playable_m']}
    if rows.keys() != expected:
        raise ValueError(('Expected one row per playable ID',len(expected),len(rows)))
    for i, row in rows.items():
        if set(row) != set(SIDES) or set(row.values()) - STATES:
            raise ValueError(('Invalid side facts', i))
    return rows, report['sides_sha256']


def outside_verge(axis, mates):
    """Check signed lateral separation against the parallel carriageway at nine stations.

    At split/merge tips the nearest piece can lie beyond the end of the pair.
    Treat inconsistent or missing support as an unresolved street.
    """
    votes = Counter()
    for s in np.linspace(.1,.9,9)*axis.length:
        point = axis.interpolate(s)
        tangent = geometry.unit(geometry.xy(axis,s+.5)-geometry.xy(axis,s-.5))
        nearby = []
        for other in mates:
            if point.distance(other)>48:
                continue
            t = other.project(point)
            direction = geometry.unit(geometry.xy(other,t+.5)-geometry.xy(other,max(t-.5,0)))
            v = geometry.xy(other,t)-np.array(point.coords[0])
            lateral = np.dot(geometry.left(tangent),v)
            if (abs(np.dot(direction,tangent))>.74 and abs(lateral)>3
                    and abs(np.dot(v,tangent))<.6*abs(lateral)):
                nearby.append((abs(lateral), 'right' if lateral>0 else 'left'))
        if nearby:
            votes[min(nearby)[1]] += 1
    return next(iter(votes)) if len(votes)==1 and sum(votes.values())>=7 else None


def apply_divided(links, net, lines, areas):
    """A marked exterior verge is eligible only off protected decks and ramps."""
    proposals = {}
    for key,r in links.items():
        if r['reason']!='divided' or 'yes' not in r.get('evidence',{}).values():
            continue
        src = net['segments']['VGIN_RCL:'+key]['source']
        axis = lines[int(key)]
        mates = [lines[int(j)] for j,b in links.items() if j!=key
                 and b['name']==r['name'] and b['profile']=='divided']
        side = outside_verge(axis,mates)
        if (side is None or r['evidence'][side]!='yes' or abs(r['length_m']-r['playable_m'])>.01
                or src['MTFCC'] not in ('S1200PRI','S1200LOC','S1400')
                or r['name'] not in ('Washington Ave','William St','Emancipation Hwy')):
            r['reason'] = 'divided street needs review'
            continue
        proposals[key] = side
    if not proposals:
        return
    # Use every area's protected, installed pavement. A deck may lie in a
    # different Blender scene than the approach. Clip the approach only.
    from regional_plan_check import source_check
    from regional_plan_coverage import ranges
    _, fixed, _ = source_check(dict(links=links,areas=areas))
    shapes = sh.polygons(fixed[:,:,:2])
    tree = sh.STRtree(shapes)
    for key,side in proposals.items():
        r = links[key]
        axis = lines[int(key)]
        reach = r['width']/2+2.6
        near = tree.query(axis,predicate='dwithin',distance=reach)
        limits = ranges(axis, sh.union_all(shapes[near]).buffer(reach)) if len(near) else []
        policy = {s:'added candidate' if s==side else 'retain asphalt' for s in SIDES}
        r.update(treatment='full', reason='outer verge on divided street', outer_side=side,
                 side_policy=policy, deck_limits=limits, style=style_for(int(key),r['name'],axis))


def divided_hold(link,pair):
    """Reject a median edge or an edge within the guarded deck interval."""
    line = sh.LineString(link['xy'])
    sign = 1 if link['outer_side']=='left' else -1
    for p in (*pair,np.mean(pair,axis=0)):
        s = line.project(sh.Point(p))
        tangent = geometry.xy(line,s+.01)-geometry.xy(line,max(s-.01,0))
        if sign*np.dot(geometry.left(tangent),p-geometry.xy(line,s))<=0:
            return 'divided median'
    a,b = sorted(line.project(sh.Point(p)) for p in pair)
    if any(a<=v and b>=u for u,v in link['deck_limits']):
        return 'approach near protected pavement'


def apply_sides(links, net, lines, rows):
    counts = Counter()
    axes = {r['id']:r['geom'] for r in catalog.layers.roads()}
    for key, row in rows.items():
        i = int(key)
        link = links[key]
        if not sh.equals_exact(axes[i], sh.LineString(link['xy']), tolerance=.01):
            raise ValueError(('Side orientation or street alignment mismatch', i))
        link['evidence'] = row
        src = net['segments']['VGIN_RCL:'+key]['source']
        walk = link['treatment'] == 'full'
        # A strong match can promote only its own side on an ordinary, at-grade street.
        # A raised or protected street, ramp or divided highway stays excluded.
        if ((link['reason'] == 'possible sidewalk gap, review needed'
             or (link['reason'] == 'major' and link['name'] in THROUGH_STREETS))
                and 'yes' in row.values() and src['DUAL_CW'] == 'N'
                and abs(link['playable_m'] - link['length_m']) < .01
                and src['VDOT_LC'] in (2, 3, 4)
                and src['MTFCC'] in ('S1200PRI', 'S1200LOC', 'S1400')):
            link.update(treatment='full', reason='supported side on '+link['reason'],
                        style=style_for(i, link['name'], lines[i]))
        if link['treatment'] != 'full':
            continue
        decisions = link['side_policy'] = {}
        for side, state in row.items():
            if state == 'yes':
                action = 'confirmed candidate' if walk else 'added candidate'
            elif not walk:
                action = 'retain asphalt'
            elif state == 'unobserved':
                # Blank interior probes cannot disprove short stretches near corners.
                action = 'review estimate'
            else:
                action = 'retain estimate'
            decisions[side] = action
            counts[action] += 1
    return counts


def style_for(i, name, line):
    mid = line.interpolate(.5, normalized=True)
    core = max(abs(mid.x), abs(mid.y)) <= CORE_BRICK.get(name, -1)
    choice = STYLE_OVERRIDES.get(i, 'brick' if core else 'concrete')
    if choice not in ('brick', 'concrete'):
        raise ValueError(('Unknown paving style', i, choice))
    return choice


# Three connected blocks in the William Ring. The eastern boundary is a major street.
BLOCKS = [
    [353030, 353302, 353616, 353424],  # Prince Edward / Hawke / Charles / Fauquier
    [353332, 353424, 353571, 353488],  # Prince Edward / Fauquier / Charles / Lewis
    [353616, 353297, 353412, 353615],  # Charles / Hawke / Princess Anne / Fauquier
]
# Include the other arms at the internal and western four-way junctions.
PILOT = {353095, 353294, 353505, 353540, 353570, 353440, 353295, 353624}.union(*BLOCKS)


def installed(pilot):
    """Validate every input and index the face owner, including pieces clipped across scenes."""
    c3 = BASE / 'c3/blender/publish'
    groups = read(c3/'manifest.json')['groups']
    paths = {'C2': BASE/'c2/blender/publish/current.json'}
    if not pilot:
        paths['C1'] = BASE/'c1/blender/publish/current.json'
        paths.update({key: c3/key/'current.json' for key in groups})
    inventory = defaultdict(list)
    areas = {}
    for area, path in sorted(paths.items()):
        blob = path.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        published = groups[area] if area in groups else read(path.parent/'index/dependencies.json')
        if digest != published['transfer_sha256']:
            raise ValueError(('Stale publication', area))
        data = json.loads(blob)
        roads = [m for m in data['meshes'] if m['kind'] == 'road']
        if not roads:
            continue
        ids = set()
        for mesh in roads:
            cursor = 0
            for obj in sorted(mesh['objects'], key=lambda o: o['start']):
                oid = obj.get('origin_id', obj['id'])
                if obj['start'] != cursor or obj['count'] <= 0:
                    raise ValueError(('Incomplete face ranges', area, oid))
                cursor += obj['count']
                ids.add(oid.split(':')[1])
                inventory[oid].append(dict(area=area, object=obj['id'], zone=obj['zone'],
                                           start=obj['start'], count=obj['count'], mesh=mesh['name'],
                                           elevated=bool(obj.get('bridge') or obj.get('grade_deck')
                                                         or obj.get('elevated_faces_at_end'))))
            if cursor != len(mesh['faces']):
                raise ValueError(('Incomplete road mesh', area))
        areas[area] = dict(input=path.relative_to(ROOT).as_posix(), sha256=digest,
                           ids=sorted(ids), meshes=[m['name'] for m in roads])
    return inventory, areas


def classify(i, rec, owned, hazards, pilot, expand):
    if rec['protected']:
        return 'original', 'Market Square ' + rec['protected']
    if not owned:
        return 'original', 'outside transfer'
    if i in hazards:
        return 'original', hazards[i]
    if rec['grade']['bridge'] or rec['grade']['spans'] or any(o['elevated'] for o in owned):
        return 'original', 'bridge or elevated span'
    if pilot and i not in PILOT:
        return 'original', 'outside trial'
    family = rec['design']['profile']
    src = rec['source']
    if expand and i in BRIDGE_EDGES:
        return 'asphalt', 'adjacent Cambridge Street deck'
    if expand and i in REVIEW_GAPS:
        return 'asphalt', 'possible sidewalk gap, review needed'
    if (expand and i == 353433 and rec['name'] == 'William St' and rec['playable_m']
            and src['MTFCC'] == 'S1200PRI' and src['DUAL_CW'] == 'N' and src['VDOT_LC'] == 3):
        return 'full', 'College to Sunken, Pathways plan reference'
    if (expand and family == 'major' and rec['playable_m'] and rec['name'] in THROUGH_STREETS
            and src['MTFCC'] in ('S1200PRI', 'S1200LOC') and src['DUAL_CW'] == 'N'
            and src['VDOT_LC'] == 2):
        return 'full', 'two-lane urban through street'
    if family in ('major', 'divided', 'alley'):
        return 'asphalt', family
    if not rec['playable_m']:
        return 'asphalt', 'scenery'
    return 'full', 'ordinary street'


def plan(pilot, work='roads4'):
    folder = ROOT/'Saved'/work/'plan'
    expand = work in ('roads4','roads5','roads6')
    net, _ = catalog.build({})
    inventory, areas = installed(pilot)
    if inventory.keys() - net['segments'].keys():
        raise ValueError(('Unknown road owners', inventory.keys() - net['segments'].keys()))
    hazards = {}
    for x in net['crossings']:
        if x['decision'] != 'at_grade':
            for arm in ('a', 'b'):
                if x[arm]['kind'] == 'road':
                    hazards[int(x[arm]['oid'].split(':')[1])] = (
                        'uncertain crossing' if x['decision'] == 'UNRESOLVED' else 'grade separation')
    links = {}
    lines = geometry.street_lines()
    for oid, rec in net['segments'].items():
        i = int(oid.split(':')[1])
        owners = inventory.get(oid, [])
        treatment, reason = classify(i, rec, owners, hazards, pilot, expand)
        links[str(i)] = dict(xy=list(lines[i].coords), name=rec['name'], profile=rec['design']['profile'],
                             width=rec['design']['width'], length_m=rec['length_m'], playable_m=rec['playable_m'],
                             treatment=treatment, reason=reason, owners=owners)
        if expand:
            links[str(i)]['style'] = style_for(i, rec['name'], lines[i]) if treatment == 'full' else None
    if work in ('roads5','roads6'):
        rows, digest = evidence(folder, links, net['sources'])
        decisions = apply_sides(links, net, lines, rows)
        if work=='roads6':
            if digest != read(ROOT/'Saved/roads5/plan/region.json')['side_sha256']:
                raise ValueError('Changed Roads 05 evidence')
            apply_divided(links, net, lines, areas)
            decisions = Counter(action for r in links.values() for action in r.get('side_policy',{}).values())
    four_way = []
    for node, rec in net['nodes'].items():
        ids = [oid.split(':')[1] for oid in rec['arms']]
        if len(ids) == 4 and all(links[i]['treatment'] == 'full' for i in ids):
            four_way.append(dict(xy=list(map(float, node[2:].split(','))), arms=ids))
    if pilot:
        for block in BLOCKS:
            if not sh.polygonize([lines[i] for i in block]).area or any(
                    links[str(i)]['treatment'] == 'original' for i in block):
                raise ValueError(('Incomplete pilot block', block))
    totals = dict(areas=len(areas), objects=sum(map(len, inventory.values())), ids=len(inventory),
                  four_way=len(four_way), planned=Counter(l['treatment'] for l in links.values() if l['owners']),
                  reasons=Counter(l['reason'] for l in links.values() if l['owners']))
    out = dict(schema=1, sources=net['sources'], areas=areas, links=links, four_way=four_way,
               pilot_blocks=BLOCKS, totals=totals)
    if work in ('roads5','roads6'):
        totals['side_policy'] = decisions
        out['sources']['side_presence'] = ('Local side classifications only, city EdgeOfPavement 19. '
                                           'Project street directions. All widths and shapes estimated.')
        out['side_sha256'] = digest
    if expand:
        for i, styles in SIDE_STYLES.items():
            if pilot and i not in PILOT:
                continue
            link = links[str(i)]
            if (link['treatment'] != 'full' or not styles or set(styles) - {'left','right'}
                    or set(styles.values()) - {'brick','concrete'}):
                raise ValueError(('Invalid sidewalk exception', i, styles))
            link['side_styles'] = styles
        out['sources']['walks'] = ('Proposed paving. Brick inferred along core streets from the authored '
                                   'Phase 3M perimeter. Scored concrete elsewhere. No verified paving inventory.')
        out['sources']['caroline'] = ('Reference only, city item 24005, fileID 23472. '
                                      'Caroline 100 and 500–800. Whole-link limits estimated from VGIN.')
        out['sources']['william'] = 'City Pathways plan, document 11943 p.129, reference only. Concrete estimate.'
        out['sources']['gaps'] = 'City comprehensive plan, document 30034 Area 5, reference only. Limits estimated.'
        totals['proposed_styles'] = Counter(r['style'] for r in links.values() if r['style'])
    folder.mkdir(parents=True, exist_ok=True)
    print(save(folder/('pilot.json' if pilot else 'region.json'), out))
    print(json.dumps(totals, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scope', choices=('pilot', 'region'))
    work_options(parser)
    args = parser.parse_args()
    plan(args.scope == 'pilot',args.work)
