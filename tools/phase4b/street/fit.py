"""Fit evidence-backed street descriptions to untouched C1 wall patches in Blender 5.2."""
import argparse
import math
import sys
import tempfile
import time
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from art_stage import BASE, WORK, bodies, copy_scene, digest, hashes, metadata, pilot
from art_wall import border, finish, wall
from assembly import read, require, sha, stamp, write_new
from preflight import CROWN_GRADE, audit, building_trees, contacts, source_flags, tree
from trial import changed, signatures

UP = Vector((0, 0, 1))
U = Vector((-2, -1, 0)).normalized()
V = UP.cross(U)
AXES = {'William': V, 'Charles': U, 'Anne': -U, 'George': -V, 'Corner': (V-U).normalized()}
COLORS = {
    'Brick': (.44,.159,.09), 'Pale': (.77,.75,.66), 'Green': (.203,.414,.355),
    'Ochre': (.61,.391,.198), 'Grey': (.24,.271,.289), 'Cream': (.89,.812,.649),
    'White': (.897,.891,.841), 'Red': (.438,.049,.032), 'Claret': (.216,.027,.022),
    'Slate': (.092,.116,.134), 'Glass': (.058,.109,.144), 'Shop': (.036,.067,.088),
    'Entry': (.026,.037,.042), 'Frame': (.681,.643,.542),
    'Pine': (.038,.116,.095), 'Forest': (.023,.048,.045), 'Iron': (.021,.029,.037),
    'Mauve': (.40,.175,.19),
}
PALETTE = {'St'+k: v for k,v in COLORS.items()}
DEFAULTS = {  # sill, height, depth, surface
    'window': (1.,1.68,.152,'Glass'), 'shop': (.43,2.15,.21,'Shop'),
    'door': (0.,2.38,.24,'Entry'), 'band': (3.,.19,-.11,'Slate'),
    'dormer': (6.,1.46,.15,'Glass'),
}


def grade_reader(path, expected=CROWN_GRADE):
    require(sha(path) == expected, 'Unreviewed grade')
    layers = [tree(m,m['faces']) for m in read(path).values()]
    require(len(layers) == 7 and sha(path) == expected, 'Expected seven Context layers')

    def grade(p):
        hits = [t.ray_cast((p.x,p.y,100),-UP)[0] for t in layers]
        require(any(v is not None for v in hits), f'Grade missing at {p}')
        return max(v.z for v in hits if v is not None)
    return grade


def patch(obj, spec):
    """Re-read current geometry every time. Refuse ambiguous runs without a plan locator."""
    direction = AXES[spec['front']]
    world = obj.matrix_world
    verts = [world @ v.co for v in obj.data.vertices]
    groups = []
    for face in obj.data.polygons:
        n = (world.to_3x3() @ face.normal).normalized()
        if abs(n.z) > 1e-5 or n.dot(direction) < .975:
            continue
        pt = verts[face.vertices[0]]
        for normal,origin,group in groups:
            if n.dot(normal) > .99999 and abs(normal.dot(pt-origin)) < .0001:
                group.append(face)
                break
        else:
            groups.append((n,pt,[face]))
    runs = []
    for n,origin,faces in groups:
        t = UP.cross(n)
        points = [verts[i] for f in faces for i in f.vertices]
        lo,hi = min(points,key=lambda p:p.dot(t)),max(points,key=lambda p:p.dot(t))
        width = (hi-lo).dot(t)
        start = Vector((lo.x,lo.y,0))
        if 'at' in spec:
            u,v = spec['at']
            offset = u*U+v*V-start
            if abs(offset.dot(n)) > .05 or not 0 < offset.dot(t) < width:
                continue
        runs.append(([f.index for f in faces], start,t,n,width,min(p.z for p in points),max(p.z for p in points)))
    require(len(runs)==1, (obj.name,spec['front'],'ambiguous or missing wall',len(runs)))
    return runs[0]


def samples(a,b):
    count = max(2,math.ceil((b-a).length/.1))
    return [a.lerp(b,i/count) for i in range(count+1)]


