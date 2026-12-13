"""End elevations. Left-to-right local brickwork runs from the square to the street.
Openings are estimated from the owner's three views, William St and the 2022 passage.
"""
from math import sin, cos, pi
from mathutils import Vector


def pipe(part, material, path, radius, count=10):
    """Continuous metal section. Blend the normals through elbows."""
    pts, faces = [], []
    path = list(map(Vector, path))
    u = Vector((1, 0, 0))
    for j, center in enumerate(path):
        tangent = (path[min(j+1,len(path)-1)] - path[max(j-1,0)]).normalized()
        v = tangent.cross(u).normalized()
        u = v.cross(tangent)
        for i in range(count):
            t = 2*pi*i/count
            pts.append(tuple(center + radius*(cos(t)*u+sin(t)*v)))
            if j:
                a,b = (j-1)*count+i, (j-1)*count+(i+1)%count
                faces.append((a,b,b+count,a+count))
    faces.extend([tuple(reversed(range(count))),tuple(range(len(pts)-count,len(pts)))])
    part.poly(material, pts, faces)


def build(api):
    Part,B,A,Q,T,D,I,G = api.Part,api.B,api.A,api.Q,api.T,api.D,api.I,api.G
    col = api.group('04   Gable ends')
    api.color('OTH_Canvas',(.335,.211,.132,.93,0))
    rain = Part('Rainwater')

    def turn(part, sign, offset):
        # Mirror south without mirroring its face normals. Preserve world-scale UVs.
        part.pts = [(sign*(offset-y),x,z) for x,y,z in part.pts]
        if sign<0:
            part.faces = [tuple(reversed(f)) for f in part.faces]
        part.place(col)

    def sash(o, center, bottom, top, width, vent=False, tall=False):
        # The sky-facing opening has a reveal on all four edges.
        r = width/2
        l,h = center-r,center+r
        pts = [(x,y,z) for y in (0,.185)
               for x,z in ((l,bottom),(h,bottom),(h,top),(l,top))]
        if not tall:
            o.poly(B,pts,[(a,b,b+4,a+4) for a,b in ((0,1),(1,2),(2,3),(3,0))])
        o.box(I if vent else G,l,h,.142,.18,bottom,top)
        for a,b in [(l,l+.085),(h-.085,h)]:
            o.box(T,a,b,.052,.147,bottom,top)
        o.box(T,l+.085,h-.085,.052,.145,top-.084,top)
        o.box(T,l+.085,h-.085,.052,.145,bottom,bottom+.085)
        o.box(T,l-.032,h+.032,-.045,.147,bottom-.045,bottom+.025)
        if vent:
            for i in range(11):
                z = bottom+.124+i*(top-bottom-.17)/11
                o.box(T,l+.085,h-.085,.067,.141,z,z+.058)
            return
        mid = .5*(bottom+top)
        o.box(T,l+.085,h-.085,.075,.145,mid-.031,mid+.031)
        for c in (center-(width-.17)/6,center+(width-.17)/6):
            o.box(T,c-.012,c+.012,.108,.144,bottom+.085,top-.084)
        rows = 6 if tall else 4
        for i in range(1,rows):
            if i*2==rows:continue
            z = bottom+.085+(top-bottom-.17)*i/rows
            o.box(T,l+.085,h-.085,.112,.141,z-.012,z+.012)

    def cap(o, main):
        z = 11.79 if main else 7.715
        peak = 15.595 if main else 11.505
        low,high = z+.18,z+1.752
        def roof(t):
            return z+(peak-z)*(1-abs(5.5-t)/(5.461 if t<5.5 else 5.5))
        def wall(a,b,base,top,right):
            points=[(a,0,base),(b,0,base)]
            if top>base+.00001:points.append((b,0,top))
            if right>base+.00001:points.append((a,0,right))
            o.poly(B,points,[tuple(range(len(points)))])
        for a,b in [(.039,3.30),(4.40,5.5),(5.5,6.60),(7.70,11)]:
            wall(a,b,z,roof(b),roof(a))
        for c in (3.85,7.15):
            a,b=c-.55,c+.55
            wall(a,b,z,low,low)
            wall(a,b,high,roof(b),roof(a))
            sash(o,c,low,high,1.10,vent=(main and c<5))

    def south_wall(o):
        o.box(B,.65,10.65,0,.35,3.71,4.46)
        o.box(B,.65,10.65,0,.35,6.73,7.715)
        for a,b in ((.65,1.39),(2.61,8.39),(9.61,10.65)):
            o.box(B,a,b,0,.35,4.46,6.73)
        for c in (2.,9.):
            # Reveals for these openings are formed by the wall boxes.
            sash(o,c,4.46,6.73,1.22,tall=True)

    def arch(o,north):
        # Both openings sit near the square. The concealed south leaf is provisional.
        base,spring,r = .055,2.13,1.034
        a,b=2-r,2+r
        o.box(A,.70,a,0,.58,-1.1,3.71)
        o.box(A,b,10.65,0,.58,-1.1,3.71)
        o.box(Q,a,b,-.13,.58,-.26,base)
        arc=[(2+r*cos(i*pi/24),spring+r*sin(i*pi/24)) for i in range(25)]
        for (x,h),(l,k) in zip(arc,arc[1:]):
            o.poly(A,[(l,0,k),(x,0,h),(x,0,3.71),(l,0,3.71)],[(0,1,2,3)])
            o.poly(Q,[(l,0,k),(l,.36,k),(x,.36,h),(x,0,h)],[(0,1,2,3)])
        o.box(api.S,a,b,.36,.58,base,3.20)
        o.box(T,1.377,2.623,.327,.37,base,spring+.122)
        o.box(D,1.467,2.533,.32,.331,base,spring+.043)
        if north:
            o.box(G,1.569,2.431,.295,.321,.437,2.064)
            for i in [1.527,2.437]:
                o.box(I,i,i+.034,.29,.327,.408,2.099)
            o.box(I,1.527,2.471,.29,.326,.407,.437)
            o.box(I,1.527,2.471,.29,.326,2.065,2.099)
        else:
            # Modest recessed timber leaf. Keep the unobserved panels simple.
            for x in (1.562,2.052):
                for z,Z in ((.221,.831),(.997,2.041)):
                    o.box(I,x,x+.386,.305,.323,z,Z)
                    o.box(D,x+.032,x+.354,.292,.311,z+.032,Z-.032)
        pipe(o,I,[(2.49,.323,.894),(2.49,.239,.926),(2.49,.234,1.113),
                  (2.49,.323,1.131)],.017,8)
        o.box(Q,1.391,2.609,.263,.363,base,.078)

    def canopy():
        hood=Part('Awning')
        def arc(r,z):
            return [(2+r*cos(i*pi/28),z+r*sin(i*pi/28)) for i in range(29)]
        hood.prism('OTH_Canvas',arc(1.224,2.142),-1.113,-1.096)
        for r,winding in [(1.224,(0,1,2,3)),(1.210,(3,2,1,0))]:
            edges=arc(r,2.142)
            for (a,z),(b,Z) in zip(edges,edges[1:]):
                hood.poly('OTH_Canvas',[(a,-1.096,z),(a,.022,z),(b,.022,Z),(b,-1.096,Z)],
                          [winding])
        for c in (.787,3.213):
            hood.box(I,c-.022,c+.022,-1.109,.04,2.094,2.143)
        hood.box(I,.766,3.234,-1.119,-1.089,2.099,2.143)
        turn(hood,1,14.70)

    for s,label in ((1,'North'),(-1,'South')):
        o=Part(label+'End')
        arch(o,s>0)
        if s<0:south_wall(o)
        cap(o,False)
        turn(o,s,14.70)
        o=Part(label+'UpperGable')
        cap(o,True)
        turn(o,s,7.35)
        # Side return from the Princess Anne gutter. End the pipe below the sloping grade.
        x = s*14.771
        pipe(rain,'Steel',[(x,10.91,1.88 if s>0 else 2.61),
             (x,10.91,7.155),(x,10.97,7.243),(x,11.2,7.382),
             (x,11.231,7.494),(x-.12*s,11.231,7.715)],.061)
        for z in (3.0,5.14,6.95):
            rain.box(I,x-.075,x+.075,10.834,10.991,z,z+.039)
        # The two tall downpipes on the square mark the wing junctions.
        u=s*7.203
        pipe(rain,'Steel',[(u,-.124,-.10),(u,-.124,.95),(u,-.081,1.22),
             (u,-.081,11.22),(u,-.25,11.514),(u,-.25,11.79)],.064)
        for z in (1.37,3.9,6.5,9.12,11.17):
            rain.box(I,u-.076,u+.076,-.161,.048,z,z+.039)
    rain.place(col)
    canopy()
