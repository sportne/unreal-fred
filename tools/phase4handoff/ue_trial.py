"""C0 only. Run one step at a time in UE 5.9 via Unreal MCP.

runpy.run_path(absolute_path_to_this_file)['step']('begin')
Then daylight, base, guards, base_repeat, roof, shared, variant, shared2, finish,
regroup, restore, cleanup. The finish stage changes the shared Steel material.
Run check and capture after each transfer, before the next import.
Never save this disposable editor world. All meshes and materials are transient.
"""
import ctypes
import gc
import hashlib
import json
import math
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace
import uuid

import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
C0 = ROOT / 'Saved/phase4c/c0/v2'
OUT = C0 / 'ue'
MAIN = '/Game/MarketSquare/L_MarketSquare_Main'
EDITOR = u.get_editor_subsystem(u.UnrealEditorSubsystem)
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
IO = u.EditorLoadingAndSavingUtils
COMPLEX = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
V = u.Vector
SESSION = '_fred_c0_trial'
STAGES = ('base', 'base_repeat', 'roof', 'shared', 'variant', 'shared2', 'finish', 'regroup')
PROTECT = ROOT / 'Saved/phase4c/builds/iso_a/protect/hashes.json'
PIN = 'f75f3598a85f6da2fabe957a107da55086627e697ab9015399a7a51f0c1bf568'
WINDOWS = {'C0_W1': 'VGIN:2310788', 'C0_W2': 'VGIN:2310846'}


def audit(stage):
    raw = PROTECT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PIN and raw == (ROOT / 'Saved/phase4c/protect/hashes.json').read_bytes()
    files = json.loads(raw)['files']
    changed = {}
    for name, stored in files.items():
        p = ROOT / name
        actual = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        if actual != stored['sha256']:
            changed[name] = [stored['sha256'], actual]
    extra = sorted(p.relative_to(ROOT).as_posix() for tree in ('Content', 'Art', 'Config')
                   for p in (ROOT / tree).rglob('*') if p.is_file()
                   and p.relative_to(ROOT).as_posix() not in files)
    world = EDITOR.get_editor_world().get_path_name()
    dirty = [p.get_path_name() for p in (*IO.get_dirty_map_packages(), *IO.get_dirty_content_packages())]
    result = dict(stage=stage, engine=u.SystemLibrary.get_engine_version(), world=world,
                  manifest_sha256=PIN, checked=len(files), changed=changed, extra=extra, dirty=dirty,
                  importer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  startup=(ROOT / 'Config/DefaultEngine.ini').read_text(encoding='utf-8-sig').split('EditorStartupMap=')[1].splitlines()[0])
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'audit.jsonl').open('a', encoding='utf8') as f:
        f.write(json.dumps(result) + '\n')
    state = getattr(sys, SESSION, None)
    assert not EDITOR.get_game_world() and len(files) == 748 and not changed and not extra, result
    assert world.split('.')[0] == (state.world if state else MAIN), result
    assert not dirty or (state and set(dirty) == {state.world}), result


def memory_mib():
    """Windows current process working set, including unrelated editor memory."""
    class Counters(ctypes.Structure):
        _fields_ = [('cb', ctypes.c_ulong), ('faults', ctypes.c_ulong),
                    ('peak', ctypes.c_size_t), ('working', ctypes.c_size_t),
                    ('other', ctypes.c_size_t * 6)]

    data = Counters()
    data.cb = ctypes.sizeof(data)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(data), data.cb):
        raise ctypes.WinError()
    return round(data.working / (1 << 20), 2)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def pos(x, y, z):
    return V(100*x, -100*y, 100*(z-10))


def transient(state, cls, name):
    obj = cls(outer=state.owner, name=name+'_'+uuid.uuid4().hex[:12])
    assert obj.get_outer() == state.owner and obj.get_path_name().startswith('/Engine/Transient.C0Trial_')
    return obj


def material(state, name, values, existing=None):
    lib = u.MaterialEditingLibrary
    if not hasattr(state, 'master'):
        master = transient(state, u.Material, 'M_C0_Flat')
        mp = u.MaterialProperty
        for index, (prop, param) in enumerate(((mp.MP_BASE_COLOR, 'Color'),
                                               (mp.MP_ROUGHNESS, 'Rough'), (mp.MP_METALLIC, 'Metal'))):
            cls = u.MaterialExpressionScalarParameter if index else u.MaterialExpressionVectorParameter
            expr = lib.create_material_expression(master, cls, -320, 170*index)
            expr.set_editor_property('parameter_name', param)
            assert lib.connect_material_property(expr, '', prop)
        lib.recompile_material(master)
        state.master = master
    mat = existing or transient(state, u.MaterialInstanceConstant, 'MI_' + digest(name)[:16])
    assert state.master.get_outer() == state.owner and mat.get_outer() == state.owner
    if not existing:
        lib.set_material_instance_parent(mat, state.master)
    assert mat.get_editor_property('parent') == state.master
    assert lib.set_material_instance_vector_parameter_value(mat, 'Color', u.LinearColor(*values[:3], 1))
    assert lib.set_material_instance_scalar_parameter_value(mat, 'Rough', values[3])
    assert lib.set_material_instance_scalar_parameter_value(mat, 'Metal', values[4])
    lib.update_material_instance(mat)
    return mat


