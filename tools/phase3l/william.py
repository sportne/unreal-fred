"""William Street exteriors. Identifiers follow the 3K building splits.

Geometry and lettering authored here. Owner views william205/209/213 and
the Crown, 216 and 218 views indexed in Saved/phase3k2/william/evidence.md
guide the design. No source photography is mapped to the buildings.
Dimensions inside the measured envelopes are visual estimates in metres.
"""
from math import cos, sin, pi


def _span(e, mat, a, b, z, top, d, back=-.012):
    e.box(mat, (a+b)/2, b-a, z, top, d, back)


def _cladding(e,mat,a,b,z,Z,d,windows):
    """Front veneer with through-openings matching the cut substrate."""
    from kit import point
    def strip(s,S,lo,hi):
        if S-s<.00001 or hi-lo<.00001:
            return
        points = [point(*e.xy(x,d),y) for x,y in
                  ((s,lo),(S,lo),(S,hi),(s,hi))]
        e.mesh.poly(mat,points[::e.orientation])
    openings = [(s-w/2,s+w/2,lo,hi) for s,w,lo,hi in windows]
    xs = sorted({a,b}|{x for p in openings for x in p[:2]})
    for s,S in zip(xs,xs[1:]):
        prev = z
        for lo,hi in sorted((l,h) for x,X,l,h in openings if x<=s and X>=S):
            strip(s,S,prev,lo)
            prev = hi
        strip(s,S,prev,Z)
    for x,X,lo,hi in openings:
        for s in (x-.015,X+.015):
            e.box(mat,s,.03,lo,hi,d-.001,-.026)
        _span(e,mat,x,X,hi,hi+.028,d-.002,-.022)
    for s in (a+.011,b-.011):
        e.box(mat,s,.022,z,Z,d-.001,-.013)


def _arches(e, a, b, centers, radius, spring, top, d=.231, back=-.014):
    """Continuous masonry wall built around the openings, including soffits."""
    sill = min(e.ground(a), e.ground(b))-.29
    prev = a
    for c in [*centers, b+radius]:
        x = c-radius
        _span(e, 'cream', prev, x, sill, top, d, back)
        _span(e, 'Ivory', prev-.032, x+.032, spring-.095, spring, d+.055, d-.02)
        _span(e, 'pale', prev-.017, x+.017, spring-.142, spring-.095, d+.027, d-.02)
        if x>=b-1e-6:
            break
        curve = [(c-radius*cos(i*pi/16), spring+radius*sin(i*pi/16)) for i in range(17)]
        for (x,z),(X,Z) in zip(curve,curve[1:]):
            e.solid('cream', [(x,z),(X,Z),(X,top),(x,top)], d, back)
        prev = c+radius


def _canvas(e, c, z):
    """Smooth canvas, turned rim and shallow interior liner."""
    from kit import point
    green = 'CrownGreen'
    slices, rings = 26, 9
    def p(i, j):
        a = pi*i/slices
        angle = max(j, 0)*pi/(2*rings)
        r = .772*cos(angle)
        return point(*e.xy(c-r*cos(a), .062+r*sin(a)),
                     z+(.71*sin(angle) if j>=0 else -.118))
    def face(points, smooth=True):
        # Radial unwrap keeps the fabric continuous across the dome, from
        # hem to crown. Only the closing bottom has a separate UV island.
        if e.orientation<0:
            points.reverse()
        uv = []
        for i,j in points:
            distance = .733*(rings-j)/rings
            uv.append((.8-e.orientation*distance*cos(pi*i/slices),
                       .05+distance*sin(pi*i/slices)))
        e.mesh.poly(green,[p(i,j) for i,j in points],smooth=smooth,
                    uvs=uv if smooth else None)
    for i in range(slices):
        for j in range(-1,rings-1):
            face([(i,j),(i+1,j),(i+1,j+1),(i,j+1)])
        face([(i,rings-1),(i+1,rings-1),(0,rings)])
    def liner(i,j):
        r,h = [(.747,-.118),(.747,-.006),(.64,.308),(.396,.526),(0,.624)][j]
        return point(*e.xy(c-r*cos(pi*i/slices), .062+r*sin(pi*i/slices)),z+h)
    for i in range(slices):
        turn = [p(i+1,-1),p(i,-1),liner(i,0),liner(i+1,0)]
        e.mesh.poly(green,turn[::e.orientation])
        for j in range(4):
            inner = [liner(i+1,j),liner(i,j),liner(i,j+1)]
            if j<3:
                inner.append(liner(i+1,j+1))
            e.mesh.poly(green,inner[::e.orientation],smooth=True)


def _glass_entry(e, c, w, b, t, depth=.46):
    """Square return with a recessed glazed door, including its own threshold."""
    e.inset(c-w/2, c+w/2, b, t)
    for side in (-1,1):
        e.box('pale', c+side*(w/2+.036), .073, b-.025, t+.018, .104, -depth-.16)
    e.box('pale', c, w, t, t+.074, .101, -depth-.16)
    e.box('Stone', c, w, b-.24, b+.018, .255, -depth-.16)
    e.glazed_door(c, w+.012, b+.018, t, 'Flashing', 'RetailDark', -depth)


