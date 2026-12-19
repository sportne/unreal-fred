"""One-time UE 5.9 adoption of the accepted Regional02 transfer into a fresh Source tree."""
from pathlib import Path
import json
import math
import runpy

import unreal as u

ROOT = Path(__file__).resolve().parents[4]
if not __debug__ or Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() != ROOT:
    raise RuntimeError('Use enabled assertions and the Fredericksburg project')
TEST = ROOT / 'Saved/stream03/source'
OLD = ROOT / 'Saved/phase4b/procedural/ue02'
PREVIEW = '/Game/Review/Regional02'
BASE = '/Game/World/Regional/Source'
DISK = ROOT / 'Content/World/Regional/Source'
MAP = BASE + '/RegionalSource'
C3 = '/Game/World/C3/L_Fredericksburg'
TEMPLATE = ROOT / 'Content/World/C3/L_Fredericksburg.umap'
env = runpy.run_path(str(ROOT / 'tools/phase4handoff/ue_reimport.py'))
wp = env['wp']
wp.BASE, wp.MAP = BASE, MAP
E, A, L = wp.E, wp.A, wp.L
TOOLS = u.AssetToolsHelpers.get_asset_tools()
mel = u.MaterialEditingLibrary


def save(asset):
    assert asset.get_path_name().startswith(BASE + '/')
    assert E.save_loaded_asset(asset, False)
    return asset


def duplicate(subpath):
    original = u.load_asset(PREVIEW + subpath)
    folder, name = (BASE + subpath).rsplit('/', 1)
    assert original and not E.does_asset_exist(BASE + subpath)
    copy = TOOLS.duplicate_asset(name, folder, original)
    assert copy and copy.get_path_name().split('.')[0] == BASE + subpath
    return copy


def texture(filename):
    """Import from the portable art tree. Do not inherit the trial's Interchange history."""
    source = ROOT / 'Art/World/Regional/Textures' / filename
    assert wp.sha(source) == wp.sha(OLD / 'export' / filename)
    path = BASE + '/Textures/' + source.stem
    assert not E.does_asset_exist(path)
    task = u.AssetImportTask()
    for key, value in dict(filename=str(source), destination_path=BASE + '/Textures',
                           automated=True, save=False, factory=u.TextureFactory()).items():
        task.set_editor_property(key, value)
    TOOLS.import_asset_tasks([task])
    tex, = task.get_objects()
    assert tex.get_path_name().split('.')[0] == path
    tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_BC7)
    tex.set_editor_property('srgb', False)
    return save(tex)