def detailing(obj,spec,p,t,n,width,records):
    """Finish a split storefront, keeping a shared party wall or roof in place."""
    mesh = obj.data
    matrix = obj.matrix_world
    inverse = matrix.inverted()
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        for cut in records:
            if 'drop' not in cut:
                continue
            moved = 0
            for vertex in bm.verts:
                pt = matrix @ vertex.co
                if (abs((pt-p).dot(n)+cut['depth'])<.0001 and
                        cut['left']-.0001 <= (pt-p).dot(t) <= cut['right']+.0001 and
                        cut['bottom']-.0001 <= pt.z <= cut['top']+.0001):
                    vertex.co = inverse @ (pt-UP*cut['drop'])
                    moved += 1
            require(moved==4,'Projection not isolated')
        if 'split' in spec:
            at = spec['split']['x']*width
            require(all(at<r['left']-.02 or at>r['right']+.02 for r in records),'Split touches cut')
            point = p+t*at
            plane = [f for f in bm.faces if all(abs((matrix@v.co-p).dot(n))<.0001 for v in f.verts)]
            bmesh.ops.bisect_plane(bm,geom=plane+list({e for f in plane for e in f.edges}),
                                   plane_co=inverse@point,plane_no=inverse.to_3x3()@t,dist=.00005)
            color = spec['split']['finish']
            target = finish(mesh,'St'+color,COLORS[color])
            old = mesh.materials.find('M_WP_St'+spec['finish'])
            for face in bm.faces:
                mid = matrix @ face.calc_center_median()-p
                if mid.dot(t)>at and abs(mid.dot(n))<.5 and face.material_index==old:
                    face.material_index = target
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()


def pitch(obj,spec,p,t,n,top,dormers):
    """Bend only the front roof strip. Keep dormer faces plumb and set glass into each."""
    mesh,mat = obj.data,obj.matrix_world
    inv = mat.inverted()
    base = spec['base']
    slope = spec['setback']/(top-base)
    require(0<slope<2 and dormers,'Unsupported pitch')
    roof = finish(mesh,'St'+spec['finish'],COLORS[spec['finish']])
    glass = finish(mesh,'StGlass',COLORS['Glass'])
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        def on_plane(v):
            return abs((mat@v.co-p).dot(n)) < .0001
        front = [f for f in bm.faces if all(on_plane(v) for v in f.verts)]
        bmesh.ops.bisect_plane(bm,geom=front+list({e for f in front for e in f.edges}),
                               plane_co=inv@(p+UP*base),plane_no=UP,dist=.00005)
        front = [f for f in bm.faces if all(on_plane(v) for v in f.verts)
                 and (mat@f.calc_center_median()).z>base]
        for f in front:
            f.material_index = roof
        for vertex in {v for f in front for v in f.verts}:
            pos = mat @ vertex.co
            vertex.co = inv @ (pos-n*((pos.z-base)*slope))
        for d in dormers:
            x = (d['left']+d['right'])/2
            face, = [f for f in bm.faces if len(f.verts)==5 and
                     abs((mat@f.calc_center_median()-p).dot(t)-x)<.001 and
                     abs((mat@f.calc_center_median()-p).dot(n)-.05)<.001]
            slot = face.material_index
            outer = list(face.verts)
            bm.faces.remove(face)
            setback = (d['bottom']-.12-base)*slope*.8
            for v in outer:
                v.co = inv @ (mat@v.co-n*(setback+.05))
            def ring(depth):
                return [bm.verts.new(inv @ (p+t*d[k]+UP*d[z]-n*(setback+depth)))
                        for k,z in [('left','bottom'),('right','bottom'),('right','top'),('left','top')]]
            opening,back = ring(0),ring(d['depth'])
            for i in range(4):
                side = outer[2:5] if i==2 else [outer[4 if i==3 else i],outer[(i+1)%4]]
                bm.faces.new(side+[opening[(i+1)%4],opening[i]]).material_index = slot
                bm.faces.new([opening[i-1],opening[i],back[i],back[i-1]]).material_index = slot
            bm.faces.new(back).material_index = glass
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()


