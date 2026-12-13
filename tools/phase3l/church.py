"""St George's exterior. Parish 2026 works photos, the DHR registration,
the owner's George Street view and the Market Square Activated view inform
these original profiles. Window colors, leadwork and dimensions are studies.
"""
from math import cos, sin, pi, hypot, sqrt

from kit import point


def surface(e, mat, poly, smooth=False):
    """Front and return faces only for applied ornament, in (s,z,d)."""
    if e.orientation < 0:
        poly = poly[::-1]
    e.mesh.poly(mat, [point(*e.xy(x, d), z) for x, z, d in poly],smooth=smooth)


def stroke(e, mat, x, y, X, Y, w, d):
    dx, dy = X-x, Y-y
    f = w/2/hypot(dx, dy)
    a, b = dy*f, -dx*f
    surface(e, mat, [(x+a,y+b,d),(X+a,Y+b,d),(X-a,Y-b,d),(x-a,y-b,d)])


def ring(e, mat, s, z, r, w, d, back=None, full=False, n=12):
    """A thin raised archivolt, or a painted line when back is omitted."""
    def at(i, R, D):
        return (s+R*cos(pi*i/n), z+R*sin(pi*i/n), D)
    for j in range(n*(2 if full else 1)):
        a,b,c,f = at(j,r,d),at(j+1,r,d),at(j+1,r-w,d),at(j,r-w,d)
        surface(e,mat,[a,b,c,f])
        if back is not None:
            surface(e,mat,[b,a,at(j,r,back),at(j+1,r,back)],True)
            surface(e,mat,[f,c,at(j+1,r-w,back),at(j,r-w,back)],True)


def aperture(e,s,b,z,r,full=False):
    """Cut a light in the shell. Close spandrels at the wall plane, then
    carry the curved return back to the glazing. The lower half of an
    oculus is also circular. No opaque plate covers the inset sash.
    """
    e.inset(s-r,s+r,z-r if full else b,z+r)
    for sign in ((1,-1) if full else (1,)):
        # Chords across the rounded head leave a triangular sliver
        # nearest the crown. Omit the coincident fourth point there.
        for j in range(16):
            a,A = j*pi/16,(j+1)*pi/16
            x,X = s+r*cos(a),s+r*cos(A)
            y,Y = z+sign*r*sin(a),z+sign*r*sin(A)
            pl=[(x,y,0)]
            if j!=8:
                pl.append((x,z+sign*r,0))
            if j!=7:
                pl.append((X,z+sign*r,0))
            pl.append((X,Y,0))
            surface(e,'Whitewash',pl[::sign])
            surface(e,'Stone',[(x,y,0),(X,Y,0),(X,Y,-.263),(x,y,-.263)][::sign],True)
    if not full:
        for sign in (-1,1):
            e.box('Stone',s+sign*(r+.021),.044,b,z,-.001,-.263)
        e.box('Stone',s,2*r,b-.029,b,-.001,-.263)


def roundel(e,mat,s,z,r,d,back,n=12):
    e.solid(mat,[(s+r*cos(j*pi/n),z+r*sin(j*pi/n)) for j in range(2*n)],d,back)


def surround(e,s,b,z,r,w,d,back,mat='Ivory'):
    ring(e,mat,s,z,r,w,d,back,n=16)
    for sign in (-1,1):
        x = s+sign*(r-w/2)
        e.box(mat,x,w,b,z,d,back)
        e.box(mat,x,w+.052,z-.065,z+.014,d+.034,back-.008)


