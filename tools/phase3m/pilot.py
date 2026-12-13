"""3M.1 William Street pilot. Run after perimeter.py and site_detail.py.

William / Caroline local frame in metres per perimeter.json. Carry forward
the exact 2B/3L.1 walks, road, thresholds and surrounding triangles. All
curb dimensions, joints and drainage grades are design estimates. See
Saved/phase3m/evidence/evidence.md for references and dating limitations.
This generator uses original geometry only, no photographic texture data.
"""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import dist, sqrt
from pathlib import Path
from struct import pack, unpack

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Saved/phase3m1/site'
ROAD = ROOT/'Art/MarketSquare-2B.json'
WALK = ROOT/'Saved/phase3l1/site/site.json'
STUDY = Path(__file__).with_name('perimeter.json')
SPEC = json.loads(STUDY.read_bytes())
D = SPEC['trial']
U0, U1 = 36.25, 59.962
VB, TB, _, TF, VF = SPEC['streets'][0]['bands']
PALETTE = ['Road','SiteSidewalk','SiteBrick','Asphalt','Curb','Gutter']


def local(p):
    x,y,z = p
    return (-2*x-y)/sqrt(5), (x-2*y)/sqrt(5), z


def world(u,v,z):
    return tuple(round(a,8) for a in ((-2*u+v)/sqrt(5),(-u-2*v)/sqrt(5),z))


def mix(a,b,t):
    return a+(b-a)*t


def lerp(p,q,t):
    return tuple(round(mix(a,b,t),8) for a,b in zip(p,q))


