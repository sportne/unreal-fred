"""Called only by the isolated Landscape 1 importer, never the production level."""
from pathlib import Path
import json
import hashlib
import unreal as u

DEST = '/Game/LandscapeTrial'
MESHES = dict(C1='/Game/World/WilliamPilot/Meshes/SM_WP_C1_terrain_block_3a8bdd9cee13f945',
              C2='/Game/World/C2/Meshes/SM_WP_C2_terrain_block_861a296123a5a2b0')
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


def material(area, tex, detail, bounds):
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
    l,b,r,t = bounds
    assert r-l == t-b
    pos = node('WorldPosition',-1900,-250)
    xy = node('ComponentMask',-1590,-250,r=True,g=True,b=False,a=False)
    link(pos,xy,'')
    offset = node('Constant2Vector',-1590,-50,r=-100*l,g=100*t)
    local = node('Add',-1370,-230)
    link(xy,local,'A')
    link(offset,local,'B')
    uv = node('Multiply',-1190,-230,const_b=1/(100*(r-l)))
    link(local,uv,'A')
    base = node('TextureSample',-980,-230,texture=tex)
    link(uv,base,'UVs')
    fine = node('Multiply',-1190,200,const_b=1/360.)
    link(xy,fine,'A')
    grain = node('TextureSample',-980,200,texture=detail)
    link(fine,grain,'UVs')
    gain = node('Multiply',-700,200,const_b=2.)
    link(grain,gain,'A','RGB')
    finish = node('Multiply',-490,100)
    link(base,finish,'A','RGB')
    link(gain,finish,'B')
    prior = node('Constant3Vector',-520,-400,constant=u.LinearColor(.32,.36,.26,1))
    pick = node('LinearInterpolate',-240,-220)
    link(prior,pick,'A')
    link(finish,pick,'B')
    link(base,pick,'Alpha','A')
    assert M.connect_material_property(pick,'',u.MaterialProperty.MP_BASE_COLOR)
    rough = node('Constant',-210,220,r=.87)
    assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(mat)
    assert E.save_loaded_asset(mat,False)
    return mat


def install(root):
    root = Path(root).resolve()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project == root.parent/'world'/'region' and root.parent.name=='landscape1', project
    info = json.loads((root/'textures.json').read_bytes())
    detail = texture(root/'T_Ground_Grain.png',info,False)
    report = {}
    for area,path in MESHES.items():
        sm = u.load_asset(path)
        tex = texture(root/('T_Ground_'+area+'.png'),info,True)
        mat = material(area,tex,detail,info['bounds'][area])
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


def refresh_textures(root):
    """Refresh color and mask pixels only in an existing isolated installation."""
    root = Path(root).resolve()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project == root.parent/'world'/'region' and root.parent.name=='landscape1'
    info = json.loads((root/'textures.json').read_bytes())
    for area,path in MESHES.items():
        mat = u.load_asset(path).get_material(0)
        assert mat.get_path_name().split('.')[0] == DEST+'/M_Ground_'+area
        name = 'T_Ground_'+area
        assert E.does_asset_exist(DEST+'/'+name)
        tex = texture(root/(name+'.png'),info,True)
        assert tex.get_path_name().split('.')[0]==DEST+'/'+name
    (root/'refreshed.json').write_text(json.dumps(info['hashes']))
    return info['hashes']
