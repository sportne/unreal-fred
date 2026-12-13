"""Princess Anne elevation. Local +x is north, +y faces the street.

References only, no photograph pixels: L. Wiley (2018), B. Wilson (2022)
and the owner's end views. Levels, stair rises and lettering are estimates.
"""
from math import cos, sin, pi, hypot
import bpy

IRON='OTH_Iron'
GREEN='OTH_SeaGreen'
INSET='OTH_SeaGreenInset'
BRASS='OTH_Bronze'
LAND=3.73
SPRING=6.065
CENTRAL=(-5.56,-2.78,0,2.78,5.56)
WINGS=(-13.32,-11.05,-8.64,8.64,11.05,13.32)


def lettering(obj,word,x,y,z,width,height):
    # One flat cut-metal face per letter. No typeface file in the asset.
    data=bpy.data.curves.new('Temporary outline','FONT')
    data.body=word
    data.resolution_u=3
    tmp=bpy.data.objects.new('Temporary text',data)
    bpy.context.scene.collection.objects.link(tmp)
    bpy.context.view_layer.update()
    shape=tmp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=shape.to_mesh()
    pts=[v.co.copy() for v in m.vertices]
    lx,rx=min(p.x for p in pts),max(p.x for p in pts)
    bottom,top=min(p.y for p in pts),max(p.y for p in pts)
    v=[(x+width*(.5-(p.x-lx)/(rx-lx)),y,z+height*(p.y-bottom)/(top-bottom)) for p in pts]
    m.calc_loop_triangles()
    faces=[tuple(t.vertices) if t.normal.z>0 else tuple(reversed(t.vertices))
           for t in m.loop_triangles if t.area>1.e-6]
    obj.poly(IRON,v,faces)
    shape.to_mesh_clear()
    bpy.data.objects.remove(tmp,do_unlink=True)
    bpy.data.curves.remove(data)


def diagonal(obj,mat,x,z,X,Z,y,d,w):
    dx,dz=X-x,Z-z
    k=w/2/hypot(dx,dz)
    a,b=dz*k,-dx*k
    obj.prism(mat,[(x+a,z+b),(X+a,Z+b),(X-a,Z-b),(x-a,z-b)],y-d/2,y+d/2)


