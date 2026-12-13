"""Market Square retained walk strips. Work only on the generated transfer."""
from copy import deepcopy
from pilot import local


def bond(u,v,mat):
    """Carry the 3L.1 returns around the newly continuous corner walks.

    Changes of brick bond or paving at inherited stations are estimates.
    The George sidewalk is concrete between short brick corner returns.
    """
    if mat not in ('SiteBrick','BrickV','SiteSidewalk'):
        return mat
    if 9.25<u<90.5 and 111.5<v<115.01:
        return 'SiteSidewalk' if 13.25<u<87.5 else 'SiteBrick'
    if 9.25<u<90.5 and 4.75<v<8.75:
        return 'SiteBrick' if u<75.5 else 'BrickV'
    if 90.5<u<94.75 and 5.75<v<115:
        return 'BrickV'
    if 5.25<u<9.25 and 5.75<v<115:
        return 'BrickV'
    return mat


def finish_strip(mesh):
    """Change the transfer strip, not surrounding terrain or passage faces."""
    points=[local(p) for p in mesh['vertices']]
    remap={}
    for i,f in enumerate(mesh['faces']):
        x,y,_=(sum(q)/3 for q in zip(*(points[j] for j in f)))
        if not (111.5<y<112.376 and 8.249<x<91.351 or
                75.5<x<90.5 and 7.75<y<8.75 or
                90.5<x<91.351 and 7.749<y<112.376):
            continue
        mat=bond(x,y,mesh['materials'][mesh['slots'][i]])
        if mat not in ('SiteBrick','BrickV'):
            continue
        mesh['slots'][i]=mesh['materials'].index('SiteBrick')
        ids=[]
        for j in f:
            key=j,mat
            if key not in remap:
                u,v,_=points[j]
                uv=((u-9.25)/2.4,(8.75-v)/2.4) if mat=='SiteBrick' else (
                    (43.7-v)/2.4,(77.225-u)/2.4)
                remap[key]=len(mesh['vertices'])
                mesh['vertices'].append(mesh['vertices'][j])
                mesh['uv0'].append([round(t,8) for t in uv])
            ids.append(remap[key])
        mesh['faces'][i]=ids
    used=sorted({j for f in mesh['faces'] for j in f})
    index={j:i for i,j in enumerate(used)}
    for key in ('vertices','uv0'):
        mesh[key]=[mesh[key][j] for j in used]
    mesh['faces']=[[index[j] for j in f] for f in mesh['faces']]


def prepare(source):
    mesh=deepcopy(source)
    points=[local(p) for p in mesh['vertices']]
    # Do not project the retaining wall up the George sidewalk. Follow the
    # street-side sample plus 65 mm at most at the inner edge of the path.
    ge={round(u,2):z for u,v,z in points if abs(v-114.125)<.001}
    gate=next((x,h) for x,y,h in points if abs(y-112.375)<.001 and abs(x-72.586)<.001)
    pa={round(v,2):z for u,v,z in points if abs(u-91.35)<.001}
    for i,(u,v,z) in enumerate(points):
        if 49.249<u<gate[0]-.001 and abs(v-112.375)<.001:
            z=min(z,ge[round(u,2)]+.065)
            # Start the approach inside the bank, anchoring to the last
            # inherited row before the gate. Never lower the gate itself.
            z=max(z,gate[1]-.148*(gate[0]-u))
        if abs(u-91.35)<.001 and 14<v<29:
            # Anchor the original upper passage landing. Spread the adjacent
            # rise into the walk on either side, keeping the steps intact.
            if v<20.4:
                z=max(z,8.62-.165*(20.41667-v))
            if v>24.31:
                z=min(z,8.62+.165*(v-24.30556))
        # Keep the rising street pavement against the back of the William
        # beds. The u=90.50 line lies inside the planters by 40 mm.
        # Leave the entire lower apron, cheek and top landing untouched.
        if abs(u-90.5)<.001 and 11.5<v<20:
            z=max(pa[round(v,2)],8.62-.165*(20.41667-v))
            assert z < 7.59+.32*int((v-10.4)/2)
        if abs(u-90.5)<.001 and 25.27<v<25.29:
            # Midpoint between the upper landing and the existing join
            # to the ground mesh behind the sloped handrail.
            z=(8.62+9.016)*.5
        mesh['vertices'][i][2]=round(z,7)
    # Include the triangles straddling both jambs (not just their centres).
    for f in mesh['faces']:
        tri=[points[i] for i in f]
        if (all(111.499<y<112.376 for x,y,h in tri) and
                max(x for x,y,h in tri)>73.18 and min(x for x,y,h in tri)<75.20):
            assert all(mesh['vertices'][i]==source['vertices'][i] for i in f)
            a,b,c=tri
            u,v,w=(j-i for i,j in zip(a,b))
            p,q,r=(j-i for i,j in zip(a,c))
            assert (v*r-w*q)**2+(w*p-u*r)**2 < (.16*(u*q-v*p))**2
    return mesh
