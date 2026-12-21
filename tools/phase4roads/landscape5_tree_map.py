"""North-up one metre plots for the five landscape pilots."""
from PIL import Image,ImageDraw,ImageFont
from landscape5_tree import OUT,GROUND,SITES,read,np,CACHE,sh,hull,CODES


def run():
    data=dict(np.load(GROUND/'ground.npz'))
    rows=read(OUT/'placements.json')['placements']
    summary=read(OUT/'coverage.json')
    img=Image.new('RGB',(1460,2020),'#f7f6f1')
    d=ImageDraw.Draw(img)
    def label(x,y,txt,size=19,b=False):
        f='segoeuib.ttf' if b else 'segoeui.ttf'
        d.text((x,y),txt,font=ImageFont.truetype('C:/Windows/Fonts/'+f,size),fill='#143b35')
    label(35,20,'Canopy over five 128 m windows',37,True)
    label(36,81,'1 m samples   ·   North ↑   ·   Estimated bases in gold   ·   Whole retained proxies in blue-green   ·   New crown envelopes in green')
    for j,title in enumerate(['2021 canopy target','Before','After']):
        label(280+390*j,120,title,23,True)
    for i,(site,meta) in enumerate(SITES.items()):
        y=170+355*i
        area=meta['area']
        info=summary[site]
        group=[r for r in rows if r['site']==site]
        label(35,y+10,site,24,True)
        label(35,y+48,meta['location'])
        label(35,y+103,f"{len(group)} new trees",22,True)
        label(35,y+141,f"{len(info['retired_ids'])} proxies retired")
        label(35,y+171,f"{len(info['retained_ids'])} proxies kept")
        label(35,y+230,'On mapped canopy')
        label(35,y+262,f"{info['before']['on_mapped']:,} → {info['after']['on_mapped']:,}",24,True)
        w=data['site']==site
        xy=np.column_stack([data['x'][w],data['y'][w]])
        prior={o['id']:sh.Polygon(o['outline']) for o in read(CACHE/(area+'.json'))['objects']}
        def hit(shapes):
            return sh.intersects_xy(sh.union_all(shapes),*xy.T)
        for j,key in enumerate(('mapped','before','after')):
            x=280+390*j
            color=np.full((len(xy),3),[225,228,206],np.uint8)
            color[~data['ground'][w]]=[191,191,183]
            color[data['hardscape'][w]]=[197,186,167]
            color[data['median'][w]]=[232,205,163]
            if key=='mapped':color[np.isin(data['lulc'][w],CODES)]=[43,110,71]
            else:
                ids=info['retained_ids']+(info['retired_ids'] if j==1 else [])
                color[hit([prior[k] for k in ids])]=[66,125,133]
                if j==2:color[hit([hull(t) for t in group])]=[43,110,71]
            img.paste(Image.fromarray(color.reshape(128,128,3)).resize((310,310),Image.Resampling.NEAREST),(x,y))
            if j==2:
                for r in group:
                    u=x+(r['x']-meta['bounds'][0])*310/128
                    v=y+(meta['bounds'][3]-r['y'])*310/128
                    d.ellipse((u-2,v-2,u+2,v+2),fill='#ffcd61')
            label(x,y+312,f"{info[key]['any']:,} samples   ·   {info[key]['percent']:.2f}%")
    label(35,1960,'USGS Chesapeake Bay 2024 edition (2021)   /   USGS 3DEP (2022)   /   Convex outlines fill foliage gaps. Historical fit only.')
    img.save(OUT/'comparison.png')
    for site,meta in SITES.items():
        panel=Image.new('RGB',(512,512),'#f7f6f1')
        draw=ImageDraw.Draw(panel)
        f=lambda p:((p[0]-meta['bounds'][0])*4,(meta['bounds'][3]-p[1])*4)
        prior=read(CACHE/(meta['area']+'.json'))['objects']
        for o in prior:
            if o['id'] in summary[site]['retained_ids']:
                draw.polygon([f(p) for p in o['outline']],fill='#69a0a4',outline='#486c74')
        for t in rows:
            if t['site']==site:
                draw.polygon([f(p) for p in hull(t).exterior.coords],fill='#478463',outline='#213e30')
                u,v=f((t['x'],t['y']))
                draw.ellipse((u-2,v-2,u+2,v+2),fill='#ffcd61')
        panel.save(OUT/(site+'.png'))


if __name__=='__main__':run()
