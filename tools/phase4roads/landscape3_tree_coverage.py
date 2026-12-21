"""Report projected envelopes separately for urban and bank samples."""
from landscape3_tree import (OUT,PREV,CODES,sh,np,read,save,hull,ground)
from landscape2_tree_coverage import proxy, label, raster, envelopes, PAPER, INK
from PIL import Image, ImageDraw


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
    if area=='C1':
        assert summary['before']==summary['after']
        return summary
    if area=='C2':
        for key,hit in [('before',first|original),('after',now|original)]:
            summary[key+'_spill']=int((~mapped & hit).sum())
            summary[key+'_misses']={name:int(((d['lulc'][mask]==code)&~hit).sum())
                for name,code in [('road',23),('structure',24),('other_impervious',25),('turf',26),('wooded',41)]}
            assert sum(summary[key+'_misses'].values())==int((mapped&~hit).sum())
        assert summary['points']==34063 and summary['mapped']['any']==10886
        assert summary['before']==read(PREV/'coverage.json')['C2']['after']
        image=Image.new('RGB',(1800,1030),PAPER)
        draw=ImageDraw.Draw(image)
        label(draw,42,18,'Canopy around Charles Street',43,bold=True)
        label(draw,44,85,'Projected crowns on the same 34,063 one-metre samples across the three blocks',25)
        for j,(title,k,hit) in enumerate([('2021 land cover','mapped',mapped),
                ('Landscape 02','before',first|original),('Landscape 03','after',now|original)]):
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
    fw=3
    px=lambda a,b:(80+round((a-np.floor(x.min()))*fw),156+round((np.ceil(y.max())-b)*fw))
    patch=raster(d,mask,x,y,original,area)
    size=(patch.width*fw,patch.height*fw)
    image=Image.new('RGB',(size[0]+160,size[1]+293),PAPER)
    image.paste(patch.resize(size,Image.Resampling.NEAREST),(80,156))
    draw=ImageDraw.Draw(image)
    label(draw,45,17,'Charles Street',34,bold=True)
    label(draw,45,76,f"{len(current)} estimated trees   ·   North ↑",23)
    old_ids={t['id']:t for t in old_rows}
    for t in current:
        ring=[px(a,b) for a,b in hull(t).exterior.coords]
        draw.polygon(ring,fill=('#488064' if 'Broad' in t['mesh'] else '#78a05b'),
                     outline='#28593e',width=2)
    for t in current:
        a,b=px(t['x'],t['y'])
        n=3
        prev=old_ids.get(t['id'],{})
        changed=any(prev.get(k)!=t[k] for k in ('yaw_deg','mesh','scale'))
        draw.ellipse((a-n,b-n,a+n,b+n),fill='#ffcd6c' if changed else '#fffeee',outline=INK)
    label(draw,48,178+size[1],'Gold dots mark refitted crowns. Cream dots mark unchanged crowns.',21,bold=True)
    label(draw,48,218+size[1],'Tree outlines include foliage gaps. Terrain and paving are estimates.',20)
    image.save(OUT/'plan.png')
    return summary


def coverage():
    d,prev=ground()
    rows=read(OUT/'placements.json')['placements']
    counts={area:sample(area,d,prev['placements'],rows) for area in ('C2','C1')}
    counts['caution']='2021 canopy measures fit to the optimization target. Tree and retained proxy convex hulls at 1m centers fill gaps. Underwater and no-data cells remain in the bank denominator.'
    save(OUT/'coverage.json',counts)
    print(counts)

if __name__=='__main__':
    coverage()