def _porch(e, william):
    # The two returning walls share a single floor, ceiling and diagonal door.
    b = 12.409
    e.inset(.55, 2.41, b, 16.36)
    _arches(e, 0, 2.79, [1.48], .93, 15.114, 16.36, .207, -.41)
    _span(e,'cream',0,2.79,16.36,17.32,.207)
    _span(e,'cream',2.41,2.79,b,16.36,-.40,-2.68)
    e.solid('Ivory', [(1.38,16.03),(1.58,16.03),(1.638,16.451),(1.322,16.451)], .267,.184)
    if not william:
        return
    _span(e,'cream',-.211,.55,b-.32,17.32,.212,-.555)
    _span(e,'Stone',-.15,2.69,12.01,b,.239,-2.66)
    _span(e,'pale',-.01,2.63,16.323,16.46,-.014,-2.64)
    f = e.segment(.585,-2.59,2.59,-.585)
    # Both street walls are cut above. The diagonal return has no host
    # shell, so build its jambs and lintel around a single deep opening.
    m = f.L/2
    for a,A in ((0,m-1.1),(m+1.1,f.L)):
        _span(f,'pale',a,A,b-.1,16.368,0,-.321)
    f.box('pale',m,2.2,15.64,16.368,0,-.321)
    f.box('DarkGlass',m,2.2,b,15.64,-.241,-.289)
    f.window(m,2.2,b+2.491,15.64,'Bronze','DarkGlass',4,1,-.096)
    f.glazed_door(m,2.2,b,b+2.491,'Bronze','RetailDark',-.112,double=True)
    # Projecting two-sided sign, plain text on a custom blade.
    _span(e,'Sash',-.127,.204,15.49,17.371,.216,-.119)
    for z in (15.64,17.19):
        _span(e,'Bronze',-.74,-.11,z-.038,z+.038,.128,.033)
    blade = e.segment(-1.65,.046,-.225,.046)
    blade.box('Sash',blade.L/2,blade.L,15.643,17.187,.111,-.081)
    for face in (blade, e.segment(-.225,-.148,-1.65,-.148)):
        face.box('Ivory',.712,1.321,15.707,16.766,.129,.085)
        face.box('CrownGreen',.712,1.321,16.791,17.139,.13,.085)
        face.sign('CROWN',.712,16.389,1.172,.283,'Sash',.148)
        face.sign('JEWELERS',.712,16.081,1.129,.145,'Sash',.149)


def _crown(e):
    william = e.side=='-v'
    e.mat('CrownGreen', [.01,.076,.051,.83,0])
    _porch(e, william)
    if william:
        _cladding(e,'cream',2.79,9.07,12.001,17.32,.126,
                  [(6.03,1.661,13.289,15.296)])
        e.box('Stone',6.03,1.787,13.208,13.289,.164,.057)
        _arches(e,9.07,e.L,[10.56,13.11,15.66,18.21,20.76],1.016,15.351,17.32)
        _glass_entry(e,18.21,1.137,e.ground(18.21)+.038,15.057)
        e.arch('Stone',18.21,1.505,15.364,16.12,.127)
        e.window(6.03,1.661,13.289,15.296,'Sash','RetailGlass',3,4,recess=.129)
        # The brick band stops on the jamb of the last blind arch. The
        # upper light belongs directly over the entry, not over a pier.
        uppers = [1.48,10.56,18.21]
        _cladding(e,'BrickField',9.07,e.L,17.332,20.36,.053,
                  [(s,1.154,17.443,19.413) for s in uppers[1:]])
        for x,X in ((3.33,4.59),(7.49,8.78)):
            # Shallow course breaks and low iron grilles between pilasters.
            for z in (13.617,14.642,15.667,16.692):
                _span(e,'Stone',x,X,z,z+.022,.134,.113)
            for z in (12.912,13.296):
                _span(e,'Sash',x,X,z,z+.024,.191,.152)
            for j in range(7):
                e.box('Sash',x+(j+.5)*(X-x)/7,.019,12.932,13.302,.184,.15)
        shades = [10.56,13.11]
        pilasters = [3.11,4.82,7.25,9.01]
    else:
        uppers = [1.48,5.4,9.24,13.1]
        shades = uppers[1:]
        pilasters = [3.372,7.32,11.174,14.71]
        _arches(e,2.79,e.L,shades,1.116,15.089,17.32)
    for c in pilasters:
        b = e.ground(c)
        e.box('pale',c,.49,b-.119,19.687,.311)
        e.box('Stone',c,.598,b-.143,b+.392,.383)
        # Gently splayed channels avoid deep, subpixel shadow strips.
        from kit import point
        for i in (-1.5,-.5,.5,1.5):
            x = c+i*.104
            pts = [(x-.042,.31),(x-.022,.318),(x+.022,.318),(x+.042,.31)]
            for (a,d),(A,D) in zip(pts,pts[1:]):
                f = [point(*e.xy(s,k),z) for s,k,z in
                     ((a,d,b+.387),(A,D,b+.387),(A,D,19.683),(a,d,19.683))]
                e.mesh.poly('cream',f[::e.orientation])
        for width,z,Z in ((.54,19.68,19.799),(.61,19.799,19.879),(.71,19.879,19.954)):
            e.box('Ivory',c,width,z,Z,width*.612)
    for c in uppers:
        e.window(c,1.154,17.443,19.413,'Sash','BlueGlass',1,1,recess=.096)
        e.solid('cream',[(c-.58,19.413),(c+.58,19.413),(c+.74,19.641),(c-.74,19.641)],.128)
        e.solid('Ivory',[(c-.12,19.41),(c+.12,19.41),(c+.168,19.797),(c-.168,19.797)],.162)
    for c in shades:
        h = 15.05 if william else 14.772
        _canvas(e,c,h)
        e.window(c,1.322,h-1.737,h+.142,'Sash','RetailGlass',3,3,recess=.181,through_sill=True)
    e.box('Ivory',e.L/2,e.L,17.32,17.424,.244)
    _span(e,'BrickField',0,e.L,20.36,21.212,.065)
    _span(e,'Flashing',0,e.L,21.212,21.276,.126)
    # Corner returns land on the Caroline side. Cornice projects past the dentils.
    e.cornice(-.58 if william else 0,e.L,20.424,'Ivory',.582)
    n = round(e.L/.338)
    for i in range(n):
        e.box('Ivory',(i+.5)*e.L/n,.117,19.962,20.154,.489,.035)