def check_palette(state, palette):
    lib = u.MaterialEditingLibrary
    assert set(state.mats) == set(palette)
    data = {}
    for name, mat in state.mats.items():
        assert mat.get_outer() == state.owner and mat.get_editor_property('parent') == state.master
        col = lib.get_material_instance_vector_parameter_value(mat, 'Color')
        values = [col.r, col.g, col.b, lib.get_material_instance_scalar_parameter_value(mat, 'Rough'),
                  lib.get_material_instance_scalar_parameter_value(mat, 'Metal')]
        assert math.dist(values, palette[name]) < .00001, (name, values, palette[name])
        data[name] = dict(path=mat.get_path_name(), values=values)
    return data


def mesh(state, record, mats, existing=None):
    """Split corners to preserve hard edges and independently authored overlapping ranges."""
    key = record['name']
    asset = existing or transient(state, u.StaticMesh, 'SM_' + digest(key)[:16])
    assert asset.get_outer() == state.owner
    buf = u.GeometryScriptSimpleMeshBuffers()
    local = [V(x*100, -y*100, z*100) for x, y, z in record['vertices']]
    faces = record['faces']
    buf.vertices = [local[j] for face in faces for j in face]
    # GeometryCore uses clockwise outside faces. Reflecting Y already changes CCW to CW.
    buf.triangles = [u.IntVector(j, j+1, j+2) for j in range(0, 3*len(faces), 3)]
    buf.uv0 = [u.Vector2D(0, 0), u.Vector2D(1, 0), u.Vector2D(0, 1)] * len(faces)
    dyn = u.DynamicMesh()
    dyn.append_buffers_to_mesh(buf)
    assert dyn.get_triangle_count() == len(faces)
    if len(mats) > 1:
        dyn.enable_material_i_ds()
        for i, slot in enumerate(record['slots']):
            if slot:
                assert dyn.set_triangle_material_id(i, slot, True)[1]
    dyn.set_per_face_normals()
    normal, valid = dyn.get_triangle_face_normal(0)
    assert valid
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_tangents = True
    opts.emit_transaction = False
    opts.replace_materials = True
    opts.new_materials = mats
    opts.new_material_slot_names = [u.Name(n) for n in record['materials']]
    _, result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
        dyn, asset, opts, u.GeometryScriptMeshWriteLOD())
    assert result == u.GeometryScriptOutcomePins.SUCCESS, key
    assert asset.get_num_triangles(0) == len(faces), (key, asset.get_num_triangles(0), len(faces))
    body = asset.get_editor_property('body_setup')
    if record['collision'] and body.get_editor_property('collision_trace_flag') != COMPLEX:
        body.set_editor_property('collision_trace_flag', COMPLEX)
    assert [asset.get_material(i) for i in range(asset.get_num_sections(0))] == mats
    return asset, normal


def begin():
    assert not hasattr(sys, SESSION)
    original_camera = EDITOR.get_level_viewport_camera_info()
    owner = u.DynamicMesh(name='C0Trial_' + uuid.uuid4().hex)
    assert owner.get_path_name().startswith('/Engine/Transient.C0Trial_')
    blank = IO.new_blank_map(False)
    assert blank and blank == EDITOR.get_editor_world()
    world = blank.get_path_name().split('.')[0]
    assert world.startswith('/Temp/Untitled')
    state = SimpleNamespace(owner=owner, world=world, original_camera=original_camera,
                            actors={}, assets={}, mats={}, hashes={}, records={}, stages=[],
                            initial=set(a.get_path_name() for a in ACTORS.get_all_level_actors()))
    setattr(sys, SESSION, state)
    print('C0 blank', world, owner.get_path_name(), memory_mib())


def smoke(state):
    mat = material(state, 'smoke' + uuid.uuid4().hex, [.2, .4, .5, .7, 0])
    data = dict(name='smoke', faces=[[0, 1, 2]], materials=['smoke'], collision=True,
                vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]])
    data['name'] += uuid.uuid4().hex
    sm, n = mesh(state, data, [mat])
    assert n.z > .999
    print('C0 smoke', sm.get_path_name(), n, sm.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))


def spawn(state, key, cls, location=V(), rotation=u.Rotator()):
    assert EDITOR.get_editor_world().get_path_name().split('.')[0] == state.world
    assert key not in state.actors
    actor = ACTORS.spawn_actor_from_class(cls, location, rotation, True)
    assert actor and actor.get_world() == EDITOR.get_editor_world()
    state.actors[key] = actor
    actor.set_actor_label(key)
    actor.set_editor_property('tags', [u.Name('C0'), u.Name(key)])
    return actor


