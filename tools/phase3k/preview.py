"""Generate an instant orthographic sketch while editing 3K. No render engine."""
from html import escape
from math import ceil


def preview(path, edges, colors, walls, grade, study):
    def paint(k):
        return '#'+''.join(f'{round(x**(1/2.2)*255):02x}' for x in colors[k])
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1240" '
           'viewBox="0 0 1440 1240" font-family="Segoe UI,sans-serif" fill="#163832">',
           '<rect width="100%" height="100%" fill="#f7f5ed"/>']
    def text(x,y,body,size=17,bold=False,align='start',fill='#163832'):
        weight = 'bold' if bold else 'normal'
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
                   f'font-weight="{weight}" text-anchor="{align}">{escape(body)}</text>')
    def shape(pts,color,outline='none'):
        p=' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)
        out.append(f'<polygon points="{p}" fill="{color}" stroke="{outline}"/>')

    def profile(e,base,height,ratio,axis,offset,ground=None):
        """Draw the opening masks from the same vectors as the engine transfer."""
        def point(s,z):
            t = e.xy(s,0)[axis]
            return offset+ratio*t,base-ratio*(z-height)
        if ground is None:
            samples = ceil(e.L/.45)
            points = [(s,grade(e.xy(s,.08))) for s in
                      (e.L*i/samples for i in range(samples+1))]
        else:
            points = [(0,ground),(e.L,ground)]
        field = [*points,(e.L,e.Z),(0,e.z)]
        shape([point(*p) for p in field],paint(walls[e.group][e.name]),'#6a695d')
        for k,pts,_ in e.panels:
            shape([point(*p) for p in pts],paint(k))
        # The game wall and its doorway pads overlap the ground by design.
        # Show the finished grade instead of the buried ends in this drawing.
        shape([point(*p) for p in points]+[point(e.L,height-1.35),point(0,height-1.35)],'#f7f5ed')

    def axis_caption(y,title,note):
        text(54,y,title,21,True)
        text(1386,y,note,16,align='end')
        shape([(54,y+13),(1386,y+13),(1386,y+14),(54,y+14)],'#aaad9f')

    text(54,39,'FREDERICKSBURG    /    MARKET SQUARE     +     3K.3    /    WORKING ELEVATIONS',16,True,fill='#a43d24')
    text(54,95,'Street rhythm and skyline',42,True)
    text(54,132,'Generated directly from the greybox. Frontage modules and openings are estimates. Inspect the Unreal views for perspective and depth.',18)
    shops = [e for e in edges if any(role=='display' for _,_,role in e.panels)]
    axis_caption(185,'Caroline     /     William to George','The retained frontage and the alley are shown as gaps in this strip.')
    for e in shops:
        if e.n[0]<-.99:
            profile(e,371,11.3,12.7,1,-46)
    for v,t in [(31,'922–924'),(41,'Alley')]:
        text(-46+12.7*v,326,t,14,True,'middle')
    text(65,402,'William corner',16)
    text(521,402,'South wall',16)
    text(1364,402,'George corner',16,align='end')
    axis_caption(454,'William     /     Caroline to Princess Anne','Roof study eaves and grade at each storefront')
    for e in shops:
        if e.n[1]<-.99:
            profile(e,714,11.9,18.9,0,-107)
    text(62,748,'Corner wrap',16)
    text(1360,748,'West gable',16,align='end')
    axis_caption(802,'St. George’s     /     George Street elevation','Princess Anne face at right   ·   estimated tower tip')
    for e in edges:
        if e.name=='Church_Nave' and e.n[1]>.99 and not e.fixed:
            profile(e,1076,17.5,19,0,67-59.8*19)
        if e.name=='Church_Nave' and e.n[0]>.99 and not e.fixed:
            profile(e,1186,19,6.55,1,1137-90.53*6.55)
    def tower(x,z):
        return 1137+(x-90.53)*6.55,1186-(z-19)*6.55
    for e in edges:
        if e.name=='Church_Tower' and e.n[0]>.99:
            profile(e,1186,19,6.55,1,1137-90.53*6.55,19.25)
            shape([tower(x,z) for x,z in [(96.53,41.9),(103.47,41.9),(101.87,47.65),
                    (100.05,66.46),(99.95,66.46),(98.13,47.65)]],paint('copper'))
            shape([tower(x,z) for x,z in [(99.91,66.44),(100.09,66.44),(100.09,67.59),(99.91,67.59)]],paint('copper'))
            shape([tower(x,z) for x,z in [(99.62,67.14),(100.38,67.14),(100.38,67.28),(99.62,67.28)]],paint('copper'))
        if e.name=='Church_Belfry_1':
            shape([tower(x,z) for x,z in [(98.96,42.10),(101.04,42.10),(101.04,45.95),
                    (100,47.35),(98.96,45.95)]],paint('cream'))
            for k,pts,_ in e.panels:
                shape([tower(98.96+s,z) for s,z in pts],paint(k))
    text(745,885,'Entry footprints',18,True)
    text(745,914,'Princess Anne facade in plan',15)
    z=35
    def plan(u,v):
        return 740+(v-90)*18,940+(u-88)*z
    shape([plan(u,v) for u,v in [(88,90.53),(88,107.25),(88.58,107.25),
          (88.58,103.04),(89.94,103.04),(89.94,96.96),(88.58,96.96),(88.58,90.53)]],paint('pale'))
    for flight in study['flights']:
        u,v,w = flight['u'],flight['v'],flight['width']
        x,y=plan(u,v-w/2)
        out.append(f'<rect x="{x}" y="{y}" width="{w*18}" height="{(flight["toe"]-u)*z}" stroke="#705e46" fill="{paint("steps")}"/>')
        tread = (flight['toe']-u-flight['landing'])/(flight['risers']-1)
        for i in range(flight['risers']-1):
            py = y+(flight['landing']+tread*i)*z
            out.append(f'<path d="M{x} {py}h{w*18}" stroke="#705e46"/>')
    text(745,1122,'Street level to threshold at 20.35 m NAVD 88',14)
    text(745,1146,'Five rises at left and six at center and right.',14)
    text(66,1123,'Six arched openings face George Street in the 2022 DHR photograph.',16)
    text(66,1157,'The lower entrance is an estimate based on the register description.',16)
    text(66,1201,'Local study only    /    VGIN · USGS    /    See the 3K.2 evidence record for photographic references.',14)
    path.write_text('\n'.join(out+['</svg>']),encoding='utf8')