def _arcade_end(e):
    # The first bay beyond the bank reads as a blind arch. Only the
    # second bay opens to a doorway. Two lights are clear in william209,
    # and the owner confirmed the third just beyond the photo crop.
    bays = [e.L*(i+.5)/3 for i in range(3)]
    a,b = bays[1:]
    _arches(e,0,e.L,bays,1.16,15.352,17.153,.23)
    w = 1.097
    _glass_entry(e,a,w,e.ground(a)+.045,15.562,.535)
    # Pale recesses continue behind the arches. Leave the entry open
    # and preserve exposed brick on the flank and service elevations.
    for left,right,z in ((.24,a-w/2,12.96),(a+w/2,e.L-.24,12.96),
                         (a-w/2,a+w/2,15.562)):
        _span(e,'Whitewash',left,right,z,16.714,.017)
    e.window(b,.937,14.191,15.829,'Sash','LightGlass',1,1,.133)
    _cladding(e,'pale',0,e.L,17.153,20.197,.048,[(s,1.236,17.308,19.242) for s in bays])
    _span(e,'Ivory',0,e.L,17.134,17.236,.25)
    for s in bays:
        e.window(s,1.236,17.308,19.242,'Sash','Glass',3,4,recess=.106)
        e.box('cream',s,1.419,19.252,19.514,.102)
        for sign in (-1,1):
            e.box('Ivory',s+sign*.43,.115,19.363,19.464,.134,.089)
    e.cornice(0,e.L,20.221,'cream',.421)
    for i in range(27):
        c = e.L*(i+.5)/27
        e.box('Ivory',c,.092,19.734,19.904,.344)
        e.box('cream',c,.074,19.677,19.734,.217)


def _boards(e, mat, seam, n, z, top, d):
    # Flush, low-contrast joints avoid subpixel shadows along raised strips.
    for i in range(n):
        a = e.L*i/n
        b = e.L*(i+1)/n
        _span(e,mat,a,b-.045,z,top,d)
        _span(e,seam,b-.045,b,z,top,d)


def _case(e,a,b,z,t,trim,depth=.299,glass='RetailDark'):
    """A shallow display alcove with a dark reflective rear and bright sill."""
    if not e.fixed:
        e.inset(a,b,z,t)
    for s in (a+.027,b-.027):
        e.box(trim,s,.056,z,t,.166,-depth-.037)
    _span(e,glass,a,b,z,t,-depth,-depth-.041)
    _span(e,trim,a+.02,b-.02,t-.053,t,.154,-depth-.008)
    _span(e,trim,a-.015,b+.015,z-.035,z+.053,.192,-depth-.025)


def _vestibule(e,c,w,splay,b,top,depth,trim,riser,shelf):
    """Keep the angled entrance returns clear of the front display cases."""
    a,A = c-w/2,c+w/2
    X,Y = a-splay,A+splay
    e.inset(X,Y,b,top)
    for args in ((X,.162,a,-depth),(A,-depth,Y,.162)):
        side = e.segment(*args)
        side.shop(side.L/2,side.L,b,top,trim,shelf,'RetailGlass',
                  width=0,riser=riser,transom=0,d=.012)
    e.threshold(c,Y-X,b,.214,-depth-.12,splay)
    e.box('Ivory',c,Y-X,top-.022,top+.018,.137,-depth-.144)
    e.box(trim,c,w+.07,b-.031,top,-depth-.074,-depth-.167)
    h = min(top,b+2.407)
    e.glazed_door(c,w,b+.023,h,trim,'RetailDark',-depth)
    if h<top-.051:
        e.box('RetailDark',c,w,h,top-.012,-depth-.031,-depth-.089)
    return X,Y


def _garment(e,s,z,mat,w,h):
    # Flat-backed, gently flared fabric hanging from a short crossrail.
    e.box('Gold',s,.021,z-.084,z+.034,-.095,-.133)
    e.solid(mat,[(s-w*.5,z-.187),(s-w*.247,z-.079),(s+w*.247,z-.079),
                 (s+w*.5,z-.187),(s+w*.43,z-.296),(s-w*.43,z-.296)],-.088,-.192)
    e.solid(mat,[(s-w*.264,z-.236),(s+w*.264,z-.236),(s+w*.467,z-h),
                 (s-w*.433,z-h)],-.096,-.186)
    e.box('Gold',s,w*.573,z-.333,z-.307,-.085,-.113)


