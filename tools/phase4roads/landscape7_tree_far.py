"""Bake all four distant silhouettes from exactly the approved source vertices and transforms."""
from functools import lru_cache
from scipy.spatial import ConvexHull
from landscape7_tree_inputs import ROOT,read,np,digest



@lru_cache(None)
def shape(mesh):
    f=ROOT/'Saved/phase4a1/transfer'/(mesh[8:]+'.json')
    m=read(f)['meshes'][0]
    assert m['materials']==['MSG_Bark','MSG_Leaf']
    vertices=np.array(m['vertices'])
    faces=np.array(m['faces'])
    leaf=vertices[faces[np.array(m['slots'])==1]].reshape(-1,3)
    # Small directional support hulls preserve the lobes and crown top.
    def shell(points):
        h=ConvexHull(points)
        tri=points[h.simplices].copy()
        a,b,c=tri.transpose(1,0,2)
        rev=(np.cross(b-a,c-a)*h.equations[:,:3]).sum(1)<0
        tri[rev]=tri[rev,::-1]
        return tri
    yaw=np.arange(7)*2*np.pi/7
    angles=np.arange(3)*2*np.pi/3
    groups=(leaf[:,:2]@np.array([np.cos(angles),np.sin(angles)])).argmax(1)
    dirs=np.array([(np.cos(a),np.sin(a),z) for a in yaw for z in (-.65,.65)]+[(0,0,1),(0,0,-1)])
    crowns=[]
    for i in range(3):
        pts=leaf[groups==i]
        crowns.append(shell(pts[(pts@dirs.T).argmax(0)]))
    # Short tapered stem reaches into the lowest foliage.
    stem=shell(np.array([(r*np.cos(a),r*np.sin(a),z) for a in yaw
                         for r,z in [(.12,-.06),(.065,np.percentile(leaf[:,2],32))]]))
    parts=[stem]+crowns
    colors=[[.08,.044,.021],[.052,.119,.028],[.061,.135,.032],[.042,.108,.023]]
    return np.vstack(parts),np.repeat(colors,[len(t) for t in parts],axis=0),len(faces),digest(f)


def build(out,rows,sha):
    result={}
    for mesh in sorted({t['mesh'] for t in rows}):
        tri,col,n,src=shape(mesh)
        a,b=tri*[100,-100,100],col
        assert np.isfinite(a).all() and len(a)==len(b)<n
        path=out/(mesh+'.far')
        path.write_bytes(a.astype('<f4').tobytes()+b.astype('<f4').tobytes())
        result[mesh]=dict(tri=len(a),full=n,sha=digest(path),placements=sha,
                          source=src,threshold_cm=75000,
                          instances=sum(t['mesh']==mesh for t in rows))
    return result
