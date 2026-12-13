"""Caroline shopfronts, from the alley south to George.

Original exterior studies in metres. Private visual references only, received
2026-12-12. Camera labels are approximate, so use the overlapping frontages
and city inventory to resolve shop boundaries. Signs are simple lettering,
not reproductions of logos. Concealed openings and recess depths estimated.
The s axis on this street runs from photo right to left.
"""
from math import sin, cos, pi
from kit import point


def detail(e, parts):
    if e.name == 'Alley_South_Gable':
        return alley_service(e)
    if e.side != '-u':
        return False
    task = FRONTS.get(e.name)
    if not task:
        return False
    assert e.orientation == -1
    task(e)
    return True


def oval(e, mat, x, z, w, h, d, back):
    e.solid(mat, [(x+w*.5*cos(i*pi/7), z+h*.5*sin(i*pi/7)) for i in range(14)], d, back)


def stripe(e,mat,s,w,b,t,d):
    """A flat paint joint, without thin grazing faces that alias in sunlight."""
    a,A=s-w*.5,s+w*.5
    pts=[point(*e.xy(x,d),z) for x,z in ((a,b),(A,b),(A,t),(a,t))]
    e.mesh.poly(mat,pts[::e.orientation])


def turned(e,mat,x,z,profile,ratio=1.,segments=10):
    """Lathed display pieces. Profiles start at the supporting surface."""
    angles=[-e.orientation*i*2*pi/segments for i in range(segments)]
    rings=[[point(*e.xy(x+r*cos(a),-.105+ratio*r*sin(a)),z+h) for a in angles]
           for h,r in profile]
    e.mesh.poly(mat,rings[0][::-1])
    for low,high in zip(rings,rings[1:]):
        for j in range(segments):
            e.mesh.poly(mat,[low[j-1],low[j],high[j],high[j-1]],smooth=True)
    e.mesh.poly(mat,rings[-1])


def artwork(e,x,z,w,d,quilt=False):
    """A little landscape or patchwork star in a timber frame."""
    h=w*(1.06 if quilt else .757)
    e.box('Bronze',x,w,z,z+h,d,d-.052)
    e.box('Stone',x,w-.042,z+.021,z+h-.021,d+.009,d-.009)
    y=z+h*.5
    r=w*.39
    stripe(e,'Zinc',x,r*2,y-h*.36,y+h*.36,d+.015)
    if quilt:
        for j in range(8):
            a = j*pi/4
            e.solid('Stone' if j%2 else 'plum',
                    [(x+R*cos(A),y+R*sin(A)) for R,A in
                     ((0,a),(.46*r,a-pi/8),(.93*r,a),(.46*r,a+pi/8))],d+.023,d+.008)
    else:
        oval(e,'Stone',x-r*.63,y+h*.14,.28*r,.28*r,d+.022,d+.013)
        for j,m in enumerate(('Sash','Bronze')):
            f = d+.026+j*.007
            e.solid(m,[(x-r,y-h*.35),(x+r,y-h*.35),
                       (x+r,y+h*(-.14-.11*j)),(x+r*(.28-.8*j),y+h*(.18-.18*j)),
                       (x-r,y-.16*h)],f,d+.006)


