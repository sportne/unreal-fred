"""Incremental pavement additions. Only retriangulate retained earth, never old walks."""
from collections import Counter
import hashlib
import math
import shutil

from regional_geo import (ROOT, Terrain, Hold, WIDTH, NARROW, source_meshes, edge_map,
                          sidewalk_hold, style_of, read, save, np, sh, finish_paving)


def chains(mapping):
    if not mapping:
        return []
    return sh.get_parts(sh.line_merge(sh.MultiLineString(list(mapping)),directed=True))


def cap(root,neighbors):
    """Follow an old apron back from the roadway, retaining its triangle splits."""
    points = [root]
    marks = [0]
    for target in (.30,.335,.48,None):
        for _ in range(64):
            v = neighbors.get(points[-1])
            if v is None:
                raise Hold('missing return')
            d = math.dist(v,root)
            points.append(v)
            if (target and abs(d-target)<.00001) or (
                    not target and min(abs(d-k) for k in (NARROW,WIDTH))<.00001):
                marks.append(len(points)-1)
                break
            if d>(target or WIDTH)+.00001:
                raise Hold('irregular return')
        else:
            raise Hold('irregular return')
    return points,marks


def bands(path,previous,following):
    a,ai = cap(path.coords[0],previous)
    b,bi = cap(path.coords[-1],following)
    width = min(math.dist(a[0],a[-1]), math.dist(b[0],b[-1]))
    width = WIDTH if width>2 else NARROW
    inner = list(path.coords)
    pieces = []
    for j,(offset,mat) in enumerate(((.3,'Gutter'),(.48,'Curb'),(width,'SiteSlab'))):
        lo,hi = ((0,1),(1,3),(3,4))[j]
        outer = sh.offset_curve(path.simplify(.002),offset,quad_segs=4)
        if outer.geom_type!='LineString' or outer.is_empty:
            raise Hold('pinched corner')
        pts = list(sh.segmentize(outer,1.25).coords)
        pts[0],pts[-1] = a[ai[hi]],b[bi[hi]]
        poly = sh.Polygon(inner+b[bi[lo]+1:bi[hi]]+pts[::-1]+a[ai[lo]+1:ai[hi]][::-1])
        if not poly.is_valid or poly.area<1e-5:
            raise Hold('pinched corner')
        pieces.append((mat,poly))
        inner = pts
    ends = [sh.LineString(p[idx[3]:]) for p,idx in ((a,ai),(b,bi))]
    clear = pieces[-1][1].buffer(-.36)
    if not any(all(part.distance(end)<=.38 for end in ends)
               for part in sh.get_parts(clear) if not part.is_empty):
        raise Hold('narrow throat')
    return width,pieces


def rounded(pt):
    return (round(pt[0],8),round(pt[1],8))


def process(terrain,old,links,owners,road):
    border = edge_map(terrain.old)
    heights = {rounded(v):v[2] for i,j in border.values() for v in terrain.old[i,[j,(j+1)%3]]}
    following = {rounded(terrain.old[i,j]):rounded(terrain.old[i,(j+1)%3]) for i,j in border.values()}
    previous = {b:a for a,b in following.items()}
    terrain.heights.update(heights)
    faces = np.asarray(road['vertices'])[road['faces']]
    adjacent = edge_map(faces)
    starts = {a for a,b in old}
    ends = {b for a,b in old}
    missing = {}
    extra = {}
    held = {}
    for pair,k in owners.items():
        if pair in old or links[k]['treatment']!='full':
            continue
        hold = sidewalk_hold(k,links[k],pair)
        a,b = map(rounded,pair)
        if following.get(a)!=b:
            hold = hold or 'edge unavailable'
        if not hold:
            edge = tuple(tuple(v) for v in np.rint(np.array(pair[::-1])*1000).astype(int))
            i,j = adjacent[edge]
            xyz = np.array([(*a,heights[a]),(*b,heights[b])])
            if abs(xyz-faces[i,[(j+1)%3,j]]).max()>=.0003:
                hold = 'road grade mismatch'
        if not hold:
            path = sh.LineString(pair)
            near = terrain.buildings.query(path,predicate='dwithin',distance=WIDTH+.03)
            if len(near):
                if sh.distance(path,terrain.buildings.geometries[near]).min()<NARROW+.03:
                    hold = 'near building edge'
                else:
                    terrain.widths[a,b]=NARROW
        if hold:
            held[pair] = hold
        if links[k].get('outer_side'):
            if not hold:
                extra[pair] = k
        else:
            missing[pair] = k
        terrain.styles[pair] = style_of(links[k],pair)
        if not hold:
            terrain.heights[pair[0]],terrain.heights[pair[1]]=heights[a],heights[b]
    log = []
    for line in chains(missing):
        if line.is_ring or line.length>10 or line.coords[0] not in ends or line.coords[-1] not in starts:
            continue
        pairs = list(zip(line.coords,line.coords[1:]))
        row = dict(xy=line.interpolate(.5,normalized=True).coords[0], length_m=line.length,
                   edges=[(*a,*b) for a,b in pairs])
        log.append(row)
        try:
            for pair in pairs:
                if pair in held:
                    raise Hold(held[pair])
            path = sh.LineString([rounded(p) for p in line.coords])
            width,parts = bands(path,previous,following)
            if parts[-1][1].area < .8*line.length:
                raise Hold('pinched corner')
            terrain.build(path,width,pairs,parts)
        except (Hold,sh.errors.GEOSException,np.linalg.LinAlgError) as err:
            row['reason'] = err.args[0] if isinstance(err,Hold) else 'overlay error'
        else:
            terrain.full.update(pairs)
            row['reason']='filled'
    for line in sorted(chains(extra),key=lambda l:-l.length):
        remap={(rounded(a),rounded(b)):(a,b) for a,b in zip(line.coords,line.coords[1:])}
        for pair,original in remap.items():
            terrain.styles[pair]=terrain.styles[original]
        terrain.try_chain([rounded(p) for p in line.coords])
        accepted = [original for pair,original in remap.items() if pair in terrain.full]
        terrain.full.difference_update(remap)
        terrain.full.update(accepted)
    return log,extra


