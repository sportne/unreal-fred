"""George Street, downhill from the fanlight to the stepped display at 900.

The protected 2B footprint and grades determine the long run. The two
street views constrain visible opening order, iron stair and chimney.
Widths and obscured openings are estimates. No imagery is on the mesh.
"""
from math import cos, sin, pi
from kit import point
from caroline import stock


def _skin(e,mat,b,t,d):
    """Apply the alternate brick finish only between genuine shell cuts."""
    cuts = e.mesh.cuts[e]
    xs = sorted({0,e.L}|{s for cut in cuts for s in cut[:2]})
    for x,X in zip(xs,xs[1:]):
        openings = sorted((z,Z) for s,S,z,Z in cuts if s<=x and X<=S)
        low = b
        for z,Z in openings+[(t,t)]:
            if low<z:
                e.box(mat,(x+X)/2,X-x,low,z,d,-.008)
            low=Z


def _sash(e,s,w,b,t,glass,depth=.111,cols=1):
    e.window(s,w,b,t,glass=glass,cols=cols,rows=2,recess=depth)
    # Broad painted outer stops wrap into each inset sash.
    for side in (-1,1):
        e.box('Ivory',s+side*(w/2+.008),.067,b,t,.067,-.035)
    e.box('Ivory',s,w+.074,b-.083,b-.003,.145,.046)


def _display(e):
    # 900g2 shows the narrow corner light set back from the broad one.
    # Use a diagonal return and a brick pier against the fire-escape end.
    L = e.L
    e.wall('Whitewash')
    e.box('Whitewash',L/2,L,18.648,20.136,.034,-.312)
    # The side sash shows just behind the leaves in george204, close to
    # the stair end. Align head and sill with the Caroline front.
    _sash(e,L-1.003,1.046,16.017,18.182,'LightGlass')
    e.box('Ivory',L-1.003,1.188,18.182,18.261,.172)
    for z,Z,d in ((19.939,20.132,.174),(20.132,20.18,.209),(20.18,20.206,.219)):
        e.box('Flashing' if d>.21 else 'Ivory',(L+.367)/2,L-.367,z,Z,d,-.329)
    e.box('Whitewash',L-.128,.26,18.65,20.133,-.145,-1.193)
    e.box('Ivory',L-.128,.375,19.942,20.169,-.317,-1.245)
    e.box('Flashing',L-.128,.39,20.169,20.202,-.33,-1.251)
    # The canopy returns from Caroline at the same height as the front.
    e.box('Flashing',L/2,L,14.93,15.05,.82,-.026)
    e.box('Ivory',L/2,L,15.021,15.062,.853,.807)
    e.box('Flashing',L/2,L,15.05,15.252,.325,-.013)
    e.box('Mahogany',L/2,L,14.722,14.934,.497,-.026)
    e.box('BrickField',L-.225,.451,11.482,14.927,.435)
    e.box('BrickField',.056,.426,11.479,14.931,.176)
    a,b = 1.994,2.422
    e.shop((.176+a)/2,a-.176,11.807,14.747,'Ivory','BrickField','LightGlass',
           width=0,riser=.475,transom=0,d=.171)
    # One broad display, no central sash. Carry the Caroline shop's
    # shallow tray and suggested goods around the angled glass return.
    w = L-.442-b
    c = b+w*.5
    e.reveal(b,b+w,12.282,14.735,.305,'Ivory')
    e.box('BrickField',c,w,11.483,12.234,.383)
    e.box('Ivory',c,w,12.224,12.31,.425,-.29)
    e.box('RetailDark',c,w,12.282,14.736,-.262,-.313)
    e.box('Sash',c,w-.103,12.31,12.36,.276,-.267)
    e.box('Ivory',c,w,14.664,14.735,.401,-.282)
    for x in (b+.026,b+w-.026):
        e.box('Ivory',x,.052,12.282,14.719,.406,-.278)
    for i,item in enumerate(('candles','bowl','vase','candles')):
        stock(e,b+w*(i+.5)/4,12.36,.5,item)
    turn = e.segment(a-.011,.154,b+.009,.392)
    turn.shop(turn.L/2,turn.L,11.807,14.747,'Ivory','BrickField','LightGlass',
              width=0,riser=.475,transom=0,d=.025)


def _drain(e,s):
    z = e.ground(s)
    e.box('Ivory',s,.097,z+.087,18.826,.162,.033)
    for h in (z+.38,15.29,18.12):
        e.box('Stone',s,.121,h,h+.036,.179,.025)
    e.box('Ivory',s,.104,z+.098,z+.2,.386,.046,.104)


