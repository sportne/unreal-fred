"""Validate the Market Square greybox. Optional --survey needs the 2A cache.
Use --layout <path> to compare against an archived 3F.3 layout.json.
"""
import argparse
import json
import hashlib
import sys

from square import (ROOT, SOURCE, OUT, KINDS, X0, X1, Y0, Y1, local, np,
                    borders, join_boundary, WALL, FOOT, LOW, court_grade, RAMP_CROSS)


def projection(records):
    faces = []
    for m in records:
        t = local(np.asarray(m['vertices']))[np.asarray(m['faces'])]
        area = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
        assert np.linalg.norm(area,axis=1).min()>1e-6
        assert area[:,2].min()>=-1e-6
        faces.extend(t[area[:,2]>1e-6])
    return np.array(faces)


def sample_faces(t):
    bounds = np.stack([t[:,:,:2].min(axis=1), t[:,:,:2].max(axis=1)])
    inv = np.linalg.inv(np.concatenate([t[:,:,:2],np.ones_like(t[:,:,2:])],axis=2))
    def sample(u,v):
        i = np.where((bounds[0,:,0]<=u)&(bounds[1,:,0]>=u)&
                     (bounds[0,:,1]<=v)&(bounds[1,:,1]>=v))[0]
        w = (np.array([u,v,1.]) @ inv[i])
        ok = w.min(axis=1) > -1e-7
        h = np.sum(w[ok]*t[i[ok],:,2],axis=1)
        assert len(h), (u,v)
        return h.max()
    return sample


def survey(t):
    sys.path.insert(0,str(ROOT/'tools/phase2a'))
    import buildings
    import shapely as sh
    cloud,_ = buildings.inputs()
    xyz = cloud[cloud[:,3]==2,:3]
    tree = sh.STRtree(sh.polygons(t[:,:,:2]))
    coeff = np.linalg.solve(np.concatenate([t[:,:,:2],np.ones_like(t[:,:,2:])],axis=2),t[:,:,2:])[:,:,0]
    def fit(a,b,c,d):
        p = xyz[(xyz[:,0]>=a)&(xyz[:,0]<b)&(xyz[:,1]>=c)&(xyz[:,1]<d)]
        q,j = tree.query(sh.points(p[:,:2]),predicate='intersects')
        assert len(np.unique(q))==len(p)
        h = np.empty(len(p))
        h[q] = (coeff[j,:2]*p[q,:2]).sum(axis=1)+coeff[j,2]
        return dict(uv=[a,b,c,d],count=len(p),median_ground_z=np.median(p[:,2]),
                    median_absolute_difference_m=np.median(abs(h-p[:,2])))
    return {k:fit(*uv) for k,uv in {
        'paving':[55.6,70.2,31,55.65], 'second_landing':[73.2,75.5,30,55.3],
        'upper_landing':[77.25,79.4,30,55.3], 'north_flight':[70.25,73,31,37],
        'south_flight':[70.25,73,49.1,55.65],'tiers':[70.25,73,37.2,48.9],
        'upper_steps':[75.5,77.22,30,55.3],
        'north_walk':[77.5,78.5,24,26.5], 'north_arcade':[77.5,78.5,29.5,31],
        'through_path':[81,83,21.5,23.4], 'canopy':[81,83,24.25,26.25]}.items()}


