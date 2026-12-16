"""Blender 5.2. Seed Marking.blend once with -- --seed. Edit the saved scene.

See marking.py for positions and docs/phase4a/survey for source dates.
The mesh is original. All aerials and photos are local visual references
only. Project-authored 3M2 paint is reused unchanged.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import marking

ROOT = marking.layout.ROOT
LIB = ROOT/'Art/Library/Streetscape'
QA = ROOT/'Saved/phase4a2/markings'


def finish():
    """Preview the existing stripe tint and 3M curb field in Blender."""
    mat = bpy.data.materials.new('M_Fred_PaintWhite')
    mat['fred_ue'] = marking.STRIPE
    mat.diffuse_color = (.76,.75,.68,1)
    graph = mat.node_tree
    shader = graph.nodes['Principled BSDF']
    shader.inputs['Roughness'].default_value = .68
    img = graph.nodes.new('ShaderNodeTexImage')
    img.location = (-825, 160)
    img.image = bpy.data.images.load(str(ROOT/'Art/MarketSquare/3M/Surfaces/T_Curb_C.png'))
    img.image.alpha_mode = 'CHANNEL_PACKED'
    tint = graph.nodes.new('ShaderNodeVectorMath')
    tint.location = (-460, 160)
    tint.operation = 'MULTIPLY'
    tint.inputs[1].default_value = (1.52,1.50,1.36)
    graph.links.new(img.outputs['Color'],tint.inputs[0])
    graph.links.new(tint.outputs['Vector'],shader.inputs['Base Color'])
    return mat


def paint(road, row, rectangles, mat):
    vertices, indices, faces, groups = [], {}, [], {}
    for i, rect in enumerate(rectangles, 1):
        start = len(vertices)
        for polygon in road.pieces(rect):
            face = []
            for p in polygon:
                key = tuple(round(k,7) for k in p)
                if key not in indices:
                    indices[key] = len(vertices)
                    vertices.append(key)
                face.append(indices[key])
            assert len(set(face))==len(face), (row['id'], rect, polygon)
            faces.append(face)
        groups[f'{row["id"]} strip {i:02}'] = list(range(start,len(vertices)))
    u,v,_ = row['position']
    # Invert the tangent frame of place.angle. Store the street's actual
    # curvature relative to that frame, including changes within a single dash.
    rotation = Matrix(marking.frame(row))
    mesh = bpy.data.meshes.new(row['mesh'])
    xyz = [rotation @ Vector((x-u, y-v, z+10-row['ground_z'])) for x,y,z in vertices]
    mesh.from_pydata(xyz,[],faces)
    mesh.materials.append(mat)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='Field')
    for poly in mesh.polygons:
        # Same 1.5 m projection as 3M4. Integer shifts keep the UV magnitude
        # small without interrupting the pigment pattern across triangle edges.
        x,y,_ = zip(*(vertices[j] for j in poly.vertices))
        a,b = round(sum(x)/len(x)/1.5), round(sum(y)/len(y)/1.5)
        for loop in poly.loop_indices:
            x,y,_ = vertices[mesh.loops[loop].vertex_index]
            uv.uv[loop].vector = (x/1.5-a, 1+y/1.5-b)
    obj = bpy.data.objects.new(mesh.name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (u-50,v-60,0)
    for name,ids in groups.items():
        obj.vertex_groups.new(name=name).add(ids,1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['survey'] = ' '.join(row['observation'])
    obj.asset_mark()
    obj.asset_data.description = 'Grade fitted to 3M4. '+row['estimate']
    obj.asset_data.author = 'Fredericksburg'
    for tag in ('Streetscape','Paint',row['id'].split('_')[0]):
        obj.asset_data.tags.new(tag)
    return obj


def seed(path):
    if path.exists() and path.parent!=QA:
        raise FileExistsError('Preserving '+str(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'M01 M02 | Approach markings'
    scene.unit_settings.system = 'METRIC'
    mat = finish()
    road = marking.Road()
    groups = list(marking.layouts())
    for group,row in zip(groups,marking.placements(groups,road),strict=True):
        paint(road, row, group[-1], mat)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((0,0,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_perspective = 'ORTHO'
            view.region_3d.view_distance = 135
            view.overlay.show_overlays = False
            view.shading.color_type = 'MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=True, compress=True)


if __name__ == '__main__':
    if '--draft' in sys.argv:
        QA.mkdir(exist_ok=True,parents=True)
        seed(QA/'draft.blend')
    elif '--seed' in sys.argv:
        seed(LIB/'Marking.blend')