def _escape(e):
    # Visual-only black iron flight. The central ledger post below the
    # landing and two posts under the run are visible through open risers.
    a,b,c = .592,6.412,10.946
    base = e.grade(e.xy(a,.714))
    top = 15.34
    n = 18
    run,rise = (b-a)/n,(top-base)/n
    e.box('Sash',(b+c)/2,c-b,top-.121,top,1.073,.004)
    for d in (.159,1.029):
        e.beam('Sash',a,base+.004,b,top+.004,.124,d+.046,d-.046)
    for i in range(n):
        s,z = a+(i+.5)*run,base+(i+1)*rise
        e.box('Sash',s,run+.04,z-.056,z,1.066,.079)
        e.box('Zinc',s-run/2-.003,.032,z-.067,z-.016,1.067,.076)
    for s in (2.756,4.997,6.878,10.822):
        z = top if s>b else base+(s-a)*rise/run
        g = e.grade(e.xy(s,.951))
        e.box('Sash',s,.091,g-.168,z-.034,.998,.907)
        e.box('Sash',s,.194,g-.038,g+.069,1.05,.853)
        if s>b:
            e.beam('Sash',s,top-.532,s-.422,top-.105,.049,.976,.926)
    # Continuous rail with thin balusters and ornamental collars.
    e.beam('Sash',a,base+1.007,b,top+1.007,.044,1.061,.996)
    e.box('Sash',(b+c)/2,c-b,top+.986,top+1.029,1.061,.996)
    for i in range(n+14):
        s = a+min(i,n)*run+max(0,i-n)*(c-b)/13
        z = base+min(i,n)*rise
        if i in (0,n,n+13):
            e.box('Sash',s,.052,z-.114,z+1.036,1.055,1.003)
            e.box('Sash',s,.085,z+1.036,z+1.109,1.072,.986)
        else:
            e.box('Sash',s,.022,z-.055,z+1.009,1.04,1.018)
            e.box('Sash',s,.04,z+.466,z+.52,1.049,1.009)
    e.box('Sash',c,.046,top+.984,top+1.026,1.011,.005)
    for d in (.344,.693):
        e.box('Sash',c,.026,top-.023,top+.999,d+.013,d-.013)


def _head(e,s,paired=False):
    # Buttressed lintel with a contrasting central wedge.
    a,b = (.504,.555) if paired else (.527,.619)
    e.solid('Ivory',[(s-a,17.833),(s+a,17.833),(s+b,18.046),(s-b,18.046)],.174)
    e.solid('Mortar',[(s-.06,17.831),(s+.06,17.831),(s+.119,18.133),(s-.119,18.133)],.194)


def _stone_sill(e,s,w,d):
    # Set a level stone cap above the uphill jamb and bury the base
    # below the downhill edge. The street falls across both doors.
    grades=[e.grade(e.xy(s+w*j/8,D)) for j in range(-4,5) for D in (.01,.17,d)]
    z=max(grades)+.056
    e.box('Mortar',s,w-.04,min(grades)-.091,z-.064,d-.026)
    e.box('Stone',s,w,z-.065,z,d)
    return z


def _utility(e,s,t):
    b = _stone_sill(e,s,1.206,.324)
    e.box('Flashing',s,1.098,b-.022,t,.053)
    e.box('Ivory',s,1.043,b,t-.028,.111)
    for start,h in ((.127,.558),(.805,.612),(1.506,.413)):
        e.box('Stone',s,.802,b+start,b+start+h,.124,.101)
        e.box('Ivory',s,.758,b+start+.022,b+start+h-.022,.131,.114)
    e.box('Sash',s,.241,b+1.285,b+1.348,.16,.109)
    e.box('Ivory',s,1.166,b-.003,b+.034,.239)
    e.box('Ivory',s,1.187,t,t+.169,.167)