def signed(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def blank(name,mats):
    return dict(name='SM_3M_'+name,vertices=[],uv0=[],slots=[],faces=[],materials=mats)


def extract(path,name,kind,rows):
    """Cut only whole cells, preserving source vertex positions at every tie."""
    src = next(m for m in json.loads(path.read_bytes())['meshes'] if m['name']==name)
    road = kind=='Road'
    out = blank(kind,['Road'] if road else src['materials'])
    remap = {}
    xyz = [(x,y,round(z-10 if road else z,7)) for x,y,z in src['vertices']]
    pts = [local(p) for p in xyz]
    removed = []
    for fi,f in enumerate(src['faces']):
        u,v,z = (sum(a)/3 for a in zip(*(pts[i] for i in f)))
        if U0<u<U1 and VF<v<VB:
            removed.append([xyz[i] for i in f])
            for i in f:
                s,t,_ = pts[i]
                row = rows[round(s,2)]
                assert row.setdefault(round(t,3),xyz[i]) == xyz[i]
            continue
        for i in f:
            if i not in remap:
                remap[i] = len(remap)
                out['vertices'].append(xyz[i])
                x,y,_ = xyz[i]
                out['uv0'].append([x/4,-y/4] if road else src['uv0'][i])
        out['faces'].append([remap[i] for i in f])
        out['slots'].append(0 if road else src['slots'][fi])
    assert len(removed)==(624 if road else 336)
    return out,removed


def section(row):
    """Order the stitched chains in increasing v, curbs from toe to back."""
    p = [row[k] for k in sorted(row)]
    assert len(p)==21 and p[4]==row[TF] and p[-4]==row[TB]
    u = local(row[0])[0]
    t = min(1,max(0,min(u-U0,U1-u)/4))
    t = t*t*(3-2*t) if t>.001 else 0
    if not t:
        return dict(far=p[:5],block=p[-4:],road=p[4:-3],
                    cf=[p[4]],cb=[p[-4]],gf=[p[4]],gb=[p[-4]],u=u,t=t)
    width = D['cap_width']
    h = D['curb_height']
    fall = D['target_crossfall']
    g = D['gutter_width']
    # The last metre of the block walk is occupied by storefront returns
    # and thresholds. Keep its complete, original triangles, even on slopes.
    # Lower the toe instead of adding a riser to the inherited street.
    def bank(s,old,back):
        v = TF if s<0 else TB
        run = abs(local(back)[1]-v)
        target = back[2]-run*fall
        toe = mix(old[2],target-h,t)
        face = world(u,v,toe)
        pan = world(u,v-s*g*t,toe+g*t*D['gutter_slope'])
        curb = [face]
        for dv,dz in [(0,.009),(0,h-.012),(.012,h),(width-.009,h),(width,h)]:
            z = toe+t*(dz+dv*fall)
            curb.append(world(u,v+s*dv*t,z))
        return pan,curb
    fp,cf = bank(-1,p[4],p[0])
    bp,cb = bank(1,p[-4],p[-2])
    def pavement(a,b,old):
        # Taper grades gently into the old section as the cap reaches zero.
        aa,bb = local(a),local(b)
        def pt(o):
            v = local(o)[1]
            z = mix(aa[2],bb[2],(v-aa[1])/(bb[1]-aa[1]))
            return world(u,v,mix(o[2],z,t))
        return [a]+[pt(o) for o in old]+[b]
    far = pavement(p[0],cf[-1],p[1:4])
    block = pavement(cb[-1],p[-2],p[-3:-2])+[p[-1]]
    # Crown follows the higher pan, giving a minimum positive outward slope.
    crest = max(bp[2],fp[2])+.091
    crown = world(u,0,mix(row[0][2],crest,t))
    road = pavement(fp,crown,p[5:11])[:-1]+pavement(crown,bp,p[12:17])
    assert len(road)==14
    return dict(far=far,block=block,road=road,cf=cf,cb=cb,
                gf=[cf[0],fp],gb=[bp,cb[0]],u=u,t=t)


def generate(rows):
    out = blank('William',PALETTE[1:])
    ids = {}
    def vertex(mat,p,w):
        u,v,_ = local(p)
        if mat=='Curb':
            # Keep the 12 mm joint bevel distinct after UE half-UV packing.
            # The offset is an integer number of repeating curb tiles.
            uv = (u/1.5-32,-w/1.5)
        elif mat=='SiteBrick':
            uv = ((u-9.25)/2.4,(VB-v)/2.4)
        elif mat=='SiteSidewalk':
            uv = ((u-75)/1.6,(78-v)/1.6)
        else:
            size = 4 if mat=='Asphalt' else 2
            uv = (u/size,-v/size)
        uv = tuple(round(k,8) for k in uv)
        key = (p,uv)
        if key not in ids:
            ids[key]=len(ids)
            out['vertices'].append(p)
            out['uv0'].append(uv)
        return ids[key]

    def strip(mat,x,y,reverse=False):
        # x and y are longitudinal chains along u, y farther across the road.
        # A collapsed chain makes a fan, so no T junctions on external edges.
        def emit(a,b,c):
            if len({a,b,c})<3:
                return
            out['faces'].append((a,c,b) if reverse else (a,b,c))
            out['slots'].append(out['materials'].index(mat))
        if len(x)==2 and len(y)==4:
            # Keep both narrow end bevels connected to the nearest toe.
            # A fan reaching the opposite stone end creates a sub-0.1 mm
            # altitude triangle and can defeat UE tangent generation.
            emit(x[0],y[1],y[0])
            emit(x[0],y[2],y[1])
            emit(x[0],x[1],y[2])
            emit(x[1],y[3],y[2])
            return
        i=j=0
        while i+1<len(x) or j+1<len(y):
            if i+1<len(x) and j+1<len(y) and (i+1)*(len(y)-1)==(j+1)*(len(x)-1):
                emit(x[i],x[i+1],y[j+1])
                emit(x[i],y[j+1],y[j])
                i+=1
                j+=1
            elif i+1<len(x) and (j+1==len(y) or (i+1)*(len(y)-1)<=(j+1)*(len(x)-1)):
                emit(x[i],x[i+1],y[j])
                i+=1
            else:
                emit(x[i],y[j+1],y[j])
                j+=1

    def curb(a,b,key,s):
        # Shallow V grooves between stones. Shared unbroken base and heel
        # edges keep the pan and pavement watertight, including both tie-ins.
        def sample(r,j,joint):
            ps = r[key]
            if not r['t']:
                return vertex('Curb',ps[0],0)
            p = ps[j]
            if joint and 1<j<5:
                u,v,z = local(p)
                dv = .005*s*r['t'] if j<4 else 0
                dz = -.005*r['t']
                p = world(u,v+dv,z+dz)
            dist = (0,.009,.108,.125,.264,.273)[j]
            return vertex('Curb',p,s*dist*r['t'])
        def track(j):
            x,y = sample(a,j,True),sample(b,j,True)
            if j in (0,5) or not a['t'] or not b['t']:
                return [x,y]
            m,n = sample(a,j,False),sample(b,j,False)
            # Uncut construction coordinates are not part of the final mesh.
            def inner(f):
                p = lerp(out['vertices'][m],out['vertices'][n],f)
                w = mix(out['uv0'][m][1],out['uv0'][n][1],f)*-1.5
                return vertex('Curb',p,w)
            return [x,inner(.012),inner(.988),y]
        chains = [track(j) for j in range(6)]
        for x,y in zip(chains,chains[1:]):
            strip('Curb',x,y,s<0)

    for a,b in zip(rows,rows[1:]):
        for key,mat in [('far','SiteSidewalk'),('block','SiteBrick'),('road','Asphalt'),
                        ('gf','Gutter'),('gb','Gutter')]:
            def chain(i):
                return [vertex(mat,r[key][min(i,len(r[key])-1)],0) for r in (a,b)]
            for i in range(max(len(a[key]),len(b[key]))-1):
                # Continue the original diagonal through every walkback cell.
                x,y = chain(i),chain(i+1)
                strip(mat,x,y)
        curb(a,b,'cf',-1)
        curb(a,b,'cb',1)
    used = sorted({i for f in out['faces'] for i in f})
    idx = {k:i for i,k in enumerate(used)}
    for key in ('vertices','uv0'):
        out[key] = [out[key][i] for i in used]
    out['faces'] = [[idx[i] for i in f] for f in out['faces']]
    return out

def check(rows,mesh,old):
    tris = [[mesh['vertices'][i] for i in f] for f in mesh['faces']]
    def edge(triangles):
        e = Counter((a,b) for tri in triangles for a,b in zip(tri,tri[1:]+tri[:1]))
        assert max(e.values())==1
        return {(a,b) for a,b in e if not e[b,a]}
    assert edge(old) == edge(tris)

    def threshold(triangles):
        return {frozenset(t) for t in triangles if min(local(p)[1] for p in t)>7.749}
    assert threshold(old)==threshold(tris)
    assert len(threshold(old))==48

    def projected(triangles):
        out = []
        for tri in triangles:
            a,b,c = map(local,tri)
            area = signed(a,b,c)
            assert area>=-1e-8
            if area>1e-8:
                out.append((a,b,c,area))
        return out

    def hit(tris,u,v):
        p = (u,v)
        for a,b,c,area in tris:
            if min(a[0],b[0],c[0])-.0001<=u<=max(a[0],b[0],c[0])+.0001:
                x,y = signed(p,b,c)/area,signed(a,p,c)/area
                if min(x,y,1-x-y)>-1e-7:
                    return x*a[2]+y*b[2]+(1-x-y)*c[2]
        raise ValueError(p)

    before,after = map(projected,(old,tris))
    assert abs(sum(f[3] for f in before)-sum(f[3] for f in after)) < 1e-6
    delta = [z-hit(before,u,v) for u,v,z in map(local,mesh['vertices'])]
    assert max(map(abs,delta))<.25
    probes = []
    for u in (36.27,38.25,41.5,48,54.5,57.6,59.94):
        for v,kind in [(-8.92,'far_back'),(-7.25,'far_walk'),(-6.33,'far_cap'),
                       (-6.2,'far_pan'),(-3,'far_lane'),(0,'crown'),(3,'block_lane'),
                       (5.7,'block_pan'),(5.83,'block_cap'),(7,'brick'),(8.06,'threshold')]:
            e,n,_ = world(u,v,0)
            z0,z1 = [hit(t,u,v) for t in (before,after)]
            if kind=='threshold':
                assert abs(z0-z1)<1e-6
            if u in (36.27,59.94):
                assert abs(z0-z1)<.005
                kind='tie_'+kind
            probes.append(dict(u=u,v=v,x_cm=round(e*100,4),y_cm=round(-n*100,4),
                               old_z_cm=round(z0*100,4),new_z_cm=round(z1*100,4),kind=kind))
    (OUT/'probes.json').write_text(json.dumps(probes,indent=2))

    slots = [mesh['materials'][k] for k,f in zip(mesh['slots'],tris) if signed(*f)>1e-8]
    assert len(slots)==len(after)
    profiles = defaultdict(list)
    for label,t in [('before',before),('after',after)]:
        for i,(a,b,c,area) in enumerate(t):
            u,v,_ = [(a[k]+b[k]+c[k])/3 for k in range(3)]
            if label=='after':
                slot = slots[i]
                if slot=='Curb':
                    continue
                if slot=='Gutter':
                    key='far_gutter' if v<0 else 'block_gutter'
                if slot=='Asphalt':
                    key='far_asphalt' if v<0 else 'block_asphalt'
                if slot=='SiteSidewalk':
                    key='far_walk'
                if slot=='SiteBrick':
                    key='threshold' if v>7.75 else 'block_walk'
            elif v<TF:
                key='far_walk'
            elif v>TB:
                key='threshold' if v>7.75 else 'block_walk'
            else:
                key='far_asphalt' if v<0 else 'block_asphalt'
            du = ((b[2]-a[2])*(c[1]-a[1])-(b[1]-a[1])*(c[2]-a[2]))/area
            dv = ((b[0]-a[0])*(c[2]-a[2])-(b[2]-a[2])*(c[0]-a[0]))/area
            core = 40.25<u<56.076
            if label=='after':
                assert du>0
                if core:
                    # +v leads toward George. Falls away from the crown
                    # reverse sign across the road and at each pavement.
                    assert (dv*v>0)==(slot in ('SiteBrick','SiteSidewalk'))
                    if slot=='Gutter':
                        assert abs(abs(dv)-D['gutter_slope'])<1e-5
                    if key in ('block_walk','far_walk'):
                        assert abs(abs(dv)-D['target_crossfall'])<.0002
            profiles[label+'_'+('core_' if core else 'tie_')+key].append(
                (round(du*100,3),round(dv*100,3),round(u,3),round(v,3)))
    results = {}
    for label,r in sorted(profiles.items()):
        results[label] = dict(long_pct=[min(r)[0],max(r)[0]],
                              cross_pct=[min(x[1] for x in r),max(x[1] for x in r)])
    for label,t in [('before',before),('after',after)]:
        for v in (-6.249,5.749):
            z = [(r['u'],hit(t,r['u'],v)) for r in rows[1:-1]]
            grades = [(round(100*(b[1]-a[1])/(b[0]-a[0]),3),round(a[0],3),round(b[0],3)) for a,b in zip(z,z[1:])]
            results[label+('_far_toe' if v<0 else '_block_toe')] = dict(
                min_pct_u0_u1=min(grades),max_pct_u0_u1=max(grades))
    half = [unpack('ee',pack('ee',*p)) for p in mesh['uv0']]
    min_det = min(-signed(*(half[i] for i in f)) for f in mesh['faces'])
    assert min_det>1e-7
    def altitude(t):
        lengths = [dist(t[i-1],t[i]) for i in range(3)]
        s = sum(lengths)/2
        a,b,c = lengths
        return 2*sqrt(s*(s-a)*(s-b)*(s-c))/max(lengths)
    min_height = min(map(altitude,tris))
    assert min_height>.001
    report = dict(edges=len(edge(old)),original_faces=len(old),new_faces=len(tris),
                  william_half_uv_min_abs_determinant=min_det,
                  william_minimum_triangle_altitude_mm=round(min_height*1000,4),
                  original_threshold_faces_kept=len(threshold(old)),
                  projected_m2=round(sum(f[3] for f in after)/2,5),
                  new_vertex_displacement_cm=[round(a*100,3) for a in (min(delta),max(delta))],
                  sources={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest()
                           for p in (ROAD,WALK,STUDY)},
                  signed_grades_positive_u_v=results)
    (OUT/'report.json').write_text(json.dumps(report,indent=2))

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    rows = defaultdict(dict)
    road,oldr = extract(ROAD,'SM_Road','Road',rows)
    walk,oldw = extract(WALK,'SM_3L_Site_Sidewalk','Sidewalk',rows)
    sections = [section(rows[k]) for k in sorted(rows)]
    patch = generate(sections)
    meshes = [road,walk,patch]
    actors = [dict(name=m['name'].removeprefix('SM_3'),mesh=m['name'],position=[0.,0.,10.]) for m in meshes]
    hide = ['SM_Road','L_Site_Sidewalk']
    result = dict(meshes=meshes,instances=actors,materials={k:k for k in PALETTE},
                  hide=hide,disable_collision=hide,collision=[a['name'] for a in actors])
    for m in meshes:
        print(m['name'],len(m['vertices']),len(m['faces']))
        assert set(m['slots']) == set(range(len(m['materials'])))
        for f in m['faces']:
            uv = [m['uv0'][i] for i in f]
            assert signed(*uv) < -1e-10,(m['name'],uv,[local(m['vertices'][i]) for i in f])
    check(sections,patch,oldr+oldw)
    dest = OUT/'site.json'
    dest.write_text(json.dumps(result,separators=(',',':')))
    print(sha256(dest.read_bytes()).hexdigest())


if __name__=='__main__':
    main()