def stained(e,s,b,t,w,index=0):
    """Tone-on-tone lights with a varying lead pattern. The owner's
    oblique view shows four bands, with lighter horizontal rails."""
    r = w/2
    z = t-r
    D = .057 if e.fixed else -.181
    if not e.fixed:
        aperture(e,s,b,z,r-.052)
    e.arch('BlueGlass',s,w,b,t,D,D-.049)
    surround(e,s,b-.074,z,r+.104,.144,.129,-.011)
    surround(e,s,b,z,r-.031,.035,D+.063,D-.024,'Stone')
    ring(e,'Stone',s,z,r+.151,.047,.086,-.017,n=16)
    e.box('Ivory',s,w+.342,b-.152,b,.157,-.214)
    e.box('Stone',s,w+.202,b-.203,b-.152,.139)
    R = r-.062
    dz = (z-b)/4
    colors = ('Violet','Aquamarine','BlueGlass','Aquamarine')
    for j in range(4):
        y = b+dz*j
        glass=colors[(j+index)%4]
        mid = y+dz/2
        if glass!='BlueGlass':
            stroke(e,glass,s-R,mid,s+R,mid,dz-.022,D+.006)
        for k in (-1,0,1):
            x = s+k*R*.63
            a = .283*R
            tint = colors[(index+2*j+k+1)%4]
            surface(e,tint,[(x-a,mid,D+.012),(x,y+.039,D+.012),
                            (x+a,mid,D+.012),(x,y+dz-.039,D+.012)])
            for sign in (-1,1):
                stroke(e,'Sash',x,y+.032,x+sign*a,mid,.023,D+.018)
                stroke(e,'Sash',x+sign*a,mid,x,y+dz-.032,.023,D+.018)
        if j:
            e.box('Ivory',s,2*R,y-.021,y+.021,D+.064,D-.004)
            stroke(e,'Sash',s-R,y-.034,s+R,y-.034,.021,D+.023)
    for i in (-1,1):
        stroke(e,'Sash',s+i*R*.31,b,s+i*R*.31,z,.026,D+.021)
    stroke(e,'Sash',s-R,z,s+R,z,.058,D+.026)
    ring(e,'Sash',s,z,R*.45,.037,D+.031)
    for j in range(1,6):
        a = pi*j/6
        stroke(e,'Sash',s+R*.42*cos(a),z+R*.42*sin(a),s+R*cos(a),z+R*sin(a),.034,D+.027)


def lattice(e,s,b,t):
    e.window(s,1.49,b,t,cols=2,rows=1,recess=.155,glass='DarkGlass')
    dx,dz = 1.34, t-b-.149
    for sign in (-1,1):
        # Parametrize the diamond strips from left to right, then clip.
        for i in range(-4,7):
            h = i*.222
            a, A = max(0,h), min(dx,h+dz*.6)
            if A-a>.03:
                stroke(e,'Ivory',s+sign*(a-dx/2),b+.074+(a-h)/.6,
                       s+sign*(A-dx/2),b+.074+(A-h)/.6,.025,-.111+.005*sign)


