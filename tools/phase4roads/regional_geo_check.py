"""Audit the complete disposable export against published triangle meshes."""
import argparse
from collections import Counter
import hashlib

from regional_geo import ROOT, WORK, read, save, np, sh, source_meshes, grade, WALKS, SCALES, SLAB_ACROSS


def border(faces):
    # Compare the full signed edge inventory, independent of triangle indexing.
    # A doubled or missing face changes the boundary or the edge multiplicity.
    flat = faces.reshape(-1,3)
    xy,indices = np.unique(np.rint(flat[:,:2]*1e8).astype(np.int64),axis=0,return_inverse=True)
    ids = indices.reshape(-1,3)
    a,b = ids.ravel(),np.roll(ids,-1,axis=1).ravel()
    keys = np.minimum(a,b)*len(xy)+np.maximum(a,b)
    unique,first,counts = np.unique(keys,return_index=True,return_counts=True)
    along = np.bincount(np.searchsorted(unique,keys),weights=np.sign(a-b))
    if max(counts)>2 or np.any(along[counts==2]) or np.any(a==b):
        raise ValueError('Non-manifold terrain')
    open_id = first[counts==1]
    directed = np.column_stack([xy[a[open_id]],xy[b[open_id]]])
    order = np.lexsort(directed.T)
    return directed[order], flat[open_id[order],2]


def walk_stats(mesh,materials,walk,segments,patches):
    """Measure transverse grade on actual panels and inspect mixed finishes."""
    edges = [e for rows in segments.values() for e in rows.get('full',[])]
    source = sh.STRtree(sh.linestrings(np.array(edges).reshape(-1,2,2)))
    middle = sh.points(walk[:,:,:2].mean(1))
    nearest = source.geometries[source.nearest(middle)]
    normal = np.cross(walk[:,1]-walk[:,0],walk[:,2]-walk[:,0])
    direction = sh.get_coordinates(middle)-sh.get_coordinates(
        sh.line_interpolate_point(nearest,sh.line_locate_point(nearest,middle)))
    direction /= np.linalg.norm(direction,axis=1)[:,None]
    cross = abs((direction*normal[:,:2]).sum(1)/normal[:,2])
    widths,steps = Counter(),Counter()
    for p in patches:
        widths[str(p['width'])] += p['length']
        steps[str(p['step'])] += p['length']
    joins = []
    if 'SiteBrick' in materials:
        faces = np.array(mesh['faces'])
        vertices = np.array(mesh['vertices'])
        inner = set(faces[materials=='Curb'].ravel().tolist())
        brick = set()
        for a,b,c in faces[materials=='SiteBrick'].tolist():
            brick.update(((a,b),(b,c),(c,a)))
        for a,b,c in faces[materials=='SiteSlab'].tolist():
            for edge in ((a,b),(b,c),(c,a)):
                if edge[::-1] not in brick:
                    continue
                u,v = edge
                if (u in inner)==(v in inner):
                    raise ValueError('Wedge across paving at '+str(vertices[u]))
                joins.append(float(np.linalg.norm(vertices[u,:2]-vertices[v,:2])))
    return dict(cross_percentiles=np.quantile(cross,[.5,.9,.99,1]).tolist(),
                walk_area_m2=normal[:,2].sum()/2,
                cross_over_10pct_m2=normal[cross>.1,2].sum()/2,
                width_m=widths,step_m=steps,finish_seams_m=joins)