def _boutique(e):
    # william209. Boarded mauve shop, high sills, off-centre entry set
    # one step up. Leaves the partially obscured upper lettering unspecified.
    s = 1.751
    b = e.ground(s)+.14
    X,Y = _vestibule(e,s,.998,.269,b,16.171,1.009,'mauve',.843,'mauve')
    for lo,hi,color in ((.125,X,'Ivory'),(Y,3.201,'Bronze')):
        _span(e,'mauve',lo,hi,b-.29,b+.843,.141)
        _case(e,lo,hi,b+.843,15.896,'mauve')
        _span(e,'Gold',lo+.048,hi-.048,15.718,15.738,-.098,-.127)
        _garment(e,(lo+hi)/2,15.722,color,.446,.861)
    _span(e,'mauve',0,.125,13.392,16.171,.102)
    seam = e.mat('MauveSeam',[.392,.294,.308,.79,0])
    # Continue the shallow vertical board joints around the tall display.
    # Restrict them to the field of siding so they never float over glass.
    x = 3.201
    for i in range(8,17):
        X = e.L*i/16
        for lo,hi in ((x,X-.045),(X-.045,X)):
            mat = 'mauve' if lo==x else seam
            _span(e,mat,lo,hi,13.392,14.624,.104)
            _span(e,mat,lo,hi,15.878,16.171,.104)
            if lo<4.338:
                _span(e,mat,lo,min(hi,4.338),14.624,15.878,.104)
            if hi>6.254:
                _span(e,mat,max(lo,6.254),hi,14.624,15.878,.104)
        x = X
    for x,X in ((.125,.983),(2.519,3.201)):
        _span(e,'mauve',x,X,15.896,16.171,.179)
    _boards(e,'mauve',seam,16,16.171,17.481,.182)
    _case(e,4.338,6.254,14.624,15.878,'mauve')
    e.box('mauve',5.296,.038,14.67,15.837,.137,.084)
    _span(e,'Gold',4.372,6.22,15.709,15.734,-.096,-.139)
    for x,mat,w,h in ((4.689,'PlumDress',.508,.943),(5.11,'Ivory',.349,.69),
                      (5.71,'mauve',.572,.998)):
        if mat=='PlumDress':
            e.mat(mat,[.193,.054,.089,.84,0])
        _garment(e,x,15.718,mat,w,h)
    e.box('Sash',s,.061,16.87,16.924,.738,.165)
    e.box('Sash',s,.046,16.401,16.917,.663,.618)
    badge = e.segment(s,.232,s,.933)
    badge.solid('Sash',[(.35+.263*cos(i*pi/8),16.575+.293*sin(i*pi/8))
                        for i in range(16)],.034,-.027)
    # Gold lozenge on both faces of the small hanging oval. The actual
    # insignia is obscured in william209.
    for f in (badge,e.segment(s,.933,s,.232)):
        f.solid('Gold',[(.35,16.391),(.424,16.575),(.35,16.759),(.276,16.575)],
                .044,.019)
    for x in (s-.717,s+.717):
        e.box('Zinc',x,.047,16.884,16.927,.431,.179)
        e.box('Zinc',x,.12,16.799,16.898,.454,.326)
        e.box('Ivory',x,.102,16.777,16.799,.444,.336)
    _span(e,'Whitewash',0,e.L,17.481,19.907,.051)
    e.cornice(0,e.L,19.933,'Ivory',.259)
    e.box('BrickField',1.107,.407,19.726,20.552,-1.117,-1.627)
    e.box('BrickField',1.107,.5,20.501,20.606,-1.069,-1.67)


def _jewelry_bay(bay,style):
    """Inset cases with varied low trays and lit necklace cards."""
    m = bay.L/2
    bay.box('RetailDark',m,bay.L,15.383,16.478,-.242,-.267)
    for s in (.018,bay.L-.018):
        bay.box('navy',s,.036,15.384,16.462,.016,-.251)
    bay.box('Ivory',m,bay.L,16.421,16.457,.022,-.245)
    bay.box('Ivory',m,bay.L,15.361,15.401,.051,-.263)
    bay.box('navy',m,bay.L-.115,15.401,15.468,.004,-.227)
    if style=='small':
        for j in range(3):
            s = m+.163*(j-1)
            z = 15.54+.067*(j==1)
            bay.box('Ivory',s,.134,15.467,z,-.033,-.197)
            bay.box('Gold',s,.093,z,z+.028,-.063,-.157)
        return
    s = m-.086 if style=='left' else m+.089
    z = 15.468 if style=='left' else 15.523
    if style!='left':
        bay.box('Ivory',s,.333,15.467,z,-.04,-.215)
    bay.solid('Ivory',[(s+x,z+h) for x,h in
             ((-.093,0),(.093,0),(.173,.318),(.075,.418),(-.075,.418),(-.173,.318))],
              -.077,-.161)
    for side in (-1,1):
        bay.beam('Gold',s+.111*side,z+.36,s,z+.143,.018,-.065,-.091)
    bay.solid('Gold',[(s,z+.081),(s-.031,z+.123),(s,z+.158),(s+.031,z+.123)],
              -.053,-.082)
    x = s+.314 if s<m else s-.294
    bay.box('Ivory',x,.172,15.467,15.599,-.023,-.16)
    bay.box('Gold',x,.115,15.599,15.636,-.051,-.143)