def portal(e,s,r,t,b=20.35,back=0.,paint='Cardinal'):
    z = t-r
    recess = 'PortWine' if paint=='Cardinal' else 'Stone'
    face = back
    if not e.fixed:
        aperture(e,s,b,z,r-.024)
        back = -.281
    pale = paint=='Ivory'
    e.arch('Stone' if pale else 'Sash',s,2*r,b,t,back+.064,back-.018)
    e.arch(paint,s,2*r-.074,b+.04,t-.037,back+.104,back+.053)
    surround(e,s,b,z,r+.157,.175,face+.236,face-.011)
    surround(e,s,b,z,r+.026,.074,face+.164,back+.047,'Stone')
    ring(e,'Ivory',s,z,r+.219,.059,face+.174,face-.014,n=16)
    e.box('Stone',s,2*r+.22,b-.085,b+.029,face+.286,back-.021)
    e.box('Stone' if pale else 'Sash',s,.047 if pale else .032,b+.03,t-.031,back+.124,back+.086)
    for sign in (-1,1):
        c = s+sign*r*.497
        x = s+sign*(r+.083)
        e.box('Ivory',x,.216,b,b+.213,face+.289,face-.019)
        e.box('Ivory',x,.124,b+.213,z-.197,face+.271,face+.195)
        for y,w,d in ((z-.197,.185,.285),(z-.121,.222,.307),(z-.056,.256,.326)):
            e.box('Ivory',x,w,y,y+.073,face+d,face+.159)
        for j in range(1 if pale else 2):
            x = c if pale else c+(j-.5)*r*.401
            panels = ((.084,.278),(.34,.915)) if pale else ((.077,.246),(.301,.724),(.778,.945))
            for l,h in panels:
                y,Y = b+l*(z-b), b+h*(z-b)
                w,lip = (r*.672,.055) if pale else (r*.345,.032)
                e.box(recess,x,w,y,Y,back+.115,back+.096)
                e.box(paint,x,w-2*lip,y+lip,Y-lip,back+.138,back+.11)
        e.box('Bronze',s+sign*.096,.066,b+.886,b+1.178,back+.157,back+.102)
        e.box('Gold',s+sign*.096,.033,b+.921,b+1.127,back+.213,back+.176)
        for h in (.934,1.115):
            e.box('Gold',s+sign*.096,.032,b+h-.014,b+h+.014,back+.186,back+.143)
    e.box(paint,s,2*r-.07,z-.042,z+.041,back+.129,back+.099)
    for i in (-2,-1,1,2):
        x=i*r*.289
        stroke(e,recess,s+x,z+.041,s+x,z+sqrt((r-.06)**2-x*x),.042 if pale else .021,back+.114)


def gable_trim(e,a,s,A,l,h,L,d,mat='Ivory'):
    for x,z in ((a,l),(A,L)):
        e.beam(mat,x,z,s,h,.16,d,-.019)
        e.beam('Flashing',x,z+.107,s,h+.107,.064,d+.039,-.024)


def front(e, s, left):
    half = 2.03 if left else 1.45
    portal(e,s,.897,23.93)
    aperture(e,s,0,26.08,.715,True)
    roundel(e,'DarkGlass',s,26.08,.765,-.142,-.195,16)
    ring(e,'Ivory',s,26.08,.9,.158,.159,-.015,True,16)
    ring(e,'Stone',s,26.08,.755,.06,.088,-.16,True,16)
    for j in range(4):
        a = pi*j/2
        ring(e,'Ivory',s+.345*cos(a),26.08+.345*sin(a),.318,.046,-.105+.004*(j%2),full=True,n=8)
    ring(e,'Ivory',s,26.08,.686,.04,-.096,full=True)
    # Shallow zigzag frieze across each side porch.
    for y in (24.04,24.51):
        e.box('Ivory',s,half*2,y,y+.099,.231)
    e.box('Stone',s,half*2,24.119,24.548,.086)
    n = 14 if left else 10
    for j in range(n):
        x = s-half+2*half*j/n
        e.beam('Ivory',x,24.132+.389*(j%2),x+2*half/n,24.521-.389*(j%2),.062,.149,.059)
    start,end = (0.,6.414) if left else (3.05,e.L)
    x = start+.34 if left else end-.34
    e.box('Whitewash',x,.648,18.62,e.ztop(x)-.298,.146)
    e.beam('copper',start,e.ztop(start),end,e.ztop(end),.127,.311,-.01)
    e.beam('Ivory',start,e.ztop(start)-.22,end,e.ztop(end)-.22,.284,.2,-.018)
    n = 4 if left else 3
    pitch = (end-start-.655)/n
    for j in range(n):
        x = start+(.65 if left else 0)+pitch*(.5+j)
        r = pitch*.423
        z = e.ztop(x)-1.734
        ring(e,'Whitewash',x,z,r+.119,.12,.154,-.02)
        ring(e,'Stone',x,z,r,.034,.015)
        e.box('Whitewash',x-r-.056,.117,z-.555,z,.156)
        e.box('Whitewash',x+r+.055,.117,z-.555,z,.155)