def _lantern(e,s,z):
    """Matching ivory wall lanterns flanking the George 208 fanlight.

    A tapered six-light cage, rolled eaves and a turned finial repeat
    unmirrored. Both mount to clear masonry rather than adjacent trim.
    """
    d = .333
    enamel = e.mat('LanternEnamel',{'finish':'Panel','tint':[.746,.718,.643,.36,.29]})
    # Chamfered mounting plate, screws and a braced arm under the lamp.
    e.solid(enamel,[(s+x,z+y) for x,y in ((-.104,-.116),(-.071,-.15),
            (.071,-.15),(.104,-.116),(.104,.123),(.071,.157),(-.071,.157),(-.104,.123))],
            .064,.018)
    for sign in (-1,1):
        e.box('Bronze',s+sign*.074,.019,z-.011,z+.008,.074,.061)
    e.box(enamel,s,.094,z-.127,z+.099,.093,.063)
    e.box(enamel,s,.055,z-.178,z-.137,d+.024,.079)
    brace = e.segment(s,.061,s,d)
    brace.beam(enamel,0,z+.037,.176,z-.163,.033,.018,-.018)

    def lathe(mat,profile,smooth=False):
        def ring(h,radius):
            return [point(*e.xy(s+radius*cos(i*pi/3),d+radius*sin(i*pi/3)),z+h)
                    for i in range(6)]
        prev = ring(*profile[0])
        e.mesh.poly(mat,prev[::-1])
        for h,r in profile[1:]:
            curr = ring(h,r)
            for j in range(6):
                e.mesh.poly(mat,[prev[j-1],prev[j],curr[j],curr[j-1]],smooth=smooth)
            prev = curr
        e.mesh.poly(mat,prev)

    lathe('Bronze',[(-.257,.013),(-.235,.032),(-.218,.025),(-.198,.025)],True)
    lathe(enamel,[(-.211,.033),(-.174,.098),(-.151,.139),(-.126,.139)])
    lathe('LightGlass',[(-.128,.115),(.15,.152)])
    # Per-corner tapered stiles. Narrow front and side faces catch light
    # against the cooler panes even when viewed from the street.
    for i in range(6):
        a=i*pi/3
        f=e.segment(s,d,s+cos(a),d+sin(a))
        f.beam(enamel,.116,z-.13,.153,z+.154,.02,.011,-.011)
    lathe(enamel,[(.144,.156),(.151,.184),(.172,.184),(.182,.156),(.237,.061),(.268,.034)])
    lathe('Bronze',[(.267,.041),(.282,.041)])
    lathe(enamel,[(.281,.027),(.301,.034),(.316,.029),(.365,.007)],True)


def _entry(e):
    # Dark sidelights, double curved moulding and ring of radial panes.
    s = e.L-1.86
    z = _stone_sill(e,s,2.745,.43)
    h = 16.713
    e.arch('Mortar',s,2.687,z-.004,h+1.344,.065)
    e.arch('Ivory',s,2.486,z-.002,h+1.243,.147)
    e.arch('DarkGlass',s,2.26,h,h+1.13,.176,.124)
    e.arch('Ivory',s,1.824,h,h+.912,.227,.153)
    e.arch('Glass',s,1.443,h,h+.7215,.245,.204)
    # The two concentric stops catch the daylight around the fanlight.
    for r,width,depth,back in ((1.171,.058,.204,.128),(.781,.045,.27,.218)):
        for i in range(16):
            e.solid('Ivory',[(s+R*cos(j*pi/16),h+R*sin(j*pi/16))
                             for j,R in ((i,r),(i+1,r),(i+1,r-width),(i,r-width))],depth,back)
    for i in range(1,10):
        a = i*pi/10
        e.beam('Ivory',s+.898*cos(a),h+.898*sin(a),s+1.158*cos(a),h+1.158*sin(a),.032,.224,.157)
    for side in (-1,1):
        c = s+side*.918
        e.box('LightGlass',c,.305,z+.506,h,.173,.138)
        for j in (1,2):
            e.box('Ivory',c,.321,z+.51+j*.578,z+.538+j*.578,.192,.144)
        e.box('Ivory',s+side*.661,.133,z+.018,h,.233,.112)
        e.box('Ivory',s+side*1.129,.142,z+.018,h,.214,.124)
        _lantern(e,s+side*1.534,h-.485)
    e.box('Ivory',s,2.473,h-.075,h+.071,.253,.138)
    e.box('Ivory',s,2.369,z-.002,z+.029,.328,.088)
    e.box('Sash',s,1.121,z+.03,h-.108,.18,.14)
    e.box('DarkGlass',s,1.009,z+1.049,h-.167,.214,.162)
    e.box('Ivory',s,1.109,z+.04,z+1.086,.23,.161)
    e.box('Stone',s,.882,z+.144,z+.684,.247,.208)
    e.box('Ivory',s,.826,z+.173,z+.655,.26,.224)
    e.box('Bronze',s,.371,z+.754,z+.864,.249,.214)
    e.box('Sash',s,.328,z+.774,z+.839,.264,.232)
    e.box('Bronze',s+.466,.057,z+.881,z+1.191,.301,.18)
    e.box('Gold',s+.466,.033,z+.922,z+1.129,.332,.295)
    # Rendered corner stones with a continuous return. Keep the joints
    # shallow, and leave a flat patch beneath the lamp backplate.
    stone = e.mat('RoseQuoin',{'finish':'Stone','tint':[.639,.459,.376,.77,0]})
    e.box(stone,e.L-.069,.154,14.25,17.073,.035,-.219)
    for j in range(7):
        h0 = 14.308+j*.391
        width = (.192 if j%2 else .163) if j in (4,5) else (.372 if j%2 else .247)
        e.box(stone,e.L+.014-width/2,width,h0,h0+.373,.048,-.242)


