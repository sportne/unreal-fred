"""Street-facing paving from installed C1 frontage planes, in local metres."""
import math
import numpy as np
import shapely as sh


def patch_key(p):
    return tuple(round(float(x),6) for x in p[:2])


def unit(v):
    return v/np.linalg.norm(v)


class Front:
    def __init__(self, patch, side, line):
        self.patch = patch
        self.side = side
        self.line = line
        ctrl = patch.cfg['frontage']
        self.clear = ctrl['clear']
        self.limit = ctrl['max_cross']
        self.margin = ctrl[side]['extension_margin']
        axis = patch.axes[-1][0]
        self.end = ctrl['terrain_end']-patch.cfg['extent'][1]
        self.reverse = side=='left'
        self.span = line.length
        sign = 1 if self.reverse else -1
        if self.clear<1.5 or self.clear>patch.profile['walk']-.15 or not 0 < self.end < line.length:
            raise ValueError('Invalid clear lane or terrain-only tail')
        if not ctrl[side]['walls'] or self.margin<=patch.profile['cap']:
            raise ValueError('Missing frontage or extension margin')
        points = []
        # Use the actual base of the street-facing wall, not a roof projection
        # or a convex hull including projecting window trim.
        for oid in ctrl[side]['walls']:
            verts = patch.ground.shell(oid)
            base = verts[verts[:,2] < verts[:,2].min()+.001,:2]
            nearest = sorted(sorted(base,key=lambda q: line.distance(sh.Point(q)))[:2],
                             key=lambda q:axis.project(sh.Point(q)))
            if len(nearest)!=2 or (points and np.linalg.norm(points[-1]-nearest[0])>.002):
                raise ValueError('Missing or discontinuous frontage '+oid)
            points.extend(nearest)
        self.wall = sh.LineString(sorted(set(map(tuple,points)),key=lambda q:axis.project(sh.Point(q))))
        d = unit(np.subtract(self.wall.coords[-1],self.wall.coords[0]))
        self.normal = sign*np.array([-d[1],d[0]])
        if any(abs((point-points[0])@self.normal)>.002 for point in points):
            raise ValueError('Frontage must be a straight run')
        if abs(unit(np.subtract(line.coords[-1],line.coords[0]))@self.normal)>.04:
            raise ValueError('Nonparallel commercial frontage')
        self.corner = None
        self.stations = []
        for point in self.wall.coords:
            st = line.project(sh.Point(point))
            if .1 < st < line.length-.1:
                self.stations.append(st)
        start,end = self.wall.coords[0],self.wall.coords[-1]
        earliest = line.coords[-1 if self.reverse else 0]
        latest = line.coords[0 if self.reverse else -1]
        if np.subtract(end,latest)@d < self.end:
            raise ValueError('Insufficient wall length for extended tie')
        setback = bool(ctrl[side].get('setback',False))
        if (np.subtract(start,earliest)@d)>0:
            if not setback:
                raise ValueError('Specify the setback side explicitly')
            self.corner = line.project(sh.Point(start))
            if self.reverse:
                self.corner = self.span-self.corner
        elif setback:
            raise ValueError('Expected setback before frontage')

    def across(self, position, normal):
        a,b = self.wall.coords[0],self.wall.coords[-1]
        width = np.linalg.solve(np.stack((normal,np.subtract(a,b)),axis=1),a-position)[0]
        if not self.clear+.15 < width < 7 or self.normal@normal<.999:
            raise ValueError('Incompatible wall distance or side')
        return width

    def pave(self, rows, samples, normals):
        key = patch_key
        patch = self.patch
        p = patch.profile
        fall = self.limit
        width = self.clear
        records = []
        tail = self.end
        towards = unit(np.subtract(self.wall.coords[-1],self.wall.coords[0]))
        order = list(range(len(rows)))
        if self.reverse:
            order.reverse()
        for idx in order:
            st,normal = samples[idx], normals[idx]
            u = self.span-st if self.reverse else st
            front = np.array(rows[idx][4])
            extra = u>self.span-1.e-5
            shop = self.corner is None or u>=self.corner-1e-6
            records.append((u,front,normal,shop,extra))
        _,front,normal,_,_ = records[-1]
        lip = front + (self.margin-p['cap'])*normal
        for offset in np.linspace(0,tail,math.ceil(tail/p['step'])+1)[1:]:
            records.append((self.span+offset,lip+towards*offset,normal,True,False))

        strips = []
        # Blend high-end curb elevations to their fixed landing before
        # stepping down across the gutter. Keep the start and end unaltered.
        high = rows[order[-1]][4]
        low_index = min(range(len(order)),key=lambda j:abs(records[j][0]-self.span+8.5))
        low = rows[order[low_index]][4]
        datum = patch.height(key(lip))
        for j in range(low_index+1,len(order)-1):
            t = (records[j][0]-records[low_index][0])/(self.span-records[low_index][0])
            row = rows[order[j]]
            # Follow the high shoulder datum where the inherited gutter
            # and the extension shoulder have different crossfalls.
            delta = (1-t)*patch.verts[low]+t*(.6*datum+.4*patch.verts[high])-patch.verts[row[4]]
            for q in row[:5]:
                patch.verts[q] = round(float(patch.verts[q]+delta),6)
        for u,x,n,shop,turn in records:
            walk = p['walk']
            front = patch.vertex(x) if u>self.span+.0001 else key(x)
            back = x + n*(self.across(x,n) if shop else walk)
            z = patch.height(key(back))
            h = patch.verts[front]
            anchor = front
            if turn:
                anchor = patch.vertex(lip)
                x = lip
                h = patch.verts[anchor]
            tie = min(1,max(0,(u-self.span+6)/6))
            distance = np.linalg.norm(back-x)
            if distance<width+.15:
                raise ValueError('Frontage too tight for walking band')
            # Shift the pedestrian band gradually, keeping the remaining
            # width available for the curb return and the threshold approach.
            a = (walk-width)*.5 if self.corner is not None else min(.55,(distance-width)*.5)
            extra = max(0,self.margin-p['cap']) if not turn and u<self.span else 0
            inner = a + tie*((distance+extra-width)*.5 + extra*.5-a)
            q,r = x+n*inner,x+n*(inner+width)
            middle = h+(z-h)*(inner+width/2)/distance
            if u<3.0:
                old = patch.height(key(x+n*(inner+width/2)))
                middle = middle*(u/3.0)+old*(1-u/3.0)
            slope = np.clip((z-h)/distance,-fall,fall)
            if shop and u>self.span-3:
                # Aim for equal grade on either side of the clear lane.
                outer = distance-inner-width
                middle = h+slope*width/2+(z-h-slope*width)*inner/(inner+outer)

            rear = patch.vertex(back)
            endcap = abs(u)<.001 or abs(u-self.span-tail)<.001
            b = patch.vertex(q,None if endcap else middle-slope*width/2)
            c = patch.vertex(r,None if endcap else middle+slope*width/2)
            strip = [front,b,c,rear]
            if shop and self.corner is not None and abs(u-self.corner)<.001:
                strip.append(rear)
                strip[3] = patch.vertex(x+n*walk)
            strips.append((u,strip,anchor))

        for (s,a,ca),(t,b,cb) in zip(strips,strips[1:]):
            for i,part in enumerate(('return','walk','apron')):
                aa,bb = a[i+1],b[i+1]
                if i==2 and len(a)>4:
                    aa=a[-1]
                points=[a[i],aa,bb,b[i]]
                if i==0:
                    if ca!=a[0]:
                        points[0]=ca
                    if cb!=b[0]:
                        points.insert(3,cb)
                if i==2 and len(a)>4:
                    points.insert(1,a[3])
                mat = 'SiteSlab' if i==1 or i==2 and min(math.dist(a[i],aa),math.dist(b[i],bb))>.8 else 'Concrete'
                def uv(v):
                    if mat=='Concrete':
                        return (np.subtract(v,self.wall.coords[0])@np.array([towards,self.normal]).T)/1.5
                    return (np.subtract(v,self.wall.coords[0])@np.array([towards,self.normal]).T)/(4.5,3.5)
                patch.surface(self.side+'/'+part,mat,points,uv)
        route=[np.mean(row[1:3],axis=0) for _,row,_ in strips]
        patch.route(self.side,route[::-1] if self.reverse else route)


