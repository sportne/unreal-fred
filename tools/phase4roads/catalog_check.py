"""Offline network checks. Example edits here are hypothetical and never installed."""
import argparse

from catalog import build, changes, check_approach, geometry, output_root, summary


def test(out):
    oid = 'VGIN_RCL:353920'
    demo = {oid: {'exceptions': [
        dict(type='driveway', side='right', id='testDrive', depth=2.2, extent=[105, 108.2], finish='Concrete'),
        dict(type='crossing', side='both', id='testCross', extent=[164, 166.6], marked=True)]}}
    current, recipe = build({})
    assert recipe == geometry.read(geometry.PROFILE)
    report = summary(current)
    assert (report['records'], report['playable'], report['playable_km']) == (4494, 729, 79.778)
    assert report['protected'] == dict(perimeter=4, approach=8)
    assert set(report['classes']) == set(current['profiles'])
    roads, nodes = current['segments'], current['nodes']
    for key, road in roads.items():
        a, b = [nodes[n] for n in road['ends']]
        code = road['source']['ONE_WAY']
        assert key in a['arms'] and key in b['arms']
        if a is not b:
            assert (key in a['outgoing']) == (key in b['incoming']) == (code in ('B', 'FT'))
            assert (key in a['incoming']) == (key in b['outgoing']) == (code in ('B', 'TF'))
    for upper in ('VGIN_RCL:650648', 'VGIN_RCL:650646'):
        lower = 'VGIN_RCL:625846'
        assert any(c['upper'] == upper and c['lower'] == lower for c in current['crossings'])
        assert not set(roads[upper]['ends']).intersection(roads[lower]['ends'])
        assert roads[upper]['grade']['spans']
    assert len(roads[oid]['design']['exceptions']) == 16
    william = roads['VGIN_RCL:353509']
    pilot = william['pilot']
    assert pilot == recipe['areas']['William']['patches'][0]
    assert not william['design']['reserve_candidates']
    for bad, message in [
        ({'extent': [12, pilot['protect_from']]}, 'Protected Market Square'),
        ({'protect_from': 42.6}, 'Protected Market Square'),
        ({'frontage': {'left': {}, 'right': {}}}, 'Invalid William terrain tie'),
    ]:
        try:
            check_approach(pilot | bad, william['length_m'])
        except ValueError as error:
            assert message in str(error)
        else:
            raise AssertionError('Accepted an invalid William tie')
    revised, updated = build(demo)
    assert updated['areas']['Germania']['patches'][0]['exceptions'] == demo[oid]['exceptions']
    assert updated['areas']['William'] == recipe['areas']['William']
    delta = changes(current, revised)
    assert delta == dict(segments=[oid], junctions=sorted(roads[oid]['ends']))
    assert build(demo) == (revised, updated)
    design = revised['segments'][oid]['design']
    for span in design['reserve_candidates']:
        u, v = span['extent']
        for item in design['exceptions']:
            if item['side'] in (span['side'], 'both'):
                a, b = item['extent']
                assert v <= a-1 or u >= b+1
    for key in ('VGIN_RCL:353506', 'VGIN_RCL:353509'):
        try:
            build({key: {'lanes': 3}})
        except ValueError as error:
            assert 'Protected street' in str(error)
        else:
            raise AssertionError('Accepted a protected edit')
    folder = out / 'test'
    folder.mkdir(parents=True, exist_ok=True)
    geometry.save(folder/'edits.json', demo)
    geometry.save(folder/'recipe.json', updated)
    report.update(local_edit=delta, protected_edits_rejected=True, invalid_ties_rejected=True, repeat_identical=True)
    geometry.save(folder/'check.json', report)
    print(report)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=output_root, default='roads', help='Name of the trial directory under Saved')
    test(parser.parse_args().work)