def _range(e):
    e.mat('Rosewash',{'paint':[.556,.367,.299]})
    # Keep the 900 return white, clad only the uphill frontage in blush.
    L = e.L
    e.mat('ShutterPaint',{'finish':'Panel','tint':[.526,.499,.451,.64,.02]})
    e.cornice(0,L,19.077,d=.374)
    # The one pale gable behind this chimney belongs to Caroline_05.
    e.box('Whitewash',.354,.73,18.879,21.061,-.239,-1.079)
    e.box('Stone',.354,.793,21.061,21.127,-.202,-1.116)
    e.box('Whitewash',.354,.832,21.127,21.237,-.182,-1.136)
    e.box('Flashing',.354,.604,21.237,21.251,-.303,-1.017)
    # george204. Third bay from Caroline over the blocked ground-floor
    # opening, with room on the landing between the door and the flight.
    for s,glass in ((3.461,'LightGlass'),(5.616,'Glass'),(7.771,None),(9.926,'LightGlass')):
        if glass is None:
            e.door(s,1.058,15.341,17.835,d=.163)
        else:
            _sash(e,s,1.015,15.955,17.834,glass)
        _head(e,s)
    _escape(e)
    # Blocked doorway beneath the landing, set back between older jambs.
    patch=e.mat('RoseInfill',{'paint':[.413,.264,.213]})
    e.reveal(7.114,8.472,12.029,15.172,.145,'Mortar')
    e.box(patch,7.793,1.361,12.024,15.174,-.105,-.161)
    e.box('Sash',.488,.313,13.054,13.379,.174)
    e.box('Zinc',.488,.337,13.332,13.379,.201,.12)
    e.box('Ivory',1.521,.034,13.546,16.298,.078,.025)
    e.box('Ivory',1.521,.29,16.286,16.395,.208,.013)
    # Service bays and drains at the join between the two views.
    for s in (.139,12.156,15.12,15.923,28.508):
        _drain(e,s)
    # Owner confirmed two closely paired upper lights in the span
    # obscured by trees. Match the adjacent single sash proportions.
    for s in (13.007,14.269):
        _sash(e,s,.995,15.955,17.834,'LightGlass')
        _head(e,s,paired=True)
    e.box('Mortar',16.842,1.183,12.567,15.754,.077)
    e.box('Rosewash',16.842,1.089,12.552,15.695,.084)
    for i in range(4):
        s=18.518+i*3.026
        g=e.ground(s)
        _sash(e,s,1.148,16.221,18.19,('LightGlass','Glass','DarkGlass','Glass')[i])
        e.box('Ivory',s,1.309,18.19,18.389,.173)
        if i==0:
            _utility(e,s,15.62)
        else:
            _sash(e,s,1.107,g+.182,15.626,'ShutterPaint',cols=2)
            e.box('Ivory',s,1.223,15.626,15.803,.169)
    _entry(e)
    _skin(e,'Rosewash',11.606,18.915,.028)


def _court(e):
    # This wedge is too low for a conventional shop opening. Follow
    # the roof grade with a continuous sheet-metal drip edge.
    e.wall('BrickField')
    for m,b,t,d in (('Mortar',-.188,-.036,.112),('Zinc',-.036,.042,.173)):
        e.solid(m,[(0,e.z+b),(e.L,e.Z+b),(e.L,e.Z+t),(0,e.z+t)],d)
    for s in (.447,6.188):
        z = e.ztop(s)
        e.box('Flashing',s,.683,z-.689,z-.294,.072)
        for i in range(4):
            h = z-.376-.087*i
            e.box('Zinc',s,.644,h,h+.042,.127,.061,.028)


def _rear(e,parts):
    # Rear openings are inherited estimates. The long wall above the
    # uphill pink eave carries subdued paint behind the brighter gable.
    e.wall(e.mat('WeatheredLime',{'paint':[.475,.424,.35]}))
    e.cornice(0,e.L,e.z,mat='Stone',d=.23)
    for i,p in enumerate(p for p in parts if p.role=='window'):
        e.window(p.s,p.w,p.b,p.t,'Ivory','Glass' if i%3 else 'DarkGlass',2,4,recess=.118)
        e.box('Stone',p.s,p.w+.135,p.t,p.t+.121,.151)
    _skin(e,'BrickField',13.083,e.z-.137,.032)
    for s in (.296,8.516,e.L-.37):
        h = e.ground(s) if s<8 else 17.58-(s-8.25)*.138
        e.box('Zinc',s,.103,h-.122,e.z-.08,.178,.047)
        e.box('Flashing',s,.135,20.299,20.359,.19,.038)
        e.box('Flashing',s,.135,h+.531,h+.591,.19,.038)


def detail(e, parts):
    if e.name=='George_Low' and e.side=='+v':
        (_display if e.L<6 else _range)(e)
        return True
    if e.name=='George_Court' and e.side=='-v':
        _court(e)
        return True
    if e.name=='George_Rear' and e.side=='-v':
        _rear(e,parts)
        return True
    return False