def gable(obj, spec):
    """Slope a flat cap to both eaves while retaining its maximum elevation."""
    _, origin, _, outward, _, _, top = patch(obj, spec)
    mesh, matrix = obj.data, obj.matrix_world
    inverse = matrix.inverted()
    local_normal = matrix.to_3x3().transposed() @ outward
    roof_slot = finish(mesh, 'St'+spec['finish'], COLORS[spec['finish']])
    rise = spec['rise']
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)

        def cap(vertex):
            return abs((matrix @ vertex.co).z - top) < .00005

        def offset(vertex):
            return (matrix @ vertex.co - origin).dot(outward)

        roof = [face for face in bm.faces if all(map(cap, face.verts))]
        sides = [offset(v) for face in roof for v in face.verts]
        require(roof and min(sides) < -.5 and abs(max(sides)) < .05, 'Gable needs an exterior eave')
        half = -min(sides) / 2
        require(.15 < rise < half, 'Gable rise exceeds the available pitch')
        # Check the ends of each recess as well as its back face before moving eaves.
        for face in bm.faces:
            if abs((matrix.to_3x3() @ face.normal).z) < .001 or face in roof:
                continue
            for vertex in face.verts:
                point = matrix @ vertex.co
                if not cap(vertex):
                    require(point.z + .02 < top - rise * abs(offset(vertex) + half) / half,
                            'Gable crosses an opening or projection')
        for face in roof:
            face.material_index = roof_slot
        roof_edges = {edge for face in roof for edge in face.edges}
        bmesh.ops.bisect_plane(bm, geom=roof + list(roof_edges),
                             plane_co=inverse @ (origin - outward * half + UP * top),
                             plane_no=local_normal, dist=.00001)
        for vertex in bm.verts:
            if cap(vertex):
                point = matrix @ vertex.co
                drop = rise * abs(offset(vertex) + half) / half
                vertex.co = inverse @ (point - UP * drop)
        bm.to_mesh(mesh)
        mesh.update()
    finally:
        bm.free()


def dressed_bays(openings,width):
    """Expand optional window dressings into ordinary, independently checked wall cuts."""
    for bay in openings:
        yield bay
        if 'dress' not in bay:
            continue
        require(bay['kind']=='window','Dressings require a rectangular window')
        detail = bay['dress']
        centers = bay['x'] if isinstance(bay['x'],list) else [bay['x']]
        z = bay['z']
        h = bay['top']-z
        if 'shutter' in detail:
            size = detail.get('width',.35)
            dx = ((size+bay['width'])/2+.04)/width
            yield dict(kind='band',x=[x+s*dx for x in centers for s in (-1,1)],
                       width=size,z=z,height=h,depth=0,paint=detail['shutter'])
        for key,level in [('sill',z-.14),('cap',z+h+.04)]:
            if key in detail:
                yield dict(kind='band',x=centers,width=bay['width']+.19,z=level,
                           height=.10,depth=-.075,paint=detail[key],trim=detail[key])


def divide_panes(obj,run):
    """Apply a flat grid to the existing recessed back face. Never overlay a second plane."""
    mat = obj.matrix_world
    left = Vector((*run['left'],0))
    t = (Vector((*run['right'],0))-left).normalized()
    n = t.cross(UP)
    for cut in run['cuts']:
        if 'grid' not in cut:
            continue
        columns,rows,paint = cut['grid']
        require(1<=columns<=8 and 1<=rows<=8,'Unsupported grid')
        cx,cz = (cut['left']+cut['right'])/2,(cut['bottom']+cut['top'])/2
        match = []
        for f in obj.data.polygons:
            if len(f.vertices)!=4 or (mat.to_3x3()@f.normal).dot(n)<.9999:
                continue
            pos = mat@f.center-left
            if abs(pos.dot(t)-cx)<.001 and abs(pos.z-cz)<.001 and pos.dot(n)<-.01:
                match.append(f)
        face, = match
        surface = obj.data.materials[face.material_index].name.removeprefix('M_WP_')
        require(surface in ('StShop','StGlass','StEntry'),'Expected recessed glass or door')
        verts = [mat@obj.data.vertices[i].co for i in face.vertices]
        width = max(v.dot(t) for v in verts)-min(v.dot(t) for v in verts)
        bottom,top = min(v.z for v in verts),max(v.z for v in verts)
        dx,dy = width/columns,(top-bottom)/rows
        require(min(dx,dy)>.12,'Pane too narrow')
        patches = [(i*dx+.02,(i+1)*dx-.02,bottom+j*dy+.02,bottom+(j+1)*dy-.02,0,surface)
                   for i in range(columns) for j in range(rows)]
        wall(obj,[face.index],'St'+paint,patches,PALETTE)


