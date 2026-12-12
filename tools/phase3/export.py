"""Export the editable Blender assembly. Only mesh objects tagged C922 are included."""
from pathlib import Path
import bpy
import json
from math import degrees

def export():
    root=Path(__file__).resolve().parents[2]
    index=json.loads((root/'data/library.json').read_bytes())
    source=(root/index['blend']).resolve()
    def check_link(block):
        assert block and not block.is_missing, "Missing architecture data"
        assert block.library and Path(bpy.path.abspath(block.library.filepath)).resolve()==source, block.name

    result=dict(materials={}, meshes=[], instances=[])
    seen=set()
    for ob in sorted(bpy.context.scene.objects,key=lambda o:o.name):
        if ob.type!='MESH' or not ob.get('C922'):
            continue
        mesh=ob.data
        if mesh.name in index["meshes"]:
            check_link(mesh)
        else:
            assert not mesh.library and mesh.name.startswith("SM_C922_"), mesh.name
        pos,rot,scale=ob.matrix_world.decompose()
        euler=rot.to_euler()
        assert max(abs(x-1) for x in scale)<.0001 and abs(euler.x)+abs(euler.y)<.0001,ob.name
        assert not ob.modifiers, "Apply modifiers before exporting"
        result['instances'].append(dict(name=ob.name,mesh=mesh.name,
              position=[round(v,6) for v in pos],yaw=round(degrees(euler.z),4)))
        if mesh.name in seen:
            continue
        seen.add(mesh.name)
        mesh.calc_loop_triangles()
        for mat in mesh.materials:
            check_link(mat)
            assert mat.asset_data, mat.name
            p=mat.node_tree.nodes['Principled BSDF']
            result['materials'][mat.name]=[round(v,6) for v in (
                *p.inputs['Base Color'].default_value[:3], p.inputs['Roughness'].default_value,
                p.inputs['Metallic'].default_value)]
        assert min(t.area for t in mesh.loop_triangles)>1e-9,mesh.name
        result["meshes"].append(dict(name=mesh.name,materials=[m.name for m in mesh.materials],
            vertices=[[round(c,6) for c in v.co] for v in mesh.vertices],
            faces=[list(t.vertices) for t in mesh.loop_triangles],
            slots=[t.material_index for t in mesh.loop_triangles]))
    assert result['meshes']
    path=Path(bpy.data.filepath).with_suffix('.json')
    path.write_text(json.dumps(result,separators=(',',':'),allow_nan=False))
    print('C922',path,len(seen),'meshes',len(result["instances"]),'instances',
          sum(len(m['faces']) for m in result['meshes']),'unique tris')
if __name__=='__main__':
    export()