def add_walks(area,spec,links,out,stage):
    base = ROOT/'Saved/roads5/geo'/stage
    source = ROOT/spec['input']
    if hashlib.sha256(source.read_bytes()).hexdigest()!=spec['sha256']:
        raise ValueError('Changed source '+area)
    original = read(base/(area+'_report.json'))
    if original['source']!=spec['input'] or hashlib.sha256((base/(area+'.json')).read_bytes()).hexdigest()!=original['sha256']:
        raise ValueError('Stale prior geometry '+area)
    def retain():
        for suffix in ('.json','_report.json','_segments.json','_styles.json'):
            shutil.copyfile(base/(area+suffix),out/(area+suffix))
        original.pop('patches')
        return original
    if 'terrain' not in original['faces']:
        return retain()
    print('Adding',area,flush=True)
    buildings=[]
    for mesh,verts in source_meshes(read(source)):
        if mesh['kind'].startswith('building'):
            polys = sh.polygons(verts[mesh['faces']][:,:,:2])
            buildings.extend(polys[sh.area(polys)>1e-5])
    for link in links.values():
        if link['reason'].startswith('Market Square'):
            buildings.append(sh.LineString(link['xy']).buffer(link['width']/2+2))
    payload = read(base/(area+'.json'))
    mesh = payload['terrain']
    bare = np.array(mesh['material'])=='Terrain'
    faces = np.asarray(mesh['faces'])
    verts = np.array(mesh['vertices'])
    # Match the existing trim precision before overlay. A millimetre x scene
    # offset can otherwise differ by ~1e-13 m from the same retained return.
    working = verts.copy()
    working[:,:2] = working[:,:2].round(8)
    terrain = Terrain((dict(kind='terrain',faces=faces[bare].tolist()),working),buildings)
    terrain.out['vertices'] = mesh['vertices']
    segments = read(base/(area+'_segments.json'))
    styles = read(base/(area+'_styles.json'))
    old = set()
    owners={}
    for k,row in segments.items():
        for name,edges in row.items():
            for e in edges:
                pair=tuple(e[:2]),tuple(e[2:])
                owners[pair]=k
                if name=='full':
                    old.add(pair)
    log,extra = process(terrain,old,links,owners,payload['road'])
    save(out/(area+'_gaps.json'),log)
    print(area,Counter(g['reason'] for g in log),len(terrain.full),'new edges',flush=True)
    if not terrain.patches:
        return retain()
    for k,row in segments.items():
        if 'asphalt' not in row:continue
        pending=[]
        for e in row['asphalt']:
            pair=tuple(e[:2]),tuple(e[2:])
            if pair in terrain.full:
                row.setdefault('full',[]).append(e)
                styles.setdefault(k,{}).setdefault(terrain.styles[pair],[]).append(e)
            else:
                pending.append(e)
        row['asphalt']=pending
    improved = terrain.finish()
    finish_paving(improved)
    for field in ('faces','material','uv'):
        improved[field].extend(mesh[field][i] for i in np.flatnonzero(~bare))
    payload['terrain']=improved
    save(out/(area+'_styles.json'),styles)
    save(out/(area+'_segments.json'),segments)
    original['sha256']=save(out/(area+'.json'),payload)
    original['faces']['terrain']=Counter(improved['material'])
    original['full_m']+=sum(p['length'] for p in terrain.patches)
    original['candidate_m']+=sum(math.dist(a,b) for a,b in extra)
    original['holds']=Counter(original['holds'])+terrain.holds
    original['patches'].extend(terrain.patches)
    save(out/(area+'_report.json'),original)
    original.pop('patches')
    return original
