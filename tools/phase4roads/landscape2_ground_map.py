"""Write matched maps of proposed finishes and a separate no-hand-edits comparison."""
from landscape2_ground_edges import *
from landscape_ground_reference import EXTENTS
from PIL import ImageDraw

PALETTE = [tuple(int(v) for v in k) for k in KEY]
EXCLUDED=(54,63,70)
OUTSIDE=(232,235,232)


def draw(area,d,hand,auto=False):
    l,b,r,t = EXTENTS[area]
    sel=d['area']==area
    cols = np.int32(d['x'][sel]-l)
    rows = np.int32(t-d['y'][sel])
    grid = np.zeros((t-b,r-l),np.uint8)
    ids = d['initial_class_id'][sel] if auto else d['class_id'][sel]
    grid[rows,cols]=np.where(ids==4,1,ids)
    grid[rows[~d['ground'][sel]],cols[~d['ground'][sel]]]=0
    if not auto:
        from scipy import ndimage
        _,nearest=ndimage.distance_transform_edt(grid==0,return_indices=True)
        grid=grid[tuple(nearest)]
    raw = KEY[grid]
    im = Image.fromarray(raw).resize(((r-l)*4,(t-b)*4),Image.Resampling.NEAREST)
    canvas=ImageDraw.Draw(im)
    def project(ring):
        return [(round((x-l)*4),round((t-y)*4)) for x,y in ring.coords]
    def fill(shape,color):
        mask=Image.new('L',im.size)
        dr=ImageDraw.Draw(mask)
        for p in sh.get_parts(shape):
            if p.geom_type!='Polygon':continue
            dr.polygon(project(p.exterior),fill=255)
            for hole in p.interiors:dr.polygon(project(hole),fill=0)
        im.paste(color,mask=mask)
    site=sites()[area]
    if auto:
        fill(automatic(d,area),PALETTE[4])
    else:
        asphalt,concrete=surfaces(hand[area])
        fill(asphalt,PALETTE[4])
        fill(concrete,(180,176,165))
    m=read(ROADS/('geo/region/'+area+'.json'))
    for k in ('terrain','road'):
        tri = triangles(m[k])
        use = (np.array(m[k]['material'])!='Terrain')
        for q in tri[use]:
            if (q[:,0].max()<l or q[:,0].min()>r or q[:,1].max()<b or q[:,1].min()>t):
                continue
            canvas.polygon([((x-l)*4,(t-y)*4) for x,y,_ in q],fill=EXCLUDED)
    fill(footprint(area,site),EXCLUDED)
    if area=='C1':
        water = d['ground'][sel]==False
        for x,y in zip(cols[water],rows[water]):
            canvas.rectangle((4*x,4*y,4*x+3,4*y+3),fill=EXCLUDED)
    fill(sh.box(l,b,r,t).difference(site),OUTSIDE)
    im.save(OUT/(area+('_auto.png' if auto else '_map.png')))


if __name__=='__main__':
    d=dict(np.load(OUT/'ground.npz'))
    hand=paths(d)
    for area in EXTENTS:
        for mode in [False,True]:
            draw(area,d,hand,mode)
