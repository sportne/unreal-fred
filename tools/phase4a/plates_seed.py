"""Blender 5.2 U06 seed. Run with -- --seed once. Edit Plates.blend thereafter.

W19, C02, C08 and C16 owner views received 12 Dec 2026, undated Galvin's
listing for 216 William. Capture dates unknown, rights unverified. Local
visual study only. Original hardware, panels and grain. No service legends.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0,str(Path(__file__).resolve().parent))
import plates
import plates_texture as texture

ROOT = plates.layout.ROOT
LIB = ROOT/'Art/Library/Streetscape'
QA = ROOT/'Saved/phase4a3/plates'


def finishes(path):
    image = bpy.data.images.load(str(path))
    image.filepath = '//'+path.name
    result = []
    for label,rough,metal in [('Aggregate',.88,0),('Gray',.76,.18),('Iron',.66,.44)]:
        m = bpy.data.materials.new('M_Fred_Plate'+label)
        m['fred_texture'] = path.relative_to(ROOT).as_posix()
        graph = m.node_tree
        shader = graph.nodes['Principled BSDF']
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        tex = graph.nodes.new('ShaderNodeTexImage')
        tex.location = (-480,210)
        tex.image = image
        graph.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        result.append(m)
    return result


def fitted(brick,row,xyz,faces):
    """Split panel faces at the local changes in 3M4 brick grade.

    Input vertices are offsets in street axes. Keep author elevations
    relative to the surface, then invert the placement's tangent frame.
    Returns new points, plan UV sources, triangles and source face IDs.
    """
    assert row['yaw']==0
    u,v,z = row['position']
    x,y,_ = zip(*xyz)
    points = [Vector(p[:2]) for p in xyz]
    edges = []
    for poly in brick.pieces((u+min(x),v+min(y),u+max(x),v+max(y))):
        start = len(points)
        points.extend(Vector((i-u,j-v)) for i,j,_ in poly)
        edges.extend((start+i,start+(i+1)%len(poly)) for i in range(len(poly)))
    verts,_,tris,_,_,sources = delaunay_2d_cdt(points,edges,faces,1,.00015)
    # Every input face is planar, including the edge rolls. Recover that
    # plane's height for the points generated along a street triangle.
    slopes = []
    for face in faces:
        a,b,c = (Vector(xyz[j]) for j in face[:3])
        n = (b-a).cross(c-a)
        assert n.z>0
        slopes.append((a,n))
    frame = Matrix(plates.marking.frame(row))
    coords, xy, out, refs, mapping = [], [], [], [], {}
    for tri,src in zip(tris,sources,strict=True):
        if not src:
            continue
        k, = src
        a,n = slopes[k]
        t = []
        for j in tri:
            if j not in mapping:
                mapping[j] = len(coords)
                dx,dy = verts[j]
                lift = a.z+((a.x-dx)*n.x+(a.y-dy)*n.y)/n.z
                dz = brick.z(u+dx,v+dy)-row['ground_z']+lift
                coords.append(frame @ Vector((dx,dy,dz)))
                xy.append((dx,dy))
            t.append(mapping[j])
        out.append(t)
        refs.append(k)
    return coords,xy,out,refs


def panel(kind):
    """Roll the outside edge into brick and sink the seam at the panel."""
    w,d,_ = plates.SIZES[kind]
    a,b,c = texture.area(kind)
    xyz,faces,tags = [],[],[]

    def ring(x,y0,y1,z,tag):
        first = len(xyz)
        for i,(px,py) in enumerate(((-x,y0),(x,y0),(x,y1),(-x,y1))):
            xyz.append((px,py,z/1000))
            if first:
                k,j = first+i, first+(i+1)%4
                faces.append((k,j,j-4,k-4))
                tags.append(tag)

    ring(a-.009,b+.009,c-.009,0,None)
    faces.append((0,1,2,3))
    tags.append('Field')
    ring(a-.005,b+.005,c-.005,.28,'Lip')
    ring(a-.002,b+.002,c-.002,-1.04,'Joint')
    ring(a+.003,b-.003,c+.003,-1.09,'Joint')
    ring(a+.007,b-.007,c+.007,-.18,'Frame')
    ring(w/2-.007,-d/2+.007,d/2-.007,-.2,'Frame')
    ring(w/2-.003,-d/2+.003,d/2-.003,-.53,'Frame')
    ring(w/2,-d/2,d/2,-4.5,'Turn')
    return xyz,faces,tags


def make(scene,kind,index,materials,brick,row):
    xyz,faces,tags = panel(kind)
    if kind=='Wall':
        xyz,xy,faces,refs = fitted(brick,row,xyz,faces)
        tags = [tags[k] for k in refs]
    else:
        xy = [p[:2] for p in xyz]
    name = 'SM_Fred_Plate'+kind
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(xyz,[],faces)
    mesh.update()
    assert not mesh.validate()
    mesh.materials.append(materials[1 if kind=='Slab' else 2])
    if kind!='Small':
        mesh.materials.append(materials[0])
    groups = {}
    for p,tag in zip(mesh.polygons,tags,strict=True):
        p.material_index = int(kind!='Small' and tag in ('Frame','Turn'))
        groups.setdefault(tag,set()).update(p.vertices)
    w,d,_ = plates.SIZES[kind]
    u,v,tw,th = texture.TILES[kind]
    uv = mesh.uv_layers.new(name='Panel')
    for loop in mesh.loops:
        x,y = xy[loop.vertex_index]
        uv.uv[loop.index].vector = ((u+tw*(.5+x/(1.05*w)))/2048,
                                    (v+th*(.5+y/(1.05*d)))/1024)
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    for name,ids in groups.items():
        obj.vertex_groups.new(name=name).add(sorted(ids),1.,'REPLACE')
    obj.location = [(-.92,0,0),(.46,.50,0),(.46,-.41,0)][index]
    obs = {'Slab':'C02 C16','Small':'C08','Wall':'W19 W13'}[kind]
    obj['fred_collision'] = 'none'
    obj['observation'] = obs
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = f'U06 | {obs} | Fitted plate. X along curb. Centre 2.5 mm above grade.'
    for tag in ('U06','Streetscape','Utilities'):
        obj.asset_data.tags.new(tag)


def seed(dest):
    blend,png = dest/'Plates.blend',dest/'T_Fred_Plates.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving authored plates and finish')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'U06 | Access plates in brick'
    scene.unit_settings.system = 'METRIC'
    texture.draw(png)
    materials = finishes(png)
    brick = plates.Brick()
    wall, = [r for r in plates.placements() if r['id']=='U06_W_001']
    for index,kind in enumerate(plates.SIZES):
        make(scene,kind,index,materials,brick,wall)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((.03,.54,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 2.65
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if '--draft' in sys.argv:
        seed(QA/'draft')
    elif '--seed' in sys.argv:
        seed(LIB)
