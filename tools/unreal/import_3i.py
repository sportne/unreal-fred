"""Import Market Square street furniture, planting and cooler paving into a copy of 3H.

Run tools/phase3i/paving.py and the Blender scripts garden.py and iron.py
first. Requires the published 3H template and hardscape.json. Stop Play and
save work before running this in Unreal. Proxies retain approved collision.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
ART = ROOT / 'Art/MarketSquare/3I'
SITE = ROOT / 'Saved/phase3i/site'
BASE = '/Game/MarketSquare/StreetLife'
MAP = BASE + '/L_MarketSquare_3I'
TAG = 'MarketStreetLife_Source'
OWNER = 'MS_3I_Placement'
OLD = '/Game/MarketSquare/Detail'
TEMPLATE = OLD + '/L_MarketSquare_3H'
MEL = u.MaterialEditingLibrary
ASSETS = u.EditorAssetLibrary
IO = u.EditorLoadingAndSavingUtils


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def helpers():
    spec = importlib.util.spec_from_file_location('study3h', ROOT/'tools/unreal/import_3h.py')
    study = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(study)
    model, mesh, mats = study.helpers()
    model.BASE = mesh.BASE = mats.BASE = BASE
    model.TAG = mats.TAG = TAG
    model.MAP, model.TEMPLATE = MAP, TEMPLATE
    mats.SOURCE = ART/'Surfaces/surface.png'
    model.local = lambda x,y,z: u.Vector(100*x, -100*y, 100*z)
    # Keep the 3H normals. Only color and roughness change.
    load = mats.texture

    def texture(model, key, normal):
        if not normal:
            return load(model, key, False)
        name = 'T_' + key + '_N'
        tex = ASSETS.load_asset(OLD + '/' + name)
        assert ASSETS.get_metadata_tag(tex, study.TAG) == sha(ART/'Surfaces'/(name+'.png'))
        return tex

    mats.texture = texture
    return model, mesh, mats


def plant(model, key, filename, rough, masked):
    source = ART/filename
    assert source.parent == ART and source.suffix == '.png'
    sig = sha(source)
    tex = model.load(source.stem)
    if not tex or ASSETS.get_metadata_tag(tex, TAG) != sig:
        task = u.AssetImportTask()
        task.set_editor_property('filename', str(source))
        task.set_editor_property('destination_path', BASE)
        task.set_editor_property('automated', True)
        task.set_editor_property('replace_existing', True)
        task.set_editor_property('save', False)
        model.TOOLS.import_asset_tasks([task])
        tex, = task.get_objects()
        assert tex == model.load(source.stem)
        tex.set_editor_property('compression_settings', u.TextureCompressionSettings.TC_DEFAULT)
        tex.set_editor_property('srgb', True)
        tex.set_editor_property('never_stream', False)
        tex.set_editor_property('compression_no_alpha', not masked)
        model.save(tex, sig)
    name = 'M_'+key
    mat = model.load(name) or model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    signature = model.digest([1, filename, masked, rough])
    if ASSETS.get_metadata_tag(mat,TAG) != signature:
        MEL.delete_all_material_expressions(mat)
        sample = MEL.create_material_expression(mat,u.MaterialExpressionTextureSample,-400,-140)
        sample.set_editor_property('texture',tex)
        sample.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
        mp = u.MaterialProperty
        assert MEL.connect_material_property(sample,'RGB',mp.MP_BASE_COLOR)
        if masked:
            mat.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
            mat.set_editor_property('two_sided',True)
            mat.set_editor_property('opacity_mask_clip_value',.36)
            assert MEL.connect_material_property(sample,'A',mp.MP_OPACITY_MASK)
        scalar = MEL.create_material_expression(mat,u.MaterialExpressionConstant,-420,200)
        scalar.set_editor_property('r',rough)
        assert MEL.connect_material_property(scalar,'',mp.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        model.save(mat,signature)
    return mat


def lantern_glass(model, key, values):
    """Keep the existing lamp slot and instance. Only the near pane tints the bulb."""
    name = 'M_' + key
    parent = model.load(name) or model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
    opacity = .20
    signature = model.digest(['unlit-glass-v1', values[:3], opacity])
    if ASSETS.get_metadata_tag(parent, TAG) != signature:
        MEL.delete_all_material_expressions(parent)
        parent.set_editor_property('blend_mode', u.BlendMode.BLEND_TRANSLUCENT)
        parent.set_editor_property('shading_model', u.MaterialShadingModel.MSM_UNLIT)
        parent.set_editor_property('two_sided', False)
        tint = MEL.create_material_expression(parent, u.MaterialExpressionConstant3Vector, -400, 0)
        tint.set_editor_property('constant', u.LinearColor(*values[:3], 1))
        alpha = MEL.create_material_expression(parent, u.MaterialExpressionConstant, -400, 200)
        alpha.set_editor_property('r', opacity)
        assert MEL.connect_material_property(tint, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
        assert MEL.connect_material_property(alpha, '', u.MaterialProperty.MP_OPACITY)
        MEL.recompile_material(parent)
        model.save(parent, signature)
    assert parent.get_editor_property('blend_mode') == u.BlendMode.BLEND_TRANSLUCENT
    assert parent.get_editor_property('shading_model') == u.MaterialShadingModel.MSM_UNLIT
    name = 'MI_' + key
    mat = model.load(name) or model.TOOLS.create_asset(
        name, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    sig = model.digest(['lamp-pane-v1', signature])
    if ASSETS.get_metadata_tag(mat, TAG) != sig or mat.get_editor_property('parent') != parent:
        MEL.clear_all_material_instance_parameters(mat)
        MEL.set_material_instance_parent(mat, parent)
        MEL.update_material_instance(mat)
        model.save(mat, sig)
    assert mat.get_editor_property('parent') == parent
    return mat


def verify(model, data, prefix):
    assert data['hide'] and data['instances']
    for key, val in data['materials'].items():
        assert model.identifier(key)==key and len(val)==5 and all(map(math.isfinite,val))
    names = set()
    for m in data['meshes']:
        n = m['name']
        assert n.startswith('SM_'+prefix) and n==model.identifier(n) and n.lower() not in names
        names.add(n.lower())
        assert len(m['vertices'])==len(m['uv0'])
        for a,k in [('vertices',3),('uv0',2)]:
            assert all(len(p)==k and all(map(math.isfinite,p)) for p in m[a]),n
        assert len(m['slots'])==len(m['faces'])>0
        assert set(m['materials'])<=data['materials'].keys()
        assert set(m['slots'])==set(range(len(m['materials']))),n
        assert all(len(t)==len(set(t))==3 and min(t)>=0 and max(t)<len(m['vertices']) for t in m['faces'])
    assert {i['mesh'] for i in data['instances']}=={m['name'] for m in data['meshes']}
    for obj in data['instances']:
        assert obj['name'].startswith(prefix) and obj['name']==model.identifier(obj['name']), obj['name']
        assert len(obj['position'])==len(obj['scale'])==3 and min(obj['scale'])>0
        assert all(map(math.isfinite, [*obj['position'], *obj['scale'], obj['yaw']]))


def place(model, mats, row, asset, actor):
    name = row['name']
    pos = mats.street(*row['position'])
    rot = u.Rotator(yaw=153.434948823-row['yaw'])
    scale = u.Vector(*row['scale'])
    changed = not actor
    if not actor:
        actor = model.ACTORS.spawn_actor_from_class(u.StaticMeshActor, pos, rot)
        actor.set_actor_label(name)
        actor.set_editor_property('tags',[u.Name(OWNER)])
        actor.set_folder_path('3I/Planting' if name.startswith('MSG_') else '3I/Ironwork')
    part = actor.static_mesh_component
    if (actor.get_actor_location()-pos).length()>.01 or abs((actor.get_actor_rotation().yaw-rot.yaw+180)%360-180)>.001:
        actor.set_actor_location_and_rotation(pos,rot,False,True)
        changed = True
    if (actor.get_actor_scale3d()-scale).length()>.00001:
        actor.set_actor_scale3d(scale)
        changed = True
    if part.static_mesh!=asset:
        part.set_static_mesh(asset)
        changed = True
    if part.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION or actor.get_actor_enable_collision() or changed:
        part.set_collision_profile_name('NoCollision')
        actor.set_actor_enable_collision(False)
    assert part.is_visible() and part.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    assert list(part.get_materials())==[asset.get_material(k) for k in range(asset.get_num_sections(0))]
    return changed


def run():
    model,mesh,mats = helpers()
    data = [json.loads((SITE/(key+'.json')).read_bytes()) for key in ('iron','garden')]
    for d, prefix in zip(data, ('MSI_','MSG_')):
        verify(model,d,prefix)
    hard = json.loads((ROOT/'Saved/phase3h/site/hardscape.json').read_bytes())
    assert len(hard['meshes'])==13
    items = [i for d in data for i in d['instances']]
    labels = {i['name'] for i in items}
    assert len({s.lower() for s in labels})==len(items)
    proxies = {name for d in data for name in d['hide']}
    assert not labels & proxies
    model.review_level()
    assert model.EDITOR.get_editor_world().get_path_name().split('.')[0]==MAP
    actors = model.ACTORS.get_all_level_actors()

    def existing(name):
        a, = [a for a in actors if a.get_actor_label()==name]
        assert isinstance(a,u.StaticMeshActor)
        return a.static_mesh_component

    managed = {}
    for a in actors:
        name = a.get_actor_label()
        if a.actor_has_tag(OWNER):
            assert isinstance(a,u.StaticMeshActor) and name.startswith(('MSI_','MSG_')) and name not in managed
            managed[name]=a
        elif name in labels:
            raise RuntimeError('Unmanaged placement already uses '+name)
    proxy = {k:existing(k) for k in proxies}
    for k,p in proxy.items():
        assert p.static_mesh.get_path_name().split('.')[0]=='/Game/MarketSquare/Square/'+k
    for r in hard['meshes']:
        p = existing(r['name'])
        assert p.static_mesh.get_path_name().split('.')[0]==OLD+'/'+r['name']
        assert ASSETS.get_metadata_tag(p.static_mesh,'MarketSurface_Source')==model.digest(r)
    palette = {k:mats.masonry(model,k) for k in hard['materials']}
    meshes,updated = {},[]
    for d in data:
        for key,values in d['materials'].items():
            assert key not in palette
            masked = key in d.get('masked',{})
            tex = d.get('masked',{}).get(key) or d.get('textured',{}).get(key)
            if key == 'MSI_Smoke':
                palette[key] = lantern_glass(model,key,values)
            elif tex:
                palette[key] = plant(model,key,tex,values[3],masked)
            else:
                palette[key] = mats.finish(model,key,values)
        mesh.WALLS = {m['name'] for m in d['meshes']}
        for record in d['meshes']:
            key = record['name']
            meshes[key],changed = mesh.wall(model,record,palette)
            if changed:
                updated.append(key)

    overrides = []
    for r in hard['meshes']:
        p = existing(r['name'])
        for slot,key in enumerate(r['materials']):
            if p.get_material(slot)!=palette[key]:
                p.set_material(slot,palette[key])
                overrides.append([r['name'],slot])
            assert p.get_material(slot)==palette[key]
    hidden = []
    for name,p in proxy.items():
        collision = p.get_collision_enabled()
        if p.is_visible() or not p.get_editor_property('hidden_in_game') or p.get_editor_property('cast_shadow'):
            p.set_visibility(False,True)
            p.set_hidden_in_game(True,True)
            p.set_cast_shadow(False)
            hidden.append(name)
        assert not p.is_visible() and collision==p.get_collision_enabled()
    placed = [i['name'] for i in items if place(model,mats,i,meshes[i['mesh']],managed.get(i['name']))]
    stale = sorted(managed.keys()-labels)
    for name in stale:
        assert model.ACTORS.destroy_actor(managed[name])
    model.ACTORS.select_nothing()
    if overrides or hidden or placed or stale or IO.get_dirty_map_packages():
        assert model.LEVEL.save_current_level()
    assert not IO.get_dirty_map_packages() and not IO.get_dirty_content_packages()
    result = dict(map=MAP, template=TEMPLATE, changed=updated, assigned=placed, removed=stale,
                  hidden=sorted(hidden), overrides=overrides, proxies=sorted(proxies),
                  meshes=len(meshes), placements=len(items), materials=len(palette),
                  triangles=sum(a.get_num_triangles(0) for a in meshes.values()),
                  placed_triangles=sum(meshes[i['mesh']].get_num_triangles(0) for i in items),
                  placed_sections=sum(meshes[i['mesh']].get_num_sections(0) for i in items),
                  transfers={k:sha(SITE/(k+'.json')) for k in ('iron','garden')})
    folder = ROOT/'Saved/phase3i/ue'
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'import.json').write_text(json.dumps(result,indent=2))
    u.log('MS_3I_IMPORT_OK '+json.dumps(result))
    return result


if __name__=='__main__':
    run()
