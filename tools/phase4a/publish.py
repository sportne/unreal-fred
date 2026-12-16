"""Publish separate UE static meshes from reviewed Blender transfers.

Uses isolated instances of the 3I UV0 and split-normal importer. No actors here.
"""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import re
import runpy
import shutil
import unreal as u

HERE = Path(__file__).resolve().parent
env = runpy.run_path(str(HERE / 'level.py'))
ROOT, OUT = env['ROOT'], env['OUT']
LIB = ROOT / 'Art/Library/Streetscape'
DEST = '/Game/Streetscape'
DISK = ROOT / 'Content/Streetscape'
TAG = 'Fred_Streetscape_Source'
INDEX = HERE / 'published.json'
E, MEL, MP = u.EditorAssetLibrary, u.MaterialEditingLibrary, u.MaterialProperty
model, mesh, _ = runpy.run_path(str(HERE.parent/'unreal/import_3i.py'))['helpers']()
model.BASE = mesh.BASE = DEST
model.TAG = TAG


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def inputs(stems):
    palette, meshes, origins = {}, {}, {}
    for stem in stems:
        assert re.fullmatch('[A-Za-z0-9_]+',stem)
        data = read(OUT/'transfer'/(stem+'.json'))
        assert (LIB/(stem+'.blend')).relative_to(ROOT).as_posix() in data['files']
        for rel,sig in data['files'].items():
            path = (ROOT/rel).resolve()
            assert path.is_relative_to(ROOT/'Art') and sha(path)==sig, 'Re-export '+stem
        for name,spec in data['materials'].items():
            assert palette.setdefault(name,spec)==spec, name
            if 'existing' in spec:
                assert re.fullmatch(r'/Game/[A-Za-z0-9_/]+',spec['existing'])
                mat = u.load_asset(spec['existing'])
                assert isinstance(mat,u.MaterialInterface)
                assert mat.get_path_name().split('.')[0]==spec['existing']
            else:
                assert re.fullmatch('M_Fred_[A-Za-z0-9_]+',name)
            if 'texture' in spec:
                assert spec['opacity']==1, 'Only opaque atlas materials are supported'
                path = (ROOT/spec['texture']).resolve()
                assert path.is_relative_to(LIB) and sha(path)==spec['sha256'], path
                assert re.fullmatch(r'T_Fred_[a-zA-Z0-9_]+\.png',path.name)
                if path.stem.startswith('T_Fred_StreetNames'):
                    runpy.run_path(str(HERE/'signs.py'))['check_atlas'](path)
        for m in data['meshes']:
            name = m['name']
            assert re.fullmatch('SM_Fred_[a-zA-Z0-9_]+',name) and name not in meshes
            assert len(m['vertices']) == len(m['normals']) == len(m['uv0'])
            assert len(m['faces']) == len(m['slots']) > 0
            assert set(m['materials']) <= data['materials'].keys()
            assert set(m['slots']) == set(range(len(m['materials'])))
            assert m['collision'] in ('none','complex')
            meshes[name],origins[name] = m,stem
    names = list(meshes)+list(palette)
    assert meshes and len(set(n.lower() for n in names)) == len(names)
    return palette,meshes,origins


def texture(spec):
    path = ROOT/spec['texture']
    tex = model.load(path.stem)
    if tex and E.get_metadata_tag(tex,TAG)==spec['sha256']:
        return tex
    task = u.AssetImportTask()
    for key,val in dict(filename=str(path),destination_path=DEST,automated=True,
                        replace_existing=True,save=False).items():
        task.set_editor_property(key,val)
    model.TOOLS.import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex,u.Texture2D) and model.load(path.stem)==tex
    tex.set_editor_property('srgb',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
    model.save(tex,spec['sha256'])
    return tex


def finish(name,spec):
    if 'existing' in spec:
        return u.load_asset(spec['existing'])
    signature = model.digest([1,spec])
    mat = model.load(name)
    if mat and E.get_metadata_tag(mat,TAG)==signature:
        return mat
    mat = mat or model.TOOLS.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    MEL.delete_all_material_expressions(mat)
    pane = spec['opacity']<1
    mat.set_editor_property('two_sided',spec['two_sided'])
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT if pane else u.BlendMode.BLEND_OPAQUE)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT if pane else
                            u.MaterialShadingModel.MSM_DEFAULT_LIT)

    def pin(prop,cls,attr,value,y,output=''):
        node = MEL.create_material_expression(mat,cls,-480,y)
        node.set_editor_property(attr,value)
        assert MEL.connect_material_property(node,output,prop)

    color = spec['color']
    if pane:
        pin(MP.MP_OPACITY,u.MaterialExpressionConstant,'r',spec['opacity'],280)
    else:
        if 'texture' in spec:
            pin(MP.MP_BASE_COLOR,u.MaterialExpressionTextureSample,'texture',texture(spec),-240,'RGB')
        else:
            pin(MP.MP_BASE_COLOR,u.MaterialExpressionConstant3Vector,'constant',u.LinearColor(*color,1),-240)
        pin(MP.MP_METALLIC,u.MaterialExpressionConstant,'r',spec['metal'],0)
        pin(MP.MP_ROUGHNESS,u.MaterialExpressionConstant,'r',spec['rough'],140)
    if pane or spec['emission']:
        rgb = [c*(spec['emission'] or 1) for c in color]
        pin(MP.MP_EMISSIVE_COLOR,u.MaterialExpressionConstant3Vector,'constant',u.LinearColor(*rgb,1),420)
    MEL.recompile_material(mat)
    model.save(mat,signature)
    return mat