def material(key, spec):
    """Rebuild the tiny two-input graph so every texture expression targets the new package."""
    name = 'M_R02_' + key
    mat = TOOLS.create_asset(name, BASE + '/Materials', u.Material, u.MaterialFactoryNew())

    def node(cls, y, **props):
        expr = mel.create_material_expression(mat, cls, -420, y)
        for k, v in props.items():
            expr.set_editor_property(k, v)
        return expr

    if spec['texture']:
        tex = texture(spec['texture'])
        assert not tex.get_editor_property('srgb')
        assert tex.get_editor_property('compression_settings') == u.TextureCompressionSettings.TC_BC7
        rgb = node(u.MaterialExpressionTextureSampleParameter2D, -240, texture=tex,
                   parameter_name='Field', sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    else:
        rgb = node(u.MaterialExpressionVectorParameter, -240, parameter_name='Tint',
                   default_value=u.LinearColor(*spec['color']))
    assert mel.connect_material_property(rgb, 'RGB' if spec['texture'] else '', u.MaterialProperty.MP_BASE_COLOR)
    rough = node(u.MaterialExpressionScalarParameter, 160, parameter_name='Rough', default_value=spec['roughness'])
    assert mel.connect_material_property(rough, '', u.MaterialProperty.MP_ROUGHNESS)
    # The NullRHI commandlet serializes the graph. Shader compilation happens on first rendered load.
    return save(mat)


def inputs():
    hashes = {
        'export/manifest.json': 'bd32ec16d4ae627165f767649ade7fd58dc4a2f75271e5e035f8bbd484ee7ef7',
        'keep/manifest.json': '6957a82ccdda489aeee506f2753bd22cf84baba74d12217c93ebeb93303334ab',
        'keep/drop.json': '6a30a8ee7033ae2117134fc14fe2ac8026ec10d10a41a7bd4150bc74dedf20e1',
    }
    assert all(wp.sha(OLD / f) == digest for f, digest in hashes.items())
    report = wp.read(OLD / 'map/verification.json')
    assert wp.sha(TEMPLATE) == report['source_hash'] == 'afc1e13cad745430b3da8796c318954bd45162fefa65396cfae3c7f468617e28'
    rows = {}
    for folder, count in [('export', 323), ('keep', 14)]:
        manifest = wp.read(OLD / folder / 'manifest.json')
        assert len(manifest['batches']) == count
        for row in manifest['batches']:
            key = row['name']
            path = OLD / folder / row['file']
            assert key not in rows and path.stat().st_size == 64 * row['count']
            rows[key] = dict(row, digest=wp.sha(path), triangles=report['meshes'][key]['triangles'])
    return wp.read(OLD / 'export/manifest.json')['materials'], rows, set(wp.read(OLD / 'keep/drop.json'))


def check_batch(actor, row):
    c = actor.static_mesh_component
    mesh = c.static_mesh
    key = row['name']
    assert mesh.get_path_name().split('.')[0] == BASE + '/Meshes/' + key
    assert E.get_metadata_tag(mesh, 'Regional02') == row['digest'], key
    assert math.dist(actor.get_actor_location().to_tuple(), row['pivot']) < .05, key
    assert c.is_visible() and not c.get_editor_property('hidden_in_game')
    assert actor.get_actor_enable_collision() and str(c.get_collision_profile_name()) == 'BlockAll'
    assert c.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION
    body = mesh.get_editor_property('body_setup')
    assert body.get_editor_property('collision_trace_flag') == wp.core.COMPLEX
    assert body.get_editor_property('double_sided_geometry')
    assert mesh.get_num_triangles(0) == row['triangles'], key
    assert mesh.get_num_sections(0) == len(row['materials'])
    mats = [x if x.startswith('/') else BASE + '/Materials/M_R02_' + x for x in row['materials']]
    assert [m.get_path_name().split('.')[0] for m in c.get_materials()] == [m.split('.')[0] for m in mats], key
    assert list(c.get_materials()) == [mesh.get_material(i) for i in range(len(mats))], key


def assemble(meshes, rows, drop):
    assert L.new_level_from_template(MAP, C3) and wp.package() == MAP
    live = wp.actors()
    assert drop <= set(live) and not set(rows) & set(live)
    sky = runpy.run_path(str(ROOT / 'tools/unreal/import_sky.py'))
    mpc = u.load_asset(sky['BASE'] + '/MPC_MS_Sky')
    for key in ('Day', 'Weather'):
        assert A.destroy_actor(live['MS_' + key])
    sky['cycle'](mpc, live['MS_Sun'], live['MS_Sky'], BASE + '/Sky', 'WP')
    sky['weather'](mpc, live['MS_Sun'], BASE + '/Sky', 'WP')
    for key in sorted(drop):
        assert isinstance(live[key], u.StaticMeshActor) and A.destroy_actor(live[key])
    for key, row in rows.items():
        a = A.spawn_actor_from_class(u.StaticMeshActor, u.Vector(*row['pivot']), u.Rotator())
        a.set_actor_label(key)
        a.set_folder_path('Regional')
        assert a.static_mesh_component.set_static_mesh(meshes[key])
        a.static_mesh_component.set_collision_profile_name('BlockAll')
        check_batch(a, row)
    A.select_nothing()
    assert set(wp.actors()) == (set(live) - drop) | set(rows)
    assert len(wp.actors()) == 695
    sequences = wp.sequences()
    assert L.save_current_level()
    return sequences


def adopt():
    if not __debug__:
        raise RuntimeError('Python assertions required')
    env['clean']()
    assert DISK.resolve() == DISK and not list(DISK.rglob('*'))
    TEST.mkdir(parents=True, exist_ok=True)
    specs, rows, drop = inputs()
    palette = {k: material(k, spec) for k, spec in specs.items()}
    meshes = {}
    for key, row in rows.items():
        assert E.get_metadata_tag(u.load_asset(PREVIEW + '/Meshes/' + key), 'Regional02') == row['digest'], key
        mesh = duplicate('/Meshes/' + key)
        for i, m in enumerate(row['materials']):
            target = u.load_asset(m) if m.startswith('/') else palette[m]
            assert target and not target.get_path_name().startswith('/Game/Review/')
            if mesh.get_material(i) != target:
                mesh.set_material(i, target)
        E.set_metadata_tag(mesh, 'Regional02', row['digest'])
        assert mesh.get_num_triangles(0) == row['triangles'], key
        meshes[key] = save(mesh)
    sequences = assemble(meshes, rows, drop)
    env['clean']()
    assert wp.sha(TEMPLATE) == wp.read(OLD / 'map/verification.json')['source_hash']
    (TEST / 'adopted.json').write_text(json.dumps(dict(sky=sequences, rows=rows, dropped=sorted(drop)), indent=2))
    u.log('Adopted 337 regional mesh batches into ' + MAP)


if __name__ == '__main__':
    adopt()
