"""Run a checked street handoff in disposable UE Context maps."""

import json
import math
from pathlib import Path
import re
import runpy

import unreal as u


ROOT = Path(__file__).resolve().parents[3]


def checked(wp, record):
    path = (ROOT / record['path']).resolve()
    assert path.is_relative_to(ROOT / 'Saved'), path
    assert wp.sha(path) == record['sha256'], path
    return path


def ray(world, wp, start, end):
    result = u.SystemLibrary.line_trace_single(
        world, wp.pos(*start), wp.pos(*end), u.TraceTypeQuery.ECC_VISIBILITY,
        False, [], u.DrawDebugTrace.NONE,
    )
    if result is None:
        return None
    hit = result.to_dict()
    actor, point = hit['hit_actor'], hit['impact_point']
    return dict(actor=actor.get_actor_label() if actor else None,
                point=[point.x / 100, -point.y / 100, 10 + point.z / 100])


def camera_checks(world, wp, cameras):
    result = {}
    for name, (eye, aim, _) in cameras.items():
        x, y, z = eye
        floor = ray(world, wp, eye, (x, y, z - 6))
        hit = ray(world, wp, eye, aim)
        result[name] = dict(floor=floor, sightline=hit,
                            eye_above_hit_m=round(z - floor['point'][2], 3) if floor else None,
                            sightline_hit_m=round(math.dist(eye, hit['point']), 3) if hit else None)
    return result


def opening_checks(world, wp, buildings):
    result = {}
    for building in buildings:
        rows = []
        for wall in building['walls']:
            ax, ay = wall['left']
            bx, by = wall['right']
            length = math.hypot(bx - ax, by - ay)
            tx, ty = (bx - ax) / length, (by - ay) / length
            nx, ny = ty, -tx

            def at(along, outward, height):
                return (ax + tx * along + nx * outward, ay + ty * along + ny * outward, height)

            for cut in wall['cuts']:
                if cut['depth'] <= 0:
                    continue
                mid = (cut['left'] + cut['right']) / 2
                if cut['kind'] == 'dormer':
                    rows.append(dict(front=wall['front'], kind=cut['kind'], along_m=mid,
                                     hold='Dormer glazing lies outside the seed wall plane.'))
                    continue
                height = (cut['bottom'] + cut['top']) / 2
                setback = cut['depth']
                # Cross the jamb and head planes midway between the exterior
                # face and the recess back, after entering the aperture.
                start, edge = .14, min(.06, (cut['right'] - cut['left']) / 4,
                                        (cut['top'] - cut['bottom']) / 4)
                beyond = setback + .12
                proportion = (start + setback / 2) / (start + beyond)
                center = ray(world, wp, at(mid, .14, height), at(mid, -setback - .12, height))
                jamb = ray(world, wp, at(cut['left'] + edge, start, height),
                           at(cut['left'] + edge - edge / proportion, -beyond, height))
                head = ray(world, wp, at(mid, start, cut['top'] - edge),
                           at(mid, -beyond, cut['top'] - edge + edge / proportion))
                ground = None
                if cut['kind'] == 'door':
                    ground = ray(world, wp, at(mid, .14, cut['bottom'] + .3),
                                 at(mid, .14, cut['bottom'] - 2))
                rows.append(dict(front=wall['front'], kind=cut['kind'], along_m=mid,
                                 center=center, jamb=jamb, head=head, door_ground=ground,
                                 expected_center=at(mid, -setback, height),
                                 expected_jamb=at(cut['left'], -setback / 2, height),
                                 expected_head=at(mid, -setback / 2, cut['top']),
                                 threshold_navd88_m=cut['bottom'] if ground else None))
        if rows:
            result[building['id']] = rows
    return result


