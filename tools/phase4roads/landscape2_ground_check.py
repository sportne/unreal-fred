"""Independent source and geometric audits for the frozen Landscape 02 trial."""
from landscape2_ground import *
from landscape_ground_finish import footprint,BOUNDS
from landscape2_ground_edges import paths,automatic
from landscape_ground import DIGEST,SOURCE
from collections import Counter


def audit():
    data=dict(np.load(OUT/'ground.npz'))
    old=dict(np.load(BASE/'ground.npz'))
    assert digest(SOURCE)==DIGEST
    for name in ['x','y','z','lulc','ground']:
        assert np.array_equal(data[name],old[name],equal_nan=True)
    for name in ['class_id','eligible','clearance']:
        assert np.array_equal(data['initial_'+name],old[name],equal_nan=True)
    info=read(OUT/'textures.json')
    assert all(digest(OUT/f)==h for f,h in info['hashes'].items())
    check=dict(hashes=info['hashes'])
    controls=paths(data)
    placements=read(OUT.parent/'trees/placements.json')['placements']
    for area,site in sites().items():
        use=(data['area']==area)
        assert digest(ROADS/f'geo/region/{area}.json')==read(OUT/'ground.json')['areas'][area]['grade_revision']
        assert digest(OUT/(area+'_naip.jpg'))==read(BASE/(area+'_naip.json'))['sha256']
        walls=footprint(area,site)
        l,b,r,t=BOUNDS[area]
        alpha=np.asarray(Image.open(OUT/f'T_Ground_{area}.png'))[:,:,3]
        pix=alpha.shape[1]//(r-l)
        yy,xx=np.where(alpha>0)
        x=l+(xx+.5)/pix
        y=t-(yy+.5)/pix
        danger=sh.union(sh.box(l,b,r,t).difference(site),walls)
        if area=='C1':
            m=read(ROOT/'Saved/phase4c/c1/blender/publish/current.json')
            wet=next(item for item in m['meshes'] if item['kind']=='water')
            pos=next(i['position'] for i in m['instances'] if i['mesh']==wet['name'])
            tri=sh.polygons((triangles(wet)+pos)[:,:,:2])
            danger=sh.union(danger,sh.union_all(tri[sh.intersects(tri,site)]))
        near=sh.intersects_xy(danger.buffer(.2),x,y)
        rad=.5/pix
        tiles=sh.box(x[near]-rad,y[near]-rad,x[near]+rad,y[near]+rad)
        sh.prepare(danger)
        overlap=float(sh.area(sh.intersection(tiles[sh.intersects(danger,tiles)],danger)).sum())
        assert overlap<1e-8, (area,overlap)
        hard=sh.union_all([p for _,kind,p in controls[area]])
        new=use&data['ground']
        trees=[row for row in placements if row['area']==area]
        seps=[]
        for tree in trees:
            q=sh.Point(tree['x'],tree['y'])
            i,=np.where((data['x']==q.x)&(data['y']==q.y))[0]
            assert data['eligible'][i] and not data['hardscape'][i]
            seps.append(q.distance(hard))
        assert not seps or min(seps)>=1.5
        oldhard=new&(old['class_id']==4)
        revised=new&(data['class_id']==4)
        known=sh.contains_xy(automatic(data,area),data['x'][new],data['y'][new])
        j,i=np.int32((t-data['y'])*pix),np.int32((data['x']-l)*pix)
        active=np.zeros(len(j),bool)
        active[use]=alpha[j[use],i[use]]>0
        check[area]=dict(overlap_m2=overlap,active_texels=len(xx),
            centers_painted=int((active&new).sum()),source_centers=int(use.sum()),
            excluded_hidden_by_other_materials=int((active&~new).sum()),
            reserved_prior_conflicts=int((new&(old['class_id']==0)).sum()),
            prior_hard=int(oldhard.sum()),kept_hard=int((oldhard&revised).sum()),
            prior_hard_to_turf=int((oldhard&(data['class_id']==1)).sum()),
            prior_hard_to_litter=int((oldhard&(data['class_id']==2)).sum()),
            additional_hard=int((revised&~oldhard).sum()),
            autonomous_hard=int(known.sum()),
            autonomous_kept_hard=int((known&oldhard[new]).sum()),
            tree_count=len(trees),minimum_clearance_m=min(seps) if seps else None)
        print(area,check[area],flush=True)
    save(OUT/'ground_check.json',check)

if __name__=='__main__':
    audit()
