"""The current incremental exporter reconstructs all neighbors from the frozen original."""
import hashlib
import json


BATCH = 'SM_Regional02_0201'
SITE = 'VGIN:2317466'
ORIGINAL = 'ad5bef2da9e1d945a78746df3576b4f1b77ac876a92a758aea72e7c8fd41e148'


def revision(digest):
    return dict(batch=BATCH, edited_ids=[SITE], original=ORIGINAL, digest=digest)


def checked_transfer(folder, active_sha):
    """Return the exact bytes checked against the Blender receipt for this scene."""
    transfer = json.loads((folder / 'transfer.json').read_bytes())
    manifest = (folder / 'manifest.json').read_bytes()
    payload = (folder / (BATCH + '.bin')).read_bytes()
    assert transfer['source_sha256'] == active_sha, 'Stale scene receipt'
    assert transfer['manifest_sha256'] == hashlib.sha256(manifest).hexdigest(), 'Manifest mismatch'
    assert transfer['binary_sha256'] == hashlib.sha256(payload).hexdigest(), 'Batch binary mismatch'
    return json.loads(manifest), memoryview(payload), transfer


def guard(index, receipt, manifest, active_sha):
    row, = manifest['batches']
    assert row['name'] == BATCH and row['file'] == BATCH + '.bin'
    assert manifest['source_sha256'] == active_sha, 'Re-export the current SophiaNorth.blend'
    assert set(manifest['overrides']) == {SITE} and SITE in row['ids']
    current = receipt['rows'][BATCH]
    approved = index['rows'][BATCH]
    assert index['revision'] == revision(approved['digest']), 'Reconcile other edits before using Sophia export'
    if current['digest'] != ORIGINAL:
        assert receipt['revision'] == index['revision'] and current == approved, 'Unrecognized prior batch'
    for field in ('name', 'file', 'ids', 'pivot', 'materials'):
        assert row[field] == current[field] == approved[field], field
    assert set(receipt['rows']) == set(index['rows'])
    assert all(v == index['rows'][k] for k, v in receipt['rows'].items() if k != BATCH)