def fit(obj,spec,grade):
    faces,p,t,n,width,bottom,top = patch(obj,spec)
    base = 'St'+spec['finish']
    cuts,records,heads,dormers = [],[],{},[]
    for bay in dressed_bays(spec['openings'],width):
        kind = bay['kind']
        sill,height,depth,paint = DEFAULTS[kind]
        depth = bay.get('depth',depth)
        require(kind=='band' or depth > 0, 'Use a genuine recess')
        xs = bay['x'] if isinstance(bay['x'],list) else [bay['x']]
        for x in xs:
            center = x*width
            half = bay['width']/2
            left,right = center-half,center+half
            pt = p+t*center
            ground = grade(pt)
            b = bay.get('z',ground+bay.get('sill',sill))
            if kind=='door':
                heights = [grade(pt+t*d) for d in (-half,0,half)]
                b = max(heights) + .025 if bay.get('align_high_jamb') else ground+.033
            h = bay.get('top',b+bay.get('height',height))
            require(min(left,width-right,b-bottom,top-h)>=.02,(kind,'margin',left,right,b,h,width,top))
            for l,r,low,high,*_ in cuts:
                require(max(left-r,l-right,b-high,low-h)>=.02, (kind,'spacing',left,right,b,h))
            record = dict(kind=kind,left=left,right=right,bottom=b,top=h,depth=depth,grade=ground)
            if 'grid' in bay:
                record['grid'] = bay['grid']
            if kind=='door':
                record['threshold_m'] = [round(b-z,4) for z in heights]
            if depth < 0:
                drop = bay.get('drop',0)
                if drop:
                    record['drop'] = drop
                clearance = min(b-drop*(q-a).length/(-depth)-grade(q) for a in samples(pt-t*half,pt+t*half)
                                for q in samples(a,a-n*depth))
                record['minimum_clearance_m'] = clearance
                require(clearance>=2.1,('Low projection',clearance))
            if kind=='dormer':
                rise = min(.47,half)
                require(b-.12>spec['mansard']['base'] and h+.12+rise<top-.02,'Dormer height')
                heads[len(cuts)] = (rise,2)
                cuts.append((left-.12,right+.12,b-.12,h+.12,-.05,'StWhite',base))
                dormers.append(record)
            else:
                cuts.append((left,right,b,h,depth,'St'+bay.get('paint',paint),'St'+bay.get('trim',spec['finish'])))
            records.append(record)
    wall(obj,faces,base,cuts,PALETTE,heads=heads)
    if 'split' in spec or any('drop' in r for r in records):
        detailing(obj,spec,p,t,n,width,records)
    if 'mansard' in spec:
        pitch(obj,spec['mansard'],p,t,n,top,dormers)
    return dict(front=spec['front'],left=list(p.xy),right=list((p+t*width).xy),
                width=width,foot=bottom,roof=top,grade=[grade(p),grade(p+t*width)],cuts=records)