def audit(row,out,protected):
    name = row['area']
    path = out/(name+'.json')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=row['sha256']:
        raise ValueError('Transfer changed '+name)
    batch = read(path)
    ground = {m['kind']:(m,v) for m,v in source_meshes(read(ROOT/row['source'])) if m['kind'] in batch}
    road = batch['road']
    old,v = ground['road']
    if old['faces']!=road['faces'] or not np.array_equal(v,road['vertices']):
        raise ValueError('Road grades changed '+name)
    if 'terrain' not in batch:
        return dict(road_faces=len(old['faces']))
    mesh = batch['terrain']
    old,v = ground['terrain']
    before = v[old['faces']]
    after = np.array(mesh['vertices'])[mesh['faces']]
    if not np.all(np.isfinite(after)):
        raise ValueError('Non-finite coordinates')
    area0 = np.linalg.det(before[:,1:,:2]-before[:,:1,:2])/2
    area1 = np.linalg.det(after[:,1:,:2]-after[:,:1,:2])/2
    delta = float(area1.sum()-area0.sum())
    if area1.min()<=0 or abs(delta)>.00001:
        raise ValueError(('Area changed or inverted',name,delta,area1.min()))
    edges,z0 = border(before)
    new_edges,z1 = border(after)
    if not np.array_equal(edges,new_edges) or abs(z1-z0).max()>.000005:
        raise ValueError('Changed external seam '+name)
    materials = np.array(mesh['material'])
    first = np.flatnonzero(materials!='Terrain')[0]
    flat = after[first:].reshape(-1,3)
    # Every new internal vertex and its partner must use the same elevation.
    _,firsts,rev = np.unique(flat[:,:2],axis=0,return_index=True,return_inverse=True)
    seam = float(abs(flat[firsts[rev.reshape(-1)],2]-flat[:,2]).max())
    if seam>.000005:
        raise ValueError('Split internal join '+name)
    tri = after[materials!='Terrain']
    if protected.query(sh.polygons(tri[:,:,:2]),predicate='intersects').size:
        raise ValueError('Walk enters protected street corridor '+name)
    norm = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    alt = norm[:,2]/np.linalg.norm(tri[:,:,:2]-np.roll(tri[:,:,:2],1,axis=1),axis=2).max(1)
    uv = np.array(mesh['uv'])[materials!='Terrain']
    uv_area = np.linalg.det(uv[:,1:]-uv[:,:1])
    if not np.all(uv_area>0):
        raise ValueError('Collapsed UVs '+name)
    paving = materials[materials!='Terrain']
    scales = np.array([[SCALES[name],SLAB_ACROSS if name=='SiteSlab' else SCALES[name]] for name in paving])
    uv_axes = np.linalg.svd(np.linalg.solve(tri[:,1:,:2]-tri[:,:1,:2],
                                          (uv[:,1:]-uv[:,:1])*scales[:,None,:]),compute_uv=False)
    if uv_axes.min()<.79 or uv_axes.max()>1.26:
        raise ValueError('Distorted paving UVs '+name)
    panels = after[np.isin(materials,list(WALKS.values()))]
    walk = grade(panels)
    gutter = grade(after[materials=='Gutter'])
    report = read(out/(name+'_report.json'))
    patches = report['patches']
    stats = walk_stats(mesh,materials,panels,read(out/(name+'_segments.json')),patches)
    if max(walk.max(),gutter.max())>.175 or grade(after[materials=='Curb']).max()>5:
        raise ValueError('Steep walk '+name)
    result = dict(**stats,terrain_faces=len(after),new_street_faces=len(tri),patches=len(patches),
                  boundary_edges=len(edges),max_external_delta_m=float(abs(z1-z0).max()),
                  max_join_delta_m=seam,area_delta_m2=delta,altitude_under_mm=int((alt<.001).sum()),
                  min_uv_area=float(uv_area.min()),min_patch_m=min(p['length'] for p in patches),
                  min_uv_scale=float(uv_axes.min()),max_uv_scale=float(uv_axes.max()),
                  max_gutter=float(gutter.max()),max_patch_seam_m=max(p['seam_error_m'] for p in patches),
                  max_cross=max(p['max_cross'] for p in patches),max_along=max(p['max_along'] for p in patches),
                  walk_grade_percentiles=np.quantile(walk,[.5,.9,.99,1]).tolist())
    print(name,result,flush=True)
    return result


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('stage',choices=('pilot','region'))
    cli.add_argument('--city-sides', action='store_true')
    cli.add_argument('--roads6', action='store_true')
    args = cli.parse_args()
    stage = args.stage
    if args.city_sides:
        WORK = ROOT/'Saved/roads5'
    if args.roads6:
        WORK = ROOT/'Saved/roads6'
    root = WORK/'geo'/stage
    plan = read(WORK/'plan'/(stage+'.json'))
    protected = sh.STRtree([sh.LineString(link['xy']).buffer(link['width']/2+2)
                            for link in plan['links'].values() if link['reason'].startswith('Market Square')])
    entries = read(root/'manifest.json')
    if sorted(r['area'] for r in entries)!=sorted(plan['areas']):
        raise ValueError('Incomplete export')
    reports = {r['area']:audit(r,root,protected) for r in entries}
    save(root/'audit.json',reports)
