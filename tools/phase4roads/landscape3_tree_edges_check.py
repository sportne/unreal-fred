"""Recheck the locked transfer against the actual vector drives, even between samples."""
from landscape3_tree import (OUT,GROUND,PREV,ROADS,ground,read,save,digest,np,sh,triangles,
    hard_edges,clearance,obstacles)
from landscape2_tree_edges_check import precise


def check():
    d,prev=ground()
    rows=read(OUT/'placements.json')['placements']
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
                  placements=digest(OUT/'placements.json'),veto=digest(PREV.parent/'ground/decisions.json'))
    print(report)
    save(OUT/'vector_check.json',report)
    assert not report['C2']['failed'] and not report['C1']['failed']


if __name__=='__main__':
    check()