def canopy(obj,host,spec,grade):
    """Sweep a valance along an ordered chain of existing wall vertices."""
    verts = [host.matrix_world @ v.co for v in host.data.vertices]
    roof = [Vector((v.x,v.y,0)) for v in verts if abs(v.z-max(w.z for w in verts)) < .001]
    inner = []
    for u,v in spec['anchors']:
        pt = U*u+V*v
        hits = [q for q in roof if (q-pt).length<.01]
        require(len(hits)==1,('Canopy anchor',u,v))
        inner.append(hits[0])
    tangents = [(b-a).normalized() for a,b in zip(inner,inner[1:])]
    normals = [t.cross(UP) for t in tangents]
    offsets = [normals[0]]+[(a+b)/(1+a.dot(b)) for a,b in zip(normals,normals[1:])]+[normals[-1]]
    inner[0] += tangents[0]*spec['start_trim']
    inner[-1] -= tangents[-1]*spec['end_trim']
    outer = [U*u+V*v for u,v in spec['edge']]
    hi,lip,low,back = spec['levels']
    require(hi>lip>low and hi>back>low, 'Canopy section')
    rows = [[a+UP*hi,b+UP*lip,b+UP*low,a+UP*back+.001*m] for a,b,m in zip(inner,outer,offsets,strict=True)]
    clearance = min(low-grade(pt) for i in range(len(inner)-1)
                    for a in samples(inner[i],inner[i+1])
                    for pt in samples(a,outer[i].lerp(outer[i+1],(a-inner[i]).length/(inner[i+1]-inner[i]).length)))
    require(clearance>=2.1,('Low canopy',clearance))
    inv = obj.matrix_world.inverted()
    mesh = obj.data
    mesh.clear_geometry()
    rings = [tuple(range(i,i+4)) for i in range(0,4*len(rows),4)]
    faces = [rings[0],rings[-1][::-1]]
    for r,s in zip(rings,rings[1:]):
        for i in range(4):
            faces.append((r[i-1],s[i-1],s[i],r[i]))
    mesh.from_pydata([inv @ v for row in rows for v in row],[],[f[::-1] for f in faces])
    slot = finish(mesh,'St'+spec['paint'],COLORS[spec['paint']])
    for f in mesh.polygons:
        f.material_index = slot
    mesh.update()
    require(mesh.polygons[3].normal.z>0,'Canopy order')
    return dict(minimum_clearance_m=clearance,segments=len(rows)-1,host=spec['host'])


def edit(plan,grade):
    parts = bodies()
    changed_ids = set()
    rows = []
    for item in plan['buildings']:
        pid = item['id']
        obj = parts[pid]
        row = dict(id=pid,walls=[])
        rows.append(row)
        if item.get('hold'):
            row['hold'] = item['hold']
            continue
        require(pid not in changed_ids and obj.data.users==1 and
                [m.name for m in obj.data.materials]==['M_WP_building'],
                (pid,'Expected an untouched single-user C1 body'))
        changed_ids.add(pid)
        if 'canopy' in item:
            spec = item['canopy']
            row['canopy'] = canopy(obj,parts[spec['host']],spec,grade)
            continue
        for spec in item['walls']:
            try:
                row['walls'].append(fit(obj,spec,grade))
            except ValueError as error:
                raise ValueError(f'{pid} {spec["front"]} at {spec.get("at")}: {error}') from error
        if 'plinth' in item:
            plinth = item['plinth']
            target = finish(obj.data,'St'+plinth['paint'],COLORS[plinth['paint']])
            sources = {'M_WP_St'+s['finish'] for s in item['walls']}
            for face in obj.data.polygons:
                if face.material_index==0 and abs(face.normal.z)<.001:
                    # Uncut side walls and setback jogs have full-height seed triangles.
                    # Keep one finish across both halves without splitting a party seam.
                    face.material_index = obj.data.materials.find('M_WP_St'+item['walls'][0]['finish'])
                    continue
                if (obj.data.materials[face.material_index].name in sources and
                        (obj.matrix_world @ face.center).z < plinth['top']):
                    face.material_index = target
        for surface,rim in [('StGlass','StFrame'),('StShop','StFrame'),('StEntry','StSlate')]:
            if 'M_WP_'+surface in obj.data.materials:
                if surface in ('StShop','StEntry') and 'shop_frame' in item:
                    rim = 'St'+item['shop_frame']
                border(obj,surface,rim,.069,PALETTE)
        for run in row['walls']:
            if any('grid' in c for c in run['cuts']):
                divide_panes(obj,run)
        if 'gable' in item:
            gable(obj, item['gable'])
        if 'shell_finish' in item:
            unpainted = [face for face in obj.data.polygons
                         if face.material_index==0 and abs(face.normal.z)<.001]
            if unpainted:
                paint = item['shell_finish']
                slot = finish(obj.data,'St'+paint,COLORS[paint])
                for face in unpainted:
                    face.material_index = slot
    return rows,changed_ids


def foundation_misses(doc, issues):
    found = []
    for oid, kind, *details in issues:
        require(kind=='Unverified or exposed boundary' and details[3] is None, issues)
        a,b,f,_ = details
        mesh, = [m for m in doc['meshes'] if any(o['id']==oid for o in m['objects'])]
        point = Vector(mesh['vertices'][a]).lerp(Vector(mesh['vertices'][b]),f)
        found.append([oid,list(point)])
    return sorted(found)