def stock(e, x, z, w, item):
    """Quiet forms inside the shallow cases. All depth stays behind the sash.

    These are invented suggestions of merchandise, not evidence of inventory.
    The opaque, view-dependent glass is the backing. Leave ample reflected
    light around the silhouettes, and avoid a city-wide transparency pass.
    """
    if isinstance(item,tuple):
        item,h=item
        e.box('Bronze',x,w-.042,z,z+h-.032,.014,-.211)
        e.box('Sash',x,w,z+h-.033,z+h,.039,-.241)
        e.box('Zinc',x,w-.10,z+.038,z+h-.061,.022,.01)
        z += h
    if item == 'lamp':
        turned(e,'Bronze',x,z,[(0,.129),(.045,.134),(.064,.083)])
        turned(e,'Zinc',x,z,[(.061,.071),(.19,.127),(.307,.092),(.397,.046)])
        turned(e,'Bronze',x,z,[(.369,.039),(.413,.027),(.60,.017)],segments=8)
        turned(e,'Stone',x,z,[(.544,.231),(.824,.13)],.59,12)
        turned(e,'Bronze',x,z,[(.526,.236),(.547,.236)],.59,12)
    elif item == 'books':
        for j,m in enumerate(('Bronze','Stone','Sash','Zinc')):
            h = z+j*.057
            e.box(m,x+(j%2)*.019,.404-.029*j,h,h+.057,-.022-.008*j,-.221)
    elif item == 'volumes':
        for j,m in enumerate(('Zinc','Bronze','Sash','Stone','Bronze','Zinc')):
            h = z+(.311,.37,.361,.312,.368,.319)[j]
            s=x+(j-2.5)*.073
            e.box(m,s,.069,z,h,-.008,-.201)
            e.box('Gold',s,.062,h-.068,h-.049,.001,-.018)
    elif item == 'vase':
        turned(e,'Zinc',x,z,[(0,.083),(.05,.096),(.237,.132),(.303,.123),
                             (.426,.065),(.504,.077)])
        turned(e,'Bronze',x,z,[(.49,.078),(.523,.092)])
    elif item == 'flask':
        turned(e,'Bronze',x,z,[(0,.095),(.044,.12),(.409,.107),(.481,.034),(.664,.033)])
        turned(e,'Gold',x,z,[(.659,.047),(.71,.042)])
    elif item in ('print','quilt'):
        artwork(e,x,z,w,-.138,item=='quilt')
    elif item == 'coffer':
        e.box('Bronze',x,w,z,z+.273,.013,-.238)
        e.box('Sash',x,w+.022,z+.263,z+.295,.021,-.244)
        e.box('Bronze',x,w+.012,z+.295,z+.37,.018,-.239)
        e.box('Gold',x,.08,z+.212,z+.31,.032,.009)
        for j in (-1,1):
            e.box('Zinc',x+j*w*.39,.033,z+.007,z+.364,.026,.011)
    elif item == 'clock':
        e.box('Bronze',x,.476,z,z+.077,-.026,-.211)
        e.arch('Bronze',x,.349,z+.064,z+.562,-.039,-.20)
        oval(e,'Stone',x,z+.37,.292,.292,-.022,-.048)
        for dx,dz in ((.097,.043),(-.021,.066)):
            e.beam('Sash',x,z+.37,x+dx,z+.37+dz,.017,-.014,-.032)
    elif item == 'bowl':
        turned(e,'Bronze',x,z,[(0,.10),(.032,.102)],.76)
        turned(e,'Stone',x,z,[(.029,.083),(.104,.183),(.211,.218)],.62)
        turned(e,'Bronze',x,z,[(.205,.227),(.232,.228)],.62)
    elif item in ('guitar','banjo'):
        # Instruments suggested by the older close-up, supported on a rack.
        e.box('Sash',x,.346,z,z+.043,-.021,-.208)
        e.box('Sash',x,.063,z+.041,z+.196,-.095,-.189)
        if item=='guitar':
            oval(e,'Mahogany',x,z+.241,.433,.354,-.047,-.166)
            oval(e,'Mahogany',x,z+.462,.317,.285,-.049,-.163)
            oval(e,'Sash',x,z+.397,.112,.112,-.036,-.067)
        else:
            oval(e,'Bronze',x,z+.278,.407,.407,-.057,-.17)
            oval(e,'Stone',x,z+.278,.357,.357,-.048,-.081)
        e.box('Bronze',x,.143,z+.215,z+.244,-.024,-.061)
        e.box('Bronze',x,.071,z+.465,z+1.074,-.032,-.111)
        e.box('Mahogany',x,.091,z+1.031,z+1.179,-.028,-.113)
        stripe(e,'Zinc',x,.023,z+.23,z+1.027,-.016)
        for j in (0,1,2):
            e.box('Gold',x,.135,z+1.038+j*.052,z+1.063+j*.052,-.061,-.096)
    elif item == 'candles':
        for j,h in enumerate((.18,.26,.148)):
            s=x+(j-1)*.166
            turned(e,'Zinc',s,z,[(0,.061),(h,.068)],segments=8)
            stripe(e,'Stone',s,.072,z+.028,z+h-.056,-.033)
            turned(e,'Bronze',s,z,[(h-.004,.073),(h+.024,.073)],segments=8)


def showcase(e,a,b,g,t,riser,trim,base,items,transom=0):
    """A 42 cm deep display case with a single reflective back and framed wings."""
    w = b-a
    c = (a+b)/2
    z = g+riser
    assert w>1 and t-z>1.26, (e.name,w,t-z)
    e.reveal(a,b,z,t,.305,trim)
    if base:
        e.box(base,c,w,g-.268,z-.055,.154,-.021)
    e.box(trim,c,w,z-.06,z+.044,.212,-.289)
    e.box('RetailDark',c,w,z,t,-.262,-.312)
    for x in (a+.024,b-.024):
        e.box(trim,x,.049,z,t,.178,-.277)
    e.box(trim,c,w-.075,t-.065,t,.173,-.288)
    if transom:
        h = t-transom
        e.box('RetailGlass',c,w-.08,h,t-.044,.101,-.269)
        e.box(trim,c,w-.079,h-.027,h+.028,.176,-.27)
        for j in range(1,round(w/.85)):
            e.box(trim,a+j*w/round(w/.85),.041,h,t-.059,.152,.086)
    # The tray is set in the recess. Narrow frame and free edge catch the sun.
    e.box('Sash',c,w-.105,z+.042,z+.092,.074,-.263)
    for i,item in enumerate(items):
        s = a+(i+.5)*w/len(items)
        stock(e,s,z+.092,min(.59,w/len(items)*.81),item)
    if w>2.24:
        e.box(trim,c,.046,z+.027,t-transom-.029,.176,.093)