def daylight(state):
    def light(key, cls, rotation):
        source = spawn(state, key, cls, V(-150000, -20000, 14500), rotation)
        component = source.light_component
        component.set_mobility(u.ComponentMobility.MOVABLE)
        return component

    sun = light('C0_Sun', u.DirectionalLight, u.Rotator(pitch=-39, yaw=173))
    sun.set_intensity(5.)
    sun.set_atmosphere_sun_light(True)
    spawn(state, 'C0_Atmosphere', u.SkyAtmosphere)
    sky = light('C0_Sky', u.SkyLight, u.Rotator())
    sky.set_editor_property('source_type', u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
    sky.set_editor_property('cubemap', u.load_asset('/Engine/EngineResources/GrayLightTextureCube'))
    sky.set_intensity(.8)
    sky.recapture_sky()
    volume = spawn(state, 'C0_Exposure', u.PostProcessVolume)
    settings = volume.get_editor_property('settings')
    for k, v in dict(auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
                     auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=0.).items():
        settings.set_editor_property('override_' + k, True)
        settings.set_editor_property(k, v)
    volume.set_editor_property('unbound', True)
    volume.set_editor_property('settings', settings)
    ACTORS.select_nothing()


def validate(doc):
    assert doc['schema'] == 'c0-v1'
    for key, data in doc['materials'].items():
        assert key and len(data) == 5 and all(map(math.isfinite, data))
    meshes = {m['name']: m for m in doc['meshes']}
    items = {i['id']: i for i in doc['instances']}
    assert len(meshes) == len(doc['meshes']) and len(items) == len(doc['instances'])
    assert meshes.keys() == {i['mesh'] for i in items.values()}
    ids = set()
    for key, item in items.items():
        assert len(item['position']) == 3 and all(map(math.isfinite, [*item['position'], item['yaw']]))
        assert key == item['name'] and key.isascii() and key.replace('_', '').isalnum()
        m = meshes[item['mesh']]
        assert len(m['faces']) == len(m['slots']) > 0
        assert set(m['materials']) <= doc['materials'].keys()
        assert set(m['slots']) == set(range(len(m['materials']))), key
        assert all(len(v) == 3 and all(map(math.isfinite, v)) for v in m['vertices'])
        assert all(len(t) == len(set(t)) == 3 and 0 <= min(t) and max(t) < len(m['vertices'])
                   for t in m['faces'])
        if m['kind'] == 'window':
            assert m['collision'] and not m['objects'] and WINDOWS[key] == item['parent']
            continue
        first = 0
        for obj in m['objects']:
            assert obj['id'] not in ids and obj['start'] == first and obj['count'] > 0, obj['id']
            ids.add(obj['id'])
            first += obj['count']
            if m['kind'].startswith('building'):
                assert m['collision'] == (obj['zone'] == 'play'), obj
        assert first == len(m['faces']), key
    assert all(i['parent'] in ids for i in items.values() if 'parent' in i)
    return meshes, items


def verify(state, meshes, items):
    """Reject changes to previously imported actors before any subsequent write."""
    # EditorActorSubsystem filters RF_Transient. Include transient mesh actors via GameplayStatics.
    assert {a.get_path_name() for a in ACTORS.get_all_level_actors()} == state.initial
    actual = {a.get_path_name() for a in u.GameplayStatics.get_all_actors_of_class(
        EDITOR.get_editor_world(), u.Actor) if a.actor_has_tag('C0') or isinstance(a, u.StaticMeshActor)}
    known = {a.get_path_name() for a in state.actors.values()}
    assert actual == known, actual ^ known
    assert {key for key, a in state.actors.items() if isinstance(a, u.StaticMeshActor)} == items.keys()
    for key, item in items.items():
        a = state.actors[key]
        m = meshes[item['mesh']]
        sm = state.assets[item['mesh']]
        part = a.static_mesh_component
        assert a.get_actor_label() == key and a.actor_has_tag('C0') and a.actor_has_tag(key)
        assert (a.get_actor_location() - pos(*item['position'])).length() < .01
        rot = a.get_actor_rotation()
        assert abs(rot.pitch)+abs(rot.roll)+abs(math.remainder(rot.yaw + item['yaw'], 360)) < .001
        assert a.get_actor_scale3d() == V(1, 1, 1)
        assert part.static_mesh == sm and sm.get_outer() == state.owner
        assert part.is_visible() == m['visible']
        assert a.get_actor_enable_collision() == m['collision']
        assert str(part.get_collision_profile_name()) == ('BlockAll' if m['collision'] else 'NoCollision')
        if m['collision']:
            assert sm.get_editor_property('body_setup').get_editor_property('collision_trace_flag') == COMPLEX
        assert sm.get_num_triangles(0) == len(m['faces'])
        assert sm.get_num_sections(0) == len(m['materials'])
        assert list(part.get_materials()) == [state.mats[n] for n in m['materials']]
        assert [str(n) for n in part.get_material_slot_names()] == m['materials']


def signatures(doc):
    """Compare by persistent ID, independent of batch names, offsets and vertex indices."""
    result = {}
    for m in doc['meshes']:
        for obj in m['objects']:
            oid = obj['id']
            assert oid not in result, oid
            start, end = obj['start'], obj['start'] + obj['count']
            parts = [(p['id'], p['start']-start, p['count']) for p in obj['parts']]
            data = {k: v for k, v in obj.items() if k not in ('start', 'count', 'parts')}
            metadata = digest([data, m['tile'], m['kind'], m['collision'], m['visible'],
                               [p[0] for p in parts]])
            faces = [[m['vertices'][i] for i in t] for t in m['faces'][start:end]]
            result[oid] = (metadata, digest([faces, parts, [m['materials'][s] for s in m['slots'][start:end]]]))
    return result


def preflight(state, stage, doc, meshes, items):
    """Only the scripted C0 edits may change a previous transfer. No UE writes here."""
    seed = json.loads((C0 / 'export/seed.json').read_bytes())
    crosswalk = json.loads((C0 / 'seed_crosswalk.json').read_bytes())
    frozen = signatures(seed)
    transfer = signatures(doc)
    assert doc['inputs'] == seed['inputs'] and doc['missing'] == seed['missing']
    assert set(frozen) == {k for k, v in crosswalk.items() if 'excluded' not in v}
    assert {o['id'] for o in doc['missing']} == set(crosswalk) - set(frozen)
    assert transfer.keys() == frozen.keys(), ('Unexpected project IDs', set(transfer) ^ set(frozen))
    assert all(v[0] == frozen[k][0] for k, v in transfer.items()), 'Lost pivot, placement ID or source metadata'
    assert {k for k, v in transfer.items() if v != frozen[k]} == set(WINDOWS.values())
    assert {k for k, v in items.items() if 'parent' in v} == WINDOWS.keys()
    for k, i in items.items():
        if k not in WINDOWS:
            assert k == i['mesh'] and i['yaw'] == 0
            tile = meshes[k]['tile']
            assert i['position'] == [*(500*int(n)+250 for n in tile.split('_')), 0]
    if not state.stages:
        return transfer
    prior = json.loads((OUT / (state.stages[-1] + '_lookup.json')).read_bytes())
    assert prior == state.lookup and set(prior) == (set(transfer) | WINDOWS.keys()), 'Stale ID lookup'
    assert state.signatures.keys() == transfer.keys()
    changed = {k for k, v in transfer.items() if v != state.signatures[k]}
    assert changed == ({WINDOWS['C0_W1']} if stage == 'roof' else set()), changed
    assert state.palette.keys() == doc['materials'].keys()
    colors = {k for k, v in doc['materials'].items() if state.palette[k] != v}
    assert colors == ({'Steel'} if stage == 'finish' else set()), colors
    if colors:
        assert doc['materials']['Steel'] == [.24, .065, .035, *state.palette['Steel'][3:]]
    unique = stage in ('variant', 'shared2', 'finish', 'regroup')
    for k in WINDOWS:
        name = 'SM_C0_SixLight_W1' if unique and k == 'C0_W1' else 'SM_SixLight'
        assert items[k] == dict(state.records[k], mesh=name)
    windows = {k for k, m in meshes.items() if m['kind'] == 'window' and digest(m) != state.hashes.get(k)}
    assert windows == {'shared': {'SM_SixLight'}, 'variant': {'SM_C0_SixLight_W1'},
                       'shared2': {'SM_SixLight'}}.get(stage, set())
    if stage == 'regroup':
        assert all(m['kind'].startswith('building') for k, m in meshes.items() if k not in state.meshes)
        assert all(m['kind'].startswith('building') for k, m in state.meshes.items() if k not in meshes)
    else:
        assert set(state.records) == set(items)
    return transfer


def guards(state):
    """Exercise failures on copied input and deliberately edited private material parameters."""
    assert state.stages == ['base']
    tests = []
    payload = (C0 / 'export/base_repeat.json').read_bytes()
    for case in ('deleted', 'renamed', 'new', 'moved', 'body', 'material', 'window'):
        doc = json.loads(payload)
        m = next(m for m in doc['meshes'] if m['kind'] == 'building')
        obj = m['objects'][-1]
        if case == 'deleted':
            m['objects'].pop()
            del m['faces'][obj['start']:]
            del m['slots'][obj['start']:]
        elif case == 'renamed':
            obj['id'] += '_new'
        elif case == 'new':
            m['objects'].append(dict(obj, id='extra', start=len(m['faces'])))
            m['faces'].extend(m['faces'][obj['start']:])
            m['slots'].extend(m['slots'][obj['start']:])
        elif case == 'moved':
            obj['pivot'][0] += 1
        elif case == 'body':
            m['vertices'][0][2] += .1
        elif case == 'material':
            doc['materials']['Steel'][0] += .4
        else:
            next(i for i in doc['instances'] if i['id'] == 'C0_W2')['position'][0] += 1
        args = validate(doc)
        try:
            preflight(state, 'base_repeat', doc, *args)
        except AssertionError:
            tests.append(case)
        else:
            raise RuntimeError('Accepted invalid transfer ' + case)
    # No loading of production packages. Simulate a write-through by presenting
    # another transient owner as the target and require refusal before mutation.
    external = u.MaterialInstanceConstant()
    assert external.get_outer() != state.owner
    try:
        material(state, 'Steel', state.palette['Steel'], external)
    except AssertionError:
        assert not external.get_editor_property('parent')
        tests.append('foreign_material')
    else:
        raise RuntimeError('Accepted a foreign material')
    mat = state.mats['Steel']
    assert mat.get_outer() == state.owner
    try:
        assert u.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mat, 'Rough', .93)
        try:
            check_palette(state, state.palette)
        except AssertionError:
            tests.append('manual_UE_roughness')
        else:
            raise RuntimeError('Failed to detect finish conflict')
    finally:
        material(state, 'Steel', state.palette['Steel'], mat)
    check_palette(state, state.palette)
    # Exercise a conflicting static mesh edit in an isolated witness mesh.
    name = 'SM_SixLight'
    original = state.meshes[name]
    changed = json.loads(json.dumps(original))
    changed['vertices'][changed['faces'][0][0]][0] += .01
    private, _ = mesh(state, changed, [state.mats[n] for n in original['materials']])
    witness = SimpleNamespace(assets={name: private}, meshes={name: original})
    try:
        readback(witness, name)
    except AssertionError:
        tests.append('manual_UE_vertex')
    else:
        raise RuntimeError('Failed to detect edited geometry')
    (OUT / 'witness.json').write_text(json.dumps(dict(mesh=private.get_path_name())))
    (OUT / 'guards.json').write_text(json.dumps(tests))
    print('C0 guards', tests)


