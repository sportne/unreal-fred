"""Incrementally update the 3K.3 working greybox over the approved 3I block.

Save changes to tools/phase3k/layout.py. With Play stopped and all work
saved, execute this Python file in Unreal. The script reloads the layout,
regenerates the transfer, and saves only changed assets in the 3K level.
No editor restart, Blender export or command-line generation is required.
For a separate elevation sheet run python tools/phase3k/block.py.

For automation, run(source=path) accepts a pre-generated JSON transfer.
Existing shells retain their original geometry and collision. Never replace
the cross-building context batches from here. Only the new church steps,
yard edges and graves contribute collision among the updated study batches.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import runpy
import time

import unreal as u

ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
TEMPLATE = '/Game/MarketSquare/StreetLife/L_MarketSquare_3I'
BASE = '/Game/MarketSquare/Block'
MAP = BASE + '/L_MarketSquare_3K'
SOURCE = ROOT / 'Saved/phase3l/grey/block.json'
OUTPUT = ROOT / 'Saved/phase3l/ue'
TAG = 'MS_3K_Visual'
SOLIDS = {'SM_3K_E_steps', 'SM_3K_C_fence', 'SM_3K_C_marker'}
spec = importlib.util.spec_from_file_location('block_mesh', ROOT/'tools/unreal/import_2b.py')
mesh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mesh)
mesh.BASE = mesh.helper.BASE = BASE


def validate(data):
    source = (ROOT/'Art/MarketSquare-2B.json').read_bytes()
    assert data['zero_navd88_m'] == 10 and data['source_sha256'] == hashlib.sha256(source).hexdigest()
    shells = {r['name'] for r in json.loads(source)['meshes'] if r['kind'] in ('building', 'church')}
    shells -= {'SM_Alley_North', 'SM_Caroline_North', 'SM_William_Court'}
    palette = data['palette']
    assert len(shells) == 32 and set(data['wall_overrides']) == shells
    assert set(data.get('roof_overrides', {})) <= shells
    for key, rgb in palette.items():
        assert re.fullmatch('[a-z][a-z0-9_]*', key)
        assert len(rgb) == 3 and all(0 <= c <= 1 for c in rgb)
    for field in ('wall_overrides', 'roof_overrides'):
        assert set(data.get(field, {}).values()) <= palette.keys()
    names = set()
    for rec in data['meshes']:
        name = rec['name']
        assert re.fullmatch('SM_3K_[A-F]_[a-z0-9_]+', name) and name not in names, name
        names.add(name)
        assert rec['kind'] in palette and rec['visible'] and not rec.get('roof')
        assert rec['collision'] == (name in SOLIDS), name
        verts = rec['vertices']
        assert verts and all(len(v) == 3 and all(map(math.isfinite, v)) for v in verts), name
        assert rec['faces'] and all(len(f) == len(set(f)) == 3 and min(f) >= 0
                                    and max(f) < len(verts) for f in rec['faces']), name
    assert {n[6] for n in names} == set('ABCDEF')
    assert SOLIDS <= names
    return names


def generate(probe=False):
    # Run directly from source so repeated edits use fresh layout values.
    model = runpy.run_path(str(ROOT/'tools/phase3k/block.py'))
    data, _ = model['generate'](probe)
    return json.dumps(data, separators=(',', ':')).encode()


def run(source=None):
    start = time.perf_counter()
    io = u.EditorLoadingAndSavingUtils
    if mesh.EDITOR.get_game_world() or io.get_dirty_map_packages() or io.get_dirty_content_packages():
        raise RuntimeError('Save your work and stop Play before updating the block.')
    payload = generate() if source is None else Path(source).read_bytes()
    data = json.loads(payload)
    names = validate(data)
    if source is None:
        SOURCE.parent.mkdir(exist_ok=True, parents=True)
        SOURCE.write_bytes(payload)
    if not mesh.ASSETS.does_asset_exist(MAP):
        assert mesh.LEVEL.new_level_from_template(MAP, TEMPLATE)
    elif mesh.EDITOR.get_editor_world().get_path_name().split('.')[0] != MAP:
        assert mesh.LEVEL.load_level(MAP, u.LevelEditorUnsavedChangesPolicy.FAIL)
    assert mesh.EDITOR.get_editor_world().get_path_name().split('.')[0] == MAP
    actors = {}
    for actor in mesh.ACTORS.get_all_level_actors():
        key = actor.get_actor_label()
        if key in data['wall_overrides'] or key in names or actor.actor_has_tag(TAG):
            assert key not in actors and (key not in names or actor.actor_has_tag(TAG)), key
            actors[key] = actor
    for key in data['wall_overrides']:
        asset = actors[key].static_mesh_component.static_mesh
        assert asset.get_name() == key and asset.get_num_sections(0) == 2
    loaded = time.perf_counter()
    swatches, overrides, changed, retired = [], [], [], []
    for kind, rgb in data['palette'].items():
        label = 'Block_' + kind
        path = BASE + '/MI_' + label
        mat = mesh.ASSETS.load_asset(path) if mesh.ASSETS.does_asset_exist(path) else None
        if mat:
            color = u.MaterialEditingLibrary.get_material_instance_vector_parameter_value(mat, 'Color')
        if not mat or any(abs(a-b) > 1e-6 for a,b in zip(rgb, (color.r,color.g,color.b))):
            mat = mesh.helper.color_material(label, rgb)
            swatches.append(kind)
        mesh.CACHE[kind] = mat
    for slot, field in enumerate(('wall_overrides', 'roof_overrides')):
        for key, kind in data.get(field, {}).items():
            part = actors[key].static_mesh_component
            if part.get_material(slot) != mesh.CACHE[kind]:
                part.set_material(slot, mesh.CACHE[kind])
                overrides.append([key, slot])
    # Removing a roof test should restore the original 2B roof, not leave
    # the previous override from this study behind.
    for key in data['wall_overrides'].keys() - data.get('roof_overrides', {}).keys():
        part = actors[key].static_mesh_component
        if part.get_material(1).get_path_name().startswith(BASE + '/MI_Block_'):
            part.set_material(1, part.static_mesh.get_material(1))
            overrides.append([key, 1])
    for rec in data['meshes']:
        name = rec['name']
        actor = actors.get(name)
        # Match the 2B builder's metadata. Skip even placement writes on a clean hit.
        if actor:
            asset = actor.static_mesh_component.static_mesh
            assert asset.get_path_name() == BASE + '/' + name + '.' + name
            sig = hashlib.sha256(json.dumps([3,10,rec],sort_keys=True).encode()).hexdigest()
            part = actor.static_mesh_component
            solid = rec['collision']
            if (mesh.ASSETS.get_metadata_tag(asset, 'MS_Source') == sig
                    and actor.get_actor_enable_collision() == solid
                    and (part.get_collision_enabled() != u.CollisionEnabled.NO_COLLISION) == solid):
                continue
        mesh.build_mesh(rec, 10)
        if not actor:
            actor, = [a for a in mesh.ACTORS.get_all_level_actors() if a.get_actor_label() == name]
            actor.set_editor_property('tags', [u.Name(TAG)])
        actor.set_folder_path('3K/' + name[6])
        changed.append(name)
    for key, actor in actors.items():
        if actor.actor_has_tag(TAG) and key not in names:
            assert key.startswith('SM_3K_') and mesh.ACTORS.destroy_actor(actor)
            retired.append(key)
    if io.get_dirty_map_packages() or changed or overrides or retired:
        mesh.ACTORS.select_nothing()
        assert mesh.LEVEL.save_current_level()
    result = dict(map=MAP, source_sha256=hashlib.sha256(payload).hexdigest(),
                  changed=changed, swatches=swatches, overrides=overrides, retired=retired,
                  actors=len(names), collision=sorted(SOLIDS),
                  triangles=sum(len(r['faces']) for r in data['meshes']),
                  preflight_s=loaded-start, total_s=time.perf_counter()-start)
    OUTPUT.mkdir(exist_ok=True, parents=True)
    (OUTPUT/'import.json').write_text(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    run()