def _jewel_box(e):
    # william209 and william213. Two display cases turn through right
    # angles and then return again alongside the glazed door. A broad,
    # dark vestibule follows the gradient across the full width.
    L = e.L
    lo,hi = 1.316,L-1.329
    c = L*.475
    back = -1.617
    left,right = c-1.113,c+1.113
    e.inset(lo,hi,14.039,16.951)
    for a,bay_end in ((.32,lo),(hi,L-.32)):
        e.inset(a,bay_end,15.383,16.479)
    # All segments advance left to right as seen from the pavement.
    for a,d,x,D in ((.32,.126,lo,.126),(lo,.126,lo,-1.133),
                    (lo,-1.133,left,-1.133),(left,-1.133,left,back),
                    (right,back,right,-1.133),(right,-1.133,hi,-1.133),
                    (hi,-1.133,hi,.126),(hi,.126,L-.32,.126)):
        bay = e.segment(a,d,x,D)
        m = bay.L/2
        bay.box('BrickField',m,bay.L+.018,13.897,15.32,.019,-.195)
        bay.box('Zinc',m,bay.L+.03,15.32,15.387,.047,-.182)
        if d==D:
            _jewelry_bay(bay,('left' if a<lo else 'right') if d>0 else 'small')
        else:
            bay.box('RetailGlass',m,bay.L+.004,15.387,16.479,.012,-.089)
            bay.box('Ivory',m,bay.L,15.361,15.401,.051,-.111)
        for s in (.02,bay.L-.02):
            bay.box('Zinc',s,.04,15.383,16.918,.042,-.077)
        bay.box('Zinc',m,bay.L,16.452,16.494,.036,-.098)
        bay.box('Ivory',m,bay.L,16.494,16.958,.033,-.134)
    # Flanking sidelights, one narrow transom and floor. The top surface
    # is a shallow crossfall, supporting the entry where grade is highest.
    _span(e,'Ivory',lo,hi,16.912,16.98,.143,back-.136)
    _span(e,'RetailDark',left,right,14.189,16.912,back-.036,back-.186)
    e.glazed_door(c,1.137,14.418,16.513,'Zinc','RetailDark',back+.131)
    # The leaf owns its push rail. Both sidelights are uninterrupted.
    for i in (-1,1):
        e.box('Zinc',c+i*.548,.048,16.512,16.923,back+.081,back-.073)
    _span(e,'Zinc',left,right,16.467,16.516,back+.133,back-.099)
    e.solid('Sash',[(lo,14.004),(hi,14.004),(hi,14.56),(lo,14.33)],
            .189,back-.196,drop=.046)
    for x in (.174,L-.174):
        e.box('navy',x,.348,13.82,16.951,.212)
        e.box('Sash',x,.085,16.342,16.713,.349,.186)
        e.box('Ivory',x,.111,16.382,16.65,.373,.281)
        e.box('Sash',x,.147,16.65,16.716,.396,.231)
    seam = e.mat('NavySeam',[.019,.036,.074,.79,0])
    _boards(e,'navy',seam,18,16.951,17.993,.214)
    for z in (16.958,17.909):
        e.box('navy',L/2,L,z,z+.083,.287)
    p = [(-1.457,-.278),(1.457,-.278),(1.539,-.192),(1.539,.192),
         (1.457,.278),(-1.457,.278),(-1.539,.192),(-1.539,-.192)]
    e.solid('Ivory',[(x+L/2,z+17.459) for x,z in p],.284,.203)
    e.sign('JEWEL BOX',L/2,17.492,2.81,.343,'navy',.301)
    for side in (-1,1):
        e.box('Gold',L/2+side*.553,.903,17.264,17.287,.303,.278)
    e.solid('Gold',[(L/2+x,17.277+h) for x,h in
                    ((0,-.067),(.076,.021),(.045,.048),(-.045,.048),(-.076,.021))],.301,.274)
    centers = (L/2-2.012,L/2,L/2+2.012)
    _cladding(e,'Whitewash',0,L,17.951,23.169,.031,
              [(x,1.11,18.243,19.869) for x in centers]+
              [(x,1.098,20.78,22.492) for x in centers])
    for x in centers:
        e.window(x,1.11,18.243,19.869,'Ivory','Glass',3,4,recess=.101)
        e.window(x,1.098,20.78,22.492,'Ivory','BlueGlass',3,4,recess=.101)
        e.box('Ivory',x,1.107,19.868,20.265,.095)
        e.box('Whitewash',x,.897,19.929,20.193,.115,.089)
        e.box('Ivory',x,.744,19.981,20.141,.146,.1)
        e.box('Ivory',x,1.23,20.265,20.33,.178)
        e.box('Ivory',x,1.371,20.33,20.406,.237)
    e.cornice(0,L,23.191,'Ivory',.351)


def _speaker(e,c,z,scale):
    from kit import point
    e.box('Bronze',c,.379*scale,z,z+.873*scale,.011,-.251)
    e.box('Sash',c,.335*scale,z+.026*scale,z+.835*scale,.025,-.018)
    for y,r in ((.267,.129),(.641,.064)):
        for mat,d,k in (('Flashing',.032,1),('Bronze',.037,.37)):
            rim = [point(*e.xy(c+scale*r*k*cos(j*pi/6),d),
                          z+scale*(y+r*k*sin(j*pi/6))) for j in range(12)]
            e.mesh.poly(mat,rim[::e.orientation])


