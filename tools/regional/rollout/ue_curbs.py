"""R8f curb experiment. Only use inside the separate, staged R8perf copy.

Run dump and then install/verify as UE Python commandlets with R8F_MODE set.
Between them, convert dumps, run curb_reduce and pack the result with system
Python. Keep the original component for collision and leave its asset alone.
"""
from collections import Counter
from pathlib import Path
import json
import os
import struct
import sys

ROOT = Path(__file__).resolve().parents[3] / 'Saved/regional-rollout/R8f'
MODE = os.environ.get('R8F_MODE')
RECORD = struct.Struct('<i24f')


def convert(operation):
    import numpy as np

    dtype = np.dtype([('mat', '<i4'), ('xyz', '<f4', (3, 3)),
                      ('uv', '<f4', (3, 2)), ('norm', '<f4', (3, 3))])
    for tile in ('C314', 'C320'):
        source = np.fromfile(ROOT / (tile + '.bin'), dtype=dtype)
        if operation == 'convert':
            np.savez(ROOT / (tile + '.npz'), **{k: source[k] for k in dtype.names})
            continue
        patch = np.load(ROOT / ('reduce' + tile + '.npz'), allow_pickle=False)
        keep = patch['keep']
        assert len(np.unique(keep)) == len(keep) and keep.min() >= 0 and keep.max() < len(source)
        drop = np.setdiff1d(np.arange(len(source), dtype='<i4'), keep)
        assert np.isin(source['mat'][drop], [1, 2]).all()
        rows = np.empty(len(patch['mat']), dtype=dtype)
        for k in ('mat', 'xyz', 'uv'):
            rows[k] = patch[k]
            assert np.isfinite(rows[k]).all()
        assert np.isin(rows['mat'], [1, 2]).all() and len(rows) < len(drop)
        a, b, c = rows['xyz'].astype(float).transpose(1, 0, 2)
        n = np.cross(c - a, b - a)  # Unreal winding
        length = np.linalg.norm(n, axis=1)
        assert length.min() > 0
        rows['norm'] = (n / length[:, None])[:, None, :]
        drop.tofile(ROOT / (tile + '.drop'))
        for slot in (1, 2):
            rows[rows['mat'] == slot].tofile(ROOT / f'{tile}.{slot}.patch')
        counts = np.bincount(source['mat'][keep]) + np.bincount(rows['mat'], minlength=5)
        (ROOT / (tile + '.counts')).write_text(json.dumps(counts.tolist()))
        print(tile, np.bincount(source['mat']), '->', counts)


def records(mesh):
    slots = u.GeometryScript_List.convert_index_list_to_array(mesh.get_all_triangle_material_i_ds()[1])
    for i, mat in enumerate(slots):
        ok, a, b, c = mesh.get_triangle_positions(i)
        x, y, z, valid = mesh.get_triangle_u_vs(0, i)
        _, l, m, n, has_normals = mesh.get_triangle_normals(i)
        assert ok and valid and has_normals
        yield RECORD.pack(mat, *a.to_tuple(), *b.to_tuple(), *c.to_tuple(),
                          *x.to_tuple(), *y.to_tuple(), *z.to_tuple(),
                          *l.to_tuple(), *m.to_tuple(), *n.to_tuple())


def simplify(mesh, tile):
    # Triangle IDs in the patch depend on exact source ordering, even if
    # the triangle count and material distribution happen to match.
    with (ROOT / (tile + '.bin')).open('rb') as f:
        for record in records(mesh):
            assert f.read(RECORD.size) == record, 'Source changed since export'
        assert not f.read(1)
    ids = [i for i, in struct.iter_unpack('<i', (ROOT / (tile + '.drop')).read_bytes())]
    _, selection = mesh.convert_index_array_to_mesh_selection(ids, u.GeometryScriptMeshSelectionType.TRIANGLES)
    _, removed = mesh.delete_selected_triangles_from_mesh(selection, True)
    assert removed == len(ids)
    mesh.compact_mesh()
    for slot in (1, 2):
        with (ROOT / f'{tile}.{slot}.patch').open('rb') as f:
            while chunk := f.read(RECORD.size * 8192):
                vertices, normals, uvs, indices = [], [], [], []
                for row in RECORD.iter_unpack(chunk):
                    assert row[0] == slot
                    i = len(vertices)
                    indices.append(u.IntVector(i, i+1, i+2))
                    for j in range(3):
                        vertices.append(u.Vector(*row[1+3*j:4+3*j]))
                        normals.append(u.Vector(*row[16+3*j:19+3*j]))
                        uvs.append(u.Vector2D(*row[10+2*j:12+2*j]))
                buffers = u.GeometryScriptSimpleMeshBuffers()
                buffers.vertices, buffers.normals = vertices, normals
                buffers.uv0, buffers.triangles = uvs, indices
                mesh.append_buffers_to_mesh(buffers, slot, True)
    return mesh