def build(api):
    Part,F,A,Q,T,G=api.Part,api.F,api.A,api.Q,api.T,api.G
    street=api.group('05   Princess Anne Street')
    api.color(GREEN,(.065,.145,.143,.61,.025))
    api.color(INSET,(.029,.068,.065,.72,.025))
    api.color(BRASS,(.53,.29,.079,.33,.62))
    wall=Part('StreetWall')
    heads=Part('StreetHeaders')
    sash=Part('StreetSash')
    vents=Part('StreetVents')
    iron=Part('StreetIron')
    steps=Part('StreetSteps')
    sign=Part('StreetName')

    # Reveal in the front 350 mm of the shell. All sash geometry runs from
    # sill to head, so a linked unit works on either of the two stories.
    sash.box(G,-.563,.563,10.80,10.874,.02,2.25)
    for s in (-1,1):
        a,b=sorted((s*.512,s*.625))
        sash.box(T,a,b,10.82,10.952,0,2.27)
        a,b=sorted((s*.484,s*.512))
        sash.box(T,a,b,10.83,10.918,.057,2.20)
        x=s*.161
        sash.box(T,x-.011,x+.011,10.868,10.895,.06,2.195)
    sash.box(T,-.512,.512,10.82,10.95,2.18,2.27)
    sash.box(T,-.512,.512,10.82,10.95,0,.088)
    sash.box(T,-.50,.50,10.86,10.937,1.103,1.163)
    for j in (1,2,4,5):
        h=.09+j*.349
        sash.box(T,-.484,.484,10.872,10.892,h-.011,h+.011)
    sash.box(T,-.661,.661,10.835,11.055,-.047,.023)

    def brick(x,X,z,Z):
        wall.box(F,x,X,10.65,11,z,Z)
    def header(x,w,z):
        # Split the UV interpolation along the fan, with a single flat face
        # across the width. No individual bricks or internal boundary faces.
        points=[(x+q*(w+d),11.012,z+h) for i in range(17) for q in [i/8-1]
                for d,h in ((0,0),(.119,.265))]
        faces=[(i,i+1,i+3,i+2) for i in range(0,32,2)]
        points.extend((a,10.992,c) for a,b,c in [points[0],points[1],points[-2],points[-1]])
        faces.extend([(0,34,35,1),(32,33,37,36),(0,32,36,34),(1,35,37,33)])
        heads.poly(api.B,points,faces)
    def wall_row(l,r,base,top,points,high=False):
        last=l
        for x in points:
            door=not high and x in (-8.64,0,8.64)
            w=(.815 if x==0 else .722) if door else .623
            brick(last,x-w,base,top)
            if door and x==0:
                arc=[(w*cos(i*pi/24),SPRING+w*sin(i*pi/24)) for i in range(25)]
                for (b,g),(a,h) in zip(arc,arc[1:]):
                    wall.prism(F,[(a,h),(b,g),(b,top),(a,top)],10.65,11)
                heads.ring(api.B,w,w+.179,SPRING,10.993,11.012,24)
            else:
                z=8.54 if high else 4.46
                if not door:
                    brick(x-w,x+w,base,z)
                    sash.place(street,x,0,z,f'_{int(x*100)+1500}_{int(high)}')
                h=6.64 if door else z+2.27
                brick(x-w,x+w,h,top)
                header(x,w,h)
            last=x+w
        brick(last,r,base,top)

    wall_row(-14.70,14.70,3.71,7.715,sorted(CENTRAL+WINGS))
    wall_row(-7.35,7.35,7.715,11.79,CENTRAL,True)
    wall.box(A,-14.7,14.7,10.65,11,-1.1,3.71)
    # Louvered openings at the high sidewalk. Use the same dark interior
    # for all eight grilles, with their bases above the high southern grade.
    for x in sorted(CENTRAL+WINGS):
        if x in (-8.64,0,8.64):continue
        vents.box(IRON,x-.50,x+.50,10.995,11.013,2.914,3.538)
        for s in (-1,1):
            u=x+s*.50
            vents.box(T,u-.042,u+.042,10.975,11.066,2.874,3.578)
        for z in (2.914,3.538):
            vents.box(T,x-.46,x+.46,10.96,11.065,z-.04,z+.04)
        for j in range(4):
            z=2.989+.132*j
            vents.box(T,x-.46,x+.46,11.011,11.054,z,z+.051)
    for o in (wall,vents):o.place(street)
    # Run the splayed lintel courses up across each window head.
    ob=heads.place(street)
    m=ob.data
    for p in m.polygons:
        if p.normal.y<.99:continue
        for i in p.loop_indices:
            x,y,z=m.vertices[m.loops[i].vertex_index].co
            if abs(x)<1.05 and z<7.2:
                from math import atan2
                u=.121+.19*(hypot(x,z-SPRING)-.815)
                v=.86*atan2(z-SPRING,x)
            else:
                c=min(CENTRAL+WINGS,key=lambda a:abs(a-x))
                h=10.81 if z>8 else 6.64 if abs(c)==8.64 else 6.73
                # Stay within a common brick interior on all three bond rows.
                w=.722 if abs(c)==8.64 else .623
                u=.121+.128*(z-h)
                v=(x-c)/(1+(.119/w)*(z-h)/.265)
            m.uv_layers.active.uv[i].vector=(u/2.64,v/2.52)

    # An arched double door with a fanlight and two rectangular transoms.
    for main in (False,True):
        o=Part('StreetDoor' if main else 'WingDoor')
        w=.815 if main else .722
        r=w-.13
        spring=SPRING if main else 6.085
        for s in (-1,1):
            a,b=sorted((s*r,s*(w+.002)))
            o.box(T,a,b,10.84,10.98,3.755,spring if main else 6.64)
            a,b=sorted((s*(r+.055),s*(r+.092)))
            o.box(T,a,b,10.975,11.011,3.755,spring if main else 6.64)
        o.box(T,-r,r,10.854,10.972,spring-.092,spring)
        o.box(T,-r,r,10.967,11.012,spring-.067,spring-.028)
        o.box(Q,-w,w,10.648,11.086,3.706,3.77)
        if main:
            o.molding(T,spring,[(r,10.865),(r,10.98),(r+.055,10.98),(r+.055,11.011),
                                 (r+.092,11.011),(r+.092,10.98),(w,10.98),(w,10.865)],24)
            o.prism(G,[((r+.016)*cos(i*pi/24),spring+(r+.016)*sin(i*pi/24))
                       for i in range(25)],10.801,10.884)
            o.prism(T,[(.172*cos(i*pi/16),spring+.172*sin(i*pi/16)) for i in range(17)],10.88,10.946)
            for i in range(1,5):
                a=i*pi/5
                diagonal(o,T,.15*cos(a),spring+.15*sin(a),r*cos(a),spring+r*sin(a),10.909,.057,.024)
            # Scalloped fanlight bars follow the curves in Wiley's front view.
            for i in range(5):
                prev=None
                for j in range(6):
                    a=(i+j/5)*pi/5
                    d=r-.115*sin(j*pi/5)
                    pt=(d*cos(a),spring+d*sin(a))
                    if prev:diagonal(o,T,*prev,*pt,10.910,.042,.018)
                    prev=pt
        else:
            o.box(G,-r,r,10.806,10.874,spring,6.60)
            o.box(T,-r,r,10.83,10.977,6.544,6.64)
            for a in (-r/2,0,r/2):o.box(T,a-.017,a+.017,10.866,10.924,spring,6.55)
        # Recessed six-panel face. Central door leaves meet under the fanlight.
        for s in (-1,1):
            x,X=sorted((s*.004,s*r))
            o.box(INSET,x,X,10.66,10.858,3.77,spring-.09)
            for a in (x+.044,X-.044):
                o.box(GREEN,a-.044,a+.044,10.854,10.898,3.77,spring-.092)
            for z,Z in ((3.77,3.92),(4.63,4.77),(5.419,5.55),(spring-.188,spring-.092)):
                o.box(GREEN,x+.088,X-.088,10.854,10.898,z,Z)
            for z,Z in ((3.92,4.63),(4.77,5.419),(5.55,spring-.188)):
                o.box(GREEN,x+.114,X-.114,10.851,10.875,z+.028,Z-.028)
        pulls=(-.049,.049) if main else (-8.64+.54,8.64-.54)
        hardware=o if main else iron
        for a in pulls:
            for z in (4.672,4.875):hardware.box(BRASS,a-.022,a+.022,10.875,10.971,z-.03,z+.03)
            hardware.box(BRASS,a-.015,a+.015,10.955,10.982,4.672,4.875)
        if main:
            o.box(Q,.12,.466,10.896,10.936,5.425,5.56)
            lettering(sign,'907',.293,10.942,5.445,.247,.092)
        for x in ((0,) if main else (-8.64,8.64)):
            o.place(street,x,0,0,'_Main' if main else '_North' if x>0 else '_South')
    lettering(sign,'Fredericksburg Area Museum',.095,11.041,7.49,10.12,.638)
    sign.place(street)
    staircases(steps,iron,A,Q)
    steps.place(street)
    iron.place(street)