async def run(receipt, approved_sha, name, *, probe_only=False):
    """Capture one receipt camera group and restore the clean installed Context."""
    ue = runpy.run_path(str(ROOT / 'tools/phase4b/ue_context.py'))
    wp, level = ue['wp'], ue['L']
    views = ue['views']['capture']
    cfg = views.__globals__
    target, source = ue['TARGET'], ue['SOURCE']
    receipt = Path(receipt).resolve()
    assert receipt.is_relative_to(ROOT / 'Saved') and receipt.name == 'handoff.json'
    assert wp.sha(receipt) == approved_sha.lower(), 'Handoff receipt changed'
    handoff = wp.read(receipt)
    assert handoff['schema'] == 1 and handoff['status'] in ('structural-pass', 'foundation-hold')
    assert handoff['label'].isalnum() and re.fullmatch(r'[A-Za-z0-9_-]+', name)
    manifest = wp.read(checked(wp, handoff['manifest']))
    registry = manifest['inputs']['context_registry']
    assert (ROOT / registry['path']).resolve() == ue['INDEX']
    assert wp.sha(ue['INDEX']) == registry['sha256'], 'Installed Context has changed'
    capture, = (group for group in handoff['captures'] if group['name'] == name)
    camera_file = checked(wp, capture['cameras'])
    transfer = checked(wp, handoff['transfer'])
    checked(wp, handoff['preflight'])
    checked(wp, handoff['stage_report'])
    fit = wp.read(checked(wp, handoff['fit_report'])) if 'fit_report' in handoff else None
    cameras = wp.read(camera_file)
    assert cameras and all(k.isidentifier() for k in cameras)
    for eye, aim, fov in cameras.values():
        assert len(eye) == len(aim) == 3 and 0 < fov < 180
        assert all(map(math.isfinite, (*eye, *aim))) and math.dist(eye, aim) > .1
    plan = ue['plan'](transfer)
    assert plan.source == handoff['transfer']['sha256']
    assert plan.changed == sorted(handoff['context_parents'])
    assert set(handoff['staged_parents']).issubset(plan.changed)
    ue['env']['clean']()
    assert wp.package() == target, 'Start with installed Context open'
    guard = ue['guard']()
    installed = {path: wp.sha(path) for path in ue['DISK'].rglob('*') if path.is_file()}
    camera = cfg['ED'].get_level_viewport_camera_info()

    out = receipt.parent / ('probes' if probe_only else 'captures') / name
    out.mkdir(parents=True)
    (out / 'cameras.json').write_bytes(camera_file.read_bytes())
    assert wp.sha(out / 'cameras.json') == capture['cameras']['sha256']
    cfg['OUT'] = out
    cfg['VIEWS'] = cameras
    original = cfg['helper']['capture']

    async def checked_capture(ctx, matched_cameras, dest, stage):
        assert matched_cameras == cameras
        world = cfg['ED'].get_editor_world()
        record = camera_checks(world, wp, cameras)
        (dest / 'sightlines.json').write_text(json.dumps(record, indent=2))
        if fit:
            openings = opening_checks(world, wp, fit['buildings'])
            (dest / 'openings.json').write_text(json.dumps(openings, indent=2))
        if not probe_only:
            await original(ctx, matched_cameras, dest, stage)

    cfg['helper']['capture'] = checked_capture
    label = 'Candidate' + handoff['label']
    try:
        assert await views('after') == len(cameras)
        assert level.load_level(source)
        assert await views(label, lambda: ue['trial'](plan)) == len(cameras)
    finally:
        assert level.load_level(target)
        if camera:
            cfg['ED'].set_level_viewport_camera_info(*camera)
    ue['env']['clean']()
    assert ue['guard']() == guard and wp.sha(receipt) == approved_sha.lower()
    assert wp.sha(ue['INDEX']) == registry['sha256']
    assert {path: wp.sha(path) for path in ue['DISK'].rglob('*') if path.is_file()} == installed
    checked(wp, handoff['transfer'])
    checked(wp, capture['cameras'])
    summary = dict(receipt_sha256=approved_sha.lower(), transfer_sha256=plan.source,
                   context_restored=wp.package(), protected_files=len(guard) + len(installed),
                   staged_parents=handoff['staged_parents'], views=list(cameras), candidate=label,
                   rendered=not probe_only)
    (out / 'capture.json').write_text(json.dumps(summary, indent=2))
    return summary