def readback(asset,m):
    actual,status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        asset,u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    assert status==u.GeometryScriptOutcomePins.SUCCESS and actual.get_triangle_count()==len(m['faces'])
    points = [model.local(*p) for p in m['vertices']]
    uv = [u.Vector2D(*p) for p in m['uv0']]
    max_err = max_uv = 0.
    for i,face in enumerate(m['faces']):
        valid,*corners = actual.get_triangle_positions(i)
        assert valid and actual.get_triangle_material_id(i)==(m['slots'][i],True),(m['name'],i)
        *coords,valid = actual.get_triangle_u_vs(0,i)
        assert valid
        for idx,pt,tex in zip(face,corners,coords):
            max_err = max(max_err,(pt-points[idx]).length())
            max_uv = max(max_uv,abs(tex.x-uv[idx].x),abs(tex.y-uv[idx].y))
    assert max_err < .01 and max_uv < .0001, (m['name'],max_err,max_uv)
    return dict(triangles=len(m['faces']),sections=len(m['materials']),error_mm=max_err*10,uv_error=max_uv)


def packages():
    return {p.name:sha(p) for p in sorted(DISK.glob('*.uasset'))}


def backup(label, paths):
    # Keep complete, verified snapshots outside Git. Never change packages on
    # disk behind a running editor, including during recovery.
    folder = OUT / 'backups' / (datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_'+label)
    folder.mkdir(parents=True)
    for path in paths:
        if path.exists():
            target = folder / path.name
            shutil.copyfile(path,target)
            assert sha(path)==sha(target)
    return folder


def run(stems=None):
    env['clean']()
    assert env['wp'].package()==env['MAP']
    env['check']()
    stems = stems or sorted(p.stem for p in LIB.glob('*.blend'))
    palette,meshes,origins = inputs(stems)
    old = read(INDEX) if INDEX.exists() else dict(packages={},sources={})
    assert packages()==old['packages'], 'Resolve manual or interrupted package changes'
    sources = old['sources']
    stale = [key for key,val in sources.items() if val in stems and key not in meshes]
    assert not stale, ('Restore missing asset names or migrate explicitly',stale)
    for name,stem in origins.items():
        assert sources.get(name,stem)==stem, name
    sources.update(origins)
    backup('publish',[INDEX,*sorted(DISK.glob('*.uasset'))])
    mats = {key:finish(key,spec) for key,spec in palette.items()}
    mesh.WALLS = set(meshes)
    proof = {}
    for key,m in meshes.items():
        # Include resolved slot paths in the mesh signature. Recoloring a
        # material in place does not require rebuilding geometry.
        m['resolved'] = [mats[k].get_path_name() for k in m['materials']]
        asset,updated = mesh.wall(model,m,mats)
        proof[key] = dict(readback(asset,m),updated=updated,slots=m['resolved'])
    env['clean']()
    current = packages()
    state = dict(packages=current,sources=sources)
    if state != old:
        tmp = INDEX.with_suffix('.pending')
        tmp.write_text(json.dumps(state,sort_keys=True,indent=2)+'\n')
        tmp.replace(INDEX)
    changed = sorted(k for k,v in current.items() if old['packages'].get(k)!=v)
    report = dict(changed=changed,meshes=proof,protected=env['check']())
    (OUT/('publish.json' if changed else 'repeat.json')).write_text(json.dumps(report,indent=2))
    return report