def run():
    assert MODE in ('dump', 'install', 'verify') and __debug__
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT / 'region'
    stage = json.loads((ROOT / 'stage.json').read_bytes())
    assert stage['source'] == 'R8perf' and stage['independent']
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(t.LEVEL)
    descs = {str(d.label): d for d in t.W.get_actor_descs() if str(d.label) in t.COUNTS}
    t.W.load_actors([d.guid for d in descs.values()])
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(
        u.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() in descs}
    assert actors.keys() == t.COUNTS.keys()
    packages = []
    result = {}
    for label, actor in sorted(actors.items()):
        tile = label.split('_')[2]
        assert not descs[label].is_spatially_loaded and actor.get_actor_enable_collision()
        parent = actor.root_component
        sm = parent.static_mesh
        assert sm.get_num_triangles(0) == t.COUNTS[label]
        if MODE == 'dump':
            with (ROOT / (tile + '.bin')).open('wb') as f:
                f.writelines(records(t.dynamic(sm)))
            continue
        counts = json.loads((ROOT / (tile + '.counts')).read_bytes())
        path = '/Game/RegionalBatches/R8f/' + label
        if MODE == 'install':
            mesh = simplify(t.dynamic(sm), tile)
            assert t.materials(mesh) == Counter(dict(enumerate(counts)))
            visual = t.make_mesh(mesh, sm, path)
            mesh.reset()
            actor.modify()
            parent.modify()
            child = t.attach(actor)
            child.set_static_mesh(visual)
            child.set_editor_property('override_materials', list(parent.get_editor_property('override_materials')))
            assert t.check(child, parent) == t.check(parent, parent)
            child.set_collision_profile_name('NoCollision')
            parent.set_visibility(False, False)
            parent.set_hidden_in_game(True, False)
            parent.set_cast_shadow(False)
            packages.extend((visual.get_package(), actor.get_package()))
        components = actor.get_components_by_class(u.StaticMeshComponent)
        child, = [c for c in components if c != parent]
        visual = child.static_mesh
        assert visual.get_path_name().split('.')[0] == path
        assert child.get_attach_parent() == parent and child.get_world_location() == parent.get_world_location()
        assert child.get_world_scale() == u.Vector(1, 1, 1)
        assert child.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        assert not parent.get_editor_property('visible') and parent.get_editor_property('hidden_in_game')
        assert not parent.get_editor_property('cast_shadow')
        assert child.get_editor_property('visible') and not child.get_editor_property('hidden_in_game')
        assert child.get_editor_property('cast_shadow')
        assert child.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
        assert t.check(parent, parent)['materials'] == [child.get_material(i).get_path_name() for i in range(5)]
        assert t.build_settings(sm).export_text() == t.build_settings(visual).export_text()
        assert visual.get_num_triangles(0) == sum(counts)
        if MODE == 'verify':
            assert t.materials(t.dynamic(visual)) == Counter(dict(enumerate(counts)))
        result[tile] = dict(actor=actor.get_package().get_name(), collision=sm.get_path_name(),
                            visual=visual.get_path_name(), counts=counts, vertices=visual.get_num_vertices(0))
        u.log('R8f ' + str(result[tile]))
    if packages:
        assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
    if MODE == 'verify':
        assert result == json.loads((ROOT / 'install.json').read_bytes())
    (ROOT / (MODE + '.json')).write_text(json.dumps(result, indent=2))


if __name__ == '__main__':
    if MODE:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import unreal as u
        import ue_terrain_batch as t
        run()
    else:
        assert sys.argv[1:] in (['convert'], ['pack'])
        convert(sys.argv[1])