def check_side_paths(records, sample):
    """Check both ramp cross-sections and the approach at the brick returns."""
    meshes = {m['name']:m for m in records}
    tiers = local(np.asarray(meshes['SM_MarketTiers']['vertices']))
    # Any vertical face left in front of the wall will fail this test.
    assert tiers[:,0].min()>=WALL-.0001
    rail = local(np.asarray(meshes['SM_MarketRail']['vertices']))
    church = rail[rail[:,1]>57]
    post_clearance = church[:,0].min()-WALL
    wall_rail = local(np.array(meshes['SM_ChurchIron']['vertices']))
    wall_rail = wall_rail[wall_rail[:,0]<73]
    clear_width = wall_rail[:,1].min()-church[:,1].max()
    assert post_clearance>.12 and clear_width>1.22
    assert abs(wall_rail[:,0].min()-church[:,0].min())<.01
    ground = local(np.asarray(meshes['SM_Ground']['vertices']))
    square = local(np.asarray(meshes['SM_Square']['vertices']))
    result = dict(rail_start_clearance_m=post_clearance, church_path_clear_width_m=clear_width)
    for tag,inner,outer in [('william',29.3,Y0),('church',57.3,Y1)]:
        a,b = sorted([inner,outer])
        floor = court_grade(WALL,inner)
        v = np.linspace(a+.001,b-.001,15)
        entry = np.array([sample(WALL,y) for y in v])
        assert np.max(abs(entry-floor))<.0001
        # Check a full-width slice in front of the brick wall as well.
        for x in (52.25,53.5,54.5,55.19):
            assert max(abs(sample(x,y)-court_grade(x,inner)) for y in v)<.001
        x = np.linspace(WALL,FOOT,152)
        paths = np.array([[sample(u,y) for u in x] for y in (v[0],v[7],v[-1])])
        slopes = np.diff(paths,axis=1)/np.diff(x)
        assert slopes.min()>.09 and slopes.max()<.105
        assert np.max(abs(paths[:,-1]-LOW))<.0001
        assert np.max(np.ptp(paths,axis=0))<.0001
        # Each common edge vertex must exist in both independent meshes.
        join = ground[(abs(ground[:,1]-outer)<.001)&(ground[:,0]>52)&(ground[:,0]<73.4)]
        assert all(np.min(np.linalg.norm(square-pt,axis=1))<.0001 for pt in join)
        cross = RAMP_CROSS[inner]
        assert abs(sample(cross,inner+.001)-sample(cross,inner-.001))<.0001
        result[tag]=dict(wall_u=WALL,wall_z=float(entry.mean()),width_m=b-a,
                         grade_min=slopes.min(),grade_max=slopes.max(),
                         shared_points=len(join),tier_crossing_u=cross)
    return result


