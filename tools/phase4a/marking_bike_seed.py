"""Blender 5.2. Seed M04 once with -- --seed. Edit the saved planar master.

Use -- --refit to preview a changed master at marking_bike.stations() in
Saved. See marking_bike.md. The original graphic uses a diamond frame,
elongated wheels, saddle, swept handlebar and two directional chevrons.
"""
from collections import Counter
from math import cos, hypot, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0,str(Path(__file__).resolve().parent))
import marking
import marking_bike
from marking_seed import LIB, ROOT, finish

SOURCE = LIB/'MarkingBike.blend'
QA = ROOT/'Saved/phase4a2/marking_bike'
MASTER = 'Bicycle stencil | Edit flat'


def graphic():
    """Draw in driver view with +Y ahead. Use the union of the paint strokes."""
    points, faces = [], []

    def fill(stroke):
        faces.append(list(range(len(points),len(points)+len(stroke))))
        points.extend(Vector(p) for p in stroke)

    def bar(p,q,width=.081):
        dx,dy = q[0]-p[0],q[1]-p[1]
        s = width/(2*hypot(dx,dy))
        fill([(x-sign*dy*s,y+sign*dx*s) for (x,y),sign in
              [(p,-1),(q,-1),(q,1),(p,1)]])

    def disc(x,y,rx,ry,n=40):
        return [(x+rx*cos(tau*i/n), y+ry*sin(tau*i/n)) for i in range(n)]

    rear, front = (-.37,-.92),(.37,-.92)
    for hub in (rear,front):
        outer,inner = disc(*hub,.254,.61),disc(*hub,.176,.443)
        for j in range(40):
            fill([outer[j-1],outer[j],inner[j],inner[j-1]])
        fill(disc(*hub,.061,.102,18))
    crank, seat, head = (-.012,-.89),(-.163,-.085),(.214,-.085)
    for a,b in [(rear,crank),(rear,seat),(crank,(-.20,.175)),
                (seat,head),(crank,head),(front,(.155,.232))]:
        bar(a,b)
    fill(disc(*crank,.073,.129,16))
    fill([(-.307,.147),(-.139,.115),(-.064,.152),(-.064,.225),(-.307,.261)])
    bar((.145,.208),(.285,.353),.091)
    bar((.251,.340),(.382,.340),.112)
    bar((.343,.353),(.384,.194),.078)
    for apex in (1.16,1.61):
        fill([(-.62,apex-.66),(0,apex-.212),(.62,apex-.66),
              (.62,apex-.441),(0,apex),(-.62,apex-.441)])

    verts,_,triangles,_,_,sources = delaunay_2d_cdt(points,[],faces,1,.0001)
    return verts,[t for t,src in zip(triangles,sources) if src]


def triangulate(points, triangles, road=None, row=None):
    """Rebuild inside the edited outline, splitting at the exact road edges."""
    edges = Counter(tuple(sorted((a,b))) for tri in triangles
                    for a,b in zip(tri,tri[1:]+tri[:1]))
    boundary = [(points[a],points[b]) for (a,b),n in edges.items() if n==1]
    segments = list(boundary)
    if road:
        u,v,_ = row['position']
        # A point at the driver's right is at +v. Ahead points toward Caroline.
        box = (u-2,v-1,u+2,v+1)
        for poly in road.pieces(box):
            local = [Vector((y-v,u-x)) for x,y,_ in poly]
            segments.extend(zip(local,local[1:]+local[:1]))

    # Interior stroke seams are unnecessary. Keep all open spaces, including
    # the wheel and frame cutouts, by testing parity against the boundary.
    def inside(p):
        return sum((a.y>p.y)!=(b.y>p.y) and
                   a.x+(p.y-a.y)*(b.x-a.x)/(b.y-a.y)>p.x for a,b in boundary)%2

    verts = [p for edge in segments for p in edge]
    pairs = [(i,i+1) for i in range(0,len(verts),2)]
    xy,_,tris,*_ = delaunay_2d_cdt(verts,pairs,[],1,.0015)
    keep = [t for t in tris if inside((xy[t[0]]+xy[t[1]]+xy[t[2]])/3)]
    used = sorted({i for t in keep for i in t})
    remap = {old:new for new,old in enumerate(used)}
    return [xy[i] for i in used],[[remap[i] for i in t] for t in keep]


def part(name, points, triangles, mat, road=None, row=None):
    xy, faces = triangulate(points,triangles,road,row)
    if row:
        u,v,_ = row['position']
        rotation = Matrix(marking.frame(row))
        verts = [rotation @ Vector((-y,x,road.z(u-y,v+x)-row['ground_z'])) for x,y in xy]
    else:
        verts = [(x,y,0) for x,y in xy]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(mat)
    mesh.update()
    assert not mesh.validate()
    uv = mesh.uv_layers.new(name='Field')
    for loop in mesh.loops:
        x,y = xy[loop.vertex_index]
        uv.uv[loop.index].vector = (-y/1.5,x/1.5)
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(obj)
    for label, test in [('Chevrons',lambda p:p.y>.45),('Bicycle',lambda p:p.y<.45)]:
        ids = [i for i,p in enumerate(xy) if test(p)]
        obj.vertex_groups.new(name=label).add(ids,1.,'REPLACE')
    obj['fred_collision'] = 'none'
    if row:
        obj['source'] = 'M04 | W17 W20 | '+row['estimate']
        obj.asset_mark()
        obj.asset_data.description = 'William shared lane, toward Caroline. Refit from the flat master.'
        obj.asset_data.author = 'Fredericksburg'
        obj.asset_data.tags.new('M04')
    return obj


def build(dest, refit):
    if dest.exists() and dest.parent!=QA:
        raise FileExistsError('Preserving the authored scene')
    road = marking.Road()
    rows = marking_bike.placements(road)
    if refit:
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
        master = bpy.data.objects[MASTER]
        for row in rows:
            old = bpy.data.objects[row['mesh']]
            mesh = old.data
            bpy.data.objects.remove(old,do_unlink=True)
            bpy.data.meshes.remove(mesh)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.name = 'M04 | William shared lane'
        scene.unit_settings.system = 'METRIC'
        master = part(MASTER,*graphic(),finish())
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                view = area.spaces.active
                view.region_3d.view_perspective = 'ORTHO'
                view.region_3d.view_rotation = Vector((0,0,-1)).to_track_quat('-Z','Y')
                view.region_3d.view_distance = 5.5
                view.overlay.show_overlays = False
                view.shading.color_type = 'MATERIAL'

    assert master.matrix_world.to_3x3()==Matrix.Identity(3)
    assert all(abs(v.co.z)<1e-6 and abs(v.co.x)<.95 and abs(v.co.y)<1.95
               for v in master.data.vertices)
    xy = [v.co.xy for v in master.data.vertices]
    faces = [list(p.vertices) for p in master.data.polygons]
    for i,row in enumerate(rows):
        obj = part(row['mesh'],xy,faces,master.data.materials[0],road,row)
        obj.location.x = 2.95 if i else -2.95
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=True,compress=True)


if __name__=='__main__':
    QA.mkdir(exist_ok=True,parents=True)
    if '--draft' in sys.argv:
        build(QA/'draft.blend',False)
    elif '--seed' in sys.argv:
        build(SOURCE,False)
    elif '--refit' in sys.argv:
        build(QA/'MarkingBike.blend',True)
