"""Reimport two texture files into the isolated Landscape 02 trial only."""
from pathlib import Path
import json
import unreal as u
from landscape_ground_ue import DEST, MESHES, E, texture


def refresh_textures(root):
    root = Path(root).resolve()
    project = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    assert project==root.parent/'world'/'region' and root.parent.name=='landscape2'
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
