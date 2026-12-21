"""Recheck the locked transfer against the actual vector drives, even between samples."""
from landscape2_tree import (OUT,GROUND,ROADS,ROOT,ground,read,save,digest,np,sh,triangles,hard_edges,
                             clearance,rotation,obstacles,verify_edges)


def precise(row,inputs):
    # Whole lower hulls fill empty space between sprays. For flagged cases
    # test every actual face whose projection is within the same 22 cm margin.
    name=row['mesh'][8:]
    m=read(ROOT/f'Saved/phase4a1/transfer/{name}.json')['meshes'][0]
    v=np.asarray(m['vertices'])*row['scale']
    v[:,:2]=v[:,:2]@rotation(row['yaw_deg'])+[row['x'],row['y']]
    v[:,2]+=row['z']-row['sink_m']
    f=v[m['faces']]
    projected=sh.convex_hull(sh.polygons(f[:,:,:2]))
    i,j=inputs[0].query(projected,predicate='dwithin',distance=.22)
    gap=f[i,:,2].min(1)-inputs[1][j]+3.4
    return round(float(np.min(gap,initial=100.)),6)


def check():
    d,prev=ground()
    rows=read(OUT/'placements.json')['placements']
    # Negative regression. A subsequent run of ground.py restores the initial C2 mask.
    stale=d.copy()
    stale['hardscape']=d['initial_class_id']==4
    try:
        verify_edges(stale)
    except AssertionError:
        pass
    else:
        raise AssertionError('The original mask should fail validation')
    report={}
    for area in ('C2','C1'):
        poly=hard_edges(area)
        hard=sh.get_parts(poly)
        tri=read(ROADS/f'geo/region/{area}.json')['terrain']
        soil=triangles(tri)[np.array(tri['material'])=='Terrain']
        s=sh.polygons(soil[:,:,:2])
        i,j=sh.STRtree(s).query(hard,predicate='intersects')
        parts=sh.intersection(hard[i],s[j])
        def heights(p,tri):
            pts,ix=sh.get_coordinates(p,return_index=True)
            a,b,c=tri[ix].transpose(1,0,2)
            n=np.cross(b-a,c-a)
            z=a[:,2]-(n[:,:2]*(pts-a[:,:2])).sum(1)/n[:,2]
            upper=np.full(len(p),-np.inf)
            np.maximum.at(upper,ix,z)
            return upper
        top=heights(parts,soil[j])
        inputs=(sh.STRtree(parts),top+3.4,np.full(len(parts),'drive'),None)
        failed=[]
        refined={}
        margins=[]
        for r in rows:
            if r['area']!=area:continue
            distance=sh.distance(poly,sh.Point(r['x'],r['y']))
            margins.append(distance-r['trunk_m'])
            if clearance(r,obstacles(r,inputs),True) is None:
                refined[r['id']]=precise(r,inputs)
            if distance < 1.5-1e-6 or refined.get(r['id'],100.)<3.4:
                failed.append((r['id'],round(float(distance),3)))
        report[area]=dict(failed=failed,refined_face_clearance_m=refined,checked=len(margins),min_trunk_margin_m=round(float(min(margins)),4))
    report.update(controls=digest(GROUND/'decisions.json'),ground=digest(GROUND/'ground.npz'),
                  placements=digest(OUT/'placements.json'),old_mask_rejected=True)
    print(report)
    save(OUT/'vector_check.json',report)
    assert not report['C2']['failed'] and not report['C1']['failed']


if __name__=='__main__':
    check()