def nave(e):
    e.cornice(0,e.L,e.z,'Ivory',.35)
    e.box('Whitewash',e.L/2,e.L,e.z-.737,e.z-.26,.148)
    e.box('Ivory',e.L/2,e.L,19.83,19.94,.187)
    e.box('Stone',e.L/2,e.L,19.77,19.83,.156)
    for j in range(7):
        x = .302+(e.L-.604)*j/6
        e.box('Whitewash',x,.602,19.94,e.z-.47,.151)
        if j in (0,6):
            e.box('Zinc',x,.113,16.68,e.z-.134,.314,.111)
            for y in (18.85,23.45,27.15):
                e.box('Flashing',x,.149,y,y+.077,.327,.095)
    for j in range(6):
        s = e.L*(j+.5)/6
        stained(e,s,20.69,26.659,1.736,j)
        base = max(e.ground(s)+.138,18.164)
        if base<19.146:
            lattice(e,s,base,19.568)
    if e.side=='+v':
        e.reveal(e.L/2-.826,e.L/2+.826,17.623,19.768,.258,'Whitewash')
        e.door(e.L/2,1.651,17.623,19.768,double=True,d=-.08)
        e.box('Ivory',e.L/2,1.989,19.827,19.994,.315)


def vent(e,s,r,b,t,d):
    e.arch('Sash',s,2*r,b,t,d-.161,-.085)
    surround(e,s,b,t-r,r+.116,.138,d,-.081)
    for j in range(7):
        h = b+(t-b)*(.066+.121*j)
        a = max(0.,h+.08-t+r)
        e.box('Ivory',s,2*sqrt(r*r-a*a)-.027,h,h+.107,d-.026,d-.171,.078)
    e.box('Ivory',s,2*r+.329,b-.114,b+.014,d+.074,-.08)


def clock(e,s,z):
    roundel(e,'Ivory',s,z,1.06,.132,-.02,16)
    ring(e,'Stone',s,z,1.133,.114,.199,-.02,True,16)
    ring(e,'Sash',s,z,.919,.023,.142,full=True,n=16)
    ring(e,'Sash',s,z,.592,.021,.143,full=True,n=16)
    for j,label in enumerate(('XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI')):
        a = j*pi/6
        def mark(x,h):
            return s+e.orientation*(h*sin(a)+x*cos(a)), z+h*cos(a)-x*sin(a)
        for i,ch in enumerate(label):
            x = (i-(len(label)-1)*.5)*.082
            for k in range(1 if ch=='I' else 2):
                dx = 0 if ch=='I' else (.033 if k else -.033)
                start = mark(x+dx,.866)
                end = mark(x-dx if ch=='X' else x,.632)
                stroke(e,'Sash',*start,*end,.024,.154+.002*k)
    for a,l,d in ((pi*5/6,.457,.197),(pi/6,.761,.225)):
        e.beam('Sash',s-.089*cos(a),z-.089*sin(a),s+l*cos(a),z+l*sin(a),.071,d,.13)
    roundel(e,'Gold',s,z,.096,.243,.115,6)


