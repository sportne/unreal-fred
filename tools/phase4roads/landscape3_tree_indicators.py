"""Check changes using raw imagery and unclassified elevation without a 2021 filter."""
from PIL import Image
from landscape3_tree import (OUT,PREV,GROUND,ground,read,save,digest,cKDTree,
                             np,sh,hull)
from landscape_ground import sites
from landscape_tree import gather
from landscape2_tree_coverage import envelopes,proxy


def compare():
    d,prior=ground()
    site=sites()['C2']
    k=d['area']=='C2'
    xy=np.column_stack((d['x'][k],d['y'][k]))
    old={r['id']:r for r in prior['placements'] if r['area']=='C2'}
    new={r['id']:r for r in read(OUT/'placements.json')['placements'] if r['area']=='C2'}
    assert set(old)==set(new)
    changed=[key for key in new if any(old[key][f]!=new[key][f] for f in ('scale','yaw_deg','mesh'))]
    for key in changed:
        assert site.covers(hull(new[key])) and site.covers(hull(old[key])),key

    # 2023 NAIP October color. Average the 4x4 pixels representing each
    # sample, then test the green channel versus red/blue. Grass can pass,
    # shadow, deciduous color or brown evergreen needles can fail.
    img=GROUND/'C2_naip.jpg'
    info=read(img.with_suffix('.json'))
    assert digest(img)==info['sha256']
    left,bottom,right,top=info['bounds_en_m']
    image=np.asarray(Image.open(img))
    assert image.shape[:2]==((top-bottom)*4,(right-left)*4)
    means=image.reshape(top-bottom,4,right-left,4,3).mean(axis=(1,3))
    r,g,b=means[np.int32(top-xy[:,1]),np.int32(xy[:,0]-left)].T
    green=2*g-r-b

    # A separate 3DEP peak test. Do not consult LULC. No inference on roofs,
    # roads, etc. where the project ground elevation is absent.
    a=gather()
    dist,ix=cKDTree(xy).query(a[:,:2])
    heights=a[:,2]-d['z'][k][ix]
    ok=(dist<.71)&d['ground'][k][ix]&(heights>4)&(heights<36)
    cloud=a[ok,:2]
    heights=heights[ok]
    tree=cKDTree(cloud)
    peaks=np.zeros(len(xy))
    np.maximum.at(peaks,ix[ok],heights)
    # Maxima in 3 m neighborhoods, at least three distinct elevated returns.
    maxima=np.array([idx for idx in np.flatnonzero(peaks>5)
                     if len(near:=tree.query_ball_point(xy[idx],3.))>=3 and
                     peaks[idx]>=np.max(heights[near])])
    before,after=[sh.intersects_xy(sh.union_all([envelopes(rows.values()),proxy('C2')]),*xy.T)
                  for rows in (old,new)]
    peak=np.zeros(len(xy),bool)
    peak[maxima]=True
    def summary(mask):
        return dict(samples=int(mask.sum()),mean_green_excess=round(float(green[mask].mean()),2),
                    green_over_10=int(np.sum((green>10)&mask)),
                    grade_available=int(np.sum(d['ground'][k]&mask)),
                    return_above_4m=int(np.sum((peaks>4)&mask)),local_peaks=int(np.sum(peak&mask)))
    edge=[]
    old_xy=cKDTree([[t['x'],t['y']] for t in old.values()])
    for p in [(-371.5,177.5),(-376.5,258.5),(-426.5,259.5)]:
        near=tree.query_ball_point(p,4.5)
        top=cloud[near[np.argmax(heights[near])]]
        edge.append(dict(xy=list(p),high_in_4p5=len(near),peak_height=round(float(max(heights[near])),2),
            peak_m_from_candidate=round(float(np.linalg.norm(top-p)),2),
            peak_m_from_old=round(float(old_xy.query(top)[0]),2),
            local_peaks_within_2p7=int(np.sum(np.linalg.norm(xy[maxima]-p,axis=1)<=2.7))))
    report=dict(before=summary(before),after=summary(after),new=summary(after&~before),
                removed=summary(before&~after),whole=summary(np.ones(len(xy),bool)),
                changed_fully_inside_blocks=len(changed),held_edges=edge,
                placements=digest(OUT/'placements.json'),naip=digest(img),
                caution='Chroma is not a canopy classifier. Unclassified 3DEP also informed heights so these are corroboration checks, not independent ground truth.')
    print(report)
    save(OUT/'indicators.json',report)


if __name__=='__main__':
    compare()
