"""Report projected envelopes separately for urban and bank samples."""
from landscape2_tree import (OUT,PREV,ROOT,ROADS,CODES,PHOTO_ONLY,sh,np,read,save,
                             hull,ground,triangles)
from PIL import Image,ImageDraw,ImageFont

PAPER='#faf8f2'
INK='#18372f'


def label(draw,x,y,text,pt=22,color=INK,bold=False):
    f='segoeuib.ttf' if bold else 'segoeui.ttf'
    draw.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/'+f,pt),fill=color)


def envelopes(rows):
    return sh.union_all([hull(t) for t in rows])


def raster(d,mask,x,y,hit,area,alpha=None):
    # North up. Draw only the local grid, with one sample per pixel.
    l,b,r,t=int(np.floor(x.min())),int(np.floor(y.min())),int(np.ceil(x.max())),int(np.ceil(y.max()))
    out=np.full((t-b,r-l,3),[250,248,242],np.uint8)
    palette=np.uint8([[224,220,205],[222,230,200],[191,211,177],[206,215,179],[210,192,165],[237,223,190]])
    color=palette[d['class_id'][mask]]
    color[~d['ground'][mask]]=(154,197,206) if area=='C1' else (193,193,188)
    color[hit]=(41,110,79)
    if alpha is not None:
        color[alpha]=(151,112,52)
    out[np.int32(t-.5-y),np.int32(x-l-.5)]=color
    return Image.fromarray(out)


def proxy(area):
    if area=='C2':
        return sh.union_all([sh.Polygon(o['polygon']) for o in read(OUT/'proxy.json')['old'] if not o['removed']])
    pub=read(ROOT/'Saved/phase4c/c1/blender/publish/current.json')
    m,=[m for m in pub['meshes'] if m['kind']=='trees']
    offset=next(v['position'] for v in pub['instances'] if v['mesh']==m['name'])
    f=triangles(m)+offset
    return sh.union_all([sh.MultiPoint(f[o['start']:o['start']+o['count'],:,:2].reshape(-1,2)).convex_hull for o in m['objects']])


def sample(area,d,previous,rows):
    mask=d['area']==area
    x,y=d['x'][mask],d['y'][mask]
    mapped=np.isin(d['lulc'][mask],CODES)
    old_rows=[t for t in previous if t['area']==area]
    current=[t for t in rows if t['area']==area]
    def project(p):
        return sh.intersects_xy(p,x,y)
    original=project(proxy(area))
    first=project(envelopes(old_rows))
    now=project(envelopes(current))
    def count(hit):
        return dict(any=int(hit.sum()),on_mapped=int((mapped&hit).sum()),
                    percent=round(100*float(hit.mean()),2))
    summary=dict(points=len(x),mapped=count(mapped),remaining=count(original),
                 before=count(first|original),after=count(now|original),new_without_proxies=count(now),
                 bases=len(current),new_bases=len(current)-len(old_rows),
                 lost_mapped=int((mapped&first&~now).sum()),gained_mapped=int((mapped&~first&now).sum()),
                 no_data=int((d['lulc'][mask]==0).sum()))
    if area=='C2':
        assert summary['points']==34063 and summary['mapped']['any']==10886
        assert summary['before']==read(PREV/'coverage.json')['hulls_and_remaining']
        image=Image.new('RGB',(1800,1030),PAPER)
        draw=ImageDraw.Draw(image)
        label(draw,42,18,'Canopy around Charles Street',43,bold=True)
        label(draw,44,85,'Projected crowns on the same 34,063 one-metre samples across the three blocks',25)
        for j,(title,k,hit) in enumerate([('2021 land cover','mapped',mapped),
                ('Landscape 01','before',first|original),('Landscape 02','after',now|original)]):
            left=42+579*j
            draw.line((left,139,left+548,139),fill='#a0b8a4',width=2)
            label(draw,left,151,title,29,bold=True)
            label(draw,left,195,f"{summary[k]['percent']:.2f}%    {summary[k]['any']:,} samples",24,'#28604a')
            patch=raster(d,mask,x,y,hit,area)
            image.paste(patch.resize((466,588),Image.Resampling.NEAREST),(left+40,250))
        draw.line((42,864,1756,864),fill='#a0b8a4',width=2)
        label(draw,42,876,'Green shows historical cover or projected crown envelopes including retained proxies.',25,bold=True)
        label(draw,42,919,'Envelopes fill gaps in foliage. All stems are estimated. Shared ground context uses the current preview.',23)
        label(draw,42,970,'USGS Chesapeake Bay 2024 edition (2021, CC0)   /   2022 USGS 3DEP   /   October 2023 USDA NAIP reference',18)
        image.save(OUT/'comparison.png')
    # Show high and low confidence estimates on the same grain as the support data.
    fw=3 if area=='C2' else 16
    px=lambda a,b:(80+round((a-np.floor(x.min()))*fw),156+round((np.ceil(y.max())-b)*fw))
    patch=raster(d,mask,x,y,original,area)
    size=(patch.width*fw,patch.height*fw)
    image=Image.new('RGB',(size[0]+160,size[1]+293),PAPER)
    image.paste(patch.resize(size,Image.Resampling.NEAREST),(80,156))
    draw=ImageDraw.Draw(image)
    label(draw,45,17,'Charles Street' if area=='C2' else 'Chatham Bridge   /   city bank',34,bold=True)
    label(draw,45,76,f"{len(current)} estimated trees   ·   North ↑",23)
    old_ids={t['id'] for t in old_rows}
    for t in current:
        low=(t['x'],t['y']) in PHOTO_ONLY
        ring=[px(a,b) for a,b in hull(t).exterior.coords]
        draw.polygon(ring,fill=('#bb9352' if low else '#488064' if 'Broad' in t['mesh'] else '#78a05b'),
                     outline='#48351b' if low else '#28593e',width=2)
    for t in current:
        a,b=px(t['x'],t['y'])
        n=3 if area=='C2' else 6
        draw.ellipse((a-n,b-n,a+n,b+n),fill='#ffcd6c' if t['id'] not in old_ids else '#fffeee',outline=INK)
    label(draw,48,178+size[1],('Gold dots mark new bases. Cream dots mark retained bases.' if area=='C2' else
                              'Ochre crowns are inferred from imagery and exposed grade alone.'),21,bold=True)
    label(draw,48,218+size[1],('Tree outlines include foliage gaps. Terrain and paving are estimates.' if area=='C2' else
                              'Blue marks excluded water or bed. All stems and crown sizes are estimates.'),20)
    image.save(OUT/('plan.png' if area=='C2' else 'bank.png'))
    return summary


if __name__=='__main__':
    d,prev=ground()
    rows=read(OUT/'placements.json')['placements']
    counts={area:sample(area,d,prev['placements'],rows) for area in ('C2','C1')}
    counts['caution']='Tree and retained proxy convex hulls at 1m centers fill gaps. Underwater and no-data cells remain in the bank denominator.'
    save(OUT/'coverage.json',counts)
    print(counts)