def _raven(e):
    # william213, center. Mirror two entrances around one glazed island.
    L = e.L
    dark = e.mat('CoalBrick',{'paint':[.028,.025,.023]})
    red = e.mat('RavenRed',[.55,.056,.034,.59,.05])
    m = L/2
    # One shared island cabinet is flanked by two entrances. Its record
    # console extends across the former full-height dividing mullion.
    left = m-L*.19+1.135/2+.151
    right = L-left
    _span(e,'Sash',left,right,14.195,15.191,.155)
    _case(e,left,right,15.191,17.549,'Bronze')
    e.box('Bronze',m,right-left-.103,15.243,15.579,.074,-.293)
    e.box('Ivory',m,right-left-.077,15.579,15.613,.083,-.291)
    for side in (-1,1):
        _speaker(e,m+side*.496,15.613,.71)
    e.box('Flashing',m,.607,15.613,15.806,.037,-.23)
    e.box('Ivory',m,.57,15.709,15.783,.046,.028)
    e.box('Sash',m,.551,15.808,15.849,.027,-.219)
    e.box('Bronze',m,.426,15.85,15.879,.004,-.189)
    for x in (-.191,.148,.213):
        e.box('Gold',m+x,.041,15.642,15.681,.059,.024)
    for side in (-1,1):
        center = L/2+side*L*.19
        b = e.ground(center)+.064
        X,Y = _vestibule(e,center,1.135,.151,b,17.549,1.216,'Bronze',
                         15.191-b,'Sash')
        a,A = (.39,X) if side<0 else (Y,L-.39)
        s = (a+A)/2
        _span(e,'Sash',a,A,b-.27,15.191,.153)
        _case(e,a,A,15.191,17.549,'Bronze',glass='RetailGlass')
        _speaker(e,s+.189*side,15.244,1.104 if side>0 else .86)
        # Tinted album sleeve and a contrasting border, no borrowed artwork.
        j = s-.224*side
        h = 16.38 if side<0 else 16.64
        e.box('Ivory',j,.452,h-.286,h+.286,-.197,-.313)
        e.box(red if side>0 else 'Bronze',j,.399,h-.187,h+.254,-.178,-.202)
        e.box('Gold',j,.23,h-.243,h-.219,-.186,-.209)
        x = L/2+side*(L/2-.196)
        e.box(dark,x,.392,14.147,18.304,.23)
        e.box('Sash',x,.418,17.64,17.792,.294)
        e.box('Sash',x,.456,17.924,18.216,.361)
        e.box('Sash',x,.453,18.211,18.367,.45)
    _span(e,'Sash',.39,L-.39,17.549,18.283,.243)
    _span(e,'Flashing',.476,L-.476,17.644,18.092,.257,.232)
    for z in (17.59,18.09):
        _span(e,'Sash',.389,L-.389,z,z+.052,.299,.204)
    for j in range(17):
        e.box('Sash',.63+(L-1.26)*j/16,.131,18.134,18.26,.353,.234)
    _span(e,'Sash',0,L,18.241,18.355,.389)
    _span(e,'Flashing',0,L,18.355,18.393,.415)
    e.sign('RAVEN HI FI',L/2,17.871,3.91,.368,red,.281)
    for x in (1.362,L-1.362):
        def star(i,r):
            a = pi/2+i*pi/5
            return (x+r*cos(a),17.869+r*sin(a))
        # Five inlaid points on either side of the inscription.
        for i in range(0,10,2):
            e.solid(red,[star(i-1,.062),star(i,.144),star(i+1,.062),
                         (x,17.869)],.278,.248)
    centers = [L*(j+.5)/4 for j in range(4)]
    _cladding(e,'Whitewash',0,L,18.316,21.448,.04,
              [(x,1.082,18.773,20.708) for x in centers])
    for x in centers:
        e.window(x,1.082,18.773,20.708,'Ivory','Glass',2,2,recess=.105)
        e.box('Whitewash',x,1.121,20.705,20.783,.133)
    e.cornice(0,L,21.48,'Ivory',.342)
    for i in range(32):
        e.box('Ivory',L*(i+.5)/32,.071,21.061,21.154,.203)
    for x in (.155,L-.155):
        e.box('Ivory',x,.228,20.936,21.288,.302)
        e.box('Ivory',x,.295,21.186,21.369,.408)


def _ochre_leaf(e,m,b,t,number,amber):
    # Integral muntins, with a recessed light in each cell. 216 has a
    # deep lower panel and letter box. 218 has an extra row of lights.
    n = 4 if number=='216' else 5
    lo,hi = b+(.513 if n==4 else .169),t-.126
    w = .764
    for side in (-1,1):
        e.box(amber,m+side*.451,.138,b+.025,t,.233,.118)
        e.box('Sash',m+side*.556,.071,b+.022,t+.049,.269,.132)
    e.box(amber,m,w,hi,t,.233,.118)
    if n==5:
        e.box(amber,m,w,b+.025,lo,.233,.118)
    else:
        e.box(amber,m,w,b+.025,b+.108,.233,.118)
        e.box(amber,m,w,b+.108,lo-.061,.221,.119)
        e.box(amber,m,w,lo-.061,lo,.233,.118)
        e.box('Sash',m,.29,b+.345,b+.419,.234,.204)
        e.box('Bronze',m,.268,b+.365,b+.399,.24,.226)
    e.box('RetailDark',m,w,lo,hi,.196,.133)
    for s in (-1,1):
        e.box(amber,m+s*w/6,.025,lo,hi,.224,.165)
    for j in range(1,n):
        z = lo+j*(hi-lo)/n
        e.box(amber,m,w,z-.012,z+.012,.222,.165)
    x = m-.443
    e.box('Bronze',x,.062,b+.721,b+1.124,.244,.214)
    e.box('Sash',x,.032,b+.845,b+1.093,.305,.277)
    for z in (b+.863,b+1.077):
        e.box('Sash',x,.027,z-.012,z+.012,.278,.235)
    e.box('Zinc',x,.041,b+.752,b+.794,.263,.236)


def _coach_lamp(e,x,z):
    """Small dark hanging lantern on a curved bracket, as in galvin2025."""
    from kit import point
    e.box('Sash',x,.101,z+.041,z+.272,.33,.232)
    side = e.segment(x,.287,x,.56)
    def p(i):
        return (.131-.111*cos(pi*i/6),z+.208+.106*sin(pi*i/6))
    for i in range(6):
        side.beam('Sash',*p(i),*p(i+1),.023,.012,-.013)
    def ring(r,h):
        return [point(*e.xy(x+r*cos(i*pi/4),.529+r*sin(i*pi/4)),z+h)
                for i in range(8)]
    def band(a,b,mat):
        for i in range(8):
            panel = [a[i-1],a[i],b[i],b[i-1]]
            e.mesh.poly(mat,panel if e.orientation<0 else panel[::-1])
    levels = [(.014,-.216),(.021,-.163),(.101,-.105),(.099,.081),
              (.12,.095),(.095,.12),(.022,.162),(.015,.217)]
    for i,(a,b) in enumerate(zip(levels,levels[1:])):
        band(ring(*a),ring(*b),'Ivory' if i==2 else 'Sash')
    step = e.orientation
    e.mesh.poly('Sash',ring(*levels[0])[::step])
    e.mesh.poly('Sash',ring(*levels[-1])[::-step])
    for i in (1,3,5,7):
        e.box('Sash',x+.104*cos(i*pi/4),.017,z-.112,z+.094,
              .54+.104*sin(i*pi/4),.518+.104*sin(i*pi/4))