def tower(e):
    s = e.L/2
    if e.side=='+u':
        portal(e,s,1.115,24.579)
        stained(e,s,26.022,31.189,1.896)
        e.solid('Sash',[(.268,22.167),(.665,21.934),(1.058,22.167),
                         (1.058,23.196),(.665,23.314),(.268,23.196)],.172,.103)
        for k in range(4):
            e.box('Gold',.663,.524-.069*k,22.987-.144*k,23.023-.144*k,.18,.166)
        e.box('Bronze',.663,.347,20.892,21.226,.178,.114)
        e.box('Gold',.663,.213,21.024,21.083,.193,.162)
    # The courtyard-facing back sits inside the nave roof at dial level.
    if e.side!='-u':
        clock(e,s,34.521)
        for j in (-1,0,1):
            x = s+j*1.229
            ring(e,'Whitewash',x,35.791,.614,.141,.183,-.019)
            ring(e,'Stone',x,35.791,.474,.038,.017)
        for x in (.45,e.L-.45):
            e.box('Whitewash',x,.776,19.083 if e.side=='+u' else 32.89,36.913,.133)
    e.box('Stone',s,e.L+.314,37.275,37.377,.213,-.048)
    for x in (s-.696,s+.696):
        vent(e,x,.516,37.726,40.106,.171)
    ring(e,'Ivory',s,39.525,1.487,.149,.155,-.089)
    roundel(e,'Stone',s,40.433,.23,.126,-.048)
    ring(e,'Ivory',s,40.433,.245,.069,.187,.117,True,8)
    for j in range(9):
        e.box('Ivory',.119+(e.L-.238)*j/8,.271,41.232,41.701,.383,-.064)
    e.box('Flashing',s,e.L+.869,41.79,41.901,.501,.216)


def dormer(e):
    vent(e,1.04,.561,43.22,45.719,.279)
    gable_trim(e,-.031,1.04,2.111,45.905,47.345,45.905,.162)
    roundel(e,'Stone',1.04,46.214,.198,.091,-.052)
    ring(e,'Ivory',1.04,46.214,.239,.074,.14,.078,True,8)


def chancel(e):
    if not e.fixed:
        e.cornice(0,e.L,e.z)
        for i in range(3):
            s = (i+.5)*e.L/3
            aperture(e,s,22.454,25.687-1.129/2,.552)
            e.window(s,1.129,22.454,25.687,arched=True,d=-.07)
            e.box('Ivory',s,1.281,22.378,22.454,.082,-.144)
        return
    gable_trim(e,0,3.63,e.L,28.328,30.911,30.911-(e.L-3.63)*.713,.249)
    if e.side=='-v':
        x = 6.07
        e.box('Whitewash',x,.776,27.792,32.395,.125,-.759)
        e.box('Ivory',x,.864,32.263,32.451,.168,-.796)
        e.box('Flashing',x,.927,32.451,32.535,.201,-.835)
        surround(e,3.52,25.19,27.112,2.405,.124,.182,-.011,'Whitewash')
        for j in (-1,0,1):
            e.arch('Limewash',3.52+j*1.53,1.049,25.248,28.947-abs(j)*.792,.022)
            surround(e,3.52+j*1.53,25.248,28.419-abs(j)*.792,.622,.138,.121,-.017,'Whitewash')
        return
    for j in (-1,0,1):
        e.arch('Limewash',3.48+j*1.32,1.104,24.12,26.561,.025)
        # One shared pier at each meeting of the blind arches prevents a
        # six-millimetre light slit and coincident impost edges.
        ring(e,'Whitewash',3.48+j*1.32,26.011,.66,.13,.157,-.02,n=16)
    for j in (-1.5,-.5,.5,1.5):
        x=3.48+j*1.32
        if abs(j)>1:
            x-=.065 if j>0 else -.065
        e.box('Whitewash',x,.26 if abs(j)<1 else .13,24.12,26.011,.157)
    e.box('Ivory',3.2,6.38,23.956,24.141,.2)
    for s in (.302,e.L-.302):
        e.box('Whitewash',s,.56,16.875,28.077,.125)
    e.solid('Whitewash',[(1.32,16.748),(5.64,16.748),(5.64,21.63),(3.48,23.46),(1.32,21.63)],.46)
    gable_trim(e,1.18,3.48,5.78,21.564,23.519,21.564,.657)
    # The ground rises across the portal and peaks at 17.84 m in front
    # of the doors. Trim the leaves from below, keeping the arch head fixed.
    # Only the visible threshold and short apron change, never the terrain.
    top=17.895
    e.box('Stone',3.48,2.434,17.08,top-.104,1.923,.426)
    e.box('Stone',3.48,2.478,top-.104,top,1.969,.419)
    e.box('Stone',3.48,2.405,17.08,top-.054,2.493,1.922)
    portal(e,3.48,.768,21.064,top,.46,'Ivory')
    roundel(e,'Stone',3.48,21.919,.264,.481,.431)
    ring(e,'Ivory',3.48,21.919,.319,.106,.545,.451,True)


