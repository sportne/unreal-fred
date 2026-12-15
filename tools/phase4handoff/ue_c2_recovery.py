"""Run with desktop Python. No editor, external dependencies, arguments or live writes.

Rehearse the documented offline recovery with a real pre-revision WilliamPilot backup
and a verified copy of the later revision. Preserve every interrupted set for review.
"""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REG = 'ue_pilot_registry.json'
PENDING = 'ue_pilot_registry.pending'
MAP = 'L_WilliamPilot.umap'
BACKUP = ROOT / 'Saved/phase4c/c1/revision/ue/recovery/52a91a835bce43c1b7e21a4866248650'
LIVE = ROOT / 'Content/World/WilliamPilot'
RECORD = ROOT / 'tools/phase4handoff' / REG
OUT = ROOT / 'Saved/phase4c/c2/ue/recovery'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def hashes(folder):
    return {f.relative_to(folder).as_posix():digest(f) for f in folder.rglob('*') if f.is_file()}


def protected():
    return {**{name:hashes(ROOT/name) for name in ('Art','Config','Content')},REG:digest(RECORD)}


def verified(source):
    meta = read(source/'verified.json')
    assert digest(source/REG)==meta['registry_sha256'], 'Registry hash mismatch'
    package_set = read(source/REG)['packages']
    assert len(package_set)==meta['pilot_files'] and MAP in package_set
    assert hashes(source/'WilliamPilot')==package_set, 'Package set mismatch'
    return package_set


def matches(folder, source):
    assert not (folder/PENDING).exists() and digest(folder/REG)==digest(source/REG)
    assert hashes(folder/'WilliamPilot')==verified(source)
    assert set(x.name for x in folder.iterdir())=={REG,'WilliamPilot'}


def restore_copy(source, destination, sandbox):
    # This rehearsal cannot be directed at an existing directory or any other project.
    assert sandbox.parent==OUT and sandbox.resolve()==sandbox
    assert destination.resolve()==destination and destination.is_relative_to(sandbox)
    assert not destination.exists(), 'Destination already exists'
    verified(source)
    destination.mkdir()
    shutil.copytree(source/'WilliamPilot',destination/'WilliamPilot')
    shutil.copyfile(source/REG,destination/REG)
    matches(destination,source)


def run():
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert OUT.resolve()==OUT and BACKUP.resolve()==BACKUP
    before = protected()
    old = verified(BACKUP)
    new = read(RECORD)['packages']
    assert hashes(LIVE)==new and not RECORD.with_suffix('.pending').exists()
    assert [k for k,v in old.items() if new.get(k)!=v]==[MAP]
    added = sorted(set(new)-set(old))
    assert len(added)==2 and all(x.startswith('Meshes/') for x in added)
    OUT.mkdir(parents=True,exist_ok=True)
    sandbox = Path(tempfile.mkdtemp(prefix='trial_',dir=OUT))
    assert sandbox.parent==OUT and sandbox.resolve()==sandbox
    source = sandbox/'baseline'
    shutil.copytree(BACKUP,source)
    assert verified(source)==old
    later = sandbox/'revision'
    shutil.copytree(LIVE,later/'WilliamPilot')
    shutil.copyfile(RECORD,later/REG)
    assert hashes(later/'WilliamPilot')==new and digest(later/REG)==before[REG]

    results = {}
    for index,name in enumerate(('mesh_saved','map_saved','pending_written')):
        case = sandbox/name
        case.mkdir()
        live = case/'working'
        restore_copy(source,live,sandbox)
        for rel in added[:1 if index==0 else 2]:
            shutil.copyfile(later/'WilliamPilot'/rel,live/'WilliamPilot'/rel)
        if index>=1:
            shutil.copyfile(later/'WilliamPilot'/MAP,live/'WilliamPilot'/MAP)
        if index==2:
            shutil.copyfile(later/REG,live/PENDING)
        # Restart from disk in the interrupted state. Never merge into a partial directory.
        interrupted = hashes(live)
        assert hashes(live/'WilliamPilot')!=read(live/REG)['packages']
        assert (live/PENDING).exists()==(index==2)
        try:
            restore_copy(source,live,sandbox)
        except AssertionError as error:
            assert str(error)=='Destination already exists'
        else:
            raise RuntimeError('Unsafe overwrite accepted')
        assert hashes(live)==interrupted
        failed = case/'interrupted'
        live.rename(failed)
        restore_copy(source,live,sandbox)
        assert hashes(failed)==interrupted
        assert not any((live/'WilliamPilot'/k).exists() for k in added)
        results[name] = dict(interrupted=interrupted,recovered=hashes(live),
                             refused_nonempty=True,preserved_interrupted=True)

    for part in ('registry','map'):
        invalid = sandbox/('mismatch_'+part)
        shutil.copytree(source,invalid)
        if part=='registry':
            shutil.copyfile(later/REG,invalid/REG)
        else:
            shutil.copyfile(later/'WilliamPilot'/MAP,invalid/'WilliamPilot'/MAP)
        dst = sandbox/('refused_'+part)
        try:
            restore_copy(invalid,dst,sandbox)
        except AssertionError as error:
            assert 'mismatch' in str(error) and not dst.exists()
            results['rejected_'+part]=str(error)
        else:
            raise RuntimeError('Mismatched backup accepted')
    assert verified(BACKUP)==verified(source)==old and before==protected()
    report = dict(backup=BACKUP.relative_to(ROOT).as_posix(),registry_sha256=digest(BACKUP/REG),
                  verified_packages=len(old),later_packages=len(new),later_registry_sha256=digest(RECORD),
                  live_unchanged={k:len(before[k]) for k in ('Art','Config','Content')},
                  current_registry_unchanged=True,cases=results,source_sha256=digest(Path(__file__)),
                  scope='Isolated disk copies only. No editor load, live replacement or simulated hardware fault.')
    (sandbox/'report.json').write_text(json.dumps(report,indent=2))
    print(sandbox.relative_to(ROOT),report['live_unchanged'],list(results))


if __name__=='__main__':
    run()