def _green_shop(e, number, count, head):
    # 216 / 218. No awnings. The transoms and side lights carry across
    # the shared wall, but their levels step up toward Princess Anne.
    L = e.L
    m = L/2
    b = e.ground(m)+.096
    cap = min(e.z,e.Z)
    paint = e.mat('DeliGreen',{'paint':[.082,.195,.089]})
    board = e.mat('DeliBoard',[.042,.101,.032,.58,.01])
    amber = e.mat('DeliOchre',[.767,.228,.093,.489,.023])
    transom = b+2.307
    displays = [(m+side*(m+.262)/2,m-.997,b+.639,transom-.097) for side in (-1,1)]
    _cladding(e,paint,0,L,e.ground(0)-.195,cap-.057,.038,
              [((i+.5)*L/count,1.005,19.245,20.724) for i in range(count)]+displays)
    e.cornice(0,L,cap-.021,'Sash',.271)
    for i in range(count):
        x = (i+.5)*L/count
        e.window(x,1.005,19.245,20.724,'Sash','Glass',3,4,recess=.098,
                 through_sill=number=='218')
        e.box('Sash',x,1.106,20.724,20.778,.191)
        e.box('Flashing',x,1.15,20.778,20.821,.221)
    # Dark fascia and continuous flashing, with brackets above each lamp.
    _span(e,'Sash',.041,L-.041,head-.051,head+.279,.236)
    _span(e,'Sash',.015,L-.015,head+.279,head+.345,.376)
    _span(e,'Flashing',.013,L-.013,head+.345,head+.39,.407)
    for side in (-1,1):
        x = m+side*(m-.27)
        c = m+side*(m+.262)/2
        w = m-1.069
        e.box('Sash',x,.317,e.ground(x)-.123,head+.043,.253)
        e.box('Flashing',x,.18,e.ground(x)+.241,head-.23,.269,.237)
        e.box('Sash',x,.351,head+.041,head+.304,.326)
        e.box('Sash',c,w+.186,b-.45,b+.639,.131)
        e.box('Sash',c,w+.186,transom-.097,head,.131)
        e.box(board,c,w+.13,b-.403,b+.599,.171)
        e.box(board,c,w+.068,b-.247,b+.519,.189)
        # Narrow sill, four lights across. Glimpses of the counter and
        # pendant shades offer different visual depth on either side.
        lo,hi = b+.639,transom-.097
        _case(e,c-w/2-.036,c+w/2+.036,lo,hi,'Sash',.36)
        for j in (-1,0,1):
            e.box('Sash',c+j*w/4,.028,lo,hi,.199,.132)
        for j in (1,2):
            h = lo+(hi-lo)*j/3
            e.box('Sash',c,w,h-.014,h+.014,.188,.134)
        e.box('Bronze',c,w,lo+.184,lo+.231,.001,-.346)
        if number=='216':
            u = c+side*.337
            e.box('Sash',u,.018,hi-.311,hi,-.107,-.131)
            e.solid('DeliOchre',[(u-.17,hi-.462),(u+.17,hi-.462),
                                 (u+.062,hi-.291),(u-.062,hi-.291)],-.053,-.23)
            e.box('Ivory',u,.174,hi-.48,hi-.458,-.077,-.161)
        else:
            for i in range(4):
                u = c+side*(w/2-.117-i*.116)
                e.box('Ivory' if i%2 else 'Stone',u,.118,lo+.042,hi,-.207+.028*(i%2),-.321)
        if (number=='218')==(side<0):
            s = c-side*.831
            e.box('Ivory',s,.351,lo+.23,lo+.714,-.071,-.169)
            e.box('Sash',s,.309,lo+.25,lo+.693,-.046,-.086)
            for j in range(3):
                e.box('Ivory',s,.147+.036*j,lo+.457+.067*j,lo+.476+.067*j,-.038,-.054)
        e.window(c,w+.072,transom,head,'Sash','LightGlass',4,1,.233)
        _coach_lamp(e,x,b+1.945)
    e.box('Sash',m,1.491,b-.24,head,.127)
    e.box('Sash',m,1.211,transom-.201,head,.207)
    e.window(m,1.265,transom+.063,head,'Sash','LightGlass',4,1,.294)
    _ochre_leaf(e,m,b,transom-.201,number,amber)
    e.box('Sash',m,1.22,b-.243,b+.022,.271)
    e.sign(number,m,transom-.131,.323,.111,'Ivory',.219)
    if number=='216':
        e.box('Sash',L-.082,.097,e.ground(L)-.076,cap,.146)


def _deli(e):
    _green_shop(e,'216',3,18.211)