def angles(line, vertices, labels, extent, tie):
    """Full triangle gradients in fractions, evaluated against the local street tangent."""
    labels = np.asarray([name.rsplit('/',1)[-1] for name in labels])
    stations = sh.line_locate_point(line,sh.points(vertices[:,:,:2].mean(1)))
    tangents = sh.get_coordinates(sh.line_interpolate_point(line,stations+.01))-sh.get_coordinates(
        sh.line_interpolate_point(line,stations-.01))
    tangents /= np.linalg.norm(tangents,axis=1)[:,None]
    normals = np.cross(vertices[:,1]-vertices[:,0],vertices[:,2]-vertices[:,0])
    gradients = -normals[:,:2]/normals[:,2:]
    across = abs((gradients*tangents[:,::-1]*[-1,1]).sum(1))
    along = abs((gradients*tangents).sum(1))
    grades = np.linalg.norm(gradients,axis=1)
    a,b = extent
    sections = dict(full=stations>0, original=(stations<=b), body=(stations>a+tie)&(stations<b-tie),
                    extension=stations>b)
    out = {}
    for band in ('walk','apron','return','lip','all_paving'):
        group = np.isin(labels,['walk','apron','return','lip']) if band=='all_paving' else labels==band
        out[band] = {}
        for key,mask in sections.items():
            ix = np.flatnonzero(group & mask)
            if len(ix):
                out[band][key] = dict(along=float(max(along[ix])), across=float(max(across[ix])),
                  combined=float(max(grades[ix])), worst_station=float(stations[ix[grades[ix].argmax()]]))
    return out