def update(state, stage):
    assert stage == STAGES[len(state.stages)]
    before = memory_mib()
    start = perf_counter()
    payload = (C0 / 'export' / (stage + '.json')).read_bytes()
    doc = json.loads(payload)
    meshes, items = validate(doc)
    ids = preflight(state, stage, doc, meshes, items)
    prior_errors = {}
    if state.stages:
        verify(state, state.meshes, state.records)
        check_palette(state, state.palette)
        prior_errors = {key: readback(state, key) for key in state.assets}
    assert len(set(items) & (state.actors.keys() - state.records.keys())) == 0
    prepared = perf_counter()
    finishes = []
    for key, color in doc['materials'].items():
        if key not in state.mats or state.palette[key] != color:
            state.mats[key] = material(state, key, color, state.mats.get(key))
            finishes.append(key)
    built = {}
    hashes = {k: digest(m) for k, m in meshes.items()}
    for key, record in meshes.items():
        if state.hashes.get(key) == hashes[key]:
            continue
        t0 = perf_counter()
        mats = [state.mats[n] for n in record['materials']]
        sm, normal = mesh(state, record, mats, state.assets.get(key))
        if record['kind'] in ('terrain', 'road', 'water', 'riverbed'):
            assert normal.z > 0, (key, normal)
        state.assets[key] = sm
        built[key] = round(perf_counter() - t0, 5)
    rebound, created = [], []
    for key, item in items.items():
        current = state.records.get(key)
        if current == item:
            continue
        if current is None:
            actor = spawn(state, key, u.StaticMeshActor, pos(*item['position']), u.Rotator(yaw=-item['yaw']))
            created.append(key)
        else:
            assert dict(current, mesh=item['mesh']) == item
            actor = state.actors[key]
            rebound.append(key)
        part = actor.static_mesh_component
        m = meshes[item['mesh']]
        part.set_static_mesh(state.assets[item['mesh']])
        part.set_collision_profile_name('BlockAll' if m['collision'] else 'NoCollision')
        actor.set_actor_enable_collision(m['collision'])
        part.set_visibility(m['visible'], True)
        part.set_hidden_in_game(not m['visible'], True)
    removed = sorted(state.records.keys() - items.keys())
    for key in removed:
        assert stage == 'regroup' and state.meshes[state.records[key]['mesh']]['kind'].startswith('building')
        assert ACTORS.destroy_actor(state.actors[key])
        del state.actors[key]
    if created:
        ACTORS.select_nothing()
    state.assets = {k: state.assets[k] for k in meshes}
    end = perf_counter()
    after = memory_mib()
    verify(state, meshes, items)
    palette = check_palette(state, doc['materials'])
    state.signatures = ids
    state.records, state.hashes, state.meshes, state.palette = items, hashes, meshes, doc['materials']
    state.stages.append(stage)
    report = dict(stage=stage, source_sha256=hashlib.sha256(payload).hexdigest(),
                  palette=palette, finishes=finishes, prior_errors_cm=prior_errors,
                  working_set_mib=[before, after], elapsed_s=end-start, parse_verify_s=prepared-start,
                  built_s=built, created=created, rebound=rebound, retired=removed,
                  actor_count=len(items), mesh_count=len(meshes), missing=len(doc['missing']),
                  unique_tris=sum(sm.get_num_triangles(0) for sm in state.assets.values()),
                  instance_tris=sum(state.assets[i['mesh']].get_num_triangles(0) for i in items.values()),
                  unique_sections=sum(sm.get_num_sections(0) for sm in state.assets.values()),
                  instance_sections=sum(state.assets[i['mesh']].get_num_sections(0) for i in items.values()),
                  assets={k: dict(path=a.get_path_name(), sha256=hashes[k], triangles=a.get_num_triangles(0),
                                  sections=a.get_num_sections(0), slots=meshes[k]['materials'],
                                  collision=meshes[k]['collision']) for k, a in state.assets.items()},
                  instances={k: dict(i, path=state.actors[k].get_path_name()) for k, i in items.items()})
    (OUT / (stage + '.json')).write_text(json.dumps(report, indent=2))
    print('C0', stage, len(items), len(meshes), len(built), round(end-start, 3), before, after)