def _gable(e):
    # 2018 R31 and the April 2026 city sheet. The red metal roof continues
    # down to two unequal eaves. End the green paint at the shop corner.
    front = e.Z>e.z
    L = e.L
    c = L-1.64 if front else 1.68
    spans = [(0,L)] if front else [(0,c-.6),(c+.6,4.3335),(5.2505,L)]
    for a,b in spans:
        _span(e,'Stone',a,b,15.738,16.889,.034)
        _span(e,'Mortar',a,b,16.889,16.936,.048)
    return_color = e.mat('Oxide',[.238,.064,.043,.543,.217])
    # Plumb cuts let the two rake boards meet on the same ridge line.
    # A low folded ridge cover follows both pitches behind that joint.
    def rake(f,a,b,H,h):
        f.solid(return_color,[(a,H-.141),(b,h-.141),(b,h+.045),(a,H+.045)],
                .136,-.071)
    end = L if front else (24-e.y)/e.t[1]
    rake(e,0,end,e.z,e.ztop(end))
    ridge = L if front else 0
    lip = L-.137 if front else .137
    R,r = e.ztop(ridge),e.ztop(lip)
    e.solid(return_color,[(ridge,R-.012),(lip,r-.012),(lip,r+.045),
                          (ridge,R+.045)],-.072,-7.054)
    # Only the wall turns at the 2B footprint chamfer. Continue the roof
    # plane straight over it to the rear eave and close the slim soffit.
    if not front:
        from kit import point
        u,v = 75.0472-e.x,24.0-e.y
        S = u*e.t[0]+v*e.t[1]
        D = u*e.n[0]+v*e.n[1]
        top = [point(*e.xy(L,0),e.Z),point(*e.xy(end,0),e.ztop(end)),
               point(*e.xy(S,D),21.93753)]
        bottom = [(x,y,z-.102) for x,y,z in top]
        e.mesh.poly('redroof',top)
        e.mesh.poly(return_color,bottom[::-1])
        e.mesh.poly(return_color,[top[2],top[1],bottom[1],bottom[2]])
        turn = e.segment(L,0,S,D)
        _span(turn,'Stone',0,turn.L,15.738,16.889,.034)
        _span(turn,'Mortar',0,turn.L,16.889,16.936,.048)
    # The standing seams follow the measured roof up to the drip edge.
    for j in range(16):
        d = -.201-j*.443
        dz = d*(.00267 if front else -.00267)
        if front:
            # At u=68.4 the front street edge turns a few cm in plan.
            a,b = -.00105*d,L-.137
        else:
            a = .137
            b = (24-e.y-e.n[1]*d)/e.t[1]
        A,B = e.ztop(a)+dz,e.ztop(b)+dz
        e.solid(return_color,[(a,A-.018),(b,B-.018),(b,B+.04),(a,A+.04)],
                d,d-.027)
    # One continuous top at each sill and at the service threshold.
    e.window(c,.958,22.279,23.826,'Ivory','Glass',3,4,recess=.118,through_sill=True)
    if front:
        return
    e.window(c,.923,19.467,20.937,'Ivory','Glass',3,4,recess=.118,through_sill=True)
    # Seat the plinth 6 mm into the sill underside. Only ivory faces up
    # between the projecting lip and the recessed sash.
    e.box('Stone',4.792,.917,15.738,16.629,.034)
    e.window(4.792,.917,16.694,18.345,'Ivory','LightGlass',3,4,recess=.143,through_sill=True)
    # Low service opening and brick stack flanking the back half of the roof.
    b = e.ground(c)+.023
    e.reveal(c-.6,c+.6,b+.031,18.701,.279,'BrickField',bottom=False)
    e.box('Stone',c,1.201,15.738,b+.031,.19,-.28)
    e.box('Sash',c,1.14,b+.031,18.609,-.165,-.253)
    e.box('Ivory',c,1.012,b+.047,18.545,-.146,-.207)
    for side in (-1,1):
        e.box('Ivory',c+side*.56,.083,b+.031,18.617,-.078,-.223)
    e.box('Ivory',c,1.2,18.617,18.701,-.064,-.209)
    e.box('Bronze',c+.39,.067,b+.922,b+1.013,-.08,-.169)
    e.box('BrickField',3.38,.817,e.ztop(3.83)-.258,e.z-.241,-.159,-1.027)
    e.box('BrickField',3.38,.916,e.z-.241,e.z-.125,-.104,-1.083)
    e.box('Mortar',3.38,.964,e.z-.125,e.z-.049,-.085,-1.101)
    e.box('Sash',3.38,.659,e.z-.049,e.z-.028,-.211,-.984)


def _west(e):
    if e.side=='+u':
        return _gable(e)
    _green_shop(e,'218',2,18.579)
    # Galvin's hanging sign uses original block lettering on both sides.
    c = e.L/2
    e.box('Sash',c,.082,19.032,20.935,.125)
    for z in (19.122,20.803):
        e.box('Sash',c,.051,z,z+.057,1.175,.04)
    blade = e.segment(c,.139,c,1.121)
    blade.box('Sash',blade.L/2,blade.L,19.174,20.807,.027,-.027)
    for face in (blade,e.segment(c,1.121,c,.139)):
        face.sign("GALVIN'S",face.L/2,20.043,.924,.148,'Gold',.045)
        face.sign('DELI',face.L/2,19.834,.572,.128,'Ivory',.045)
        for z in (19.324,20.621):
            face.box('Gold',face.L/2,face.L,z,z+.019,.038,.017)


HANDLERS = {'William_Corner': _crown, 'William_02': _arcade_end,
            'William_03': _boutique, 'William_04': _jewel_box,
            'William_05': _raven, 'William_06': _deli, 'William_West': _west}


def detail(e, parts):
    if e.name not in HANDLERS or e.side=='+v':
        return False
    HANDLERS[e.name](e)
    return True
