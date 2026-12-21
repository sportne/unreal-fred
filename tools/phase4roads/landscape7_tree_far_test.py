"""Independent far transfer audit. Camera XY predicts masks, not streaming or measured render time."""
from landscape7_tree_inputs import OUT,ROOT,np,read,digest,sh,save
from collections import Counter


def inspect():
    audit=read(OUT/'audit.json')
    trees=read(OUT/'placements.json')['placements']
    assert audit['placements_sha']==digest(OUT/'placements.json')
    count=Counter(t['mesh'] for t in trees)
    bill={}
    totals=[0,0]
    for mesh,spec in audit['far'].items():
        path=OUT/(mesh+'.far')
        assert spec['sha']==digest(path) and spec['instances']==count[mesh]
        src=ROOT/f'Saved/phase4a1/transfer/{mesh[8:]}.json'
        assert spec['source']==digest(src)
        m=read(src)['meshes'][0]
        n=spec['tri']
        packed=np.fromfile(path,dtype='<f4')
        assert len(packed)==12*n
        tri=packed[:9*n].reshape(n,3,3)/[100,-100,100]
        a,b,c=tri.transpose(1,0,2)
        assert (np.linalg.norm(np.cross(b-a,c-a),axis=1)>.00001).all()
        far=tri.reshape(-1,3)
        near=np.asarray(m['vertices'])
        profiles=[]
        for theta in np.linspace(0,np.pi,12,endpoint=False):
            right=np.array([np.cos(theta),np.sin(theta),0])
            mat=np.column_stack([right,[0,0,1]])
            hull,proxy=[sh.MultiPoint(v@mat).convex_hull for v in (near,far)]
            profiles.append(proxy.intersection(hull).area/hull.union(proxy).area)
        top_error=abs(float(near[:,2].max()-far[:,2].max()))
        assert top_error<.001 and min(profiles)>.70
        bill[mesh]=dict(n=count[mesh],min_profile_iou=min(profiles),
                        mean_profile_iou=float(np.mean(profiles)),top_error_m=top_error)
        totals[0]+=count[mesh]*len(m['faces'])
        totals[1]+=count[mesh]*n
    # Nominal complement, including the exact boundary and the two sweeps.
    d=np.array([74999,75000,75001],np.float32)
    far=np.floor(np.minimum(d/75000,1))
    assert far.tolist()==[0,1,1] and ((1-far)+far==1).all()
    xy=np.array([[t['x'],t['y']] for t in trees])
    views={}
    for dist in (500,750,950,1880):
        near=np.linalg.norm(xy-[-600-dist,1200],axis=1)<750
        views[str(dist)]=dict(detail=int(near.sum()),distant=int((~near).sum()))
    result=dict(models=bill,near_triangles=totals[0],far_triangles=totals[1],west_approach_m=views,
        caveat='Convex hull similarity ignores opacity and interior gaps. Intended representation counts only.')
    save(OUT/'far_test.json',result)
    print(result)


if __name__=='__main__':inspect()
