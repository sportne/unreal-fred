"""UE PythonScript commandlet. Set FRED_GROUND to dump, build or verify."""
import hashlib
import json
import os
from pathlib import Path
import struct
import unreal as u

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / 'Saved/Horizon/ground'
DEST = '/Game/HorizonGround/'
ED = u.get_default_object(u.StaticMeshEditorSubsystem)
MODE = os.environ['FRED_GROUND']
XYZ = struct.Struct('<i9f')


def candidates():
    content = ROOT / 'Content'
    selected = [*content.glob('RegionalBatches/R8e/SM_*.uasset'),
                *content.glob('RegionalBatches/R8g/R8gDistant_*.uasset'),
                *content.glob('World/Regional/CityBlocks/SM_*_Surface*.uasset')]
    for folder in ('World/C3/*', 'World/C2', 'World/WilliamPilot'):
        for f in content.glob(folder + '/Meshes/SM_WP_*.uasset'):
            if f.stat().st_size > 60000 and ('_terrain_' in f.stem or '_road_' in f.stem):
                if not f.stem.startswith(('SM_WP_C314_terrain_block', 'SM_WP_C320_terrain_block')):
                    selected.append(f)
    for f in sorted(selected, key=lambda p: -p.stat().st_size):
        yield '/Game/' + f.relative_to(content).with_suffix('').as_posix(), f


def dynamic(sm, render=False):
    lod = u.GeometryScriptMeshReadLOD()
    if render:
        lod.set_editor_property('lod_type', u.GeometryScriptLODType.RENDER_DATA)
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    return dm


def geometry(dm):
    slots = u.GeometryScript_List.convert_index_list_to_array(dm.get_all_triangle_material_i_ds()[1])
    out = bytearray(XYZ.size * dm.get_triangle_count())
    assert len(slots) == dm.get_triangle_count()
    for i, s in enumerate(slots):
        ok, a, b, c = dm.get_triangle_positions(i)
        assert ok
        XYZ.pack_into(out, XYZ.size*i, s, *a.to_tuple(), *b.to_tuple(), *c.to_tuple())
    return out


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump():
    rows = {}
    for path, f in candidates():
        sm = u.load_asset(path)
        dm = dynamic(sm)
        data = geometry(dm)
        row = dict(path=path, hash=digest(f.read_bytes()), geometry=digest(data),
                   faces=dm.get_triangle_count(), rendered=sm.get_num_triangles(0),
                   slots=[str(s.material_slot_name) for s in sm.get_editor_property('static_materials')],
                   uv=dm.get_num_uv_sets())
        assert f.stem not in rows
        rows[f.stem] = row
        (WORK / (f.stem + '.bin')).write_bytes(data)
        (WORK / 'inventory.json').write_text(json.dumps(rows))
        dm.reset()
        if len(rows) % 25 == 0:
            u.log('Ground export %d' % len(rows))
            u.SystemLibrary.collect_garbage()


assert __debug__ and Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT
WORK.mkdir(parents=True, exist_ok=True)
if MODE == 'dump':
    dump()


