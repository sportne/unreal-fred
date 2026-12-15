"""Offline rollback for interrupted C3 updates, using desktop Python 3.12.

Close all Unreal editors. Run this script with inspect, then restore <backup-id>.
The registry replacement is the commit point. A committed revision requires a
separate reviewed undo. No initial bootstrap, C1 or C2 recovery is performed.
The test command uses copies under Saved/phase4c/c3/recovery only.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'Saved/phase4c/c3/recovery'
PACKAGES = Path('Content/World/C3')
BACKUPS = Path('Saved/phase4c/c3/ue/recovery')
INDEX = Path('tools/phase4handoff/ue_c3_registry.json')
PENDING = INDEX.with_suffix('.pending')
LEVEL = '/Game/World/C3/L_Fredericksburg'
MAP = 'L_Fredericksburg.umap'
DAYLIGHT = ('Materials/M_WP_C3_trees_2e35decb5e1825a2.uasset',
            'Materials/M_WP_C3_water_13dbe81278c71b00.uasset')


def require(condition, message):
    if not condition:
        raise RuntimeError(str(message))


def local(path):
    require(path.resolve() == path and not path.is_symlink() and not path.is_junction(), path)
    return path


def digest(path):
    with local(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(local(path).read_bytes())


def inventory(folder):
    require(local(folder).is_dir(), folder)
    result = {}
    for path in folder.rglob('*'):
        if local(path).is_dir():
            continue
        require(path.is_file(), path)
        result[path.relative_to(folder).as_posix()] = digest(path)
    return result


def snapshot(root):
    pending = local(root/PENDING)
    return dict(registry=digest(root/INDEX), pending=digest(pending) if pending.exists() else None,
                packages=inventory(root/PACKAGES))


def plan(root, label):
    require(re.fullmatch('[0-9a-f]{32}', label), 'Expected the installer backup ID')
    source = local(root/BACKUPS/label)
    proof = read(source/'verified.json')
    record = source/INDEX.name
    require(proof['registry'] == digest(record), 'Backup registry checksum mismatch')
    previous = read(record)
    expected = previous['packages']
    require(previous['level'] == proof['level'] == LEVEL and MAP in expected,
            'Expected a C3 update backup containing the Fredericksburg map')
    require(proof['packages'] == len(expected) and inventory(source/'C3') == expected,
            'Backup package checksum mismatch')
    state = snapshot(root)
    require(state['registry'] == proof['registry'],
            'Installed registry differs. The update may already have committed. Refusing rollback.')
    actual = state['packages']
    # Each reimport can append new content-addressed versions of existing
    # batches. No previously registered material, sky or mesh may change.
    mismatch = [k for k,h in expected.items() if k != MAP and actual.get(k) != h]
    require(not mismatch, f'Other installed packages changed or missing: {mismatch[:4]}')
    extras = sorted(actual.keys() - expected.keys())
    for name in extras:
        # The first daylight migration can add these two C3-only overrides.
        if name in DAYLIGHT and not previous.get('daylight'):
            continue
        match = re.fullmatch(r'(C3[0-9]{2})/Meshes/(SM_WP_C3[0-9]{2}_\w+)_[0-9a-f]{16}\.uasset', name)
        require(match and previous['meshes'].get(match[2], {}).get('tag') == match[1],
                f'Unrecognized package outside the update: {name}')
    return source, state, extras, actual.get(MAP) != expected[MAP]


def editor_closed():
    require(os.name == 'nt', 'Live restore requires the Windows editor host')
    listing = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], check=True, capture_output=True,
                             text=True, errors='replace', timeout=30)
    processes = [row[0].lower() for row in csv.reader(listing.stdout.splitlines()) if len(row) >= 2]
    require(processes and not any(name.startswith(('unrealeditor', 'ue4editor')) for name in processes),
            'Close all Unreal editors and commandlets before restoring C3')


def restore(root, label):
    # Only the CLI can target the project. Test roots have the same layout
    # under an isolated, randomly named child of WORK.
    live = root == ROOT
    require(live or (local(root).parent.parent == WORK and root.parent.name.startswith('trial_')),
            'Invalid rehearsal root')
    if live:
        editor_closed()
    out = local(root/'Saved/phase4c/c3/recovery')
    out.mkdir(exist_ok=True, parents=True)
    with local(out/'recovery.lock').open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        source, state, extra, changed_map = plan(root, label)
        if not (extra or changed_map or state['pending']):
            return dict(status='already verified', backup=label)
        archive = Path(tempfile.mkdtemp(prefix='interrupted_', dir=out))
        (archive/'before.json').write_text(json.dumps(dict(backup=label, **state), indent=2), encoding='utf8')
        disk = root/PACKAGES
        original = source/'C3'/MAP
        stage = archive/'restore.umap'
        if changed_map:
            if MAP in state['packages']:
                shutil.copyfile(disk/MAP, archive/MAP)
                require(digest(archive/MAP) == state['packages'][MAP], 'Interrupted map changed')
            shutil.copyfile(original, stage)
            require(digest(stage) == read(source/INDEX.name)['packages'][MAP], 'Staging checksum mismatch')
        if live:
            editor_closed()
        require(snapshot(root) == state, 'Concurrent C3 change. Stop the other writer before recovery.')
        # All renames stay on one volume. A second invocation after a crash
        # checks the same backup and completes only the outstanding operations.
        if changed_map:
            stage.replace(disk/MAP)
        for name in extra:
            target = archive/'C3'/name
            target.parent.mkdir(exist_ok=True, parents=True)
            require(digest(disk/name) == state['packages'][name], name)
            (disk/name).rename(target)
        if state['pending']:
            require(digest(root/PENDING) == state['pending'], 'Pending registry changed')
            (root/PENDING).rename(archive/PENDING.name)
        _, after, remaining, mismatch = plan(root, label)
        require(not (remaining or mismatch or after['pending']), 'Incomplete restore. Repeat the same command.')
        return dict(status='restored', backup=label, archive=str(archive.relative_to(root)),
                    map_restored=changed_map, removed_from_project=extra, preserved_pending=bool(state['pending']))


def inspect():
    backups = local(ROOT/BACKUPS)
    labels = sorted((p.name for p in backups.glob('*') if re.fullmatch('[0-9a-f]{32}', p.name)))
    for label in labels:
        try:
            _, state, extra, changed_map = plan(ROOT, label)
            print(label, dict(map_changed=changed_map, extra_packages=len(extra), pending=bool(state['pending'])))
        except (OSError, RuntimeError, ValueError, KeyError, TypeError) as exc:
            print(label, 'unavailable', exc)
    if not labels:
        print('No C3 update backups found')


def rehearse():
    """Inject file-level interruptions into private copies of the 179-package installation."""
    before = snapshot(ROOT)
    initial = read(ROOT/INDEX)
    require(before['pending'] is None and initial['packages'] == before['packages'], 'C3 is already changing')
    local(WORK).mkdir(exist_ok=True, parents=True)
    trial = Path(tempfile.mkdtemp(prefix='trial_', dir=WORK))
    root = trial/'project'
    label = '0'*32
    source = root/BACKUPS/label
    source.mkdir(parents=True)
    shutil.copytree(ROOT/PACKAGES, source/'C3')
    shutil.copyfile(ROOT/INDEX, source/INDEX.name)
    proof = dict(level=LEVEL, registry=before['registry'], packages=len(before['packages']))
    (source/'verified.json').write_text(json.dumps(proof), encoding='utf8')
    disk = root/PACKAGES
    disk.parent.mkdir(parents=True)
    shutil.copytree(source/'C3', disk)
    (root/INDEX).parent.mkdir(parents=True)
    shutil.copyfile(source/INDEX.name, root/INDEX)
    require(snapshot(root) == before, 'Initial copy differs')

    # Modify a same-length mesh reference in actual C3 bytes. The fixtures
    # simulate update bookkeeping only and are never loaded as Unreal packages.
    map_data = (disk/MAP).read_bytes()
    old = next(Path(name) for name in before['packages'] if '/Meshes/' in name and Path(name).stem.encode() in map_data)
    signature = hashlib.sha256(b'C3 isolated recovery test').hexdigest()
    new = old.with_name(old.stem[:-16]+signature[:16]+old.suffix)
    require(not (disk/new).exists(), new)
    revised_map = map_data.replace(old.stem.encode(), new.stem.encode())
    revised_mesh = (disk/old).read_bytes().replace(old.stem.encode(), new.stem.encode())
    require(revised_map != map_data, 'No mesh reference in fixture map')
    results = {}
    for case in ('mesh_saved','map_saved','pending_written','pending_partial'):
        (disk/new).write_bytes(revised_mesh)
        materials = [] if initial.get('daylight') else DAYLIGHT[:1 if case=='mesh_saved' else 2]
        for name in materials:
            require(not (disk/name).exists(), name)
            (disk/name).write_bytes(revised_mesh)
        if case != 'mesh_saved':
            (disk/MAP).write_bytes(revised_map)
        if case.startswith('pending'):
            following = dict(initial, packages=inventory(disk))
            packet = json.dumps(following, separators=(',',':')).encode()
            (root/PENDING).write_bytes(packet if case == 'pending_written' else packet[:100])
        interrupted = snapshot(root)
        result = restore(root, label)
        require(result['status'] == 'restored' and snapshot(root) == before, case)
        archive = root/result['archive']
        require(digest(archive/'C3'/new) == interrupted['packages'][new.as_posix()], case)
        for name in materials:
            require(digest(archive/'C3'/name)==interrupted['packages'][name],case)
        if case != 'mesh_saved':
            require(digest(archive/MAP) == interrupted['packages'][MAP], case)
        if case.startswith('pending'):
            require(digest(archive/PENDING.name) == interrupted['pending'], case)
        repeat = restore(root, label)
        require(repeat['status'] == 'already verified' and snapshot(root) == before, case)
        results[case] = dict(**result, repeat=repeat['status'], preserved=True)

    rejected = {}
    for case,path in [('stale_registry',root/INDEX), ('damaged_backup',source/'C3'/MAP),
                      ('changed_existing_mesh',disk/old), ('unrelated_extra',disk/'Other.uasset'),
                      ('unrelated_material',disk/'Materials/M_WP_C3_water_0000000000000000.uasset')]:
        saved = path.read_bytes() if path.exists() else None
        path.write_bytes((saved or b'') + b' ')
        dirty = snapshot(root)
        try:
            restore(root, label)
        except RuntimeError as exc:
            rejected[case] = str(exc)
        else:
            raise RuntimeError('Accepted an invalid backup or target: '+case)
        require(snapshot(root) == dirty, 'Refused operation altered the project')
        if saved is None:
            path.rename(trial/(case+'.uasset'))
        else:
            path.write_bytes(saved)
    require(snapshot(root) == before == snapshot(ROOT), 'Installed or recovered files changed')
    report = dict(**proof, passed=results, rejected=rejected, project_unchanged=True,
                  script_sha256=digest(Path(__file__).resolve()),
                  scope='Offline package copies and simulated update bytes. No Unreal load or production restore.')
    (trial/'report.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print(trial/'report.json', 'verified', proof['packages'], 'packages', list(results), list(rejected))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command', required=True)
    commands.add_parser('inspect')
    commands.add_parser('restore').add_argument('backup_id')
    commands.add_parser('test')
    args = cli.parse_args()
    if args.command == 'inspect':
        inspect()
    elif args.command == 'restore':
        print(json.dumps(restore(ROOT, args.backup_id), indent=2))
    else:
        rehearse()