def retailer(e,a,b,c,w,g,t,riser,depth,splay,trim,base,items,transom=0,double=False):
    """Recessed display cabinets flanking a glazed entrance with turned returns."""
    l,r = c-w/2,c+w/2
    X,Y = l-splay,r+splay
    showcase(e,a,X,g,t,riser,trim,base,items[0],transom)
    showcase(e,Y,b,g,t,riser,trim,base,items[1],transom)
    e.inset(X,Y,g,t)
    for i,args in enumerate(((X,.17,l,-depth),(r,-depth,Y,.17))):
        side = e.segment(*args)
        if e.name in ('Caroline_04','Caroline_05','Caroline_02') and i==0:
            # A recessed tray with a solid return to the front case. Keep
            # the merchandise behind the sash and out of the entrance.
            u,v=.485,side.L-.052
            mid=(u+v)*.5
            sill=g+riser
            side.shop(u/2,u,g,t,trim,base,'RetailGlass',width=0,
                      riser=riser,transom=transom,d=.013)
            side.box(base,mid,v-u,g-.26,sill-.04,-.009,-.29)
            side.box(trim,mid,v-u,sill-.049,sill+.007,.026,-.286)
            side.box('RetailGlass',mid,v-u,sill,t,-.262,-.301)
            side.box(trim,mid,v-u,t-.054,t,.011,-.27)
            for j in (u-.021,v+.026):
                side.box(trim,j,.056,g-.16,t,.019,-.282)
            if transom:
                side.box(trim,mid,v-u,t-transom-.024,t-transom+.03,.009,-.283)
            for j,kind in enumerate((('books','volumes') if e.name=='Caroline_02'
                                     else ('bowl','coffer'))):
                stock(side,u+(v-u)*(j+.5)/2,sill+.007,.479,kind)
            continue
        side.shop(side.L/2,side.L,g,t,trim,base,'RetailGlass',width=0,
                  riser=riser,transom=transom,d=.013)
        # Shallow case dressing on the turned returns keeps the displays
        # visible on approach as well as from directly across Caroline.
        if e.name=='Caroline_03' and i==1:
            artwork(side,side.L*.51,g+1.209,.737,.033,True)
            stripe(side,'Bronze',.233,.102,g+.695,t-.605,.022)
    e.threshold(c,Y-X,g,.213,-depth-.12,splay)
    e.box('Ivory',c,Y-X,t-.022,t+.018,.136,-depth-.14)
    e.box('Sash',c,w+.075,g-.037,t+.014,-depth-.082,-depth-.173)
    head = min(g+2.42,t-transom)
    e.glazed_door(c,w,g+.023,head,trim,'RetailGlass',-depth,double)
    e.box('RetailGlass',c,w,head,t,-depth-.038,-depth-.105)
    for u in (l+.026,r-.026):
        e.box(trim,u,.052,head,t,-depth,-depth-.096)
    e.box(trim,c,w-.074,t-.06,t,-depth-.012,-depth-.094)


def alley_service(e):
    # 2018 Wiley square photograph. Door, transom, lamps, stack and gutters
    # are part of the shared context kit. The terrace is at z ~14.42 here.
    if e.side != '+u':
        e.beam('Flashing', .0, e.z, e.L, e.Z, .164, .14, -.05)
        return True
    e.window(4.50, .57, 14.79, 15.68, 'Bronze', 'DarkGlass', 3, 2, recess=.114)
    for s,w,b,t in [(3.20,.26,15.18,15.66), (6.74,.34,14.96,15.69)]:
        e.box('Bronze', s, w, b, t, .066)
        n = round((t-b)/.066)
        for j in range(n):
            z = b + j*(t-b)/n
            e.box('Stone', s, w-.048, z+.025, z+.064, .10, .059, drop=.021)
    repair=e.mat('InfillBrick',{'paint':[.308,.102,.062]})
    e.box(repair, 5.86, .58, 14.77, 15.69, .012)
    # One run of conduit under compact meter cabinets.
    e.box('Flashing', 5.02, .049, 14.29, 15.91, .091)
    for s,h in ((4.72,15.93), (5.03,15.98), (5.04,15.58), (5.40,15.93)):
        e.box('Zinc', s, .229, h-.119, h+.119, .132)
        e.box('Ash', s, .203, h-.098, h+.098, .144, .127)
    e.beam('Zinc', 4.7, 15.85, 5.44, 15.85, .026, .072, .041)
    return True


def alley_shop(e):
    # 920 Caroline. 2025 Wack street photograph, left edge. The display
    # plinth and post are visible. Entry width and second post inferred.
    e.wall('BrickField')
    L = e.L
    c = .53*L
    retailer(e,.275,L-.275,c,1.78,e.ground(c),15.09,.63,1.06,.38,'Ivory','BrickField',
             (('volumes',('books',.312)),(('coffer',.23),'flask')),transom=.55,double=True)
    e.cornice(.0, L, 16.34, 'Flashing', .165)
    plum = e.mat('PlumCanvas',{'finish':'Canvas','tint':[.198,.117,.148,.84,0]})
    e.box(plum, L/2, L-.04, 15.69, 15.79, 1.29, -.014, drop=.82)
    e.box(plum, L/2, L-.03, 14.66, 14.885, 1.301, 1.24)
    e.box(plum, L/2, L-.025, 14.652, 14.682, 1.316, 1.224)
    for sign in (-1,1):
        s = L/2 + sign*(L/2-.146)
        e.box('Ivory', s, .148, e.ground(s)-.22, 14.94, 1.216, 1.065)
        for z in (12.07,14.62):
            e.box('Stone', s, .201, z-.082, z+.082, 1.247, 1.032)
        end = L/2+sign*(L/2-.045)
        side = e.segment(end,0,end,1.26)
        side.solid(plum,[(0,14.67),(1.26,14.67),(1.26,14.89),(0,15.72)],.012,-.012)
    e.box('Flashing', c, .55, 14.58, 14.79, -1.053, -1.11)
    e.sign('920', c, 14.68, .41, .136, 'Ivory', -1.039)


