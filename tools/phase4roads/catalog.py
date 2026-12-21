"""Plan the VGIN network offline. Emit only the reviewed pilot patches for geometry.py."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'phase4c'))
import layers
import pipeline
from greybox import width_of
import shapely as sh

import geometry

B4 = pipeline.BUILDS / 'geo_b4'
PERIMETER = {353506, 353033, 353047, 353450}
SIDES = ('left', 'right')


def output_root(work):
    if not re.fullmatch('[a-zA-Z0-9_-]+', work):
        raise argparse.ArgumentTypeError('Use a simple trial directory name under Saved')
    folder = pipeline.ROOT / 'Saved' / work / 'catalog'
    if folder.resolve() != folder:
        raise argparse.ArgumentTypeError('Unexpected trial directory')
    return folder


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def profiles(recipe):
    # Design defaults, separate from the source. Do not assume a sidewalk
    # on a median, highway or alley without local evidence.
    return {k: recipe['profiles'][k] for k in ('residential', 'commercial')} | {
        'major': dict(walk=None, rise=None, gutter=None, cap=None),
        'divided': dict(walk=None, rise=None, gutter=None, cap=None, keep_carriageways=True),
        'alley': dict(walk=0, rise=0, gutter=0, cap=0),
    }


def classify(r):
    if r['name'].lower().endswith((' aly', ' alley')):
        return 'alley'
    if r['dual'] == 'Y':
        return 'divided'
    if r['mtfcc'] != 'S1400' or (r['lanes'] or 0) >= 3:
        return 'major'
    return 'residential'


def endpoint(p):
    return 'N:' + ','.join(str(x) for x in p)


def entrances(patch, line):
    for oid, _, edge, _ in geometry.toes(patch['entries'], line):
        a, b = sorted(line.project(sh.Point(x)) for x in edge.coords)
        p, q = line.interpolate(a), line.interpolate(b)
        side = 'left' if (q.x-p.x)*(edge.centroid.y-p.y) > (q.y-p.y)*(edge.centroid.x-p.x) else 'right'
        yield dict(type='entrance', id=oid, side=side, extent=[round(a, 3), round(b, 3)])


def reservations(choices, extent, tie):
    """Candidate furnishing strip along the curb. Subtract transition and entry gaps."""
    start, end = extent
    for side in SIDES:
        width = choices[side]['reserve']
        if not width:
            continue
        walk = choices[side]['walk']
        require(walk and walk - width >= 1.5, 'Leave 1.5 m clear in the planning model')
        spans = [(start+tie, end-tie)]
        for item in choices['exceptions']:
            if item['side'] in (side, 'both'):
                a, b = item['extent']
                spans = [(x, y) for u, v in spans for x, y in ((u, min(v, a-1)), (max(u, b+1), v))
                         if y-x >= 1]
        for a, b in spans:
            if b-a >= 1:
                yield dict(side=side, extent=[round(a, 3), round(b, 3)], curb_offset=[0, width])


def design(r, library, patch, edit):
    require(not edit.keys() - {'profile', 'lanes', 'surface', 'width', 'exceptions', 'dimensions', *SIDES}, edit)
    family = edit.get('profile', patch['profile'] if patch else classify(r))
    base = library[family]
    dims = edit.get('dimensions', {})
    require(dims.keys() <= {'walk', 'rise', 'gutter', 'cap'} and
            all(valid_width(v) for v in dims.values()), dims)
    if patch and dims:
        patch['override'] = patch.get('override', {}) | dims
    if patch:
        require(family == patch['profile'], 'Change the pilot profile in profiles.json')
    applied = base | (patch.get('override', {}) if patch else dims)
    width, _ = width_of(r)
    options = dict(profile=family, lanes=edit.get('lanes', r['lanes'] or None),
                   surface=edit.get('surface', 'Asphalt' if patch else None),
                   width=edit.get('width', round(width, 3)), exceptions=[])
    require(options['lanes'] is None or type(options['lanes']) is int and options['lanes'] > 0, edit)
    require(valid_width(options['width']) and options['width'] > 0, edit)
    require(options['surface'] is None or isinstance(options['surface'], str), edit)
    if patch and 'entries' in patch:
        options['exceptions'].extend(entrances(patch, r['geom']))
    if patch and edit.get('exceptions'):
        patch.setdefault('exceptions', []).extend(edit['exceptions'])
    extent = patch['extent'] if patch else [0, r['geom'].length]
    for item in (patch or edit).get('exceptions', []):
        a, b = item['extent']
        require(item.get('id') and item['type'] in ('driveway', 'entrance', 'crossing')
                and extent[0] <= a < b <= extent[1], item)
        if item['type'] == 'crossing':
            require(item['side'] == 'both' and isinstance(item.get('marked', False), bool), item)
        else:
            require(item['side'] in SIDES and valid_width(item.get('depth')) and item['depth'] > 0
                    and item.get('finish', 'Concrete') in ('Asphalt', 'Concrete'), item)
        require(all(existing['id'] != item['id'] for existing in options['exceptions']), 'Repeated exception ID')
        options['exceptions'].append(item)
    for side in SIDES:
        measures = {k: applied[k] for k in ('walk', 'rise', 'cap', 'gutter')}
        measures.update(parking=None, planting=None, reserve=None)
        changes = edit.get(side, {})
        require(changes.keys() <= measures.keys() and all(valid_width(v) for v in changes.values()), changes)
        options[side] = measures | changes
        # Shopfronts need an entrance survey before reserving curbside space.
        if patch and 'frontage' not in patch and 'reserve' not in changes and options[side]['walk'] >= 1.75:
            options[side]['reserve'] = round(min(.5, options[side]['walk']-1.5), 3)
    options['reserve_candidates'] = list(reservations(options, extent, applied.get('tie', 5)))
    return options


def valid_width(value):
    return type(value) in (float, int) and math.isfinite(value) and value >= 0


def check_approach(patch, length):
    require(patch.get('link') == 353509 and patch['extent'][1] < patch['protect_from'] <= 38.83,
            'Protected Market Square continuation')
    if 'frontage' in patch:
        # A longer tie is permitted only on the terrain beside the fixed road.
        frontage = patch['frontage']
        end = frontage.get('terrain_end')
        require(all(side in frontage for side in SIDES) and valid_width(end)
                and patch['extent'][1] < end <= length, 'Invalid William terrain tie')


def build(edits):
    pin = geometry.read(pipeline.LOCK_SUMMARY)['groups']['raw_vgin_rcl']
    require(pipeline.group_digest('raw_vgin_rcl') == pin['digest'], 'Unexpected VGIN input')
    records = {r['id']: r for r in layers.roads()}
    require(len(records) == geometry.read(pipeline.BASE/'raw/vgin_rcl/count.json')['count'], 'RCL count mismatch')
    fields = {f['properties']['RCL_ID']: f['properties'] for path in pipeline.group_files('raw_vgin_rcl')
              if path.suffix == '.geojson' for f in geometry.read(path)['features']}
    boundary = geometry.read(B4/'boundary/boundary_local.geojson')
    play, = [sh.geometry.shape(f['geometry']) for f in boundary['features']
             if f['properties']['name'] == 'playable_draft']
    sh.prepare(play)
    diagnostics = geometry.read(B4/'greybox/diagnostics.json')
    grades = diagnostics['grade_separations']
    bridges = {b['id']: b for b in diagnostics['bridges']}
    recipe = geometry.read(geometry.PROFILE)
    library = profiles(recipe)
    lines = geometry.street_lines()
    segments, nodes, links, junctions = {}, {}, {}, {}
    ends = {i: [endpoint(r['geom'].coords[j]) for j in (0, -1)] for i, r in records.items()}
    fixed = {key for i in PERIMETER for key in ends[i]}
    for area in recipe['areas'].values():
        for patch in area['patches']:
            ids = [patch['link']] if 'link' in patch else list(map(int, patch['arms']))
            for i in ids:
                require(lines[i].equals_exact(records[i]['geom'], 1.e-6), ('Pilot alignment mismatch', i))
                require(i not in PERIMETER, ('Protected perimeter', i))
                if fixed.intersection(ends[i]):
                    check_approach(patch, lines[i].length)
            if 'link' in patch:
                links[ids[0]] = (patch, area['input'])
            else:
                key, = set.intersection(*(set(ends[i]) for i in ids))
                junctions[key] = dict(patch=patch, ground=area['input'])
    for i, r in sorted(records.items()):
        oid = f'VGIN_RCL:{i}'
        p = fields[i]
        line = r['geom']
        direction = r['one_way']
        require(direction in ('B', 'FT', 'TF') and p['REVERSIBLE'] == 'N', ('Review traffic', oid))
        for j, key in enumerate(ends[i]):
            node = nodes.setdefault(key, dict(arms=[], incoming=[], outgoing=[]))
            node['arms'].append(oid)
            if direction in ('B', ('TF', 'FT')[j]):
                node['incoming'].append(oid)
            if direction in ('B', ('FT', 'TF')[j]):
                node['outgoing'].append(oid)
        protected = 'perimeter' if i in PERIMETER else 'approach' if fixed.intersection(ends[i]) else None
        require(not protected or oid not in edits, ('Protected street', oid))
        patch, ground = links.get(i, (None, None))
        length = line.intersection(play).length if play.intersects(line) else 0
        width, rule = width_of(r)
        segments[oid] = dict(name=r['name'], ends=ends[i], length_m=round(line.length, 4),
                             playable_m=round(length, 4), protected=protected,
                             source={k: p[k] for k in ('RCL_ID', 'MTFCC', 'DUAL_CW', 'ONE_WAY', 'VDOT_LC',
                                                       'VDOT_PWM', 'VDOT_PTYP', 'SEG_EXISTS')},
                             width_estimate_m=round(width, 3), width_rule=rule,
                             grade=dict(ground=ground or '4C terrain estimate', bridge=bridges.get(oid),
                                        spans=grades['segment_decks'].get(oid, [])),
                             pilot=patch, design=design(r, library, patch, edits.get(oid, {})))
    require(edits.keys() <= segments.keys(), ('Unknown edits', edits.keys()-segments.keys()))
    for key, data in junctions.items():
        node = nodes[key]
        require(set(node['arms']) == {'VGIN_RCL:'+k for k in data['patch']['arms']}, 'Junction arms changed')
        node.update(data)
    return dict(schema=1, sources=dict(vgin='2026 Q3 CC0, 13 Dec 2026', rcl=pin['digest'],
                                      terrain='4C geo_b4, USGS 3DEP 2022 public domain, estimated'),
                profiles=library, segments=segments, nodes=nodes, crossings=grades['crossings']), recipe


def changes(previous, current):
    """Compare descriptions first and invalidate only directly connected junctions."""
    def diff(field):
        a, b = previous[field], current[field]
        return {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
    links, nodes = diff('segments'), diff('nodes')
    for net in (previous, current):
        for oid in links & net['segments'].keys():
            nodes.update(k for k in net['segments'][oid]['ends'] if len(net['nodes'][k]['arms']) > 1)
    return dict(segments=sorted(links), junctions=sorted(nodes))


def summary(network):
    segments = list(network['segments'].values())
    play = [s for s in segments if s['playable_m']]
    return dict(sources=network['sources'], records=len(segments), nodes=len(network['nodes']),
                playable=len(play), playable_km=round(sum(s['playable_m'] for s in play)/1000, 3),
                classes=Counter(s['design']['profile'] for s in segments),
                playable_classes=Counter(s['design']['profile'] for s in play),
                traffic=Counter(s['source']['ONE_WAY'] for s in play),
                unknown_lanes=sum(not s['source']['VDOT_LC'] for s in play),
                protected=Counter(s['protected'] for s in segments if s['protected']),
                crossings=Counter(c['decision'] for c in network['crossings']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=output_root, default='roads', help='Name of the trial directory under Saved')
    parser.add_argument('--label', default='current')
    parser.add_argument('--edits', type=Path)
    parser.add_argument('--previous', type=Path)
    args = parser.parse_args()
    folder = args.work / args.label
    require(re.fullmatch('[a-zA-Z0-9_-]+', args.label) and folder.resolve() == folder, folder)
    require(not args.edits or args.edits.resolve() not in {folder/(k+'.json') for k in ('network', 'recipe', 'summary')},
            'Keep edits separate from generated outputs')
    network, recipe = build(geometry.read(args.edits) if args.edits else {})
    report = summary(network)
    if args.previous:
        report['changed'] = changes(geometry.read(args.previous), network)
    folder.mkdir(parents=True, exist_ok=True)
    report['network_sha256'] = geometry.save(folder/'network.json', network)
    report['recipe_sha256'] = geometry.save(folder/'recipe.json', recipe)
    geometry.save(folder/'summary.json', report)
    print(json.dumps(report, indent=2))
