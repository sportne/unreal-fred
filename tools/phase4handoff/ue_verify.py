"""Compare the eight recorded UE C0 V2 runs. Needs Pillow, reads outputs only."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[2]
C0 = ROOT / 'Saved/phase4c/c0/v2'
OUT = C0 / 'ue'
STAGES = ('base', 'base_repeat', 'roof', 'shared', 'variant', 'shared2', 'finish', 'regroup')


def read(name):
    return json.loads((OUT / (name + '.json')).read_bytes())


def image_delta(previous, stage, key):
    def rgb(name):
        with Image.open(OUT / f'{name}_{key}.png') as image:
            return image.convert('RGB')
    delta = ImageChops.difference(rgb(previous), rgb(stage))
    return [sum(channel.histogram()[15:]) for channel in delta.split()]


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    audit = [json.loads(line) for line in (OUT / 'audit.jsonl').read_text().splitlines()]
    pin = hashlib.sha256((ROOT / 'Saved/phase4c/builds/iso_a/protect/hashes.json').read_bytes()).hexdigest()
    assert all(a['manifest_sha256'] == pin for a in audit)
    assert len(read('guards')) == 10 and not read('cleanup')['residual_meshes']
    assert all(a['checked'] == 748 and not a['changed'] and not a['extra'] and
               (not a['dirty'] or a['dirty'] == [a['world'].split('.')[0]] and a['world'].startswith('/Temp/Untitled'))
               for a in audit)
    assert audit[-1]['world'] == audit[-1]['startup'] and not audit[-1]['dirty']
    previous = None
    comparisons = []
    for stage in STAGES:
        run, qa, lookup = read(stage), read(stage + '_qa'), read(stage + '_lookup')
        transfer = (C0 / 'export' / (stage + '.json')).read_bytes()
        assert run['source_sha256'] == hashlib.sha256(transfer).hexdigest()
        assert not qa['errors'] and qa['seam_triplets'] == 100 and qa['seam_max_cm'] < 1
        assert qa['counts']['play'] == 438 and qa['counts']['scenery'] == 198
        assert run['missing'] == 80 and run['instance_tris'] == 45934
        assert run['palette'] == qa['palette']
        assert all(len(qa[w]['closed_panes_cm']) == 6 for w in ('C0_W1','C0_W2'))
        assert len(qa['road_overlaps']) == 16 and qa['max_road_overlap_cm'] < 4.942
        assert len(run['instances']) == run['actor_count'] == len({i['path'] for i in run['instances'].values()})
        assert len(run['assets']) == run['mesh_count'] == len({m['path'] for m in run['assets'].values()})
        assert {i['mesh'] for i in run['instances'].values()} == run['assets'].keys()
        if previous:
            old, prior = read(previous), read(previous + '_lookup')
            assert run['prior_errors_cm'] == read(previous + '_qa')['geometry_errors_cm']
            assert run['finishes'] == (['Steel'] if stage == 'finish' else [])
            assert all(run['palette'][k]['path'] == m['path'] for k, m in old['palette'].items())
            assert [k for k, m in old['palette'].items() if run['palette'][k] != m] == run['finishes']
            assert old['instances'].keys() - run['instances'].keys() == set(run['retired'])
            assert run['instances'].keys() - old['instances'].keys() == set(run['created'])
            assert lookup.keys() == prior.keys()
            assert all(obj['pivot'] == prior[k]['pivot'] for k, obj in lookup.items())
            changes = sorted(k for k, obj in lookup.items() if obj.get('geometry') != prior[k].get('geometry'))
            assert changes == (['VGIN:2310788'] if stage == 'roof' else [])
            for k in old['instances'].keys() & run['instances'].keys():
                expected = old['instances'][k].copy()
                if k == 'C0_W1' and stage == 'variant':
                    expected['mesh'] = 'SM_C0_SixLight_W1'
                assert run['instances'][k] == expected
            builds = set(run['built_s'])
            assert builds == {k for k, a in run['assets'].items() if old['assets'].get(k) != a}
            if stage == 'regroup':
                assert len(builds) == len(run['created']) == 20 and len(run['retired']) == 10
                assert all('building' in key for key in builds | set(run['retired']))
            else:
                assert not run['created'] and not run['retired']
                assert builds == dict(base_repeat=set(), roof={'SM_C0_n04_p00_building_block'},
                                      shared={'SM_SixLight'}, variant={'SM_C0_SixLight_W1'},
                                      shared2={'SM_SixLight'}, finish=set())[stage]
            assert run['rebound'] == (['C0_W1'] if stage == 'variant' else [])
            if stage == 'base_repeat':
                assert run['source_sha256'] == old['source_sha256'] and prior == lookup
            pixels = {k: image_delta(previous, stage, k) for k in ('west', 'east', 'roof')}
            comparisons.append(dict(stage=stage, changed_geometry=changes, pixels_channel_delta_ge15=pixels))
            if stage in ('base_repeat', 'regroup'):
                assert not any(map(max, pixels.values()))
            if stage == 'shared':
                assert min(pixels['west'] + pixels['east']) > 10000
            if stage == 'variant':
                assert min(pixels['west']) > 10000 and not max(pixels['east'])
            if stage == 'shared2':
                assert min(pixels['east']) > 1000 and not max(pixels['west'])
            if stage == 'finish':
                assert min(max(pixels['west']), max(pixels['east'])) > 1000
        previous = stage
    print(json.dumps(dict(checkpoints=len(audit), indexed=len(lookup), comparisons=comparisons), indent=2))


if __name__ == '__main__':
    main()