def readback(state, key):
    """Check editable LOD 0 triangles, including source order and slot assignments."""
    sm, data = state.assets[key], state.meshes[key]
    actual, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), u.GeometryScriptMeshReadLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS and actual.get_triangle_count() == len(data['faces'])
    expected = [V(100*x, -100*y, 100*z) for x, y, z in data['vertices']]
    error = 0
    for i, (face, slot) in enumerate(zip(data['faces'], data['slots'])):
        ok, a, b, c = actual.get_triangle_positions(i)
        assert ok and actual.get_triangle_material_id(i) == (slot, True), (key, i, slot)
        error = max(error, (a-expected[face[0]]).length(), (b-expected[face[1]]).length(),
                    (c-expected[face[2]]).length())
        if data['kind'] in ('terrain', 'road', 'riverbed', 'water'):
            norm, valid = actual.get_triangle_face_normal(i)
            assert valid and norm.z > 0, (key, i, norm.z)
    assert error < .01, (key, error)
    return error


def trace(state, x, y, top=90, bottom=-15, allow=None, detailed=False):
    ignore = [] if allow is None else [state.actors[k] for k in state.records if k not in allow]
    hit = u.SystemLibrary.line_trace_single(EDITOR.get_editor_world(), pos(x, y, top), pos(x, y, bottom),
                                           u.TraceTypeQuery.ECC_VISIBILITY, detailed, ignore, u.DrawDebugTrace.NONE)
    if hit:
        h = hit.to_dict()
        return h['hit_actor'].get_actor_label(), h['impact_point'].z/100 + 10
    return None, None


