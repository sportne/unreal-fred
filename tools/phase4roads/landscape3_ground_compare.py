"""Compare already frozen estimates, isolated from automatic inference."""
from landscape3_ground import *
from landscape2_ground_edges import automatic, LINES

def score(test,ref):
    tp=int((test&ref).sum())
    return dict(shared=tp, predicted=int(test.sum()), estimate=int(ref.sum()),
                precision=round(tp/max(1,int(test.sum())),4), recall=round(tp/max(1,int(ref.sum())),4),
                iou=round(tp/max(1,int((test|ref).sum())),4))

def compare():
    prior=dict(np.load(PRIOR/'ground.npz'))
    d=dict(np.load(OUT/'ground.npz'))
    k=(d['area']=='C2')&d['ground']
    x,y=d['x'][k],d['y'][k]
    i,j=np.int32(x-x.min()),np.int32(y-y.min())
    ref=prior['class_id'][k]==4
    variants=dict(original=d['initial_class_id'][k]==4,
                  automatic_02=sh.contains_xy(automatic(d,'C2'),x,y),
                  automatic_03=d['class_id'][k]==4)
    def broad(a):
        grid=np.zeros((j.max()+1,i.max()+1),bool)
        grid[j,i]=a
        u,v=np.mgrid[-2:3,-2:3]
        return nd.binary_opening(grid,structure=u*u+v*v<=4)[j,i]
    wide=broad(ref)
    report=dict(sample_count=int(k.sum()),estimate='Landscape 02 local interpretation. No independent ground truth.',
        strata='Broad survives a radius 2m disk opening on each mask independently. Narrow includes corners and clipped edges.',
        ground_hash=digest(OUT/'ground.npz'),methods={})
    guides=read(PRIOR/'decisions.json')['controls']['C2']
    lines=sh.union_all([sh.geometry.shape(r['polygon']) for r in guides if r['id'] in LINES])
    connectors=sh.contains_xy(lines,x,y)&ref
    for name,p in variants.items():
        w=broad(p)
        result=dict(all=score(p,ref), broad=score(w,wide), narrow=score(p&~w,ref&~wide),
                    narrow_as_broad=int((w&ref&~wide).sum()),
                    connector_hits=int((connectors&p).sum()),connector_centers=int(connectors.sum()))
        report['methods'][name]=result
        print(name,result)
    save(OUT/'comparison.json',report)
    return report

if __name__=='__main__':compare()
