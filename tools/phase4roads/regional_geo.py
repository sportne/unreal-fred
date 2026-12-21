"""Build trial roads in a copy of published C1/C2/C3 ground. Coordinates in metres."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import hashlib
import time

from geometry import ROOT, read, save, np, sh

WORK = ROOT/'Saved/roads4'
# Estimates. The gutter uses the first part of the verge to preserve all road elevations.
WIDTH = 2.25
BANDS = ((.30, 'Gutter'), (.335, 'Curb'), (.48, 'Curb'), (WIDTH, 'SiteSlab'))
STEP = .09
NARROW = 1.70  # 1.22 m clear of the gutter and coping
WALKS = {'concrete':'SiteSlab','brick':'SiteBrick'}
SCALES = {'SiteSlab':4.5, 'SiteBrick':2.4, 'Gutter':2., 'Curb':1.5}
SLAB_ACROSS = 3.5  # Phase 3M frontages.slab_uv has rectangular repeats.
BASE_UV = [[0, 1], [1, 1], [0, 0]]


def source_meshes(data):
    origin = {i['mesh']:i['position'] for i in data['instances']}
    for mesh in data['meshes']:
        if mesh['kind'] in ('road', 'terrain', 'building', 'building_provisional'):
            yield mesh, np.array(mesh['vertices']) + origin[mesh['name']]


def edge_map(faces):
    # Road and terrain have independent Blender origins. Use the pre-export
    # millimetre grid for matching only. Keep original vertex positions.
    left = {}
    for i, (a, b, c) in enumerate(np.rint(faces[:, :, :2]*1000).astype(int).tolist()):
        a,b,c = tuple(a),tuple(b),tuple(c)
        for j, edge in enumerate(((a,b),(b,c),(c,a))):
            if left.pop(edge[::-1], None) is None:
                left[edge] = (i,j)
    return left


def output(mesh, vertices):
    n = len(mesh['faces'])
    return dict(vertices=vertices.tolist(), faces=mesh['faces'].copy(),
                material=[mesh['kind'].title()]*n, uv=[BASE_UV]*n)


def grade(tris):
    normals = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    return np.linalg.norm(normals[:,:2],axis=1)/np.maximum(normals[:,2],1e-15)


def cdt(polys):
    parts = sh.get_parts(sh.constrained_delaunay_triangles(polys))
    return sh.get_coordinates(sh.orient_polygons(parts)).reshape(-1,4,2)[:,:3]


def strip(a,b,closed):
    if closed:
        return sh.Polygon(a,[b]) if sh.is_ccw(a) else sh.Polygon(b,[a])
    return sh.Polygon(list(a.coords)+list(b.coords)[::-1])


class Hold(Exception):
    pass


def outlines(path,width):
    closed = path.is_ring
    core = path.simplify(.006)
    if not core.is_simple:
        raise Hold('crossing')
    turn = -1 if closed and sh.is_ccw(core) else 1
    previous = path
    for d,material in BANDS:
        if d==WIDTH:
            d = width
        if closed:
            inset = sh.Polygon(core).buffer(turn*d,quad_segs=4)
            if inset.geom_type!='Polygon' or inset.is_empty or inset.interiors:
                raise Hold('tight corner')
            edge = sh.orient_polygons(inset,exterior_cw=not sh.is_ccw(core)).exterior
        else:
            edge = sh.offset_curve(core,d,quad_segs=4)
            if edge.geom_type!='LineString' or edge.is_empty:
                raise Hold('split offset')
        edge = sh.segmentize(edge,1.25)
        band = strip(previous,edge,closed)
        if not band.is_valid or abs(edge.length-core.length)>max(18,core.length*.35):
            raise Hold('invalid offset')
        yield material,band
        previous = edge


def side_of(link,pair):
    line = sh.LineString(link['xy'])
    middle = np.mean(pair,axis=0)
    station = line.project(sh.Point(middle))
    a = np.array(line.interpolate(max(0,station-.01)).coords[0])
    b = np.array(line.interpolate(station+.01).coords[0])
    return 'left' if np.linalg.det([b-a,middle-a])>0 else 'right'


def style_of(link,pair):
    if not link.get('side_styles'):
        return link['style']
    return link['side_styles'].get(side_of(link,pair),link['style'])


def sidewalk_hold(rcl,link,pair):
    policy = link.get('side_policy')
    if policy is None:
        return
    # Local collision in the installed level. The neighboring building is in a
    # different publication and the per-area footprint test cannot see it.
    if rcl == '736947' and sh.LineString(pair).distance(sh.Point(-502.6,-324.1)) <= WIDTH+.12:
        return 'Day Street building contact'
    if link.get('outer_side'):
        from regional_plan import divided_hold
        return divided_hold(link,pair)
    if 'retain asphalt' in policy.values() and policy[side_of(link,pair)] == 'retain asphalt':
        return 'retain asphalt'


def unmatched(tris):
    counts = Counter()
    for a,b,c in tris.tolist():
        a,b,c = tuple(a),tuple(b),tuple(c)
        counts.update([(a,b),(b,c),(c,a)])
    if max(counts.values())!=1:
        raise Hold('duplicate edge')
    return {e for e in counts if not counts[e[::-1]]}


def seam_heights(before,after):
    old = {tuple(v[:2]):v[2] for v in before.reshape(-1,3).tolist()}
    boundary = unmatched(after[:,:,:2])
    if boundary!=unmatched(before[:,:,:2].round(8)):
        raise Hold('trim seam')
    perimeter = {a for a,b in boundary}
    reference = {tuple(np.round(k,8)):v for k,v in old.items()}
    error = max((abs(v[2]-reference[tuple(v[:2])]) for v in after.reshape(-1,3).tolist()
                 if tuple(v[:2]) in perimeter),default=0.)
    if error>.000005:
        raise Hold('height seam')
    return error


class Terrain:
    def __init__(self, terrain, buildings):
        mesh,verts = terrain
        self.out = output(mesh,verts)
        self.old = verts[mesh['faces']]
        self.polys = sh.polygons(self.old[:,:,:2])
        self.tree = sh.STRtree(self.polys)
        self.buildings = sh.STRtree(buildings)
        self.used = {}
        self.holds = Counter()
        self.patches = []
        self.full = set()
        self.result = []
        self.cuts = []
        self.styles = {}
        self.heights = {}
        self.widths = {}

    def try_chain(self,points):
        if len(points)<2:
            return
        path = sh.LineString(points)
        if path.length<6:
            self.holds['short']+=1
            return
        pairs = list(zip(points,points[1:]))
        width = min(self.widths.get(pair,WIDTH) for pair in pairs)
        try:
            self.build(path,width,pairs)
        except (Hold,sh.errors.GEOSException,np.linalg.LinAlgError) as err:
            reason = err.args[0] if isinstance(err, Hold) else 'overlay error'
            if width==WIDTH and reason in ('steep','building','invalid offset','shared trim'):
                try:
                    self.build(path,NARROW,pairs)
                except (Hold,sh.errors.GEOSException,np.linalg.LinAlgError):
                    pass
                else:
                    self.full.update(pairs)
                    return
            self.holds[reason]+=1
            if len(points)<=2:
                return
            # Excise only the failing edge. Preserve both neighbouring runs,
            # including the part that crosses the arbitrary origin of a loop.
            i = len(pairs)//2
            if isinstance(err, Hold) and len(err.args)>1:
                i = int(np.argmin(sh.distance(sh.linestrings(pairs),sh.Point(err.args[1]))))
            if path.is_ring:
                self.try_chain(points[i+1:]+points[1:i+1])
            else:
                self.try_chain(points[:i+1])
                self.try_chain(points[i+1:])
            return
        self.full.update(pairs)

    def build(self,path,width,pairs,connector=None):
        bands = list(outlines(path,width)) if connector is None else connector
        patch = sh.coverage_union_all([poly for mat,poly in bands])
        if not patch.is_valid or patch.geom_type!='Polygon':
            raise Hold('overlapping strips')
        hits = self.buildings.query(patch,predicate='intersects')
        if len(hits):
            raise Hold('building',self.buildings.geometries[hits[0]].intersection(patch).representative_point().coords[0])
        indices = self.tree.query(patch,predicate='intersects')
        ids = indices[sh.area(sh.intersection(self.polys[indices],patch))>1e-12]
        if not len(ids):
            raise Hold('outside terrain')
        for k in {k for i in ids for k in self.used.get(i,())}:
            if patch.intersects(self.cuts[k]):
                raise Hold('shared trim',patch.intersection(self.cuts[k]).representative_point().coords[0])
        old = self.polys[ids]
        if abs(sh.area(sh.intersection(old,patch)).sum()-patch.area)>1e-7:
            missing = sh.difference(patch,sh.coverage_union_all(old))
            if not missing.is_empty:
                raise Hold('outside terrain',missing.representative_point().coords[0])
            raise Hold('outside terrain')
        rest = cdt(sh.difference(old,patch))
        parts = [rest]
        names = ['Terrain']*len(rest)
        for mat,band in bands:
            # Intersect then merge so the outer edge follows every change of
            # terrain triangle. The narrow strips have no diagonal cut slivers.
            cuts = sh.intersection(old,band)
            if connector is not None:
                # Endcaps follow old triangle seams. A crossing triangle can
                # intersect the band as a polygon plus a dangling line.
                cuts = sh.get_parts(cuts)
            surface = sh.coverage_union_all(cuts[sh.area(cuts)>1e-12])
            if not surface.is_valid:
                raise Hold('invalid strip')
            tri = cdt(surface)
            names.extend([mat]*len(tri))
            parts.append(tri)
        tris = np.concatenate(parts).round(8)
        points,back = np.unique(tris.reshape(-1,2),return_inverse=True,axis=0)
        back = back.reshape(-1)
        pts = sh.points(points)
        nearest = self.tree.nearest(pts)
        f = self.old[nearest]
        n = np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        z = f[:,0,2] - (n[:,:2]*(points-f[:,0,:2])).sum(1)/n[:,2]
        s = sh.line_locate_point(path,pts)
        d = sh.distance(path,pts)
        fade = np.ones_like(d) if path.is_ring else np.minimum(1,np.minimum(s,path.length-s)/3.)
        # Low returns at changes in street direction, with 2 m transitions.
        xy = sh.get_coordinates(path.simplify(.05))
        delta = np.diff(xy,axis=0)
        delta /= np.linalg.norm(delta,axis=1)[:,None]
        dots = (delta*np.roll(delta,1,axis=0)).sum(1)
        if not path.is_ring:
            dots[0]=1
        for corner in xy[:-1][dots<.80]:
            fade = np.minimum(fade,np.clip((np.linalg.norm(points-corner,axis=1)-1.3)/2,0,1))
        station = np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(path.coords),axis=0),axis=1))]
        road_z = np.interp(s,station,[self.heights[p] for p in path.coords])
        # Follow the installed carriageway at the gutter. Preserve the old
        # ground on every cut edge. Prefer the standard 9 cm curb.
        gutter = d < .3175
        fixed = np.unique(back[:3*len(rest)])
        mats = np.array(names,dtype='U12')
        slab = mats=='SiteSlab'
        paving = slab | (mats=='Gutter')
        best = None
        for step in ((STEP,.035,.135,0.) if connector is None else (0.,)):
            target = np.where(gutter,road_z-np.minimum(d/.30,1)*.006,road_z+step)
            # A return through a corner stays at road height. Blend towards
            # the substrate only at a physical end, where the trim is fixed.
            end = np.ones_like(d) if path.is_ring else np.minimum(1,np.minimum(s,path.length-s)/3.)
            fit = z+(road_z-z)*end+(target-road_z)*fade
            fit[d<.00001] = z[d<.00001]
            fit[fixed] = z[fixed]
            if connector is not None:
                # Both retained walk ends already taper into the surveyed substrate.
                # Stay flush with every subdivision on these two exposed boundaries.
                fit = z
            world = np.column_stack([points,fit]).round(8)[back].reshape(-1,3,3)
            grades = grade(world)
            bad = np.where(paving,grades/.175,np.where(mats=='Curb',grades/5,0))
            if bad.max()<=1:
                break
            if best is None or (bad>1).sum()<best[0]:
                issues = np.where(bad>1)[0]
                positions = s[back.reshape(-1,3)[issues]].mean(axis=1)
                best = (len(issues),issues[np.argsort(positions)[len(issues)//2]])
        else:
            raise Hold('steep',tris[best[1]].mean(axis=0))
        walk = grades[slab]
        if not np.all(np.isfinite(world)):
            raise Hold('nonfinite')
        error = seam_heights(self.old[ids],world)
        uv = np.stack((s,d),axis=1)[back].reshape(-1,3,2)
        if path.is_ring:
            wrap = np.ptp(uv[:,:,0],axis=1)>path.length/2
            uv[:,:,0] += path.length*(wrap[:,None] & (uv[:,:,0]<path.length/2))
        foot = world[slab]
        middle = foot[:,:,:2].mean(axis=1)
        proj = sh.line_locate_point(path,sh.points(middle))
        styles = np.array([self.styles[pair] for pair in pairs])
        panel = np.searchsorted(station[1:-1],proj)
        mats[slab] = [WALKS[st] for st in styles[panel]]
        names = mats.tolist()
        uv[slab,:,1] -= .48
        for mat,scale in SCALES.items():
            if not (mats==mat).any():
                continue
            uv[mats==mat] /= scale
            # Points inside a corner can share a station. Use metric plan
            # projection on those panels instead of a collapsed texture.
            select = np.where(mats==mat)[0]
            transform = np.linalg.solve(tris[select,1:]-tris[select,:1],
                                        (uv[select,1:]-uv[select,:1])*scale)
            axes = np.linalg.svd(transform,compute_uv=False)
            invalid = select[(np.linalg.det(transform)<=0)|(axes[:,0]>1.25)|(axes[:,1]<.8)]
            uv[invalid] = tris[invalid]/scale
        uv[:len(rest)] = BASE_UV
        uv = uv.round(9)
        if np.any(np.linalg.det(uv[len(rest):,1:]-uv[len(rest):,:1])<=0):
            raise Hold('collapsed UV')
        self.result.append((world[len(rest):],names[len(rest):],uv[len(rest):]))
        for i in ids:
            self.used.setdefault(i,[]).append(len(self.cuts))
        self.cuts.append(patch)
        direction = middle-sh.get_coordinates(sh.line_interpolate_point(path,proj))
        direction /= np.linalg.norm(direction,axis=1)[:,None]
        normals = np.cross(foot[:,1]-foot[:,0],foot[:,2]-foot[:,0])
        gradient = -normals[:,:2]/normals[:,2:]
        cross = abs((direction*gradient).sum(axis=1))
        along = abs((direction[:,::-1]*[-1,1]*gradient).sum(axis=1))
        self.patches.append(dict(length=path.length,area=patch.area,triangles=len(tris),old=len(ids),
                                 width=width, step=step, styles=sorted(set(styles)),
                                 start=path.coords[0],end=path.coords[-1],seam_error_m=error,
                                 max_cross=float(cross.max()),max_along=float(along.max()),
                                 max_walk=float(walk.max()),ramp_vertices=int((fade<.5).sum())))

    def finish(self):
        out = self.out
        for k in ('faces','material','uv'):
            out[k] = [row for j,row in enumerate(out[k]) if j not in self.used]
        ids = list(self.used)
        trims = self.polys[ids].copy()
        for j in range(max(map(len,self.used.values()))):
            ix = [k for k,i in enumerate(ids) if len(self.used[i])>j]
            trims[ix] = sh.difference(trims[ix],[self.cuts[self.used[ids[k]][j]] for k in ix])
        rest = cdt(trims).round(8)
        old = self.old[ids]
        combined = np.concatenate([rest]+[x[0][:,:,:2] for x in self.result])
        if unmatched(combined)!=unmatched(old[:,:,:2].round(8)):
            raise ValueError('Incomplete terrain seams')
        points = rest.reshape(-1,2)
        f = self.old[self.tree.nearest(sh.points(points))]
        n = np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        z = f[:,0,2] - (n[:,:2]*(points-f[:,0,:2])).sum(1)/n[:,2]
        world = np.column_stack([points,z]).reshape(-1,3,3).round(8)
        self.result.append((world,['Terrain']*len(world),np.tile(BASE_UV,(len(world),1,1))))
        for world,names,uv in self.result:
            start = len(out['vertices'])
            vertices,indices = np.unique(world.reshape(-1,3),return_inverse=True,axis=0)
            out['vertices'].extend(vertices.tolist())
            out['faces'].extend((indices.reshape(-1,3)+start).tolist())
            out['material'].extend(names)
            out['uv'].extend(uv.tolist())
        return out


def align_transitions(mesh):
    """At style changes, keep one finish across each corner fan.

    The constrained triangulation uses only boundary vertices. A divider
    between two coping points makes a triangular wedge in the paving. Give
    the faces on both sides one finish, leaving only curb-to-back seams.
    """
    if 'SiteBrick' not in mesh['material']:
        return
    faces = np.array(mesh['faces'])
    mats = np.array(mesh['material'])
    verts = np.array(mesh['vertices'])[:,:2]
    inner = set(faces[mats=='Curb'].ravel().tolist())
    groups = defaultdict(set)
    seen = {}
    for i in np.flatnonzero(np.isin(mats,list(WALKS.values()))):
        a,b,c = faces[i].tolist()
        for u,v in ((a,b),(b,c),(c,a)):
            if (u in inner)!=(v in inner):
                continue
            other = seen.pop((v,u),None)
            if other is None:
                seen[u,v] = i
            else:
                groups[i].add(other)
                groups[other].add(i)
    while groups:
        first = next(iter(groups))
        cluster = set()
        stack = [first]
        while stack:
            i = stack.pop()
            cluster.add(i)
            stack.extend(groups.pop(i,set())-cluster)
        if len({mats[i] for i in cluster})==1:
            continue
        totals = Counter()
        for i in sorted(cluster):
            a,b,c = verts[faces[i]]
            totals[mats[i]] += abs(np.linalg.det([b-a,c-a]))
        chosen = totals.most_common(1)[0][0]
        for i in cluster:
            if mats[i]!=chosen:
                mesh['material'][i] = str(chosen)
                ratio = SCALES[mats[i]]/SCALES[chosen]
                mesh['uv'][i] = (np.array(mesh['uv'][i])*ratio).tolist()


def finish_paving(mesh):
    align_transitions(mesh)
    # Convert from square working UVs after assigning corner fans, so any
    # change of material gets the same physical repeat as the rest of the run.
    for name,uv in zip(mesh['material'],mesh['uv']):
        if name=='SiteSlab':
            for point in uv:
                point[1] *= SCALES['SiteSlab']/SLAB_ACROSS


def build(area,spec,links,out):
    print('Starting',area,flush=True)
    src = ROOT/spec['input']
    if hashlib.sha256(src.read_bytes()).hexdigest()!=spec['sha256']:
        raise ValueError('Changed source '+area)
    buildings = []
    ground = {}
    for mesh,verts in source_meshes(read(src)):
        if mesh['kind'].startswith('building'):
            polys = sh.polygons(verts[mesh['faces']][:,:,:2])
            buildings.extend(polys[sh.area(polys)>1e-5])
        else:
            ground[mesh['kind']] = mesh,verts
    road,vertices = ground['road']
    packet = output(road,vertices)
    r = vertices[road['faces']]
    owner = {}
    for obj in road['objects']:
        rcl = obj.get('origin_id',obj['id']).split(':')[1]
        if links[rcl]['treatment']=='original':
            continue
        if obj.get('bridge') or obj.get('elevated_faces_at_end') or obj.get('grade_deck'):
            raise ValueError('Deck '+rcl)
        for part in obj['parts']:
            for i in range(part['start'],part['start']+part['count']):
                owner[i] = rcl
                packet['material'][i] = 'Asphalt'
                packet['uv'][i] = (r[i,:,:2]/4).round(6).tolist()
    if not owner:
        return None
    result = {'road':packet}
    shared = {}
    candidates = {}
    terrain = None
    if 'terrain' in ground and any(links[i]['treatment']=='full' for i in spec['ids']):
        # Hold a generous corridor around the fixed perimeter and its approaches,
        # including continuations that are separate from the published road mesh.
        for link in links.values():
            if link['reason'].startswith('Market Square'):
                buildings.append(sh.LineString(link['xy']).buffer(link['width']/2+2))
        terrain = Terrain(ground['terrain'],buildings)
        edge = edge_map(r)
        for key,(i,j) in edge_map(terrain.old).items():
            other = edge.get(key[::-1])
            if not other or other[0] not in owner:
                continue
            rcl = owner[other[0]]
            a,b = terrain.old[i,[j,(j+1)%3]]
            u,v = r[other[0],[other[1],(other[1]+1)%3]]
            pair = tuple(a[:2]),tuple(b[:2])
            shared[pair] = rcl
            if links[rcl]['treatment']=='full' and max(abs(a-v).max(),abs(b-u).max())<.0003:
                hold = sidewalk_hold(rcl,links[rcl],pair)
                if hold:
                    terrain.holds[hold] += 1
                    continue
                candidates[pair] = rcl
                terrain.heights[pair[0]],terrain.heights[pair[1]] = a[2],b[2]
                terrain.styles[pair] = style_of(links[rcl],pair)
        if candidates:
            pairs = list(candidates)
            paths = sh.linestrings(pairs)
            near,bldg = terrain.buildings.query(paths,predicate='dwithin',distance=WIDTH+.03)
            for i,dist in zip(near,sh.distance(paths[near],terrain.buildings.geometries[bldg])):
                if dist<NARROW+.03 and pairs[i] in candidates:
                    candidates.pop(pairs[i])
                    terrain.holds['near building edge']+=1
                elif dist>=NARROW+.03:
                    terrain.widths[pairs[i]] = NARROW
        if candidates:
            lines = sh.line_merge(sh.MultiLineString(list(candidates)),directed=True)
            for line in sorted(sh.get_parts(lines),key=lambda x:-x.length):
                terrain.try_chain(list(line.coords))
        if terrain.patches:
            result['terrain'] = terrain.finish()
            finish_paving(result['terrain'])
    coverage = defaultdict(lambda:defaultdict(list))
    styles = defaultdict(lambda:defaultdict(list))
    for pair,rcl in shared.items():
        treatment = 'full' if terrain and pair in terrain.full else 'asphalt'
        coverage[rcl][treatment].append([*pair[0],*pair[1]])
        if treatment=='full':
            styles[rcl][terrain.styles[pair]].append([*pair[0],*pair[1]])
    save(out/(area+'_styles.json'),styles)
    save(out/(area+'_segments.json'),coverage)
    digest = save(out/(area+'.json'),result)
    patches = terrain.patches if terrain else []
    holds = terrain.holds if terrain else {}
    summary = dict(area=area,source=spec['input'],meshes=[ground[k][0]['name'] for k in result],
                   candidate_m=sum(sh.length(sh.linestrings(list(candidates)))) if candidates else 0.,
                   full_m=sum(p['length'] for p in patches), holds=holds,
                   faces={k:Counter(v['material']) for k,v in result.items()},sha256=digest)
    save(out/(area+'_report.json'),dict(**summary,patches=patches))
    print(area,summary['faces'],round(summary['full_m']),round(summary['candidate_m']),holds,flush=True)
    return summary


def main(stage,label=None,workers=1):
    plan = read(WORK/'plan'/(stage+'.json'))
    if WORK.name in ('roads5','roads6'):
        from regional_plan import evidence
        rows, digest = evidence(WORK/'plan', plan['links'], plan['sources'])
        if digest != plan['side_sha256']:
            raise ValueError('Side facts changed, repeat planning')
        for i,row in rows.items():
            link = plan['links'][i]
            if link['evidence'] != row or (link['treatment']=='full' and link['side_policy'].keys()!=row.keys()):
                raise ValueError(('Stale side policy',i))
    out = WORK/'geo'/(label or stage)
    out.mkdir(parents=True,exist_ok=True)
    start = time.monotonic()
    links = plan['links']
    areas = sorted(plan['areas'].items(),
                   key=lambda x:-sum(links[k]['treatment']=='full' for k in x[1]['ids']))
    task = build
    if WORK.name=='roads6':
        from regional_gap import add_walks
        from functools import partial
        task = partial(add_walks,stage=stage)
    if workers>1:
        with ProcessPoolExecutor(workers) as pool:
            futures = [pool.submit(task,k,v,links,out) for k,v in areas]
            manifest = [f.result() for f in futures]
    else:
        manifest = [task(k,v,links,out) for k,v in areas]
    manifest = sorted(filter(None,manifest),key=lambda x:x['area'])
    save(out/'manifest.json',manifest)
    print('Seconds',round(time.monotonic()-start,2))


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',choices=['pilot','region'])
    cli.add_argument('--label')
    cli.add_argument('--workers',type=int,default=1)
    cli.add_argument('--city-sides', action='store_true')
    cli.add_argument('--roads6', action='store_true')
    args = cli.parse_args()
    if args.city_sides:
        WORK = ROOT/'Saved/roads5'
    if args.roads6:
        WORK = ROOT/'Saved/roads6'
    main(args.stage,args.label,args.workers)