def road_contacts(mesh_data, position, point):
    """Return overlapping road triangles from the transfer for a vertical 10 cm segment."""
    x, y, z = (a-b for a, b in zip(point, position))
    v = mesh_data['vertices']
    heights = []
    for obj in mesh_data['objects']:
        for face in mesh_data['faces'][obj['start']:obj['start']+obj['count']]:
            a, b, c = (v[i] for i in face)
            bx, by = b[0]-a[0], b[1]-a[1]
            cx, cy = c[0]-a[0], c[1]-a[1]
            det = bx*cy - by*cx
            if det <= 0:
                continue
            u1 = ((x-a[0])*cy - (y-a[1])*cx)/det
            u2 = (bx*(y-a[1]) - by*(x-a[0]))/det
            if min(u1, u2, 1-u1-u2) >= 0:
                h = a[2] + u1*(b[2]-a[2]) + u2*(c[2]-a[2])
                if abs(h-z) < .05:
                    heights.append((h+position[2], obj['id']))
    return sorted(heights)


def check(state):
    stage = state.stages[-1]
    verify(state, state.meshes, state.records)
    errors = {key: readback(state, key) for key in state.assets}
    report = dict(stage=stage, max_vertex_error_cm=max(errors.values()), geometry_errors_cm=errors,
                  palette=check_palette(state, state.palette))
    counts = dict(play=0, scenery=0, terrain=0, road=0, riverbed=0, water=0)
    failures, index = [], {}
    for key, item in state.records.items():
        m = state.meshes[item['mesh']]
        kind = m['kind']
        if kind == 'window':
            index[key] = dict(actor=key, mesh=item['mesh'], parent=item['parent'], pivot=item['position'])
            continue
        v = m['vertices']
        for obj in m['objects']:
            first, count = obj['start'], obj['count']
            section = m['faces'][first:first+count]
            index[obj['id']] = dict(actor=key, mesh=item['mesh'], start=first, count=count,
                                    source_id=obj['source_id'], pivot=obj['pivot'], parts=obj['parts'],
                                    geometry=digest([[v[i] for i in tri] for tri in section]))
            if not (kind.startswith('building') or kind in ('road', 'terrain', 'water', 'riverbed')):
                continue
            def area(face):
                a, b, c = (v[i] for i in face)
                return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

            # A large triangle avoids ambiguous edge hits on skinny roof or road slivers.
            face = max(section, key=area)
            assert area(face) > 0, (key, obj['id'])
            x, y, z = [pivot + sum(v[i][j] for i in face)/3 for j, pivot in enumerate(item['position'])]
            label, height = trace(state, x, y, z+.05, z-.05, [key])
            if kind == 'road':
                contacts = road_contacts(m, item['position'], [x, y, z])
                if len(contacts) > 1:
                    report.setdefault('road_overlaps', []).append(dict(x=x, y=y, z=z, hit=height, contacts=contacts))
                z = contacts[-1][0]
            if m['collision']:
                if label != key or abs(height-z) > .002:
                    failures.append([obj['id'], key, [x, y, z], label, height])
            elif label:
                failures.append([obj['id'], 'nonblocking', label])
            bucket = ('play' if m['collision'] else 'scenery') if kind.startswith('building') else kind
            counts[bucket] += 1
    report.update(counts=counts, errors=failures)
    # V1 baseline. Fail on additional overlap or a larger vertical spread in this frozen fixture.
    overlap = report.get('road_overlaps', [])
    report['max_road_overlap_cm'] = max((100*(o['contacts'][-1][0]-o['contacts'][0][0])
                                         for o in overlap), default=0.)
    assert counts['road'] == 77 and len(overlap) <= 16 and report['max_road_overlap_cm'] < 4.942
    # The two adjacent tiles have a shared 500 m lattice boundary. Test the seam
    # itself plus points 3 mm either side, ignoring roofs and overlaid roads.
    terrain = [k for k, m in state.meshes.items() if m['kind'] == 'terrain']
    seam = []
    for j in range(100):
        hits = [trace(state, -1500+dx, j*5+2.5, allow=terrain) for dx in (-.003, 0, .003)]
        assert all(k in terrain for k, z in hits) and hits[0][0] != hits[2][0], (j, hits)
        heights = [z for k, z in hits]
        seam.append((max(heights)-min(heights))*100)
    report.update(seam_triplets=len(seam), seam_max_cm=max(seam))
    assert max(seam) < 1
    for x in (-1504, -1497):
        key, z = trace(state, x, 177)
        assert key == index['VGIN:2310788']['actor'] and abs(z-(48.055 if stage.startswith('base') else 49.305)) < .002
        report.setdefault('spanning', []).append([x, 177, z, key])
    report['water'] = []
    for x in range(-1450, -1000, 50):
        for y in range(1790, 2000, 35):
            label, z = trace(state, x, y)
            if label and state.meshes[label]['kind'] == 'riverbed':
                report['water'].append([x, y, z])
    assert len(report['water']) >= 10
    for key in ('C0_W1', 'C0_W2'):
        a = state.actors[key]
        sm = a.static_mesh_component.static_mesh
        box = sm.get_bounding_box()
        report[key] = dict(actor=a.get_path_name(), mesh=sm.get_path_name(), sill_cm=box.max.y,
                           materials=[str(n) for n in a.static_mesh_component.get_material_slot_names()])
        head = min(v[1] for v in state.meshes[state.records[key]['mesh']]['vertices'] if v[2] > .7625)
        assert abs(head + (.125 if stage in ('variant', 'shared2', 'finish', 'regroup') and key == 'C0_W1' else .025)) < .00001
        report[key]['head_projection_cm'] = -100*head
        # Isolate the wall to test the aperture, then test the complete closed fixture.
        wall = index[state.records[key]['parent']]['actor']
        p = a.get_actor_location() + a.get_actor_forward_vector()*76.2
        offset = a.get_actor_right_vector()*25
        for z, expect in ((76.25, True), (76.15, False), (.05, False), (-.05, True)):
            q = p + V(0, 0, z)
            hit = u.SystemLibrary.line_trace_single(EDITOR.get_editor_world(), q+offset, q-offset,
                                                   u.TraceTypeQuery.ECC_VISIBILITY, False, [a], u.DrawDebugTrace.NONE)
            target = hit.to_dict()['hit_actor'].get_actor_label() if hit else None
            report[key].setdefault('wall_at_cm', {})[z] = target
            assert target == (wall if expect else None), (key, z, target)
        for dx in (-50, 0, 50):
            for z in (19, 57):
                q = p + a.get_actor_forward_vector()*dx + V(0, 0, z)
                hit = u.SystemLibrary.line_trace_single(EDITOR.get_editor_world(), q+offset, q-offset,
                                                       u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)
                assert hit and hit.to_dict()['hit_actor'] == a, (key, dx, z)
                report[key].setdefault('closed_panes_cm', []).append([dx, z])
        sill = 6.5 if stage in ('base', 'base_repeat', 'roof') else 16.5
        if key == 'C0_W2' and stage in ('shared2', 'finish', 'regroup'):
            sill = 20.5
        assert abs(box.max.y - sill) < .01
    assert (report['C0_W1']['mesh'] == report['C0_W2']['mesh']) == (stage in ('base','base_repeat','roof','shared'))
    assert index.keys() == (set(state.signatures) | WINDOWS.keys())
    state.lookup = index
    (OUT / (stage + '_lookup.json')).write_text(json.dumps(index, indent=2))
    (OUT / (stage + '_qa.json')).write_text(json.dumps(report, indent=2))
    print('C0 checks', stage, counts, 'max error cm', max(errors.values()), max(seam), len(failures))
    assert not failures, failures[:4]