def prepare(sm, key, metadata, plan):
    dm = dynamic(sm)
    assert digest(geometry(dm)) == metadata['geometry']
    uv_count = dm.get_num_uv_sets()
    patch = (WORK / (key + '.patch')).read_bytes()
    drop = [i for i, in struct.iter_unpack('<i', (WORK / (key + '.drop')).read_bytes())]
    assert len(drop) == plan['remove'] and len(patch) == plan['add'] * 12
    coords = {}
    with (WORK / (key + '.bin')).open('rb') as f:
        original = f.read()
    assert digest(original) == metadata['geometry']
    for c, in struct.iter_unpack('<i', patch):
        face, corner = divmod(c, 3)
        if face in coords:
            continue
        slot, *pos = XYZ.unpack_from(original, face * XYZ.size)
        tex = []
        for ch in range(uv_count):
            a, b, d, valid = dm.get_triangle_u_vs(ch, face)
            assert valid
            tex.append([a, b, d])
        coords[face] = slot, [u.Vector(*pos[n:n+3]) for n in (0, 3, 6)], tex

    _, sel = dm.convert_index_array_to_mesh_selection(drop, u.GeometryScriptMeshSelectionType.TRIANGLES)
    _, removed = dm.delete_selected_triangles_from_mesh(sel, True)
    assert removed == len(drop)
    dm.compact_mesh()
    for start in range(0, len(patch), 12*5000):
        verts, uv, ids, index = [], [[] for _ in range(uv_count)], [], []
        for triplet in struct.iter_unpack('<3i', patch[start:start+12*5000]):
            i = len(verts)
            index.append(u.IntVector(i, i+1, i+2))
            ids.append(coords[triplet[0] // 3][0])
            for c in triplet:
                f, j = divmod(c, 3)
                s, p, tex = coords[f]
                assert s == ids[-1]
                verts.append(p[j])
                for ch in range(uv_count):
                    uv[ch].append(tex[ch][j])
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices, buf.triangles, buf.uv0 = verts, index, uv[0]
        if uv_count == 3:
            buf.uv1, buf.uv2 = uv[1:]
        buf.triangles = index
        # Assign material IDs on the appended faces after the final chunk.
        dm.append_buffers_to_mesh(buf, 0, True)
    _, ids, valid = dm.get_all_triangle_material_i_ds()
    assert valid
    final = list(u.GeometryScript_List.convert_index_list_to_array(ids))
    final[len(final)-plan['add']:] = [coords[a // 3][0] for a, b, c in struct.iter_unpack('<3i', patch)]
    dm.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(final))
    dm.set_per_face_normals()
    assert dm.get_triangle_count() == plan['after'] and dm.get_num_uv_sets() == uv_count
    return dm


def make(key, sm, row, plan):
    path = DEST + key
    assert not u.EditorAssetLibrary.does_asset_exist(path)
    dm = prepare(sm, key, row, plan)
    options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = True
    options.enable_nanite = False
    options.enable_collision = False
    mesh, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, options)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    mesh.set_editor_property('static_materials', list(sm.get_editor_property('static_materials')))
    settings = ED.get_lod_build_settings(mesh, 0)
    settings.set_editor_property('use_full_precision_u_vs', True)
    settings.set_editor_property('generate_lightmap_u_vs', False)
    settings.set_editor_property('remove_degenerates', False)
    ED.set_lod_build_settings(mesh, 0, settings)
    assert mesh.get_num_triangles(0) == plan['after'], (key, mesh.get_num_triangles(0), plan)
    assert mesh.get_path_name() == path + '.' + key
    assert u.EditorAssetLibrary.save_loaded_asset(mesh, False)
    dm.reset()
    return mesh


def execute():
    inventory = json.loads((WORK / 'inventory.json').read_bytes())
    plans = json.loads((WORK / 'plan.json').read_bytes())
    result = {}
    for i, (key, plan) in enumerate(plans.items()):
        row = inventory[key]
        source = ROOT / ('Content/' + row['path'][6:] + '.uasset')
        assert digest(source.read_bytes()) == row['hash']
        sm = u.load_asset(row['path'])
        if MODE == 'build':
            mesh = make(key, sm, row, plan)
        else:
            mesh = u.load_asset(DEST + key)
            dm = dynamic(mesh, True)
            (WORK / (key + '.render')).write_bytes(geometry(dm))
            dm.reset()
        assert mesh.get_num_triangles(0) == plan['after']
        assert sm.get_num_sections(0) == mesh.get_num_sections(0), (key, sm.get_num_sections(0), mesh.get_num_sections(0))
        assert all(sm.get_material(j) == mesh.get_material(j) for j in range(len(row['slots'])))
        result[key] = digest((ROOT / 'Content/HorizonGround' / (key + '.uasset')).read_bytes())
        if i % 15 == 0:
            u.log('Ground %s %s of %s' % (MODE, i + 1, len(plans)))
            u.SystemLibrary.collect_garbage()
    (WORK / (MODE + '.json')).write_text(json.dumps(result, indent=2))


if MODE in ('build', 'verify'):
    execute()