def skin(e,mat,L,b,t,holes,d,back):
    """One coat of cladding, with full returns around a row of windows."""
    last=0.
    for s,w,z,Z in sorted(holes):
        a,A = s-w*.5,s+w*.5
        assert last<a<A<L and b<z<Z<t
        e.box(mat,(a+last)/2,a-last,b,t,d,back)
        e.box(mat,s,w,b,z,d,back)
        e.box(mat,s,w,Z,t,d,back)
        last=A
    e.box(mat,(L+last)/2,L-last,b,t,d,back)


def deco_upper(e, bays, left):
    # HFFI 2014 and caroline917. One stepped slate face over two shells.
    # The middle window grouping straddles the source seam.
    L = e.L
    slate='steel'
    skin(e,slate,L,15.91,20.98,[((v-e.y)/e.t[1],1.065,16.91,19.42) for v in bays],.053,-.142)
    e.box('steel', L/2, L, 20.83, 21., .136, -.185)
    e.box('Flashing', L/2, L, 21., 21.036, .15, -.195)
    e.box('steel', L/2, L, 16.55, 16.76, .156)
    e.box('Zinc', L/2, L, 16.76, 16.81, .169)
    for v in bays:
        s = (v-e.y)/e.t[1]
        assert .55 < s < L-.55
        e.window(s, 1.065, 16.91, 19.42, 'Ivory', 'LightGlass' if v in
                 (55.64,64.49) else 'Glass', 1, 1, recess=.124)
        e.box('Ivory', s, .98, 18.81, 18.885, -.041, -.133)
        e.box('Ivory', s, .06, 16.966, 18.82, -.061, -.126)
        e.box('Flashing', s, 1.095, 19.429, 19.492, .122, .05)
        if 57 < v < 63:
            # Narrow upright relief on the three central bays.
            e.box('Zinc', s, 1.17, 19.495, 20.968, .082, .028)
            for j in range(-3,4):
                x = .169*j
                e.box('steel',s+x,.09,19.548+.039*abs(j),20.922-.039*abs(j),.127,.067)
    for s in ([L-.137,(63.13-e.y)/e.t[1]] if left else [.159,(56.78-e.y)/e.t[1]]):
        e.box('steel', s, .24, 16.61, 21.028, .127, -.025)
        for j in range(-1,2):
            e.box('Zinc', s+j*.067, .031, 16.7, 21.03, .142, .105)


def oldies(e):
    # 918, right-hand antique dealer. Low shelving and taller shop glass.
    L = e.L
    deco_upper(e, (53.90,55.64,57.90,59.90), False)
    c = .525*L
    g = e.ground(c)
    pine = e.mat('DeepPine',[.036,.084,.069,.6,.08])
    retailer(e,.38,L-.38,c,1.39,g,15.31,.41,1.43,.67,'Ivory',pine,
             (('lamp',('coffer',.241)),('volumes','books','vase')))
    # A lower open shelf in the deeper display and a narrow recessed
    # panel on each green kickboard. Maintain the single glass storefront.
    left,right=c+1.365,L-.38
    e.box('Bronze',(left+right)*.5,right-left-.092,g+1.286,g+1.316,.008,-.272)
    stock(e,left+.441,g+1.316,.36,'clock')
    stock(e,right-.458,g+1.316,.38,'flask')
    e.box('Bronze',c-2.645,1.986,g+1.543,g+1.578,.005,-.271)
    stock(e,c-3.08,g+1.578,.51,'books')
    stock(e,c-2.128,g+1.578,.43,'bowl')
    for a,b in ((.38,c-1.365),(left,right)):
        e.box('Sash',(a+b)*.5,b-a-.162,g+.018,g+.303,.162,.142)
        e.box(pine,(a+b)*.5,b-a-.214,g+.048,g+.276,.177,.158)
    for s in (.192,L-.192):
        e.box(pine,s,.386,g-.25,15.365,.186)
        for i in (-1,1):
            stripe(e,'Sash',s+.081*i,.029,g+.11,15.26,.189)
    e.box('steel',L/2,L,15.37,16.59,.078)
    e.box('Ivory',L/2,L,15.29,15.53,.29)
    e.box('Zinc',L/2,L,15.53,15.556,.295)
    e.box('Flashing',c,2.75,15.68,16.388,.131)
    e.box('Ivory',c,2.666,15.726,16.34,.167,.112)
    e.sign('OLDIES BUT GOODIES',c,16.04,2.49,.22,'Sash',.183)


