"""Measure projected crown envelopes on the same 1 m sample as the canopy study."""
from landscape_tree import OUT, ROOT, np, sh, read, save, field, ASSETS, math
from PIL import Image, ImageDraw, ImageFont


def comparison(d, selection, x, y, mapped, before, after, hull, result):
    """Matched sample centers. Draw envelopes at the same scale in each view."""
    background = '#f8f7f2'
    image=Image.new('RGB',(1800,1010),background)
    canvas=ImageDraw.Draw(image)

    def label(x,y,s,size=24,bold=False,color='#223832'):
        file='segoeuib.ttf' if bold else 'segoeui.ttf'
        canvas.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/'+file,size),fill=color)

    label(42,20,'Charles Street and adjoining blocks',45,True)
    label(44,83,'Crown cover on the same 34,063 one-metre samples across three blocks',26)
    label(1638,80,'North ↑',25,True)
    panel=[('2021 land cover','mapped',mapped),('Original greybox','original',before),
           ('Tree trial','hulls_and_remaining',hull|after)]
    for k,(title,key,covered) in enumerate(panel):
        left=42+579*k
        canvas.line((left,144,left+548,144),fill='#a4afa6',width=2)
        label(left,161,title,29,True)
        stats=result[key]
        label(left,204,f"{stats['percent']:.2f}%    {stats['any']:,} samples",23,color='#277253')
        # Underlay comes from the current trial. It is identical in all three panels.
        base=np.full((294,233,3),[248,247,242],np.uint8)
        paint=np.array([[229,223,211],[223,232,209],[223,232,209],[223,232,209],[212,205,189],[227,218,198]],np.uint8)
        colors=paint[d['class_id'][selection]]
        colors[~d['ground'][selection]]=(192,193,188)
        colors[covered]=(45,123,84)
        base[np.int32(377.5-y),np.int32(x+480.5)]=colors
        image.paste(Image.fromarray(base).resize((466,588),Image.Resampling.NEAREST),(left+40,258))
    canvas.line((42,872,1756,872),fill='#a4afa6',width=2)
    label(42,891,'Green marks historical cover, original proxy footprints or projected tree envelopes including remaining proxies.',25,True)
    label(42,935,'Tree envelopes fill gaps between branches. All trunk locations are estimates. Ground context uses Roads 06 in each view.',23)
    label(42,973,'USGS Chesapeake Bay 2024 edition (2021, CC0)   /   2022 USGS 3DEP   /   Fredericksburg landscape trial',18)
    image.save(OUT/'comparison.png')


def measure():
    d,_ = field()
    rows = read(OUT/'placements.json')['placements']
    selection=d['area']=='C2'
    x,y = d['x'][selection],d['y'][selection]
    mapped = np.isin(d['lulc'][selection],[23,24,25,26,40,41,53,54,63,64,73,74])
    prev = read(OUT/'proxy.json')['old']
    old = sh.union_all([sh.Polygon(o['polygon']) for o in prev])
    kept = sh.union_all([sh.Polygon(o['polygon']) for o in prev if not o['removed']])
    disk = np.zeros(len(x),bool)
    hull = np.zeros(len(x),bool)
    source = {}
    for name in ASSETS:
        path=ROOT/f'Saved/phase4a1/transfer/{name}.json'
        if not path.is_file():
            break
        m = read(path)['meshes'][0]
        source[m['name']] = sh.get_coordinates(sh.MultiPoint(np.asarray(m['vertices'])[:,:2]).convex_hull)
    for t in rows:
        if t['area']!='C2':
            continue
        disk |= (x-t['x'])**2+(y-t['y'])**2<=t['radius_m']**2
        if t['mesh'] in source:
            a = math.radians(t['yaw_deg'])
            c,s = math.cos(a),math.sin(a)
            ring = source[t['mesh']] @ np.array([[c,-s],[s,c]])*t['scale'][0]+[t['x'],t['y']]
            hull |= sh.intersects_xy(sh.Polygon(ring),x,y)
    count=lambda arr:dict(any=int(arr.sum()),on_mapped=int((arr&mapped).sum()),percent=round(100*arr.mean(),2))
    before,after=sh.intersects_xy(old,x,y),sh.intersects_xy(kept,x,y)
    result=dict(points=len(x),mapped=count(mapped),original=count(before),remaining=count(after),
                nominal_disks=count(disk),disks_and_remaining=count(disk|after),
                caution='Max radius discs and convex hulls fill gaps in foliage. No claim of actual 2026 coverage.')
    if len(source)==len(ASSETS):
        result.update(projected_hulls=count(hull),hulls_and_remaining=count(hull|after))
        comparison(d,selection,x,y,mapped,before,after,hull,result)
    print(result)
    save(OUT/'coverage.json',result)

if __name__=='__main__':
    measure()