VIEWS = {
    'bounce': ((-1499.65427, 201.51888, 35.62422), (-1500.8495, 199.1395, 36.362), 12),
    'opposite': ((-1498.2, 198.62, 36.04), (-1500.8495, 199.1395, 35.981), 52),
    'jamb': ((-1498.9, 201.1, 36.16), (-1500.8495, 199.1395, 35.981), 50),
    'highsill': ((-1499.65427, 201.51888, 36.9), (-1500.8495, 199.1395, 35.60), 23),
    'head': ((-1499.65427, 201.51888, 35.62422), (-1500.8495, 199.1395, 36.362), 12),
    'sill': ((-1499.65427, 201.51888, 35.62422), (-1500.8495, 199.1395, 35.6), 12),
    'above': ((-1499.65427, 201.51888, 36.9), (-1500.8495, 199.1395, 36.362), 12),
    'west': ((-1499.65427, 201.51888, 35.62422), (-1500.8495, 199.1395, 35.981), 60),
    'east': ((-1497.28102, 266.44651, 31.23319), (-1499.303, 264.714, 31.731), 60),
    'roof': ((-1449, 229, 79), (-1501, 190, 41), 64),
    'overhead': ((-1500, -55, 655), (-1500, 245, 28), 92),
    'river': ((-1250, 1940, 195), (-1250, 1725, 10), 88),
}


