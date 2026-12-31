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
STAGE = ROOT / 'Saved/phase4a2/ue'
UTILITY_STAGE = ROOT / 'Saved/phase4a3/ue'
UTILITY_PIN = HERE / 'utility_base.json'
CHARACTER_STAGE = ROOT / 'Saved/phase4a4/ue'
CHARACTER_PIN = HERE / 'character_base.json'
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
                runpy.run_path(str(HERE/'atlas.py'))['check_atlas'](path)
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


def check_base(*,match_package=None):
    """Retain the accepted 4A.1 library, sky and initial placement records."""
    protected = read(HERE/'junction_base.json')
    assert len(protected)==67
    for rel,digest in protected.items():
        path = ROOT / rel
        data = path.read_bytes()
        if path.suffix=='.json':
            data = data.replace(b'\r\n',b'\n')
        actual = hashlib.sha256(data).hexdigest()
        if actual != digest:
            # Consumers may approve exact material or shared prop successors.
            # Publishing and historical placement keep the original pins.
            assert (match_package is not None and path.parent==DISK
                    and (path.match('M_Fred_*.uasset') or path.name in {
                        'SM_Fred_StreetTree.uasset', 'SM_Fred_BroadTree.uasset', 'SM_Fred_CurbLantern.uasset'})
                    and match_package(DEST+'/'+path.stem,digest,actual)), '4A.1 changed: '+rel
    return {Path(p).stem.lower() for p in protected}


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def check_utility_base(*,relocations=None,match_package=None):
    """Check the approved library and the inherited part of both ledgers."""
    locked = check_base(match_package=match_package)
    pin = read(UTILITY_PIN)
    assert len(pin['files'])==116
    for rel,signature in pin['files'].items():
        data = (ROOT/rel).read_bytes()
        if rel.endswith('.json'):
            data = data.replace(b'\r\n',b'\n')
        assert hashlib.sha256(data).hexdigest()==signature, '4A.2 changed: '+rel
        locked.add(Path(rel).stem.lower())
    index = read(INDEX)
    inherited = dict(
        sources={k:v for k,v in index['sources'].items() if k.lower() in locked},
        packages={k:v for k,v in index['packages'].items() if Path(k).stem.lower() in locked},
        junction_owners=index['junction_owners'])
    assert digest(inherited)==pin['published'], 'Inherited package ownership changed'
    installed = read(HERE/'installed.json')
    assert sha(ROOT/'Content/World/MarketStreets/L_MarketStreets.umap')==installed['map_sha256']
    old = read(HERE/'junctions.json')['placements']
    keys = {r['id'] for r in old} | {r['id']+'_Block' for r in old if 'proxy' in r}
    inherited_actors = {k:installed['actors'][k] for k in keys}
    if relocations:
        assert relocations.keys() <= inherited_actors.keys()
        inherited_actors.update(relocations)
    assert len(keys)==201 and digest(inherited_actors)==pin['actors']
    if len(installed['actors'])==len(keys):
        assert installed['map_sha256']==pin['map_sha256']
    return locked


def check_character_base(*,match_package=None):
    """The five signed plaza lamp visuals and its cylinder move together."""
    pin = read(CHARACTER_PIN)
    installed = read(HERE/'installed.json')
    active = installed['actors']
    moved = 'L02_P_001_Shoe' in active
    expected = pin['moved'] if moved else pin['prior']
    assert len(expected)==6 and all(active[k]==v for k,v in expected.items()), 'WP09 drift'
    if not moved:
        assert installed['map_sha256']==pin['map_sha256']
    prior = dict(pin['prior'])
    if 'crown' in installed:
        crown = read(HERE/'crown.json')
        assert installed['crown']==digest(crown)
        assert len(crown['prior'])==7 and crown['prior'].keys()==crown['moved'].keys()
        assert all(active[k]==v for k,v in crown['moved'].items()), 'Crown drift'
        # The three visitor blade records are new in 4A.4 and thus not part
        # of either inherited ledger. Only restore William's four originals.
        inherited = {k:v for k,v in crown['prior'].items() if not k.startswith('N08_')}
        assert set(inherited)=={'N01_W_001','N01_W_001_Tab','N02_W_001','N02_W_002'}
        prior.update(inherited)
    locked = check_utility_base(relocations=prior,match_package=match_package)
    assert len(pin['files'])==97
    for rel,signature in pin['files'].items():
        data = (ROOT/rel).read_bytes()
        if rel.endswith('.json'):
            data = data.replace(b'\r\n',b'\n')
        assert hashlib.sha256(data).hexdigest()==signature, '4A.3 changed: '+rel
        locked.add(Path(rel).stem.lower())
    index = read(INDEX)
    inherited = dict(
        sources={k:v for k,v in index['sources'].items() if k.lower() in locked},
        packages={k:v for k,v in index['packages'].items() if Path(k).stem.lower() in locked},
        junction_owners=index['junction_owners'],utility_owners=index['utility_owners'])
    assert digest(inherited)==pin['published']
    old = read(HERE/'utilities.json')['placements']
    keys = {r['id'] for r in old} | {r['id']+'_Block' for r in old if 'proxy' in r}
    restored = {k:active[k] for k in keys}
    restored.update(prior)
    assert len(keys)==240 and digest(restored)==pin['actors']
    return locked