def check_seat_turns(tiers, sample, desc):
    """Test the generated triangle joins, including the turn around the middle tier."""
    vertices = local(np.asarray(tiers['vertices']))
    faces = vertices[np.asarray(tiers['faces'])]
    top = np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])[:,2] > 1e-6
    # A flat join needs one shared chain of edges between two top sheets.
    # A single point of contact or a tapered vertical triangle is not enough.
    tri = np.asarray(tiers['faces'])[top]
    edges = np.sort(np.vstack([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1)
    edges,counts = np.unique(edges,axis=0,return_counts=True)
    pairs = vertices[edges]
    eps = .00002

    def shared(axis,pos,lo,hi):
        other = 1-axis
        mids = pairs[:,:,other].mean(axis=1)
        across = (abs(pairs[:,:,axis]-pos)<eps).all(axis=1)&(mids>lo)&(mids<hi)
        assert np.all(counts[across]==2)
        spans = np.sort(pairs[across,:,other],axis=1)
        spans = spans[spans[:,0].argsort()]
        assert len(spans) and abs(spans[0,0]-lo)<eps and abs(spans[-1,1]-hi)<eps
        assert np.all(abs(spans[1:,0]-spans[:-1,1])<eps)
        mids = faces[:,:,other].mean(axis=1)
        assert not np.any((~top)&(abs(faces[:,:,axis]-pos)<eps).all(axis=1)&(mids>lo)&(mids<hi))
        return len(spans)

    result = {}
    for key,a,b in [('church',56.8,57.3),('william',29.3,30.325)]:
        n = shared(0,55.6,a,b)
        # Compare both sides of the seam and the full width of the corner cap.
        z = np.array([[sample(x,y) for y in np.linspace(a+.0001,b-.0001,61)]
                      for x in (55.201,55.5999,55.6001,55.90)])
        assert np.max(np.ptp(z,axis=1))<eps
        assert max(abs(z[1]-z[2]))<eps
        result[key] = dict(join_u=55.6,span_v=[a,b],shared_edges=n,
                           joint_z=round(float(z[1:3].mean()),5),
                           peak_delta_over_0_2_mm_m=max(abs(z[1]-z[2])))

    start,end = desc['jog_u'],desc['william_middle_u']
    assert (start,end)==(66.52,66.985) and end==desc['rows'][-1][0]
    shared(0,start,30.325,31.35)
    shared(1,31.35,start,end)
    shared(0,end,31.35,31.975)
    # Follow the low seat from the alley, across the half-band and up to the stair.
    path = [(55.601,30.9),(64.75,30.9),((start+end)/2,30.9),
            ((start+end)/2,31.65),(70.249,31.65)]
    grades = []
    for a,b in zip(path,path[1:]):
        uv = np.linspace(a,b,151)
        z = np.array([sample(x,y) for x,y in uv])
        grades.extend(abs(np.diff(z))/np.linalg.norm(uv[1]-uv[0]))
    assert max(grades)<.04
    for x in np.linspace(start+.0001,end-.0001,13):
        assert np.ptp([sample(x,y) for y in np.linspace(30.326,31.974,13)])<eps
    # Only the middle level rises at the far edge of the connecting strip.
    step = [sample(end+.0001,y)-sample(end-.0001,y) for y in np.linspace(30.326,31.349,23)]
    assert min(step)>.28 and max(step)<.29 and np.ptp(step)<eps
    assert abs(sample(64.75,30.9)-sample(64.75,31.65)-.48)<.01
    result['turn'] = dict(low_link_u=[start,end],low_link_v=[30.325,31.975],
                          middle_rise_m=np.mean(step),low_path_max_grade=max(grades))
    return result


def check_terrace(records, sample, desc, archive):
    """Recover the actual extents and areas per bay, including the cut-back G4 rim."""
    by_kind = {m['kind']:m for m in records if m['name'] in KINDS.values()}
    panels, soil = [projection([by_kind[k]]) for k in ('panels','soil')]
    rail = local(np.array(by_kind['rail']['vertices']))
    def measure(faces,x,y):
        inside = np.max(abs(faces[:,:,:2].mean(axis=1)-[x,y]),axis=1)<1.5
        t = faces[inside]
        uv = t[:,:,:2].reshape(-1,2)
        area = np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2].sum()/2
        return np.stack([uv.min(axis=0),uv.max(axis=0)],axis=1),area,len(t)

    wells = markers = panel_faces = soil_faces = 0
    dims = {}
    for j,y in enumerate([54.32,50.78,47.24,43.70,40.16,36.62,33.08]):
        for i,x in enumerate([57.67,61.21,64.75,68.29]):
            key = f'{chr(65+j)}{i+1}'
            bounds,area,n = measure(panels,x,y)
            expected = np.array([[x],[y]])+[-1.305,1.305]
            if key=='G4':
                expected[1,0] += .20
            assert np.allclose(bounds,expected,atol=.00002,rtol=0),key
            panel_faces += n
            dims[key] = dict(visible_panel=bounds.round(3).tolist())
            if j in (0,6):
                inner,earth,n = measure(soil,x,y)
                assert np.allclose(inner,np.array([[x],[y]])+[-.95,.95],atol=.00002,rtol=0)
                assert abs(earth-1.9**2)<.0001
                dims[key]['soil'] = inner.round(3).tolist()
                area += earth
                wells += 1
                soil_faces += n
            assert abs(area-np.prod(np.diff(expected,axis=1)))<.0001,key
            if key in ('B4','F4'):
                pole = rail[np.max(abs(rail[:,:2]-[x,y]),axis=1)<.25]
                z = sample(x,y)
                assert np.allclose(pole[:,:2].mean(axis=0),[x,y])
                assert pole[:,2].min()<z and abs(pole[:,2].max()-z-3.60)<.002
                markers += 1
    assert len(soil)==soil_faces and len(panels)==panel_faces
    assert wells==8 and markers==2
    # The lower walk crosses from gray into brick or soil without any vertical lips.
    t = np.vstack([panels,soil,projection([by_kind['paving']])]).reshape(-1,3)
    t = t[(t[:,0]>55.61)&(t[:,0]<70.24)]
    assert max(abs(z-court_grade(u,v)) for u,v,z in t)<.00002
    for v in (37.925,49.475):
        assert abs(abs(sample(55.4,v-.001)-sample(55.4,v+.001))-.47)<.001
    assert .47<sample(66.521,31.75)-sample(66.519,31.75)<.50
    tiers = {}
    for x in [57.67,61.21,64.75,68.29]:
        edges = [31.35,30.325]
        if x>66.52:
            edges.insert(0,31.975)
        rises = [sample(x,v-.001)-sample(x,v+.001) for v in edges]
        church = [sample(x,v+.001)-sample(x,v-.001) for v in [56.3,56.8]]
        assert min(rises+church)>.15
        tiers[str(x)] = dict(william=rises,church=church)
    # Check both stair ends after each change of width and all ledge joints.
    for i,(v0,v1) in enumerate([[31.975,56.3],[31.35,56.8],[30.325,57.3]]):
        u = FOOT+1.05*i
        for v,sign in [(v0,1),(v1,-1)]:
            assert abs(sample(u+.1,v-.001*sign)-sample(u+.1,v+.001*sign)-.32)<.001
            assert abs(sample(u+.8,v-.001*sign)-sample(u+.8,v+.001*sign))<.001
        for v in [30.,31.,31.7,56.5,57.1]:
            assert abs(sample(FOOT-.001,v)-sample(FOOT+.001,v))<.001
    if archive:
        plan = json.loads(open(archive,encoding='utf8').read())
        assert len(plan['bays'])==len(dims)
        for b in plan['bays']:
            actual = dims[b['id']]
            target = b.get('visible_paving_bounds',b['outer'])
            assert actual['visible_panel']==[target['u'],target['v']]
            if 'soil_opening' in b:
                assert actual['soil']==[b['soil_opening'][k] for k in ('u','v')]
        wall = plan['wall_returns']
        assert desc['wall_tips_v']==[wall['william_v'][1],wall['church_v'][0]]
        assert desc['jog_u']==plan['side_seating']['projection_start_u']
        assert desc['outer_v']==[[g['william_outer_v'],g['church_outer_v']]
                                 for g in plan['stair_connections']['groups']]
    return dict(paved_count=len(dims)-wells,soil_count=wells,lamps=markers,
                turns=check_seat_turns(by_kind['tiers'],sample,desc),
                tier_rises_m=tiers,compared_to_archived_plan=bool(archive),bays=dims)


def check_routes(records):
    """Probe actual 3G stair collision, retained lower paths and post locations."""
    rec = {m['name']:m for m in records}
    def verts(name):
        return local(np.array(rec[name]['vertices']))
    passage = [rec[k] for k in ('SM_ChurchPassage','SM_ChurchThreshold')]
    flight = projection(passage)
    area = np.cross(flight[:,1]-flight[:,0],flight[:,2]-flight[:,0])[:,2].sum()*.5
    assert abs(area-7*3.50)<.001
    other = projection([rec['SM_Sidewalk']])
    x,y,_ = other.mean(axis=1).T
    assert not np.any((x>82.5)&(x<89.5)&(y>55.30)&(y<58.80))
    path = sample_faces(np.vstack([other[(x>78)&(x<94)&(y>54)],flight]))
    # Both sides rise together. Only the church side clears the iron barriers.
    for v in (56.97,57.92,58.15,58.40):
        heights = np.array([path(x,v) for x in np.arange(82.453,89.56,.01)])
        delta = np.diff(heights)
        assert np.count_nonzero(abs(delta)>.02)==16
        # Sample close to each edge to exclude the lower and upper apron grades.
        steps = np.array([path(x+.0001,v)-path(x-.0001,v) for x in 83.35+.34*np.arange(16)])
        assert np.allclose(steps,.17,atol=.00002)
        assert np.max(abs(delta[abs(delta)<=.02]))<.002
    openings=[]
    iron = verts('SM_ChurchIron')
    for u in (83.1,88.93):
        gate = iron[abs(iron[:,0]-u)<.04]
        assert gate[:,1].min()<56.5 and gate[:,1].max()>57.56
        clear = 58.755-gate[:,1].max()
        assert clear>1.15
        openings.append(clear)
    # Both William handrails flank the original north-flight collision proxy.
    north = verts('SM_WilliamRail')
    rails = north[(north[:,0]>86)&(north[:,0]<90.4)]
    width = rails[rails[:,1]>22.5,1].min()-rails[rails[:,1]<22.5,1].max()
    assert 3.60<width<3.61
    posts = verts('SM_HallCanopyPosts')
    assert len(posts)==16 and np.allclose(posts[:,2].max(),19.116)
    assert posts[:,1].min()-25.4>.53
    centers = [posts[posts[:,0]<81.6,:2].mean(axis=0),posts[posts[:,0]>81.6,:2].mean(axis=0)]
    assert np.allclose(centers,[[80.387,25.962],[82.813,25.962]],atol=.0001)
    return dict(church_rises=len(steps),church_rise_m=round(float(steps.mean()),3),
                church_gain_m=round(float(steps.sum()),3),church_replaced_m2=area,
                nominal_gate_gaps_m=openings,william_between_rails_m=width,
                canopy_post_centers_uv=[[80.387,25.962],[82.813,25.962]])


def check():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--survey',action='store_true')
    parser.add_argument('--routes-only',action='store_true',help='Check the standalone routes build')
    parser.add_argument('--layout',help='Optional reference plan in JSON format')
    args = parser.parse_args()
    outdir = ROOT/'Saved/phase3g/routes' if args.routes_only else OUT
    data = json.loads((outdir/'square.json').read_bytes())
    assert data['source_sha256']==hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    rec = data['meshes']
    desc = data['study']
    if args.routes_only:
        assert all(m['collision'] for m in rec)
    else:
        from dressing import VISUAL_ONLY, RECORDS
        assert RECORDS.items() <= {m['name']:m['kind'] for m in rec}.items()
        assert {m['name'] for m in rec if not m['collision']} == VISUAL_ONLY
    assert [m['name'] for m in rec if not m['visible']]==['SM_StairRamps']
    assert len(rec)==len({m['name'] for m in rec})
    ramp, = [m for m in rec if not m['visible']]
    assert local(np.array(ramp['vertices']))[:,0].min()>84
    playing = [m for m in rec if m['kind'] in KINDS and m['name'] in KINDS.values() and m['kind']!='rail']
    t = projection(playing)
    t = t[t[:,:,0].mean(axis=1)<X1]
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    grades=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    assert max(grades)<.561
    area = n[:,2].sum()/2
    assert abs(area-(X1-X0)*(Y1-Y0))<.01
    sample = sample_faces(t)
    risers = {}
    for v in [*desc['stair_paths'],41.75]:
        s = np.array([sample(x,v) for x in np.arange(69.97,73.5,.01)])
        rise = np.diff(s)
        steps = rise[abs(rise)>.02]
        assert np.allclose(steps,[.48]*3 if v==41.75 else [.16]*9,atol=.001)
        risers[str(v)]=steps.round(3).tolist()
    s = np.array([sample(x,41.75) for x in np.arange(75.01,77.96,.01)])
    rises=np.diff(s)
    steps=rises[abs(rises)>.02]
    assert np.allclose(steps,[.195]*4,atol=.001)
    risers['upper']=steps.round(3).tolist()
    for v in desc['end_paths']:
        s = np.array([sample(x,v) for x in np.arange(74.01,79.45,.01)])
        assert np.max(abs(np.diff(s))) < (.23 if v==28. else .005)
    lip = np.array([17.055-sample(79.45,v) for v in np.arange(27.057,56.444,.01)])
    assert lip.min()>.01 and lip.max()<.04
    walk_faces = projection(playing+[next(m for m in rec if m['name']=='SM_Sidewalk')])
    north_sample = sample_faces(walk_faces)
    north = [[a,b,round(float(north_sample(a,b)),5)] for a,b in [
        (78.,25.),(78.,30.),(77.8,28.),(77.81,28.),(82,22.5),(82,24.30),(82,24.32),(82,25.5)]]
    assert .4<north[1][2]-north[0][2]<.47
    assert .18<north[3][2]-north[2][2]<.21
    assert .15<north[6][2]-north[5][2]<.17
    face = [[v,round(float(north_sample(79.45,v)),5),round(float(north_sample(79.55,v)),5)]
            for v in (24.5,25,26,26.5,27)]
    assert all(.19<high-low<.24 for _,low,high in face)
    original = json.loads(SOURCE.read_bytes())
    sq, = [m for m in original['meshes'] if m['name']=='SM_Square']
    sides, _ = borders(join_boundary(sq))
    flat = t.reshape(-1,3)
    edge = {}
    for k,axis,value in [(0,0,X0),(1,0,X1),(2,1,Y0),(3,1,Y1)]:
        pair = flat[abs(flat[:,axis]-value)<.001][:,[1-axis,2]]
        pair = pair[pair[:,0].argsort()]
        u,z,_ = sides[k]
        edge[str(k)] = max(abs(np.interp(u,pair[:,0],pair[:,1])-z))
    assert max(edge.values())<.0001
    stats=dict(side_paths=check_side_paths(rec,sample),front_v_low_high=face,north_uvz=north,study=data['study'],source_sha256=data['source_sha256'],
               transfer_sha256=hashlib.sha256((outdir/'square.json').read_bytes()).hexdigest(),
               projection_m2=area,max_court_grade=max(grades),edge_max_delta_m=edge,
               approach_rises_m=risers,apron_lip_m=[lip.min(),np.median(lip),lip.max()],
               triangles={m['name']:len(m['faces']) for m in rec})
    stats['terrace'] = check_terrace(rec,sample,desc,args.layout)
    stats['routes'] = check_routes(rec)
    if args.survey: stats['ground_fit']=survey(walk_faces)
    out=json.dumps(stats,indent=2,allow_nan=False)
    (outdir/'checks.json').write_text(out)
    print(out)


if __name__=='__main__':
    check()