def fill_light(state):
    fill = spawn(state, 'C0_Fill', u.DirectionalLight, V(-150000,-20000,14000),
                 u.Rotator(pitch=-11, yaw=107)).light_component
    fill.set_mobility(u.ComponentMobility.MOVABLE)
    fill.set_atmosphere_sun_light(False)
    fill.set_cast_shadows(False)
    fill.set_intensity(2.5)
    state.actors['C0_Sun'].light_component.set_intensity(3.)
    ACTORS.select_nothing()


def capture(state, keys):
    verify(state, state.meshes, state.records)
    rt = u.RenderingLibrary
    world = EDITOR.get_editor_world()
    camera = state.actors.get('C0_Camera') or spawn(state, 'C0_Camera', u.SceneCapture2D)
    ACTORS.select_nothing()
    cam = camera.capture_component2d
    cam.set_editor_property('capture_every_frame', False)
    cam.set_editor_property('capture_on_movement', False)
    cam.set_editor_property('capture_source', u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    texture = rt.create_render_target2d(world, 1440, 900, u.TextureRenderTargetFormat.RTF_RGBA8)
    cam.set_editor_property('texture_target', texture)
    for key in keys:
        origin, target, fov = VIEWS[key]
        point = pos(*origin)
        camera.set_actor_location_and_rotation(point, u.MathLibrary.find_look_at_rotation(point, pos(*target)),
                                              False, True)
        cam.set_editor_property('fov_angle', fov)
        cam.capture_scene()
        rt.export_render_target(world, texture, str(OUT), state.stages[-1] + '_' + key + '.png')
    cam.set_editor_property('texture_target', None)
    rt.release_render_target2d(texture)


def restore(state):
    assert {a.get_path_name() for a in ACTORS.get_all_level_actors()} == state.initial
    if state.stages:
        verify(state, state.meshes, state.records)
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    assert level.load_level(MAIN, u.LevelEditorUnsavedChangesPolicy.DISCARD)
    delattr(sys, SESSION)
    if state.original_camera:
        EDITOR.set_level_viewport_camera_info(*state.original_camera)
    print('C0 restored', EDITOR.get_editor_world().get_path_name())


def cleanup():
    assert not hasattr(sys, SESSION)
    gc.collect()
    u.collect_garbage()
    paths = {m['path'] for stage in STAGES if (OUT / (stage + '.json')).is_file()
             for m in json.loads((OUT / (stage + '.json')).read_bytes())['assets'].values()}
    if (OUT / 'witness.json').is_file():
        paths.add(json.loads((OUT / 'witness.json').read_bytes())['mesh'])
    materials = {m['path'] for stage in STAGES if (OUT / (stage + '.json')).is_file()
                 for m in json.loads((OUT / (stage + '.json')).read_bytes())['palette'].values()}
    assert not any(u.find_object(None, path) for path in materials)
    assert not any(u.find_object(None, path) for path in paths)
    assert not any(a.actor_has_tag('C0') for a in u.GameplayStatics.get_all_actors_of_class(
        EDITOR.get_editor_world(), u.Actor))
    (OUT / 'cleanup.json').write_text(json.dumps(dict(mesh_paths_checked=len(paths),
        material_paths_checked=len(materials), residual_meshes=[], residual_materials=[],
        residual_actors=[], world=EDITOR.get_editor_world().get_path_name())))
    print('C0 released', len(paths), 'unique transient meshes')


def step(stage):
    if not __debug__ or Path(__file__).resolve() != ROOT / 'tools/phase4handoff/ue_trial.py':
        raise RuntimeError('Expected enabled guards and the project-local C0 trial')
    audit(stage + ':before')
    try:
        if stage == 'begin':
            begin()
        elif stage == 'smoke':
            smoke(getattr(sys, SESSION))
        elif stage == 'daylight':
            daylight(getattr(sys, SESSION))
        elif stage in STAGES:
            update(getattr(sys, SESSION), stage)
        elif stage == 'check':
            check(getattr(sys, SESSION))
        elif stage == 'guards':
            guards(getattr(sys, SESSION))
        elif stage == 'fill':
            fill_light(getattr(sys, SESSION))
        elif stage == 'bounce':
            light = getattr(sys, SESSION).actors['C0_Fill']
            light.set_actor_rotation(u.Rotator(pitch=40, yaw=155), False)
            light.light_component.set_intensity(5.)
        elif stage.startswith('capture '):
            capture(getattr(sys, SESSION), stage.split()[1:])
        elif stage == 'restore':
            restore(getattr(sys, SESSION))
        elif stage == 'cleanup':
            cleanup()
        else:
            raise ValueError(stage)
    except Exception as error:
        try:
            audit(stage + ':failed')
        except Exception as audit_error:
            raise RuntimeError(f'{error!r} and post-failure audit failed: {audit_error!r}') from error
        raise
    else:
        audit(stage + ':after')
