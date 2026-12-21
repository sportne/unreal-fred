"""Called only by the isolated Landscape 5 importer, never the production level."""
from pathlib import Path
import json
import hashlib
import unreal as u

DEST = '/Game/Landscape5'
MESHES = dict(C314='/Game/World/C3/C314/Meshes/SM_WP_C314_terrain_block_fdda08827e3fb9cb',
              C320='/Game/World/C3/C320/Meshes/SM_WP_C320_terrain_block_bb1f801d691d74f5')
ORIGINAL = '/Game/World/WilliamPilot/Materials/MI_WP_terrain_dbcf11e3cc4381e9'
E = u.EditorAssetLibrary
M = u.MaterialEditingLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()


def texture(file, info, clamp):
    assert hashlib.sha256(file.read_bytes()).hexdigest() == info['hashes'][file.name]
    task = u.AssetImportTask()
    for key,val in dict(filename=str(file), destination_path=DEST, automated=True,
                        replace_existing=True, save=False).items():
        task.set_editor_property(key,val)
    TOOLS.import_asset_tasks([task])
    tex, = task.get_objects()
    assert isinstance(tex,u.Texture2D)
    tex.set_editor_property('srgb',True)
    tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_BC7)
    if clamp:
        for axis in ('address_x','address_y'):
            tex.set_editor_property(axis,u.TextureAddress.TA_CLAMP)
    assert E.save_loaded_asset(tex,False)
    return tex


def material(area, windows, detail):
    name = 'M_Ground_'+area
    path = DEST+'/'+name
    mat = E.load_asset(path) if E.does_asset_exist(path) else TOOLS.create_asset(name,DEST,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)
    def node(kind,x,y,**props):
        n = M.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,y)
        for k,v in props.items():
            n.set_editor_property(k,v)
        return n
    def link(a,b,pin,output=''):
        assert M.connect_material_expressions(a,output,b,pin), (str(a),str(b),pin)
    pos = node('WorldPosition',-1900,-250)
    xy = node('ComponentMask',-1590,-250,r=True,g=True,b=False,a=False)
    link(pos,xy,'')
    fine = node('Multiply',-1190,200,const_b=1/360.)
    link(xy,fine,'A')
    grain = node('TextureSample',-980,200,texture=detail)
    link(fine,grain,'UVs')
    gain = node('Multiply',-700,200,const_b=2.)
    link(grain,gain,'A','RGB')
    pick = node('Constant3Vector',-650,-550,constant=u.LinearColor(.32,.36,.26,1))
    for i,(tex,(l,b,r,t)) in enumerate(windows):
        assert r-l==t-b
        row=-900-i*390
        offset = node('Constant2Vector',-1590,row,r=-100*l,g=100*t)
        local = node('Add',-1370,row)
        link(xy,local,'A')
        link(offset,local,'B')
        uv = node('Multiply',-1190,row,const_b=1/(100*(r-l)))
        link(local,uv,'A')
        base = node('TextureSample',-980,row,texture=tex)
        link(uv,base,'UVs')
        finish = node('Multiply',-650,row)
        link(base,finish,'A','RGB')
        link(gain,finish,'B')
        mix = node('LinearInterpolate',-415,row)
        link(pick,mix,'A')
        link(finish,mix,'B')
        link(base,mix,'Alpha','A')
        pick=mix
    assert M.connect_material_property(pick,'',u.MaterialProperty.MP_BASE_COLOR)
    rough = node('Constant',-210,220,r=.87)
    assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    assert E.save_loaded_asset(mat,False)
    return mat


def install(root):
    root = Path(root).resolve()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project == root.parent/'world'/'region' and root.parent.name=='landscape5', project
    info = json.loads((root/'textures.json').read_bytes())
    for name,value in info['inputs'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==value
    assert set(info['owners'].values())==set(MESHES)
    detail = texture(root/'T_Ground_Grain.png',info,False)
    report = {}
    for area,path in MESHES.items():
        sm = u.load_asset(path)
        windows=[(texture(root/('T_Ground_'+name+'.png'),info,True),info['bounds'][name])
                 for name,owner in info['owners'].items() if owner==area]
        mat = material(area,windows,detail)
        assert sm.get_material(0).get_path_name().split('.')[0] in (ORIGINAL,DEST+'/M_Ground_'+area)
        n = sm.get_num_triangles(0)
        remaining = [sm.get_material(i) for i in range(1,sm.get_num_sections(0))]
        sm.set_material(0,mat)
        assert E.save_loaded_asset(sm,False)
        assert sm.get_material(0)==mat and n==sm.get_num_triangles(0)
        assert remaining == [sm.get_material(i) for i in range(1,sm.get_num_sections(0))]
        report[area] = dict(path=path, material=mat.get_path_name(),triangles=n)
    (root/'installed.json').write_text(json.dumps(report,indent=2))
    return report


def refresh_divided(root):
    """Texture-only refresh in the already installed trial copy."""
    root=Path(root).resolve()
    project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project==root.parent/'world'/'region' and root.parent.name=='landscape5'
    info=json.loads((root/'textures.json').read_bytes())
    for name,value in info['inputs'].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==value
    path=DEST+'/T_Ground_Divided'
    assert E.does_asset_exist(path)
    assert u.load_asset(MESHES['C320']).get_material(0).get_path_name().split('.')[0]==DEST+'/M_Ground_C320'
    tex=texture(root/'T_Ground_Divided.png',info,True)
    assert tex.get_path_name().split('.')[0]==path
    (root/'refreshed.json').write_text(json.dumps(info['hashes']))
    return info['hashes']