def stack(e):
    e.box('Whitewash',0,.82,28.59,32.065,.36,-.36)
    e.box('Ivory',0,.623,32.065,33.24,.303,-.303)
    for a,d,b,D in ((-.316,.303,.316,.303),(.316,.303,.316,-.303),
                    (.316,-.303,-.316,-.303),(-.316,-.303,-.316,.303)):
        f=e.segment(a,d,b,D)
        for x in (.179,.45):
            f.arch('Sash',x,.088,32.302,33.074,.012)
    e.box('Flashing',0,.755,33.236,33.315,.37,-.37)
    # A shallow four-sided cap, retaining the original tip elevation.
    rim=[point(*e.xy(x,y),33.315) for x,y in
         ((-.3775,-.37),(.3775,-.37),(.3775,.37),(-.3775,.37))]
    tip=point(*e.xy(0,0),33.413)
    for a,b in zip(rim,rim[1:]+rim[:1]):
        e.mesh.poly('copper',[a,b,tip])


def pipe(e,x,b):
    e.box('Zinc',x,.087,b,e.ztop(x)-.04,.187,.004)
    for z in (b+.391,e.ztop(x)-.62):
        e.box('Flashing',x,.103,z,z+.048,.201,-.025)


def courtyard_link(e):
    """McGuire Hall's six infilled arches have a continuous brick reveal."""
    pitch = e.L/6
    yard = e.side=='+u'
    e.cornice(.01,e.L-.01,e.z)
    for x in (.254,e.L-.254):
        pipe(e,x,15.82 if yard else 14.67)
    for j in range(6):
        x = (j+.5)*pitch
        b,t = (21.44,22.79) if yard else (20.74,22.22)
        e.window(x,.961,b,t,cols=3,rows=4,recess=.138,
                 glass='DarkGlass' if j in (0,3,5) else 'Glass')
        if not yard:
            continue
        r,z = 1.118,19.97
        aperture(e,x,15.64,z,r)
        e.arch('Limewash',x,2*r+.052,15.604,z+r+.026,-.149,-.214)


def hall(e,parts):
    if e.fixed:
        # At the Annex junction the square-facing shell edge jogs 137 mm.
        # Return the slate and fascia over the jog, using the original
        # corner vertices (2,0,6) so that there is no second roof skin.
        a = point(70.66290989,59.0014442,22.7478)
        b = point(70.79999874,59.0014612,22.74781)
        c = point(70.79999874,59.47299963,22.96793)
        d = point(70.66299933,59.47298621,22.96792)
        def base(v):
            return (*v[:2],21.697)
        e.mesh.poly('SlateField',[a,b,c,d])
        e.mesh.poly('Whitewash',[base(a),base(b),b,a])
        e.mesh.poly('Whitewash',[base(b),base(c),c,b])
        lip=e.segment(70.8-e.x,59.0014612-e.y,70.65291-e.x,59.001443-e.y)
        lip.cornice(0,lip.L,22.7469)
        e.box('Whitewash',0,1.195,24.781,27.253,.402,-.402)
        e.box('Ivory',0,1.284,27.151,27.266,.436,-.436)
        e.box('Stone',0,1.352,27.266,27.373,.471,-.471)
        e.box('Flashing',0,1.059,27.373,27.413,.324,-.324)
        return
    e.cornice(0,e.L,e.z)
    for p in parts:
        if p.role=='window':
            e.window(p.s,p.w,p.b,p.t,cols=3,rows=4,recess=.126,
                     glass='LightGlass' if p.b<20 and p.s<5 else 'Glass')
            e.box('Ivory',p.s,p.w+.129,p.t,p.t+.092,.047)
            if p.b<20:
                e.box('Ivory',p.s,p.w+.218,p.t+.074,p.t+.126,.083)
    for x in (.225,e.L-.225):
        pipe(e,x,15.53)


