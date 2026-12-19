"""Apply one checked batch with a fixed ID list, pivot and slot order to the regional Source."""
import json
import math
import os
from pathlib import Path
import runpy
import shutil
import struct

import unreal as u

src = runpy.run_path(str(Path(__file__).with_name('adopt.py')))
scope = runpy.run_path(str(Path(__file__).with_name('scope.py')))
wp, out, disk = src['wp'], src['TEST'], src['DISK']


def build_mesh(data, row, mesh):
    n = row['count']
    assert type(n) is int and n > 0 and len(data) == 64 * n
    assert all(map(math.isfinite, data[:60*n].cast('f')))
    slots = data[60*n:].cast('i').tolist()
    assert set(slots) == set(range(len(row['materials'])))
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [u.Vector(*p) for p in struct.iter_unpack('<3f', data[:36*n])]
    buf.uv0 = [u.Vector2D(*uv) for uv in struct.iter_unpack('<2f', data[36*n:60*n])]
    buf.triangles = [u.IntVector(i, i+1, i+2) for i in range(0, 3*n, 3)]
    dyn = u.DynamicMesh()
    dyn.append_buffers_to_mesh(buf)
    assert dyn.get_triangle_count() == n
    dyn.enable_material_i_ds()
    for i, slot in enumerate(slots):
        if slot:
            assert dyn.set_triangle_material_id(i, slot, True)[1]
    dyn.set_per_face_normals()
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.emit_transaction = False
    opts.replace_materials = False
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn, mesh, opts, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    body = mesh.get_editor_property('body_setup')
    body.set_editor_property('double_sided_geometry', True)
    body.set_editor_property('collision_trace_flag', wp.core.COMPLEX)
    assert mesh.get_num_triangles(0) == n, (mesh.get_num_triangles(0), n)
    assert mesh.get_num_sections(0) == len(row['materials'])


def apply(folder):
    if not __debug__:
        raise RuntimeError('Python assertions required')
    src['env']['clean']()
    receipt = wp.read(out / 'adopted.json')
    active = wp.sha(wp.ROOT / 'Art/World/Regional/SophiaNorth.blend')
    manifest, data, transfer = scope['checked_transfer'](folder, active)
    row, = manifest['batches']
    key = row['name']
    index = Path(__file__).with_name('batches.json')
    scope['guard'](wp.read(index), receipt, manifest, active)
    prior = receipt['rows'][key]
    digest = transfer['binary_sha256']
    assert wp.L.load_level(wp.MAP) and wp.package() == wp.MAP
    actor = wp.actors()[key]
    src['check_batch'](actor, prior)
    relative = 'Meshes/' + key + '.uasset'
    assert disk.resolve() == disk and (disk / relative).resolve() == disk / relative
    before = wp.read(out / 'verified.json')['files']
    assert {p.relative_to(disk).as_posix(): wp.sha(p) for p in disk.rglob('*') if p.is_file()} == before
    if receipt.get('updates'):
        assert receipt['updates'][-1]['current'] == before[relative], 'Batch changed after installation'
    if prior['digest'] == digest:
        u.log('Unchanged batch ' + key)
        return
    backup = out / 'recovery' / (key + '_' + before[relative])
    backup.mkdir(parents=True, exist_ok=False)
    for path in [disk / relative, out / 'adopted.json', out / 'verified.json', index]:
        shutil.copyfile(path, backup / path.name)
        assert wp.sha(backup / path.name) == wp.sha(path)
    mesh = actor.static_mesh_component.static_mesh
    build_mesh(data, row, mesh)
    wp.E.set_metadata_tag(mesh, 'Regional02', digest)
    prior.update(count=row['count'], triangles=row['count'], digest=digest)
    receipt['revision'] = scope['revision'](digest)
    src['check_batch'](actor, prior)
    src['save'](mesh)
    after = {p.relative_to(disk).as_posix(): wp.sha(p) for p in disk.rglob('*') if p.is_file()}
    assert set(before) == set(after) and {p for p in after if before[p] != after[p]} == {relative}
    receipt.setdefault('updates', []).append(dict(batch=key, manifest=transfer['manifest_sha256'],
                                                   previous=before[relative], current=after[relative]))
    pending = out / 'adopted.pending'
    pending.write_text(json.dumps(receipt, indent=2))
    pending.replace(out / 'adopted.json')
    u.log('Updated one regional batch ' + key)


if __name__ == '__main__':
    folder = (wp.ROOT / os.environ.get('FRED_SOURCE_FOLDER', 'Saved/stream03/buildings/export')).resolve()
    assert folder.is_relative_to(wp.ROOT / 'Saved')
    apply(folder)