def court_of_shoppes(e):
    # 914-916. The pale signboard lowers the storefront ceiling here.
    L = e.L
    deco_upper(e, (61.90,64.49,66.23), True)
    c = .581*L
    g = e.ground(c)
    pine = e.mat('DeepPine',[.036,.084,.069,.6,.08])
    retailer(e,.30,L-.30,c,1.81,g,14.86,.47,1.26,.49,'Ivory',pine,
             ((('print',.297),'bowl',('flask',.673),'vase'),
              (('volumes',.583),'coffer')),double=True)
    # A pale paneled fascia over the second shop, distinct from the
    # exposed gray sign band next door and picked up by a metal lip.
    face = e.mat('ShopPanel',{'finish':'Panel','tint':[.706,.674,.632,.64,.05]})
    for s in (.145,L-.145):
        e.box(pine,s,.316,g-.24,14.91,.186)
    for s in (1.66,L-.94):
        e.box('Zinc',s,.768,g+.083,g+.368,.162,.139)
        e.box('Sash',s,.722,g+.103,g+.348,.169,.154)
        for j in range(-2,3):
            e.box('Zinc',s+j*.135,.019,g+.108,g+.34,.177,.166)
    e.box(face,L/2,L,14.85,16.46,.168)
    for i in (1,2,3,4):
        e.box('Stone',L*i/5,.016,15.17,16.46,.177,.15)
    e.box(face,L/2,L,16.46,16.535,.199)
    e.box('Ivory',L/2,L,14.815,15.12,.381,.052)
    e.box('Zinc',L/2,L,15.12,15.174,.39,.067)
    e.box('Zinc',c,2.893,15.414,16.187,.198,.156)
    e.box(pine,c,2.822,15.445,16.155,.223,.193)
    e.sign('ANTIQUE',c,15.963,2.52,.27,'Ivory',.239)
    e.sign('COURT OF SHOPPES',c,15.639,2.52,.207,'Ivory',.239)


def vestibule(e, c, w, g, head, depth, wall, trim, double=False, paneled=False,
              pediment=False):
    """Straight-sided entrance cut. No storefront glazing on the jambs."""
    e.inset(c-w/2,c+w/2,g,head)
    D = -depth
    e.threshold(c,w,g,.193,D-.11)
    e.box(wall,c,w,head-.024,head+.016,.105,D-.119)
    for sign in (-1,1):
        e.box(wall,c+sign*(w/2-.027),.058,g,head,.088,D-.095)
    e.box(wall,c,w+.06,g-.028,head+.026,D-.069,D-.164)
    door = min(g+2.306,head-.059)
    if paneled:
        e.box(trim,c,w-.104,g+.009,door,D+.029,D-.075)
        for sign in (-1,1):
            x = c+sign*w*.176
            for b,t in ((.16,.796),(.927,1.824)):
                e.box('Stone',x,w*.302,g+b,g+t,D+.038,D+.025)
                e.box(trim,x,w*.302-.045,g+b+.023,g+t-.023,D+.053,D+.029)
        e.box('RetailDark',c,.215,g+1.896,g+2.151,D+.039,D+.02)
        e.box('Bronze',c+.37*w,.057,g+.937,g+1.084,D+.097,D+.025)
    else:
        n = 2 if double else 1
        W = (w-.105)/n
        for j in range(n):
            x = c+W*(j-(n-1)/2)
            e.box(trim,x,W-.006,g+.011,door,D+.024,D-.095)
            e.box('RetailDark',x,W-.234,g+.247,door-.16,D+.036,D+.013)
            if double:
                for i in (-1,1):
                    e.box(trim,x+i*(W-.236)/6,.029,g+.247,door-.16,D+.058,D+.031)
                for i in range(1,5):
                    h = g+.247+(door-g-.407)*i/5
                    e.box(trim,x,W-.228,h-.016,h+.016,D+.053,D+.029)
            u = x+W*(.39 if j==0 else -.39)
            e.box('Bronze',u,.046,g+.869,g+1.166,D+.089,D+.007)
            e.box('Gold',u,.024,g+.912,g+1.111,D+.112,D+.061)
    if pediment:
        for sign in (-1,1):
            x = c+sign*(w/2-.064)
            e.box(trim,x,.104,g,door,D+.076,D-.097)
            stop = c+sign*.082
            e.solid(trim,[(x,door+.051),(stop,door+.051),(stop,door+.334)],D+.054,D-.084)
            e.beam(trim,x,door+.068,stop,door+.35,.043,D+.093,D+.037)
        e.box(trim,c,w,door-.063,door+.068,D+.093,D-.079)
        e.box('Gold',c,.068,door+.06,door+.334,D+.048,D-.091)
        if double:
            e.sign('902',c,door+.007,.225,.097,'Ivory',D+.108)
    elif head-door>.28:
        e.box('RetailGlass',c,w-.19,door+.058,head-.076,D+.008,D-.103)
        e.box(trim,c,w-.08,door-.007,door+.091,D+.143,D-.082)


