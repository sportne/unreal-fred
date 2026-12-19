from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from run import INDEX, OUT, ROOT, index
from scope import BATCH, ORIGINAL, checked_transfer, guard


def test():
    registry = json.loads(INDEX.read_bytes())
    receipt = json.loads((OUT / 'adopted.json').read_bytes())
    assert index(receipt) == INDEX.read_text()
    folder = OUT.parent / 'buildings/export'
    active = sha256((ROOT / 'Art/World/Regional/SophiaNorth.blend').read_bytes()).hexdigest()
    manifest, payload, _ = checked_transfer(folder, active)
    with TemporaryDirectory(dir=OUT) as tmp:
        swapped = Path(tmp)
        for name in ('transfer.json', 'manifest.json'):
            (swapped / name).write_bytes((folder / name).read_bytes())
        data = bytearray(payload)
        data[:36], data[36:72] = data[36:72], data[:36]
        (swapped / (BATCH + '.bin')).write_bytes(data)
        try:
            checked_transfer(swapped, active)
        except AssertionError as error:
            assert str(error) == 'Batch binary mismatch'
        else:
            raise RuntimeError('Accepted swapped geometry under a valid scene receipt')
    guard(registry, receipt, manifest, active)
    base = deepcopy(receipt)
    base['rows'][BATCH]['digest'] = ORIGINAL
    base.pop('revision')
    guard(registry, base, manifest, active)

    def reject(reg=registry, r=receipt, m=manifest, sha=active):
        try:
            guard(reg, r, m, sha)
        except AssertionError:
            return
        raise RuntimeError('Accepted an unsafe update')

    reject(sha='0'*64)
    stale = deepcopy(receipt)
    stale['rows'][BATCH]['digest'] = '1'*64
    reject(r=stale)
    changed = deepcopy(registry)
    changed['rows'][BATCH]['digest'] = '1'*64
    reject(reg=changed, r=stale)
    changed['revision'].update(digest='1'*64, edited_ids=['VGIN:2317499'])
    stale['revision'] = changed['revision']
    reject(reg=changed, r=stale)
    reject(reg=changed, r=base)
    other = deepcopy(manifest)
    other['overrides']['VGIN:2317499'] = {}
    reject(m=other)
    print('Matched original and installed batch. Refused a swapped binary and six conflicting revisions.')


if __name__ == '__main__':
    test()
