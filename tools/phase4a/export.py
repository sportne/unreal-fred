"""Blender 5.2 headless library export. Reads artist files, never saves them."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / 'Art/Library/Streetscape'
OUT = ROOT / 'Saved/phase4a1/transfer'


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def surface(mat):
    if mat.name in ('MSG_Bark','MSG_Leaf'):
        assert mat.library and Path(bpy.path.abspath(mat.library.filepath)).resolve() == (
            ROOT / 'Art/MarketSquare/3I/Planting.blend').resolve()
        return dict(existing='/Game/MarketSquare/StreetLife/M_'+mat.name)
    if 'fred_ue' in mat:
        return dict(existing=mat['fred_ue'])
    assert re.fullmatch(r'M_Fred_[A-Za-z0-9_]+',mat.name), mat.name
    if mat.node_tree:
        shader, = [n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED']
        pins = [shader.inputs[k] for k in ('Base Color','Roughness','Metallic')]
        assert not any(p.is_linked for p in pins[1:]), mat.name
        if pins[0].is_linked:
            link, = pins[0].links
            node = link.from_node
            assert node.type=='TEX_IMAGE' and link.from_socket.name=='Color', mat.name
            assert 'fred_texture' in mat and node.image and not node.image.packed_file, mat.name
            file = bpy.path.abspath(node.image.filepath, library=node.image.library)
            assert Path(file).resolve()==(ROOT/mat['fred_texture']).resolve(), mat.name
        color,rough,metal = [p.default_value for p in pins]
    else:
        color,rough,metal = mat.diffuse_color,mat.roughness,mat.metallic
    result = dict(color=list(color[:3]),rough=rough,metal=metal,
                  two_sided=bool(mat.get('fred_two_sided',False)),
                  emission=float(mat.get('fred_emission',0)),
                  opacity=float(mat.get('fred_opacity',1)))
    assert 0 < result['opacity'] <= 1 and result['emission'] >= 0
    if 'fred_texture' in mat:
        path = (ROOT / mat['fred_texture']).resolve()
        assert path.is_relative_to(LIB) and re.fullmatch(r'T_Fred_[A-Za-z0-9_]+\.png',path.name)
        if path.stem.startswith('T_Fred_StreetNames'):
            runpy.run_path(str(ROOT/'tools/phase4a/signs.py'))['check_atlas'](path)
        result.update(texture=path.relative_to(ROOT).as_posix(), sha256=sha(path))
    return result


def export_object(obj, palette):
    assert obj.type == 'MESH' and obj.name == obj.data.name
    assert re.fullmatch(r'SM_Fred_[a-zA-Z0-9_]+', obj.name), obj.name
    assert obj.matrix_world.to_3x3() == Matrix.Identity(3), obj.name
    collision = obj.get('fred_collision','complex')
    assert collision in ('none','complex')
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active
    used = sorted({tri.material_index for tri in mesh.loop_triangles})
    names = []
    for i in used:
        mat = evaluated.material_slots[i].material
        val = surface(mat)
        assert palette.setdefault(mat.name,val) == val
        names.append(mat.name)
    assert len(names)==len(set(names))>0
    record = dict(name=obj.name, collision=collision, materials=names,
                  vertices=[], normals=[], uv0=[], faces=[], slots=[])
    # Unreal SimpleMeshBuffers stores UVs and normals per vertex. Preserve
    # Blender's corner splits without cutting the authored geometry apart.
    indices = {}
    normals = mesh.corner_normals
    for tri in mesh.loop_triangles:
        assert tri.area > 0, (obj.name, tri.index)
        face = []
        for i in tri.loops:
            idx = mesh.loops[i].vertex_index
            normal = tuple(normals[i].vector)
            u,v = uv.data[i].uv if uv else (0,0)
            key = (idx,normal,u,v)
            if key not in indices:
                indices[key] = len(indices)
                record['vertices'].append(tuple(mesh.vertices[idx].co))
                record['normals'].append(normal)
                record['uv0'].append((u,1-v))
            face.append(indices[key])
        record['faces'].append(face)
        record['slots'].append(used.index(tri.material_index))
    evaluated.to_mesh_clear()
    print(obj.name,len(record['faces']),'triangles',names)
    return record


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    filters = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    inputs = [LIB / name for name in filters] or sorted(LIB.glob('*.blend'))
    assert inputs
    for path in inputs:
        assert path.suffix=='.blend' and path.resolve().parent==LIB
        signature = sha(path)
        bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
        assert bpy.context.scene.unit_settings.scale_length == 1
        palette = {}
        parts = [export_object(o,palette) for o in sorted(bpy.context.scene.objects,key=lambda o:o.name)
                 if o.asset_data and o.name.startswith('SM_Fred_')]
        assert parts and sha(path)==signature, path
        files = {path:signature}
        for lib in bpy.data.libraries:
            source = Path(bpy.path.abspath(lib.filepath)).resolve()
            files[source] = sha(source)
        data = dict(files={p.relative_to(ROOT).as_posix():h for p,h in files.items()},
                    materials=palette,meshes=parts)
        dest = OUT / (path.stem+'.json')
        temp = dest.with_suffix('.tmp')
        temp.write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
        temp.replace(dest)


if __name__ == '__main__':
    run()