def sisters(e):
    # Two Primitives storefront on the southern half of the gray row.
    a = e.L*.5
    c = .75*e.L
    g = e.ground(c)
    vestibule(e,c,1.3,g,15.08,.91,'BrickField','plum')
    for x in (a,e.L):
        s = c+(x-c)*.55
        # Recess through the actual brickwork, not a second brick skin.
        showcase(e,s-.735,s+.735,12.922,14.725,0,'plum',None,
                 (('books',.213),'bowl') if x>c else ('candles',('quilt',.381)))
        e.box('BrickField',s,1.52,12.827,12.883,.151)
        for k in (-1,1):
            e.box('plum',s+.716*k,.087,12.91,14.758,.192,.085)
        e.box('plum',(x-.13 if x>c else x+.13),.26,g-.27,15.09,.146)
        # Sidelights and small joined clerestory panes in the upper bay.
        y = (x+c)/2
        e.window(y,2.41,17.322,19.79,'Ivory','Glass',1,1,recess=.133)
        e.box('Ivory',y,2.32,19.298,19.386,-.047,-.138)
        for i in range(-4,5):
            e.box('Ivory',y+i*.226,.026,19.373,19.735,-.098,-.141)
        for i in (-1,1):
            e.box('Ivory',y+i*.606,.117,17.363,19.315,-.043,-.142)
        e.box('Ivory',y,1.18,18.295,18.364,-.061,-.144)
    e.box('BrickField',c,a,15.08,16.89,.039)
    e.box('Ivory',c,a,14.995,15.102,1.126,.02)
    # Three changing slopes and folded vertical seams on the canopy.
    for x,X,z,Z in ((.031,.69,16.976,15.716),(.69,.92,15.716,15.345),(.92,1.13,15.345,15.155)):
        e.box('sage',c,a,z-.092,z,X,x,drop=z-Z)
        for i in range(17):
            # Give each folded seam its own tonal edge so it reads as a
            # continuous line even when the relief projects under one pixel.
            e.box('Sash',a+.057+(a-.114)*i/16,.032,z-.018,z+.016,X,x,drop=z-Z)
    e.box('sage',c,a,15.078,15.194,1.141,1.1)
    # Provide a dark, nonreflecting sign field in the shadow of the hood.
    # The original cream lettering disappeared against sky reflections.
    label=e.mat('SistersInk',{'finish':'Panel','tint':[.009,.014,.017,.94,0]})
    white=e.mat('SistersPaint',[.981,.942,.853,.77,0])
    e.box(label,c+2.20,1.37,13.926,14.665,.123,.085)
    e.sign('TWO',c+2.20,14.535,.85,.18,white,.13)
    e.sign('PRIMITIVE',c+2.20,14.312,1.133,.166,white,.13)
    e.sign('SISTERS',c+2.20,14.081,1.003,.185,white,.13)


def arcade_sash(e,s):
    # Widening ivory archivolt around a round head and segmented border.
    axis = 19.06
    for r,d,mat in ((.976,.073,'Ivory'),(.903,.101,'Ivory'),(.725,.117,'Ivory'),
                    (.685,.124,'mist'),(.641,.146,'Ivory')):
        e.arch(mat,s,2*r,axis-.022,axis+r,d,.012)
    e.box('Ivory',s,1.27,17.22,axis,.142,.023)
    e.arch('Glass',s,1.037,17.28,axis+.5185,.153,.127)
    e.arch('Ivory',s,.896,18.49,axis+.448,.162,.138)
    e.arch('Glass',s,.814,18.51,axis+.407,.171,.141)
    for i in range(9):
        a = i*pi/8
        e.beam('Ivory',s+.428*cos(a),axis+.428*sin(a),
               s+.537*cos(a),axis+.537*sin(a),.027,.186,.143)
    for i in (-1,1):
        for x in (.429,.526):
            e.box('Ivory',s+i*x,.038,18.483,axis,.177,.141)
        e.box('Ivory',s+i*.482,.103,18.734,18.764,.172,.144)
    e.box('Ivory',s,1.115,18.432,18.51,.198,.135)
    e.box('Ivory',s,1.311,17.171,17.268,.205,.095)


def caroline_square(e):
    e.wall('BrickField')
    L = e.L
    gray = e.mat('CarolineWash',{'paint':[.328,.363,.403]})
    skin(e,gray,L,16.831,21.806,[(s*L,2.41,17.322,19.79) for s in (.625,.875)],.046,-.147)
    e.box('mist',L/2,L,16.838,17.0,.104)
    e.box('mist',L/2,L,20.36,20.43,.088)
    e.box('mist',L/2,L,20.81,21.846,.122)
    e.box('Flashing',L/2,L,21.845,21.887,.162,-.133)
    sisters(e)
    w = .5*L
    c = w*.403
    g = e.ground(c)
    casing=e.mat('GalleryCasing',{'finish':'Wood','tint':[.306,.26,.208,.73,.01]})
    retailer(e,.19,w-1.67,c,1.237,g,15.041,.68,1.531,.68,'plum',casing,
             (('bowl',('flask',.327)),(('quilt',.362),'vase')),transom=.575)
    artwork(e,1.088,13.852,.691,-.198)
    for x,y in ((.19,c-1.2985),(c+1.2985,w-1.67)):
        for j in range(1,4):
            h=g+j*.156
            stripe(e,'Zinc',(x+y)/2,y-x-.014,h-.02,h,.157)
    vestibule(e,w-.831,1.056,e.ground(w-.831),15.052,.371,'Ivory','Ivory',paneled=True)
    e.box('Ivory',w-.831,1.021,14.144,14.305,.116)
    e.sign('912',w-.831,14.222,.361,.106,'Sash',.131)
    for x,mat,width in ((.12,'Ivory',.24),(w-1.467,'plum',.247),(w-.135,'plum',.268)):
        e.box(mat,x,width,g-.302,15.027,.254)
        e.box(mat,x,width+.031,14.908,15.061,.283)
        e.box(mat,x,width+.028,g-.14,g+.231,.279)
        if mat=='plum':
            for j in (-1,1):
                stripe(e,'Bronze',x+j*.052,.028,g+.23,14.91,.257)
    e.box('Ash',w/2,w,15.11,16.84,.129)
    e.box('Ivory',w/2,w,15.01,15.355,.351)
    e.box('Ivory',w/2,5.738,15.628,16.396,.186,.104)
    e.sign('CAROLINE SQUARE',w/2,16.005,5.413,.566,'plum',.202)
    e.box('Ivory',w/2,w,18.994,19.148,.068,.023)
    for i in range(4):
        arcade_sash(e,(i+.5)*w/4)