def annex(e,parts):
    e.cornice(0,e.L,e.z)
    for p in parts:
        if p.role=='window':
            e.window(p.s,p.w,p.b,p.t,cols=3,rows=4,recess=.136)
            e.box('Ivory',p.s,p.w+.107,p.t,p.t+.083,.048)
        if p.role=='door':
            e.reveal(p.s-p.w/2,p.s+p.w/2,p.b,p.t,.231,'Whitewash')
            e.door(p.s,p.w,p.b,p.t-.393,d=-.053)
            e.window(p.s,p.w,p.t-.393,p.t,cols=3,rows=1,d=-.059)
            e.box('Stone',p.s,p.w+.107,p.b-.066,p.b+.012,.102,-.193)
            e.box('Ivory',p.s,p.w+.251,p.t,p.t+.103,.096)
            e.box('Flashing',p.s,p.w+.277,p.t+.103,p.t+.134,.123)
    pipe(e,e.L-.203,17.98)


def faulkner(e,parts):
    if e.side!='+u':
        annex(e,parts)
        return
    # The short gable is split at its ridge. The shared context author
    # already owns the two openings closest to the Market Square passage.
    e.beam('Ivory',0,e.z-.149,e.L,e.Z-.149,.256,.185,-.039)
    e.beam('Flashing',0,e.z+.021,e.L,e.Z+.021,.086,.211,-.074)
    if e.z<e.Z:
        s,z = 3.57,24.01
        aperture(e,s,0,z,.346,True)
        roundel(e,'Sash',s,z,.376,-.157,-.192,16)
        ring(e,'Ivory',s,z,.461,.12,.082,-.012,True,16)
        for j in range(-3,4):
            y = .082*j
            e.box('Ivory',s,2*sqrt(.353**2-y*y),z+y-.021,z+y+.021,-.037,-.162,.027)
    else:
        e.window(1.01,.939,20.45,21.89,cols=3,rows=4,recess=.145)


def detail(e,parts):
    if e.name=='Church_Nave' and e.fixed and parts[0].role!='chimney':
        # Preserve the original stair and both handrails. Fill between their
        # posts, following each flight's rise and run instead of local grade.
        for p in parts:
            if p.kind=='dark' and p.w>.35:
                (s,z),(S,Z) = p.polygon[:2]
                n = round((S-s)/.129)
                for j in range(1,n):
                    h = z+(Z-z)*j/n
                    e.box('dark',s+(S-s)*j/n,.022,h-.963,h+.011,p.depth-.022,p.back+.022)
        return False
    if e.name=='Church_Spire':
        return False
    e.wall('Whitewash')
    e.mat('Limewash',{'paint':[.556,.537,.493]})
    e.mat('Cardinal',[.266,.014,.027,.56,.04])
    e.mat('PortWine',[.098,.012,.023,.58,.02])
    e.mat('Violet',[.085,.109,.157,.29,.17])
    e.mat('Aquamarine',[.066,.143,.171,.31,.11])
    if e.name=='Church_Nave':
        if e.fixed:
            stack(e)
        elif e.side=='+u':
            left = e.z<e.Z
            front(e,3.72 if left else 5.21,left)
        else:
            nave(e)
    elif e.name=='Church_Tower':
        tower(e)
    elif e.name.startswith('Church_Belfry'):
        dormer(e)
    elif e.name=='Church_East':
        chancel(e)
    elif e.name=='Church_Link':
        courtyard_link(e)
    elif e.name=='Church_Hall':
        hall(e,parts)
    elif e.name=='Church_Annex':
        annex(e,parts)
    elif e.name=='Church_West':
        faulkner(e,parts)
    else:
        return False
    return True
