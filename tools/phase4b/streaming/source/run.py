"""Run isolated Unreal commandlets with unchanged source packages guarded between calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from scope import checked_transfer, guard

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'Saved/stream03/source'
INDEX = HERE / 'batches.json'
ENGINE = Path(os.environ.get('UE_ROOT', 'C:/Program Files/Epic Games/UE_5.9'))
EXE = ENGINE / 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'


def commandlet(step, folder):
    log = OUT / f'{step}-{time.time_ns()}.log'
    print(step, log, flush=True)
    command = [str(EXE), str(ROOT / 'Fredericksburg.uproject'), '-run=pythonscript',
               f'-script={HERE / (step + ".py")}', '-nullrhi', '-unattended', '-nop4',
               '-nosplash', '-nosound', '-NoAssetRegistryCache', f'-abslog={log}']
    with log.with_suffix('.out').open('wb') as stream:
        subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, FRED_SOURCE_FOLDER=folder))


def index(receipt):
    """Keep one line per batch. Order matters when joining the original Blender transfer."""
    rows = receipt['rows']
    ids = [oid for row in rows.values() for oid in row['ids']]
    assert len(rows) == 337 and len(set(ids)) == len(ids) == 23162
    def compact(item):
        return json.dumps(item, separators=(',', ':'))
    lines = [f'    {compact(k)}:{compact(rows[k])}' for k in sorted(rows)]
    return ('{\n  "revision":' + compact(receipt.get('revision')) +
            ',\n  "sky":' + compact(receipt['sky']) + ',\n  "dropped":' + compact(receipt['dropped']) +
            ',\n  "rows":{\n' + ',\n'.join(lines) + '\n  }\n}\n')


def main():
    if not __debug__:
        raise RuntimeError('Use enabled assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('adopt', 'verify', 'update'))
    parser.add_argument('--folder', default='Saved/stream03/buildings/export')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    receipt = OUT / 'adopted.json'
    if args.action == 'adopt':
        assert not receipt.exists(), 'Keep the existing receipts with their matching Content tree.'
        commandlet('adopt', args.folder)
    elif not receipt.exists():
        receipt.write_bytes(INDEX.read_bytes())
    if args.action == 'update':
        active = hashlib.sha256((ROOT / 'Art/World/Regional/SophiaNorth.blend').read_bytes()).hexdigest()
        manifest, _, _ = checked_transfer(ROOT / args.folder, active)
        guard(json.loads(INDEX.read_bytes()), json.loads(receipt.read_bytes()), manifest, active)
        assert (OUT / 'verified.json').is_file(), 'Verify the transferred source packages before updating'
        commandlet('update', args.folder)
    commandlet('verify', args.folder)
    expected = index(json.loads(receipt.read_bytes()))
    if args.action == 'update':
        if not INDEX.exists() or INDEX.read_text() != expected:
            pending = INDEX.with_suffix('.pending')
            with pending.open('x', encoding='utf8', newline='\n') as f:
                f.write(expected)
            pending.replace(INDEX)
    elif args.action == 'verify':
        assert INDEX.read_text() == expected, 'Batch registry mismatch. Check the receipt before publishing.'
    print('Verified', json.loads((OUT / 'verified.json').read_bytes())['source_batches'], 'batches')


if __name__ == '__main__':
    main()