def blue_shark(e, width, south):
    # 904 / 906-908. A shared sign course over two turned display cases.
    # The 2022 city street view distinguishes blind panels from glass.
    name = 'ANTIQUES' if south else 'COLLECTIBLES'
    w = width if south else width-1.298
    c = w*.517
    g = e.ground(c)
    stock_sets = (((('coffer',.472),'volumes'),('bowl',('lamp',.265))) if south else
                  ((('vase',.395),'books'),('flask',('clock',.606))))
    retailer(e,.36,w-.36,c,1.734,g,14.786,.507,1.635,.776,
             'Zinc','cornflower',stock_sets,transom=.442,double=True)
    # Pairs of shallow turned cases under a dark woven valance. Keep the
    # trim pattern broad enough to survive a view across Caroline.
    cloth=e.mat('SharkValance',{'finish':'Canvas','tint':[.426,.412,.378,.83,0]})
    joint=e.mat('SharkBoard',{'finish':'Wood','tint':[.107,.221,.32,.68,0]})
    for a,b in ((.36,c-1.643),(c+1.643,w-.36)):
        m=(a+b)/2
        span=b-a
        e.box('cornflower',m,span,g+.401,g+.513,.222,.148)
        n=round(span/.145)
        for i in range(n):
            stripe(e,joint,a+(i+.5)*span/n,.029,g-.119,g+.403,.157)
        e.box(cloth,m,span-.115,14.251,14.724,.184,.091)
        for j in range(1,n):
            stripe(e,'Zinc',a+j*span/n,.051,14.251,14.724,.187)
        for h in (14.28,14.429,14.578):
            stripe(e,'Zinc',m,span-.119,h,h+.041,.189)
    for s in (.18,w-.18):
        e.box('cornflower',s,.361,g-.248,14.822,.178)
        for i in (-1,0,1):
            stripe(e,joint,s+i*.094,.036,g-.137,14.791,.181)
    if not south:
        vestibule(e,width-.652,1.044,e.ground(width-.652),14.789,.654,
                  'Whitewash','Ivory',paneled=True)
        for x in (w+.073,width-.073):
            e.box('Ivory',x,.155,g-.239,14.83,.123)
    e.box('Ivory',width/2,width,14.777,15.734,.149)
    e.box('Ivory',width/2,width,14.77,14.96,.239)
    e.box('Ivory',width/2,width,15.69,15.744,.189)
    e.box('mist',c,4.167,15.006,15.65,.197,.127)
    e.sign('BLUE SHARK',c+.782,15.517,2.0,.151,'navy',.213)
    e.sign(name,c,15.219,3.95,.372,'navy',.213)
    for col in range(4):
        s = (col+.5)*width/4
        for row,(b,t) in enumerate(((15.814,17.56),(18.251,19.912))):
            closed = south and row==0
            e.window(s,1.07,b,t,'Ivory','pale' if closed else 'Glass',
                     3 if south else 1,4 if south else 2,recess=.122)
            e.box('Ivory',s,1.197,b-.096,b-.03,.087,-.014)
            if south:
                e.solid('Ivory',[(s-.545,t),(s+.545,t),(s+.654,t+.187),(s-.654,t+.187)],.168)
                e.solid('Ivory',[(s-.108,t),(s+.108,t),(s+.143,t+.229),(s-.143,t+.229)],.191)
            else:
                e.box('Ivory',s,1.17,t,t+.095,.183)
    e.cornice(0,width,20.691,'Ivory',.236)


def collectibles(e):
    blue_shark(e,e.L,False)