def staircases(steps,iron,A,Q):
    # Flights run along the wall. The central landing has a flight on each
    # side, each wing faces back toward the center. Fit to local sidewalk.
    def block(x,X,z,Z,mat,front=12.44):
        steps.box(mat,min(x,X),max(x,X),10.999,front,z,Z)
    def rail(x,X,z,Z):
        for drop,w in ((0,.039),(.126,.019)):
            diagonal(iron,IRON,x,z-drop,X,Z-drop,12.351,.046,w)
    def post(x,z,Z,w=.014):
        iron.box(IRON,x-w,x+w,12.351-w,12.351+w,z,Z)
    for mid in (0,8.64,-8.64):
        left,right=mid-1.08,mid+1.08
        block(left,right,2.21,LAND-.064,A)
        block(left-.026,right+.026,LAND-.064,LAND,Q,12.476)
        peak=LAND+.929
        rail(left,right,peak,peak)
        for i in range(15):
            x=left+2.16*i/14
            post(x,LAND-.006,peak,.019 if i in (0,7,14) else .011)
        if mid:
            x=right if mid>0 else left
            iron.box(IRON,x-.023,x+.023,11,12.37,peak-.019,peak+.019)
            for i in range(9):
                y=11.039+.146*i
                iron.box(IRON,x-.012,x+.012,y-.012,y+.012,LAND-.012,peak)
        for direction in ((1,-1) if not mid else (-1,) if mid>0 else (1,)):
            count=6 if mid>0 else 5
            base=2.579 if mid>0 else 2.741 if mid<0 else 2.611 if direction==1 else 2.682
            rise=(LAND-base)/(count+1)
            start=mid+direction*1.08
            end=start+direction*.3*count
            rail(start,end,peak,peak-rise*count)
            for i in range(count):
                x=start+direction*.3*i
                X=x+direction*.3
                z=LAND-(i+1)*rise
                block(x,X,2.21,z-.048,A)
                block(x,X+direction*.023,z-.048,z,Q,12.47)
                for j in (.28,.78):
                    post(x+direction*j*.3,z-.008,peak-rise*(i+j))
            post(end,base-.083,peak-rise*count,.022)
    # The tall block has downpipes beside the wings, visible against the brick.
    for x in (-7.31,7.31):
        iron.box('Steel',x-.053,x+.053,10.99,11.106,3.74,11.55)
        iron.box(IRON,x-.068,x+.068,10.979,11.12,3.715,4.74)
        iron.box('Steel',x-.054,x+.054,11.056,11.256,11.456,11.556)
    for l,r,e in ((-14.7,-7.35,7.715),(-7.35,7.35,11.79),(7.35,14.7,7.715)):
        iron.box('Steel',l,r,11.18,11.295,e-.037,e+.061)
