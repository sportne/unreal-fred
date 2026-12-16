"""Blender wall edits on an artist-selected rectangular patch of an existing mesh.

Pass face indices from the current mesh. Coordinates are metres from the left
as seen from outside, with absolute project elevations. Each cut is
(left, right, bottom, top, depth, surface[, return finish]). Positive depth
recesses an opening, negative projects a band and zero paints a patch.
The perimeter is preserved, including intermediate vertices at party walls.
Save to your own working copy, then check the whole parent with pilot.transfer.
"""
import bmesh
import bpy
from mathutils import Vector, geometry


def part(pid):
    result, = [o for o in bpy.context.scene.objects if o.get('placement_id') == pid]
    return result


def finish(mesh, name, rgb):
    """Get a local flat finish without changing any existing material."""
    label = 'M_WP_' + name
    mat = bpy.data.materials.get(label)
    if not mat:
        mat = bpy.data.materials.new(label)
        mat.diffuse_color = (*rgb, 1)
        mat.roughness = .87
        shader = mat.node_tree.nodes['Principled BSDF']
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = mat.roughness
    if any(abs(a-b) > 1e-6 for a,b in zip(mat.diffuse_color, rgb, strict=False)):
        raise ValueError('Finish conflict ' + label)
    if label not in mesh.materials:
        mesh.materials.append(mat)
    return mesh.materials.find(label)


def wall(obj, faces, base, cuts, palette, *, heads=None):
    """Optional heads map cut index to (rise, segments), 2 for a peak, 4+ for a shallow arch."""
    mesh = obj.data
    if mesh.users != 1 or obj.mode != 'OBJECT' or obj.modifiers or mesh.shape_keys:
        raise ValueError('Use a single-user editable body in Object mode')
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        old = [bm.faces[i] for i in faces]
        bm.normal_update()
        verts = list(dict.fromkeys(v for f in old for v in f.verts))
        up = Vector((0,0,1))
        normal = old[0].normal.copy()
        tangent = up.cross(normal).normalized()
        low = min(v.co.dot(tangent) for v in verts)
        z = obj.matrix_world.translation.z
        if abs(normal.z) > 1e-5 or any(f.normal.dot(normal) < .99999 for f in old):
            raise ValueError('Select outward-facing vertical triangles in a common plane')
        plane = verts[0].co.dot(normal)
        points = [Vector((v.co.dot(tangent)-low, v.co.z+z)) for v in verts]
        width = max(p.x for p in points)
        bottom, top = min(p.y for p in points), max(p.y for p in points)
        if (abs(sum(f.calc_area() for f in old)-width*(top-bottom)) > .001 or
                any(abs(normal.dot(v.co)-plane) > .0001 for v in verts) or
                any(min(p.x, width-p.x, p.y-bottom, top-p.y) > .0001 for p in points)):
            raise ValueError('Select one complete rectangular wall, without previous edits')
        def local(x,h,d):
            return tangent*(x+low) + up*(h-z) + normal*(plane-d)
        def face(loop, key):
            f = bm.faces.new(loop)
            f.material_index = finish(mesh, key, palette[key])
        loops, holes, bounds = [], [], []
        for l,r,b,t,depth,paint,*trim in cuts:
            rise,segments = (heads or {}).get(len(loops), (0,1))
            if not (0 < l < r < width and bottom < b < t and t+rise < top and
                    rise >= 0 and segments >= 1):
                raise ValueError((obj.name, 'Cut outside wall', (l,r,b,t), width, bottom, top))
            if any(l < x2 and r > x1 and b < y2 and t+rise > y1 for x1,x2,y1,y2 in bounds):
                raise ValueError('Overlapping cuts')
            bounds.append((l,r,b,t+rise))
            coords = [(l,b),(r,b)]
            for j in range(segments+1):
                u = j/segments
                coords.append((r-(r-l)*u, t+4*rise*u*(1-u)))
            holes.append(list(range(len(points),len(points)+len(coords))))
            loop = [bm.verts.new(local(x,h,0)) for x,h in coords]
            loops.append(loop)
            points.extend(Vector(p) for p in coords)
            verts.extend(loop)
            if depth:
                back = [bm.verts.new(local(x,h,depth)) for x,h in coords]
                for i in range(len(loop)):
                    face([loop[i-1],loop[i],back[i],back[i-1]], trim[0] if trim else base)
                loop = back
            face(loop,paint)
        count = len(points)-sum(map(len,holes))
        perimeter = {verts.index(loop.vert):verts.index(loop.link_loop_next.vert)
                     for face_old in old for loop in face_old.loops
                     if sum(f in old for f in loop.edge.link_faces)==1}
        if len(perimeter)!=count:
            raise ValueError('Wall is disconnected or has interior vertices')
        _,_,tris,ids,_,regions = geometry.delaunay_2d_cdt(points,list(perimeter.items()),holes,1,.00001)
        if len(ids) != len(points) or any(len(indices)!=1 for indices in ids):
            raise ValueError('Coincident vertices or crossing cuts')
        for f in old:
            bm.faces.remove(f)
        for tri,region in zip(tris, regions, strict=True):
            a,b,c = [ids[i][0] for i in tri]
            if not region:
                face([verts[a],verts[b],verts[c]],base)
        for e in list(bm.edges):
            if not e.link_faces:
                bm.edges.remove(e)
        bm.to_mesh(mesh)
        mesh.update()
        return width,bottom,top
    finally:
        bm.free()


def border(obj, surface, paint, width, palette):
    """Add a broad flat rim to convex recessed faces with a chosen finish."""
    mesh = obj.data
    slot = mesh.materials.find('M_WP_'+surface)
    if slot == -1 or mesh.users != 1 or width <= 0:
        raise ValueError('Check surface name, rim width and single-user mesh')
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        targets = [f for f in bm.faces if f.material_index==slot]
        if not targets or any(len(f.verts)<4 or min(e.calc_length() for e in f.edges)<=width*2
                              for f in targets):
            raise ValueError('Choose only faces wide enough for the rim')
        result = bmesh.ops.inset_individual(bm, faces=targets, thickness=width, depth=0,
                                            use_even_offset=True)
        new = finish(mesh, paint, palette[paint])
        for face in result['faces']:
            face.material_index = new
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()
