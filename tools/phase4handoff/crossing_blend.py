"""Seed one read-only selection from the corrected build, then export editable copies."""
import shutil
import sys
from pathlib import Path
from time import perf_counter

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import read, write_new, extract, seed, sha, require, stamp
from crossing import WORLD, RUN
from trial import protected, signatures, changed


def main():
    plan = read(RUN/'plan.json')
    source = WORLD/'greybox/tiles'
    require(plan['world'] == WORLD.name, 'Crossing source mismatch')
    require(bpy.app.version[:2] == (5, 2) and not (RUN/'edit').exists(), RUN)
    checks = protected()
    write_new(RUN/'protected_before.json', checks)
    report = dict(blender=bpy.app.version_string, io=[], stages={}, plan_sha256=sha(RUN/'plan.json'),
                  revision=plan['revision'], scripts={f.name:sha(f) for f in
                  (Path(__file__), Path(__file__).with_name('assembly.py'), Path(__file__).with_name('trial.py'))})
    paths = []
    (RUN/'edit').mkdir()
    for tile, ids in plan['selection'].items():
        original = RUN/'seed'/f'T_{tile}.blend'
        src = source/f'T_{tile}.json'
        require(sha(src) == plan['inputs'][tile], src)
        seed(src, original, report['io'], RUN, set(ids))
        paths.append(RUN/'edit'/original.name)
        shutil.copyfile(original, paths[-1])
    seeds = {p.name:sha(p) for p in paths}
    report['files'] = seeds
    report['registry'] = {p.name:sha(p) for p in (RUN/'registry').glob('*.json')}
    for stage in ['base', 'base_repeat', 'regroup']:
        start = perf_counter()
        # No library references are needed in the unadorned crossing.
        doc = extract(paths, RUN/'edit/Library/Architecture.blend', report['io'], regroup=stage=='regroup')
        require(doc['inputs'] == plan['inputs'], stage)
        target = RUN/'export'/f'{stage}.json'
        write_new(target, doc)
        elapsed = perf_counter()-start
        ids = signatures(doc)
        if stage == 'base':
            baseline = ids
        require(not changed(baseline, ids) and not doc['missing'], stage)
        require(protected() == checks and all(sha(p) == seeds[p.name] == sha(RUN/'seed'/p.name) for p in paths), stage)
        report['stages'][stage] = dict(sha256=sha(target), export_s=elapsed, ids=len(ids),
            protected=stamp(checks), geometry=stamp(ids), meshes=len(doc['meshes']),
            triangles=sum(len(m['faces']) for m in doc['meshes']))
        print(stage, report['stages'][stage])
    require(sha(RUN/'export/base.json') == sha(RUN/'export/base_repeat.json'), 'Unstable export')
    write_new(RUN/'blender.json', report)


if __name__ == '__main__':
    main()
