"""Reimport only the C2 world-space texture in the isolated Landscape 03 build."""
from pathlib import Path
import json
import hashlib
import unreal as u
from landscape_ground_ue import DEST, MESHES, E, texture


def refresh_textures(root):
    root=Path(root).resolve()
    project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project==root.parent/'world'/'region' and root.parent.name=='landscape3'
    info=json.loads((root/'textures.json').read_bytes())
    for file,key in [('ground.npz','ground_hash'),('decisions.json','control_hash')]:
        assert hashlib.sha256((root/file).read_bytes()).hexdigest()==info[key]
    mat=u.load_asset(MESHES['C2']).get_material(0)
    assert mat.get_path_name().split('.')[0]==DEST+'/M_Ground_C2'
    name='T_Ground_C2'
    assert E.does_asset_exist(DEST+'/'+name)
    tex=texture(root/(name+'.png'),info,True)
    assert tex.get_path_name().split('.')[0]==DEST+'/'+name
    (root/'refreshed.json').write_text(json.dumps(info['hashes']))
    return info['hashes']
