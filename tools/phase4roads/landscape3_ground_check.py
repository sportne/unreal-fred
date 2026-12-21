"""Audit and rerun final inference without refreshing any installed output."""
from landscape3_ground import *
from landscape3_ground_finish import finish,BOUNDS
from landscape3_ground_compare import compare
from tempfile import TemporaryDirectory
import json


def audit():
    validate()
    try:
        validate({PILOT:'0'*64})
    except ValueError:
        pass
    else:
        raise AssertionError('Stale fixture accepted')
    d=dict(np.load(OUT/'ground.npz'))
    initial=dict(np.load(INITIAL/'ground.npz'))
    prior=dict(np.load(PRIOR/'ground.npz'))
    info=read(OUT/'textures.json')
    assert digest(OUT/'ground.npz')==info['ground_hash']
    assert digest(OUT/'decisions.json')==info['control_hash']
    assert all(digest(OUT/f)==h for f,h in info['hashes'].items())
    assert digest(OUT/'C2_naip.jpg')==PINS[AERIAL]
    c1=d['area']=='C1'
    c2=d['area']=='C2'
    q=c2&d['ground']
    for name in ['x','y','z','lulc','ground']:
        assert np.array_equal(d[name],initial[name],equal_nan=True)
    for name in ['class_id','eligible','clearance']:
        assert np.array_equal(d['initial_'+name],initial[name],equal_nan=True)
    assert np.array_equal(initial['area'],d['area'])
    for name in prior:
        assert np.array_equal(d[name][c1],prior[name][c1],equal_nan=name!='area'),name
    for f in ['T_Ground_C1.png','T_Ground_Grain.png','C1_map.png','C2_auto.png']:
        assert digest(OUT/f)==digest(PRIOR/f)
    saved=read(OUT/'decisions.json')
    rows,stats=classify()
    assert json.loads(json.dumps(rows))==saved['controls']['C2']
    assert stats==saved['algorithm']
    assert saved['controls']['C1']==read(PRIOR/'decisions.json')['controls']['C1']
    polys=[sh.geometry.shape(r['polygon']) for r in rows]
    assert sh.is_valid(polys).all()
    hard=sh.union_all(polys)
    dist=sh.distance(sh.points(d['x'][q],d['y'][q]),hard)
    assert np.array_equal(d['hardscape'][q],dist==0)
    assert np.array_equal(d['class_id'][q]==4,dist==0)
    assert np.array_equal(d['eligible'][q],initial['eligible'][q]&(dist>=CLEAR))
    assert not np.any(d['hardscape'][~d['ground']&c2])
    locked=[p for p in read(TREE)['placements'] if p['area']=='C2']
    seps=[]
    for tree in locked:
        i,=np.where((d['x']==tree['x'])&(d['y']==tree['y']))[0]
        assert d['eligible'][i] and not d['hardscape'][i]
        seps.append(hard.distance(sh.Point(tree['x'],tree['y'])))
    assert min(seps)>=CLEAR
    site=sites()['C2']
    mesh=read(GEO)['terrain']
    parts=sh.polygons(triangles(mesh)[np.isin(mesh['material'],['SiteSlab','SiteBrick']),:,:2])
    walks=sh.union_all(parts[sh.intersects(parts,site)])
    pieces=[p for p in sh.get_parts(hard) if p.area>1.]
    gaps=[round(walks.distance(p),3) for p in pieces]
    l,b,r,t=BOUNDS['C2']
    alpha=np.asarray(Image.open(OUT/'T_Ground_C2.png'))[:,:,3]
    pix=alpha.shape[1]//(r-l)
    yy,xx=np.where(alpha>0)
    x=l+(xx+.5)/pix
    y=t-(yy+.5)/pix
    danger=sh.union(sh.box(l,b,r,t).difference(site),footprint('C2',site))
    near=sh.intersects_xy(danger.buffer(.2),x,y)
    rad=.5/pix
    tiles=sh.box(x[near]-rad,y[near]-rad,x[near]+rad,y[near]+rad)
    sh.prepare(danger)
    overlap=float(sh.area(sh.intersection(tiles[sh.intersects(danger,tiles)],danger)).sum())
    assert overlap<1e-8
    j,i=np.int32((t-d['y'])*pix),np.int32((d['x']-l)*pix)
    active=np.zeros(len(j),bool)
    active[c2]=alpha[j[c2],i[c2]]>0
    oldhard=q&(initial['class_id']==4)
    revised=q&(d['class_id']==4)
    values=dict(overlap_m2=overlap,active_texels=len(xx),
        centers_painted=int((active&q).sum()),source_centers=int(c2.sum()),
        excluded_hidden_by_other_materials=int((active&~q).sum()),
        reserved_prior_conflicts=int((q&(initial['class_id']==0)).sum()),
        prior_hard=int(oldhard.sum()),kept_hard=int((oldhard&revised).sum()),
        prior_hard_to_turf=int((oldhard&(d['class_id']==1)).sum()),
        prior_hard_to_litter=int((oldhard&(d['class_id']==2)).sum()),
        additional_hard=int((revised&~oldhard).sum()),
        autonomous_hard=int(revised.sum()),
        autonomous_kept_hard=int((revised&oldhard).sum()),
        tree_count=len(locked),minimum_clearance_m=min(seps),
        connected_pieces=len(pieces),pieces_touching_walk=gaps.count(0.),
        gaps_to_walk_m=[g for g in gaps if g>0],interior_holes_m2=[
            round(sh.Polygon(ring).area,3) for p in pieces for ring in p.interiors])
    print(values,flush=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        finish(Path(tmp))
        assert digest(Path(tmp)/'T_Ground_C2.png')==info['hashes']['T_Ground_C2.png']
    report=compare()
    save(OUT/'ground_check.json',dict(hashes=info['hashes'],ground_hash=info['ground_hash'],
        control_hash=info['control_hash'],stale_fixture_rejected=True,vector_repeat=True,
        texture_repeat=True,C1=read(PRIOR/'ground_check.json')['C1'],C2=values,
        comparison=report['methods']))

if __name__=='__main__':audit()