def junction_owners(old,stems,palette,meshes,origins,protected,field='junction_owners'):
    """Every new authored package has one source. Share by fred_ue reference."""
    owners = dict(old.get(field,{}))
    names = {key.lower():key for key in owners}
    expected = set()
    def claim(key,stem):
        name = key+'.uasset'
        assert key.lower() not in protected,key
        assert names.setdefault(name.lower(),name)==name, 'Case clash: '+key
        assert owners.setdefault(name,stem)==stem, 'Use fred_ue for shared package: '+key
        expected.add(name)
    for key,m in meshes.items():
        owner = origins[key]
        claim(key,owner)
        for name in m['materials']:
            spec = palette[name]
            if 'existing' in spec:
                continue
            claim(name,owner)
            if 'texture' in spec:
                claim(Path(spec['texture']).stem,owner)
    orphaned = {k for k,s in owners.items() if s in stems} - expected
    assert not orphaned, ('Restore original names or migrate explicitly',sorted(orphaned))
    prior = {k for k in old['packages'] if Path(k).stem.lower() not in protected}
    assert set(owners)==prior|expected, 'Initialize owners with all reviewed junction stems'
    return owners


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


def run(stems=None,*,junctions=False,utilities=False,character=False):
    env['clean']()
    assert env['wp'].package()==env['MAP']
    env['check']()
    assert sum((character,utilities,junctions))<=1
    dest = CHARACTER_STAGE if character else UTILITY_STAGE if utilities else STAGE if junctions else OUT
    owner_field = 'character_owners' if character else 'utility_owners' if utilities else 'junction_owners'
    check = check_character_base if character else check_utility_base if utilities else check_base
    staged = character or utilities or junctions
    if staged:
        assert stems and not isinstance(stems,str), 'Pass the reviewed new file stems'
        dest.mkdir(parents=True,exist_ok=True)
        protected = check()
        assert not {s.lower() for s in stems} & protected
    stems = stems or sorted(p.stem for p in LIB.glob('*.blend'))
    palette,meshes,origins = inputs(stems)
    expected = set(meshes) | {k for k,spec in palette.items() if 'existing' not in spec}
    expected |= {Path(s['texture']).stem for s in palette.values() if 'texture' in s}
    if staged:
        assert not {k.lower() for k in expected} & protected, 'Use fred_ue for shared materials'
    old = read(INDEX) if INDEX.exists() else dict(packages={},sources={})
    assert packages()==old['packages'], 'Resolve manual or interrupted package changes'
    assert character or not old.get('character_owners'), 'Use the character workflow for this library'
    assert character or utilities or not old.get('utility_owners'), 'Use the utilities workflow for this library'
    if staged:
        owners = junction_owners(old,stems,palette,meshes,origins,protected,owner_field)
    else:
        assert not old.get('junction_owners'), 'Use the junction workflow for this library'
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
    if staged:
        check()
        assert old['packages'].keys()<=current.keys()
        assert all(Path(k).stem in expected for k,v in current.items() if old['packages'].get(k)!=v)
    state = dict(packages=current,sources=sources)
    if staged:
        assert set(owners)=={k for k in current if Path(k).stem.lower() not in protected}
        state[owner_field] = owners
        if utilities or character:
            state['junction_owners'] = old['junction_owners']
        if character:
            state['utility_owners'] = old['utility_owners']
    if state != old:
        tmp = INDEX.with_suffix('.pending')
        tmp.write_text(json.dumps(state,sort_keys=True,indent=2)+'\n')
        tmp.replace(INDEX)
    changed = sorted(k for k,v in current.items() if old['packages'].get(k)!=v)
    report = dict(changed=changed,meshes=proof,protected=env['check']())
    suffix = '_'+stems[0] if staged else ''
    (dest/(('publish' if changed else 'repeat')+suffix+'.json')).write_text(json.dumps(report,indent=2))
    return report