def thresholds(patch, controls, verts, labels):
    """Find each selected opening floor on its own installed wall. Compare
    its outer two corners and center against paving just outside the opening."""
    m = patch.ground.building
    line = patch.axes[-1][0]
    pavement = verts[[k.endswith('/apron') for k in labels]]
    tree = sh.STRtree(sh.polygons(pavement[:,:,:2]))
    contacts = []
    for oid,material,station in controls['thresholds']:
        part, = [p for owner in m['objects'] for p in owner['parts'] if p['id']==oid]
        found = []
        for i in range(part['start'],part['start']+part['count']):
            if m['materials'][m['slots'][i]]!=material:
                continue
            tri = np.array([m['vertices'][j] for j in m['faces'][i]])
            if np.ptp(tri[:,2])>.10:
                continue
            a,b,c = sorted(tri,key=lambda q:line.distance(sh.Point(q)))
            center = (a+b)*.5
            s = line.project(sh.Point(center))
            if (abs(s-station)>.15 or np.linalg.norm(a-b)<.75 or
                    line.distance(sh.Point(b))-line.distance(sh.Point(a))>.05 or
                    line.distance(sh.Point(c))-line.distance(sh.Point(b))<.20):
                continue
            if abs(patch.height(tuple(center[:2]))-center[2])<.08:
                found.append((a,b,c,s))
        if len(found)!=1:
            raise ValueError(('Review opening threshold',oid,station,len(found)))
        a,b,c,s = found[0]
        d = unit(a[:2]-b[:2])
        outward = np.array([d[1],-d[0]])
        if outward@(c[:2]-a[:2])>0:
            outward = -outward
        rises = []
        for point in (a,(a+b)*.5,b):
            q = point[:2]+outward*.002
            i = tree.nearest(sh.Point(q))
            if tree.geometries[i].distance(sh.Point(q))>.00001:
                raise ValueError(('Missed contact',oid,s))
            f = pavement[i]
            n = np.cross(f[1]-f[0],f[2]-f[0])
            z = f[0,2]-n[:2]@(q-f[0,:2])/n[2]
            rises.append(round(float(point[2]-z),6))
        if min(rises)<0 or max(rises)>.08:
            raise ValueError(('Threshold contact changed',oid,s,rises))
        contacts.append(dict(part=oid,station=s,material=material,rise=rises,
                             enu=((a+b)*.5).tolist(),out=outward.tolist()))
    return contacts


def audit(patch, verts):
    import json
    from pathlib import Path
    controls = json.loads(Path(__file__).with_name('frontage_controls.json').read_bytes())
    labels = [row[0] for row in patch.tris]
    line = patch.axes[-1][0]
    angle = angles(line,verts,labels,patch.cfg['extent'],patch.profile['tie'])
    if (angle['walk']['full']['combined']>.08 or angle['walk']['body']['across']>.03 or
            angle['all_paving']['full']['combined']>.13):
        raise ValueError(('Recheck frontage grade',angle))
    initial = [not name.endswith('/lip') for name in labels]
    shape = sh.coverage_union_all(sh.polygons(verts[initial,:,:2]))
    gap = shape.distance(sh.Polygon(controls['extension']))
    if gap<.001:
        raise ValueError('Protected extension overlap')
    return dict(grades=angle,graded_walk_clearance_m=gap, thresholds=thresholds(patch,controls,verts,labels))


