"""Audit masks in texture space before importing the isolated trial."""
import csv
from landscape_ground import (OUT, SOURCE, DIGEST, ORIGIN, ROADS, triangles, sites, sample_lulc,
                              read, save, digest, Image, np, sh, pyproj)
from landscape_ground_finish import footprint


def check():
    assert digest(SOURCE)==DIGEST
    m = read(OUT/'textures.json')
    for f,h in m['hashes'].items():
        assert digest(OUT/f)==h
    d = dict(np.load(OUT/'ground.npz'))
    audit = {}
    # Exercise both sides of both raster axes with a two-pixel fixture.
    tiny = np.arange(4).reshape((2,2))
    for x,y in [(-.001,0),(0,-.001),(2,0),(0,2)]:
        try:
            sample_lulc(tiny,np.array([1589535+x]),np.array([1854793-y]))
        except ValueError:
            continue
        raise AssertionError('accepted an off-raster point')
    u,v = pyproj.Transformer.from_crs(ORIGIN,5070,always_xy=True).transform(d['x'],d['y'])
    raw = sample_lulc(np.asarray(Image.open(SOURCE)),u,v)
    assert np.array_equal(raw,d['lulc'])
    wet = raw==51
    with (SOURCE.parent/'crosswalk.csv').open() as handle:
        codes = {int(row['value']):row['lulc'] for row in csv.DictReader(handle)}
    assert codes[51]=='Riverine Wetlands Herbaceous' and wet.sum()==4
    assert np.all(d['area'][wet]=='C1') and np.all(d['class_id'][wet]==3)
    audit['wetland_51'] = dict(meaning=codes[51], finish='rough herbs',
                                xy=np.column_stack((d['x'][wet],d['y'][wet])).tolist())
    for area,site in sites().items():
        use = d['area']==area
        alpha = np.asarray(Image.open(OUT/('T_Ground_'+area+'.png')))[:,:,3]
        l,b,r,t = m['bounds'][area]
        pix = alpha.shape[0]//(r-l)
        # Recompute UE world-to-texture from XY centimetres at every sample.
        x,y = d['x'][use]*100,-d['y'][use]*100
        i,j = np.int32((x-100*l)*pix/100),np.int32((y+100*t)*pix/100)
        centers = alpha[j,i]>0
        # The pixel may be nonzero where a different material owns the
        # surface. Independently check each such tap against walking faces.
        pavement = read(ROADS/('geo/region/'+area+'.json'))['terrain']
        is_walk = np.isin(pavement['material'],['SiteSlab','SiteBrick'])
        faces = sh.polygons(triangles(pavement)[is_walk,:,:2])
        pts = sh.points(d['x'][use],d['y'][use])
        walk = np.zeros(len(pts),bool)
        walk[sh.STRtree(faces).query(pts,predicate='intersects')[0]] = True
        hidden = centers & walk & ~d['ground'][use]
        inferred = centers & ~hidden & (d['class_id'][use]==0)
        assert np.all(d['ground'][use][inferred])
        assert np.all(np.isin(d['lulc'][use][inferred],[20,23]))
        # Pixel centers fall on four-way sample joins. Check every texel
        # used by a bilinear sample on protected locations independently.
        protect = (d['class_id'][use]==0)&~(d['ground'][use]&np.isin(d['lulc'][use],[20,23]))&~walk
        for dy in [-1,0]:
            for dx in [-1,0]:
                assert np.all(alpha[j[protect]+dy,i[protect]+dx]==0)
        baseline = OUT/'firstPass'/('T_Ground_'+area+'.png')
        if baseline.exists():
            previous = np.asarray(Image.open(baseline))[:,:,3]
            assert not np.any((previous>0)&(alpha==0))
        # Intersect complete texel footprints with nearby building outlines.
        rows,cols = np.where(alpha>0)
        xx = l+(cols+.5)/pix
        yy = t-(rows+.5)/pix
        walls = footprint(area,site)
        outside = sh.difference(sh.box(l,b,r,t),site)
        danger = sh.union(walls,outside)
        sh.prepare(danger)
        near = sh.intersects_xy(danger.buffer(1),xx,yy)
        rad = .5/pix
        tile = sh.box(xx[near]-rad,yy[near]-rad,xx[near]+rad,yy[near]+rad)
        hits = tile[sh.intersects(danger,tile)]
        overlap = float(sh.area(sh.intersection(hits,danger)).sum())
        assert overlap<1e-8, (area,overlap)
        audit[area] = dict(overlap_m2=overlap,active_texels=len(rows),
                           centers_painted=int((centers&~hidden).sum()),held_or_excluded_activated=int(inferred.sum()),
                           hidden_by_walk_slot=int(hidden.sum()),
                           inferred_visual_road_20_23=int(inferred.sum()),other_held_or_excluded_activated=0,
                           source_centers=int(use.sum()),terrain_revision=read(OUT/'ground.json')['areas'][area]['grade_revision'])
    audit['hashes'] = m['hashes']
    save(OUT/'ground_check.json',audit)
    print(audit)

if __name__=='__main__':
    check()
