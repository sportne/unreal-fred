from landscape3_ground import *
from landscape_ground_finish import KEY,footprint
from landscape_ground_reference import EXTENTS
from PIL import ImageDraw

def render():
    meta=read(OUT/'decisions.json')
    d=dict(np.load(OUT/'ground.npz'))
    l,b,r,t=EXTENTS['C2']
    use=d['area']=='C2'
    x,y=np.int32(d['x'][use]-l),np.int32(t-d['y'][use])
    grid=np.zeros((t-b,r-l),np.uint8)
    c=d['class_id'][use]
    grid[y,x]=np.where(c==4,1,c)
    _,nearest=nd.distance_transform_edt(grid==0,return_indices=True)
    image=Image.fromarray(KEY[grid[tuple(nearest)]]).resize(((r-l)*4,(t-b)*4),Image.Resampling.NEAREST)
    def fill(p,color):
        mask=Image.new('L',image.size)
        pen=ImageDraw.Draw(mask)
        def frame(ring):
            return [((x-l)*4,(t-y)*4) for x,y in ring.coords]
        for part in sorted(sh.get_parts(p),key=lambda g:-g.area):
            if part.geom_type!='Polygon':continue
            pen.polygon(frame(part.exterior),fill=255)
            for ring in part.interiors:pen.polygon(frame(ring),fill=0)
        image.paste(color,mask=mask)
    for row in meta['controls']['C2']:
        fill(sh.geometry.shape(row['polygon']),(136,143,158) if row['finish']=='asphalt' else (180,176,165))
    site=sites()['C2']
    m=read(GEO)['terrain']
    p=sh.polygons(triangles(m)[np.array(m['material'])=='Terrain',:,:2])
    terrain=sh.union_all(p[sh.intersects(p,site)])
    fill(site.difference(terrain).union(footprint('C2',site)),(54,63,70))
    fill(sh.box(l,b,r,t).difference(site),(232,235,232))
    image.save(OUT/'C2_map.png')

if __name__=='__main__':render()