def finish_lips(patch):
    """Give clipped terrain trapped between the walk and the fixed extension
    the same concrete as the return. Do not change the extension or the road."""
    from geometry import key, cdt
    from pathlib import Path
    import json
    c = json.loads(Path(__file__).with_name('frontage_controls.json').read_bytes())
    limits = c['lip']
    if (patch.cfg.get('link')!=limits['link'] or patch.name!=limits['owner']
            or patch.cfg['extent']!=limits['extent']
            or patch.cfg['frontage']['terrain_end']!=limits['terrain_end']):
        raise ValueError('William-specific frontage controls require the reviewed approach')
    fixed = np.array(c['extension'])
    origin = (fixed[2]+fixed[3])*.5
    d = unit(fixed[0]-fixed[3])
    n = np.array([-d[1],d[0]])
    mapping = np.array([d,n]).T
    terrain = patch.ground.trims['Terrain']
    stats = {}
    # One complete C1 triangle fits between the cut and the extension.
    # Pin geometry rather than a face index and preserve its exact collision.
    intact = np.array(limits['untrimmed_left_xyz'])
    matches = np.flatnonzero((patch.ground.faces['Terrain'].round(6)==intact).all((1,2)))
    if len(matches)!=1 or matches[0] in terrain:
        raise ValueError('Review intact left approach triangle')
    for side,sign in [('left',1),('right',-1)]:
        part = patch.name+'/'+side+'/return'
        border = np.unique([q for label,_,points,_ in patch.tris if label==part for q in points],axis=0)
        station,dist = ((border-origin)@mapping).T
        outside = (station>0)&(sign*dist<limits['max_offset'])
        if not outside.any():
            raise ValueError('Missing terrain margin at fixed approach')
        stop = max(station[outside])
        width = max(sign*dist[outside])
        moved,tip = [],[]
        for i,parts in terrain.items():
            keep = []
            for tri in parts:
                u,v = ((np.array(tri)[:,:2]-origin)@mapping).T
                if (min(u)>limits['min_station'] and min(u)<stop-.0001 and min(v*sign)>limits['min_offset']
                        and max(v*sign)<=width+.00001 and min(abs(v))<limits['touch']):
                    if max(u)>stop+.00001:
                        tip.append(tri)
                    else:
                        moved.append(tri)
                else:
                    keep.append(tri)
            terrain[i] = keep
        if not tip or not moved:
            raise ValueError('Review terrain at extension lip')
        # An inherited terrain edge can continue beyond the walk. Clip the
        # thin strip at its last station and retain the unpainted tip.
        original = np.array(tip)
        tree = sh.STRtree(sh.polygons(original[:,:,:2]))
        poly = sh.coverage_union_all(tree.geometries)
        a = origin+d*stop
        mask = sh.Polygon([a-8*n,a+8*n,a+8*n-10*d,a-8*n-10*d])
        def height(q):
            t = original[tree.nearest(sh.Point(q))]
            axis = np.cross(t[1]-t[0],t[2]-t[0])
            return round(float(t[0,2]-axis[:2]@(q-t[0,:2])/axis[2]),6)
        for piece,output in [(poly.intersection(mask),moved),(poly.difference(mask),terrain[next(iter(terrain))])]:
            for tri in cdt(piece):
                vertices = [[*key(q),height(q)] for q in tri]
                if len(set(key(q) for q in vertices))==3:
                    output.append(vertices)
        for tri in moved:
            points = [patch.vertex(v[:2],v[2]) for v in tri]
            patch.add(side+'/lip','Concrete',points,lambda q: (q-origin)@mapping/1.5)
        if side=='left':
            moved.append(intact.tolist())
        region = sh.union_all(sh.polygons(np.array(moved)[:,:,:2]))
        stats[side] = dict(triangles=len(moved),area=region.area,
                           inherited_overlap=region.intersection(sh.Polygon(fixed)).area)
        if (abs(region.area-limits['area_m2'][side])>.00001 or
                abs(stats[side]['inherited_overlap']-limits['overlap_m2'][side])>.000002):
            raise ValueError('William lip coverage changed. Review the extension and trimmed ground.')
    terrain[matches[0]] = []
    patch.add('left/lip','Concrete',[patch.vertex(v[:2],v[2]) for v in intact],
              lambda q: (q-origin)@mapping/1.5)
    patch.report['lip_finishes'] = stats
    patch.report['lip_controls'] = limits