def run(source,expected,description,assignment,label,reuse,*,out=None,grade=None,expect_grade=CROWN_GRADE):
    start = time.perf_counter()
    grade = grade or WORK/'ue/grade.json'
    before = hashes(source)
    require(before[pilot.SCENE]==expected.lower(),'Unexpected baseline')
    require(label.isalnum(),label)
    out = out or WORK/'efficiency/auto'/label
    require(out.resolve()==out and out.is_relative_to(WORK/'efficiency'),out)
    require(sha(description)==assignment.lower(),'Assignment drift')
    plan = read(description)
    deps = [Path(__file__),*(HERE.parent/f for f in ('art_wall.py','art_stage.py','preflight.py')),
            *(HERE.parents[1]/'phase4handoff'/f for f in ('pilot.py','trial.py','assembly.py'))]
    key = stamp([before,assignment.lower(),sha(grade),list(map(sha,deps)),bpy.app.version_string])
    if reuse:
        report = read(out/'report.json')
        require(key==report['key'] and read(out/'input.json')==plan and
                hashes(out/'work')==report['merged'],'Stale cache or edited output')
        print('Cached',out,report['export'],report['audit'].get('hold'),time.perf_counter()-start)
        return report
    out.mkdir(parents=True)
    write_new(out/'input.json',plan)
    with tempfile.TemporaryDirectory(dir=pilot.WORK) as temp:
        scratch = Path(temp)/'author'
        copy_scene(source,scratch)
        require(hashes(scratch)==before,'Source drift')
        base = pilot.transfer(scratch)
        meta = metadata()
        original = {k:digest(o) for k,o in bodies().items()}
        setup = time.perf_counter()
        rows,ids = edit(plan,grade_reader(grade,expect_grade))
        require(ids and meta==metadata(),'Changed object metadata or no eligible work')
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(scratch/pilot.SCENE))
        built = time.perf_counter()
        data = pilot.transfer(scratch)
        require(meta==metadata(),'Reload changed object metadata')
        delta = {k for k,o in bodies().items() if digest(o)!=original[k]}
        require(delta==ids,('Placement drift',delta ^ ids))
        owners = {k.split('/')[0] for k in ids}
        require(changed(signatures(base),signatures(data))==sorted(owners),'Parent drift')
        require(all(data['materials'][k]==v for k,v in base['materials'].items()),'Changed shared paint')
        result = audit(data,owners,grade,expect_grade)
        result.update(source_flags=source_flags(owners),prior_contacts=contacts(building_trees(base),owners))
        if result['errors']:
            prior = audit(base,owners,grade,expect_grade)
            print('Prior issues',prior['errors'])
            holes = foundation_misses(data,result['errors'])
            require(holes==foundation_misses(base,prior['errors']),'Changed boundary holes')
            result.update(hold='Existing foundation ray miss',holes=holes,prior_errors=prior['errors'])
        print(result,flush=True)
        require(not result['source_flags'],'Audit failed')
        checked = time.perf_counter()
        require(pilot.transfer(scratch)==data,'Repeat transfer mismatch')
        require(before==hashes(source) and sha(description)==assignment.lower() and read(description)==plan,
                'Source or input drift')
        copy_scene(scratch,out/'work')
        final = hashes(out/'work')
        require(final==hashes(scratch) and all(before[k]==v for k,v in final.items() if k!=pilot.SCENE),'Copy drift')
        times = dict(setup=setup-start,fit=built-setup,audit=checked-built,repeat=time.perf_counter()-checked)
        report = dict(key=key,description=str(description),assignment_sha=assignment.lower(),before=before,merged=final,
                      export=stamp(data),buildings=rows,seconds=times,audit=result)
        write_new(out/'report.json',report)
        print(out,times,report['export'])
        return report


if __name__=='__main__':
    require(bpy.app.version[:2]==(5,2) and bpy.app.background,'Background Blender 5.2 required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('description',type=Path)
    parser.add_argument('label')
    parser.add_argument('--baseline',choices=['installed','artist'],default='installed')
    parser.add_argument('--expect',required=True)
    parser.add_argument('--assignment',required=True)
    parser.add_argument('--reuse',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(BASE if args.baseline=='artist' else pilot.SOURCE,args.expect,args.description,args.assignment,
        args.label,args.reuse)