def pickers(e,a):
    # 902 in caroline901. Favor burgundy and a shallow canopy over the
    # striped older one in the 2014 closeup. Side entrance has its own stoop.
    L = e.L
    w = L-a
    c = a+w/2
    g = e.ground(c)
    head = 15.058
    render='tan'
    canopy=e.mat('MusicAwning',{'finish':'Canvas','tint':[.225,.034,.038,.75,0]})
    e.box(render,c,w,head,20.735,.054,-.046)
    e.box('plum',c,w,head,17.354,.116)
    e.box('Ivory',c,w,17.354,17.638,.126)
    e.cornice(a,L,20.721,'Ivory',.327)
    for x in (a+.123,L-.123):
        e.box('Ivory',x,.207,20.038,20.656,.278)
        e.box('plum',x,.246,g-.273,head,.181)
    # A house-shaped shield and individual letters in the common sign hand.
    for d,r in ((.185,.067),(.206,.0)):
        s = w*.36+r
        e.solid('Bronze' if r else 'Ivory',
                [(c-s,17.001-r),(c+s,17.001-r),(c+s,17.75+r),
                 (c,18.053+r),(c-s,17.75+r)],d,.113)
    e.sign("PICKER'S SUPPLY",c,17.421,w*.664,.451,'Sash',.221)
    e.box(canopy,c,w-.126,15.184,15.259,.91,.069,drop=.261)
    e.box(canopy,c,w-.148,14.787,15.007,.928,.869)
    e.box('Ivory',c,w-.113,14.971,15.018,.946,.873)
    e.box('Bronze',c,w-.074,15.24,15.302,.231,.104)
    e.box('Ivory',a+.051,.074,g-.21,20.426,.231,.145)
    e.box('Bronze',c,.053,16.61,16.686,.893)
    e.box('Bronze',c,.069,15.752,16.648,.836,.26)
    e.box('Gold',c,.087,15.829,16.58,.789,.304)
    # Glazed right-hand case, including the side wall of the deep entry.
    x = c+.043
    left = x-1.079
    right = x+1.079
    b = a+.23
    showcase(e,b,left,g,head,.344,'Ivory','BrickField',('guitar','banjo','guitar'),
             transom=1.103)
    vestibule(e,x,2.158,g,head,1.465,'tan','Mahogany',double=True,pediment=True)
    side = e.segment(left+.035,.134,left+.035,-1.379)
    side.shop(side.L/2,side.L,g,head,'Ivory','BrickField','Glass',
              width=0,riser=.344,transom=1.103,d=.071)
    door = L-1.038
    ground = e.ground(door)
    vestibule(e,door,1.079,ground+.292,head,.533,'tan','Mahogany',pediment=True)
    # The narrow door's red surround stands at the mouth of its own entry.
    top=ground+2.618
    for k in (-1,1):
        jamb=door+k*.507
        e.box('plum',jamb,.1,ground+.282,top,.142,-.016)
        e.beam('plum',door+k*.072,top+.263,jamb+k*.106,top,.061,.187,.03)
        e.solid('plum',[(door+k*.087,top+.23),(jamb,top),(door+k*.087,top)],.138,-.043)
    e.box('plum',door,1.181,top-.069,top+.019,.195,.038)
    for m,M in ((right-.009,door-.529),(door+.531,L-.244)):
        e.box('tan',(m+M)/2,M-m,g-.28,head,.095)
        for j in range(1,13):
            h = g+j*.256
            e.box('tan',(m+M)/2,M-m,h,h+.017,.116,.077)
    e.box('BrickField',door,1.071,ground-.213,ground+.28,.173)
    e.box('Stone',door,1.052,ground-.215,ground+.146,.746,.151)
    e.box('Stone',door,1.05,ground+.146,ground+.293,.469,.162)


def south_pair(e):
    split = e.L*.55
    blue_shark(e,split,True)
    pickers(e,split)


def corner_900(e):
    # The white two-story parapet hides the pitched shell at the corner.
    # Keep George's short display return and the pink range separately owned.
    L = e.L
    c = L/2
    g = e.ground(c)
    e.wall('Whitewash')
    retailer(e,.188,L-.188,c,1.359,g,14.744,.549,1.802,.298,
             'Ivory','BrickField',(('candles',('vase',.352)),(('candles',.438),'flask')))
    # Pale globes visible beneath the wraparound overhang in the city packet.
    for x,h in ((.759,13.773),(L-.966,14.06)):
        e.box('Bronze',x,.014,h+.095,14.715,-.068,-.083)
        oval(e,'Stone',x,h,.214,.233,-.023,-.152)
        e.box('Bronze',x,.076,h+.09,h+.131,-.043,-.122)
    for x in (.094,L-.094):
        e.box('BrickField',x,.188,g-.235,14.943,.16)
    e.box('Whitewash',c,L,18.648,20.139,.036,-.318)
    e.box('Ivory',c+.09,L+.18,19.939,20.132,.174,-.332)
    e.box('Ivory',c+.099,L+.198,20.132,20.18,.209,-.341)
    e.box('Flashing',c+.107,L+.214,20.18,20.206,.219,-.342)
    for s in (1.003,L-1.003):
        e.window(s,1.046,16.017,18.182,'Ivory','LightGlass',1,2,recess=.111)
        for sign in (-1,1):
            e.box('Ivory',s+sign*.531,.067,16.017,18.182,.067,-.035)
        e.box('Ivory',s,1.12,15.934,16.014,.145,.046)
        e.box('Ivory',s,1.188,18.182,18.261,.172)
    # Thin dark projecting cornice wraps George at z=14.93–15.05.
    e.box('Flashing',c+.41,L+.82,14.93,15.05,.82,-.027)
    e.box('Ivory',c+.41,L+.82,15.021,15.062,.853,.807)
    e.box('Flashing',c,L,15.05,15.252,.325,-.013)
    e.box('Mahogany',c+.251,L+.502,14.721,14.933,.497,-.011)
    e.box('Sash',c,.069,17.229,17.323,.914,-.012)
    for d in (.343,.794):
        e.box('Sash',c,.03,17.068,17.28,d+.021,d-.021)
    e.box('Sash',c,.067,16.181,17.107,.884,.244)
    for a,b in ((.244,.884),(.884,.244)):
        blade = e.segment(c,a,c,b)
        blade.sign('900',blade.L/2,16.64,.477,.22,'Ivory',.048)


FRONTS = {'Alley_South_Low': alley_shop, 'Caroline_01': oldies, 'Caroline_02': court_of_shoppes,
          'Caroline_03': caroline_square, 'Caroline_04': collectibles, 'Caroline_05': south_pair,
          'George_Low': corner_900}
