"""Isolated corrected crossing. Use Unreal MCP and the same stage discipline as ue_trial.py."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

import unreal as u


# A private module instance keeps the V2 paths, master material and trial evidence isolated.
spec = importlib.util.spec_from_file_location('c0_crossing_core', Path(__file__).with_name('ue_trial.py'))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
core.C0 = core.ROOT / 'Saved/phase4c/c0/crossing_b4'
core.OUT = core.C0 / 'ue'
core.STAGES = ('base', 'base_repeat', 'regroup')
core.SESSION = '_fred_c0_crossing'


def load(name):
    return json.loads((core.C0 / (name + '.json')).read_bytes())


def archive(name, data):
    (core.OUT / (name + '.json')).write_text(json.dumps(data, indent=2))


def preflight(state, stage, doc, meshes, items):
    source = load('seed_crosswalk')
    ids = core.signatures(doc)
    assert doc['inputs'] == load('plan')['inputs']
    assert hashlib.sha256((core.C0 / 'export' / (stage + '.json')).read_bytes()).hexdigest() == (
        load('blender')['stages'][stage]['sha256'])
    assert set(ids) == {k for k, v in source.items() if 'excluded' not in v}
    assert {o['id'] for o in doc['missing']} == set(source) - set(ids)
    for key, m in meshes.items():
        assert items[key]['mesh'] == key and items[key]['yaw'] == 0
        pivot = [0,0,0] if m['tile'] == 'barriers' else [*(500*int(n)+250 for n in m['tile'].split('_')), 0]
        assert items[key]['position'] == pivot
        for obj in m['objects']:
            src = source[obj['id']]
            assert src['tile'] == m['tile'] and src['collision'] == m['collision']
            assert src['source_start'] == obj['source_start'] and src['count'] == obj['count']
    if state.stages:
        assert state.signatures == ids and state.palette == doc['materials']
        assert state.lookup == load('ue/' + state.stages[-1] + '_lookup')
        if stage == 'base_repeat':
            assert doc == load('export/base') and items == state.records
        else:
            assert set(items) != set(state.records)
            assert all(items[k] == state.records[k] for k in items.keys() & state.records.keys())
    return ids


def cast(state, start, end, only=None, capsule=False):
    ignored = [a for k, a in state.actors.items() if only and k in state.records and k != only]
    args = (core.EDITOR.get_editor_world(), core.pos(*start), core.pos(*end))
    opts = (u.TraceTypeQuery.ECC_VISIBILITY, False, ignored, u.DrawDebugTrace.NONE)
    if capsule:
        hit = u.SystemLibrary.capsule_trace_single(*args, 35., 90., *opts)
    else:
        hit = u.SystemLibrary.line_trace_single(*args, *opts)
    if hit:
        h = hit.to_dict()
        p = h['impact_point']
        return h['hit_actor'].get_actor_label(), [p.x/100, -p.y/100, p.z/100+10]
    return None, None


def vertical(state, x, y, z, only=None):
    return cast(state, (x, y, z+.8), (x, y, z-.8), only)


def wall_tests(state, lookup, ids):
    """Probe both sides of every barrier panel and the walls of each hollow support."""
    checks = []
    for oid in ids:
        obj = lookup[oid]
        name = obj['actor']
        m = state.meshes[name]
        position = state.records[name]['position']
        assert m['collision'] and m['visible'] == (m['kind'] != 'barrier')
        for i in range(obj['start'], obj['start'] + obj['count']):
            points = [[x+y for x,y in zip(position, m['vertices'][idx])] for idx in m['faces'][i]]
            x, y, z = [sum(col)/3 for col in zip(*points)]
            a, b = max(((p, q) for p in points for q in points), key=lambda ab: math.dist(ab[0][:2], ab[1][:2]))
            length = math.dist(a[:2], b[:2])
            dx, dy = .15*(a[1]-b[1])/length, .15*(b[0]-a[0])/length
            hits = []
            for d in (-1, 1):
                key, point = cast(state, (x+dx*d, y+dy*d, z), (x-dx*d, y-dy*d, z), name)
                hits.append(key == name and math.dist(point, [x,y,z]) < .005)
            result = dict(id=oid, triangle=i, center=[x,y,z], hits=hits)
            if oid.startswith('X-') and (i-obj['start'])%2 == 0:
                floor_actor, ground = cast(state, (x,y,90.), (x,y,-5.))
                if ground and floor_actor != name:
                    waist = ground[2]+1
                    result['at_grade'] = dict(floor=floor_actor, z=waist, hits=[
                        cast(state, (x+dx*d,y+dy*d,waist), (x-dx*d,y-dy*d,waist), name)[0] == name
                        for d in (-1, 1)])
            checks.append(result)
    return checks


def checked_sheets(state):
    """Use both sides of thin collision sheets. Render the bottom of each flat deck."""
    core.verify(state, state.meshes, state.records)
    raw = load('ue/base_qa')
    archive('as_imported', raw)
    changed = []
    for name, m in state.meshes.items():
        if m['collision'] and m['kind'] in ('barrier', 'road', 'bridge_structure'):
            asset = state.assets[name]
            assert asset.get_outer() == state.owner
            body = asset.get_editor_property('body_setup')
            assert body.get_outer() == asset
            body.set_editor_property('double_sided_geometry', True)
            part = state.actors[name].static_mesh_component
            part.set_static_mesh(None)
            part.set_static_mesh(asset)
            assert body.get_editor_property('double_sided_geometry')
            changed.append(name)
    for key in {n for m in state.meshes.values() if m['kind'] == 'road' for n in m['materials']}:
        mat = state.mats[key]
        assert mat.get_outer() == state.owner
        props = mat.get_editor_property('base_property_overrides')
        props.set_editor_property('override_two_sided', True)
        props.set_editor_property('two_sided', True)
        mat.set_editor_property('base_property_overrides', props)
        u.MaterialEditingLibrary.update_material_instance(mat)
    core.verify(state, state.meshes, state.records)
    archive('sheets', dict(double_sided_collision=changed, double_sided_material_kind='road'))


def ribbon_z(state, entry, x, y):
    """Constrain the expected height to one source ID, even when both decks share the road actor."""
    name = entry['actor']
    mesh = state.meshes[name]
    dx, dy, dz = state.records[name]['position']
    x, y = x-dx, y-dy
    for face in mesh['faces'][entry['start']:entry['start']+entry['count']]:
        a,b,c = (mesh['vertices'][i] for i in face)
        ux,uy = b[0]-a[0],b[1]-a[1]
        vx,vy = c[0]-a[0],c[1]-a[1]
        det = ux*vy-uy*vx
        if det <= 0:
            continue
        f = ((x-a[0])*vy-(y-a[1])*vx)/det
        g = (ux*(y-a[1])-uy*(x-a[0]))/det
        if min(f,g,1-f-g) >= -1e-6:
            return dz+a[2]*(1-f-g)+b[2]*f+c[2]*g


def route(state, lookup, line):
    name = lookup[line['id']]['actor']
    stations = line['samples']
    traces, obstructions, heads, lateral = [], [], [], []
    previous_lane = {}
    # The two outside paths follow the modeled edge, with room for a 35 cm capsule radius.
    edge = line['width_m']/2 - .6
    for offset in (-edge, -edge/2, 0., edge/2, edge):
        last = None
        lane = {}
        for i, (x,y,z) in enumerate(stations):
            a, b = stations[max(0, i-1)], stations[min(i+1, len(stations)-1)]
            length = math.dist(a[:2], b[:2])
            x += (a[1]-b[1])*offset/length
            y += (b[0]-a[0])*offset/length
            surface = ribbon_z(state, lookup[line['id']], x, y)
            expected = z if surface is None else surface
            key, p = vertical(state, x, y, expected, name)
            live, point = vertical(state, x, y, expected)
            traces.append(dict(index=i, offset=offset, expected=[x,y,expected], ribbon=p, actual=point, actor=live))
            if surface is None or key != name or live != name or abs(expected-point[2]) > .01:
                obstructions.append(dict(index=i, offset=offset, unexpected=live))
            if not point:
                last = None
                continue
            origin = [x,y,point[2]+1.]
            lane[i] = origin
            if i in previous_lane:
                for p1, p2 in ((previous_lane[i], origin), (origin, previous_lane[i])):
                    hit, where = cast(state, p1, p2, capsule=True)
                    if hit:
                        lateral.append(dict(index=i, offset=offset, hit=hit, where=where))
            if last:
                for p1, p2 in ((last, origin), (origin, last)):
                    hit, where = cast(state, p1, p2, capsule=True)
                    if hit:
                        obstructions.append(dict(index=i, offset=offset, hit=hit, where=where))
            last = origin
            # Cast down toward grade from above the clearance envelope to test one-sided sheets.
            hit, at = cast(state, [x,y,point[2]+2.05], [x,y,point[2]+.12])
            if hit:
                heads.append(dict(index=i, offset=offset, hit=hit, where=at))
        previous_lane = lane
    return dict(traces=traces, obstructions=obstructions, headroom_obstructions=heads, lateral_obstructions=lateral,
                max_center_error_m=max(abs(t['ribbon'][2]-t['expected'][2]) for t in traces
                                       if t['ribbon'] and not t['offset']))


def check(state):
    cfg = load('probes')
    stage = state.stages[-1]
    core.verify(state, state.meshes, state.records)
    core.check_palette(state, state.palette)
    errors = {key: core.readback(state, key) for key in state.assets}
    lookup = {o['id']: dict(actor=k, source_id=o['source_id'], start=o['start'], count=o['count'],
                           pivot=o['pivot'], signature=list(state.signatures[o['id']]))
              for k, m in state.meshes.items() for o in m['objects']}
    assert lookup.keys() == state.signatures.keys()
    if stage != 'base':
        assert all(dict(o, actor=None, start=None) == dict(state.lookup[k], actor=None, start=None)
                   for k, o in lookup.items())
    state.lookup = lookup
    archive(stage + '_lookup', lookup)
    assert cfg['supports'] and cfg['barriers']
    walls = wall_tests(state, lookup, cfg['supports'] + cfg['barriers'])
    contacts = {}
    for oid in cfg['supports']:
        record = lookup[oid]
        batch = record['actor']
        m = state.meshes[batch]
        obj = next(o for o in m['objects'] if o['id'] == oid)
        pivot = state.records[batch]['position']
        faces = m['faces'][obj['start']:obj['start']+obj['count']]
        ring = {}
        for index in {j for face in faces for j in face}:
            x,y,z = (a+b for a,b in zip(pivot, m['vertices'][index]))
            ring[(x,y)] = max(z, ring.get((x,y), -math.inf))
        samples = []
        for (x,y), z in ring.items():
            name, p = vertical(state, x, y, z, lookup[obj['deck']]['actor'])
            samples.append(dict(x=x, y=y, pier=z, deck=p[2] if p else None))
        contacts[oid] = samples
    paths = {k: route(state, lookup, cfg[k]) for k in ('upper', 'upper2', 'lower')}
    centers, gaps, beams = {}, {}, {}
    for suffix in ('', '2'):
        key = 'upper' + suffix
        xy = cfg['xy'+suffix]
        center = {}
        for level in (key, 'lower'):
            entry = lookup[cfg[level]['id']]
            z = ribbon_z(state, entry, *xy)
            actor, hit = vertical(state, *xy, z)
            assert actor == entry['actor'] and abs(hit[2]-z)<.01, (level, actor, hit, z)
            center[level] = hit
        centers[key] = center
        gaps[key] = center[key][2]-center['lower'][2]
        assert abs(gaps[key]-cfg['surface_gap_m'+suffix]) < .01
        x,y,beam,grade = cfg['clearances'+suffix]['critical_xy_beam_road_m']
        actor, p = vertical(state, x, y, grade)
        beams[key] = dict(x=x, y=y, expected=grade, actor=actor, hit=p, beam=beam,
                          gap=beam-p[2] if p else None)
        # An exact polygon boundary can select the adjacent terrain. Sample the
        # nearest beam 1 cm along its axis toward the center of the road as well.
        samples = cfg[key]['samples']
        a,b = samples[len(samples)//2-1],samples[len(samples)//2+1]
        length = math.dist(a[:2],b[:2])
        for d in (-.01,.01):
            xx,yy = x+d*(b[0]-a[0])/length, y+d*(b[1]-a[1])/length
            entry = lookup[cfg['lower']['id']]
            ground = ribbon_z(state, entry, xx, yy)
            if ground is not None:
                name,loc = vertical(state,xx,yy,ground)
                assert name == entry['actor'] and abs(loc[2]-ground)<.002
                beams[key]['inboard'] = dict(point=loc, actor=name, expected=ground)
                break
        assert 'inboard' in beams[key]
    # The visible edge beam extends below the sheet. Record its clearance separately.
    heights = []
    upper = lookup[cfg['upper']['id']]['actor']
    for t in paths['lower']['traces']:
        if t['actual']:
            x, y, z = t['actual']
            for level in gaps:
                surface = ribbon_z(state, lookup[cfg[level]['id']], x, y)
                if surface is not None:
                    hit, point = vertical(state, x, y, surface, upper)
                    assert hit == upper and abs(point[2]-surface)<.01, (level,x,y,surface,hit)
                    heights.append([x,y,point[2]-z,level])
    neighbors = []
    for n in cfg['neighbors']:
        key = lookup[n['id']]['actor']
        actor, p = vertical(state, *n['sample'], key)
        neighbors.append(dict(id=n['id'], expected=n['sample'], actual=p, hit=actor == key))
    report = dict(stage=stage, build=load('export/base')['inputs'], readback_errors_cm=errors,
                  center=centers, sheet_separation_m=gaps, paths=paths, neighbors=neighbors,
                  covered_samples=heights, support_heads=contacts, critical_beams=beams,
                  wall_checks=walls, wall_misses=sum(2-sum(w['hits']) for w in walls),
                  crossing_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    archive(stage + '_qa', report)
    print('C0 crossing', stage, len(lookup), gaps, len(walls), 'wall misses', report['wall_misses'],
          'obstructions', {k: (len(v['obstructions']),len(v['headroom_obstructions']),
                                len(v['lateral_obstructions'])) for k,v in paths.items()})


def step(stage):
    assert Path(__file__).resolve() == core.ROOT / 'tools/phase4handoff/ue_crossing.py'
    assert not hasattr(sys, '_fred_c0_trial')
    if stage == 'begin':
        assert not (core.OUT / 'audit.jsonl').exists(), 'Keep completed runs intact'
    core.preflight = preflight
    core.check = check
    if stage == 'sheets':
        if not __debug__:
            raise RuntimeError('Assertions required')
        core.audit('sheets:before')
        try:
            checked_sheets(getattr(sys, core.SESSION))
        except Exception:
            core.audit('sheets:failed')
            raise
        core.audit('sheets:after')
        return
    if stage.startswith('capture '):
        cfg = load('probes')
        core.VIEWS = {k: (v['eye'], v['target'], v['fov']) for k,v in cfg['views'].items()}
        lower = cfg['lower']['samples']
        eye = lower[len(lower)//2-2]
        target = cfg['upper']['samples'][len(cfg['upper']['samples'])//2]
        underside = ([*eye[:2],eye[2]+1.68],target,78)
        core.VIEWS.update(underside=underside, raw=underside)
        core.VIEWS.update(piers=([-2136,-907,37.6],[-2122,-896.3,38.3],83),
                          soffit=([-2114,-906.5,36.8],[-2129,-896,39.2],84),
                          detail=([-2110,-925,50],[-2125,-904,37],80))
        for key in ('upper','upper2'):
            samples = cfg[key]['samples']
            p,q = samples[5],samples[-6]
            core.VIEWS[key] = ([*p[:2],p[2]+1.68], [*q[:2],q[2]+.9],70)
        p,q = lower[len(lower)//2],lower[len(lower)//2+3]
        core.VIEWS['beneath'] = ([*p[:2],p[2]+1.68], [*q[:2],q[2]+3.1],92)
        archive('views', core.VIEWS)
    core.step(stage)
