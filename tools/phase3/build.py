"""One 922–924 Caroline exterior. Run in Blender with --factory-startup.
Local X runs along the storefront away from the alley. Y runs uphill.
The entrance datum is 0.15 m above the southeast site origin.
"""
from math import pi, sin, cos, radians
from pathlib import Path
from random import Random
import runpy
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
rng = Random(922)
W, D, T = 13.04, 40.60, .15
paint = {
    "Lime": (.73,.677,.544,.83,0), "Reveal": (.47,.413,.328,.86,0),
    "Porcelain": (.51,.455,.374,.33,.08), "Stone": (.255,.222,.193,.63,0),
    "Joints": (.194,.153,.118,.95,0), "Roof": (.41,.40,.37,.82,0),
    "Bronze": (.088,.059,.038,.29,.65), "Edge": (.26,.21,.146,.27,.65),
    "Steel": (.041,.048,.046,.37,.53), "Zinc": (.146,.144,.126,.43,.55),
    "Black": (.009,.012,.012,.77,0), "Threshold": (.48,.452,.386,.76,0),
    "Glass": (.084,.15,.167,.125,.32), "LightGlass": (.132,.22,.239,.13,.36),
    "BlueGlass": (.096,.168,.193,.15,.35), "DarkGlass": (.057,.103,.115,.16,.30),
    "MetalDoor": (.11,.129,.112,.51,.33), "Mortar": (.265,.175,.126,.92,0),
    "Infill": (.292,.101,.061,.96,0),
}
for i, c in enumerate([(.22,.066,.038),(.32,.108,.059),(.27,.084,.050),(.355,.137,.086),
                        (.275,.096,.068),(.378,.161,.112),(.178,.054,.032),(.26,.107,.071)]):
    paint['Brick'+str(i)] = (*c,.94,0)
shared = runpy.run_path(str(Path(__file__).with_name("shared_lib.py")))
flags = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
publishing = "--publish-library" in flags or "--replace-library" in flags
mats, linked = ({}, {}) if publishing else shared["link"](paint)
for name,(r,g,b,rough,metal) in (paint.items() if publishing else ()):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(r,g,b,1)
    mat.roughness=rough
    mat.metallic=metal
    nt=mat.node_tree
    p=nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=mat.diffuse_color
    p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal
    if name.startswith("Brick") or name in ("Lime","Mortar","Stone","Infill"):
        coord=nt.nodes.new('ShaderNodeTexCoord')
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=24 if name!="Lime" else 6
        noise.inputs['Detail'].default_value=4
        bump=nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.31
        bump.inputs['Distance'].default_value=.006
        nt.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        nt.links.new(bump.outputs[0],p.inputs['Normal'])
        coord.location=(-1040,0)
        noise.location=(-820,0)
        bump.location=(-500,-200)
    mats[name]=mat

def group(name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

shell=group("01  Envelope")
front=group("02  Caroline")
shop=group("03  Recessed storefront")
side=group("04  Market Square alley")
back=group("05  Square end")
stage=group("90  Review only")

class Part:
    """Build a local mesh once. Instances share its Blender data block."""
    def __init__(self, label):
        self.name='SM_C922_'+label
        self.verts,self.faces,self.keys,self.ids=[],[],[],[]
        self.data=None

    def poly(self,mat,pts,faces):
        if mat not in self.keys:
            self.keys.append(mat)
        offset=len(self.verts)
        self.verts.extend(pts)
        self.faces.extend(tuple(i+offset for i in f) for f in faces)
        self.ids.extend([self.keys.index(mat)]*len(faces))

    def box(self,mat,x,X,y,Y,z,Z):
        if X-x<.0001 or Y-y<.0001 or Z-z<.0001:
            return
        self.poly(mat,[(a,b,c) for c in (z,Z) for a,b in [(x,y),(X,y),(X,Y),(x,Y)]],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

    def rod(self,mat,a,b,r,n=12):
        a,b=Vector(a),Vector(b)
        h=(b-a).normalized()
        v=h.orthogonal().normalized()*r
        w=h.cross(v)
        self.poly(mat,[p+v*cos(i*2*pi/n)+w*sin(i*2*pi/n) for p in (a,b) for i in range(n)],
                  [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                  [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])

    def place(self,group,loc=(0,0,0),angle=0,tag=""):
        if self.data is None:
            self.data=linked.get("SM_" + self.name[8:])
        if not self.data:
            me=self.data=bpy.data.meshes.new(self.name)
            me.from_pydata(self.verts,[],self.faces)
            for key in self.keys:
                me.materials.append(mats[key])
            me.polygons.foreach_set("material_index",self.ids)
            if me.validate(verbose=True):
                raise ValueError(self.name)
            me.update()
        o=bpy.data.objects.new(self.name[8:]+tag,self.data)
        group.objects.link(o)
        o.location=loc
        o.rotation_euler.z=radians(angle)
        o["C922"]=True
        return o

def spans(start,end,holes,z,Z):
    left=start
    for a,b,c,d in sorted(holes):
        if d<=z or c>=Z or b<=start or a>=end:
            continue
        if a>left:
            yield left,min(end,a)
        left=max(left,b)
    if end>left:
        yield left,end

def wall(m,mat,a,b,z,Z,holes,depth=.285):
    heights=sorted({z,Z}|{t for h in holes for t in h[2:] if z<t<Z})
    for bot,top in zip(heights,heights[1:]):
        for l,r in spans(a,b,holes,bot,top):
            m.box(mat,l,r,0,depth,bot,top)

def masonry(m,a,b,z,Z,holes,base=0,grade=lambda x:0):
    # Running bond clipped to openings. Each brick is a face over the recessed
    # continuous mortar substrate, avoiding thousands of independent objects.
    row=0
    while z<Z-.012:
        top=min(z+.068,Z)
        start=a-(.105 if row%2 else 0)
        for l,r in spans(a,b,holes,z,top):
            x=start+int((l-start)/.211)*.211
            while x<r:
                left,right=max(l,x)+.004,min(r,x+.211)-.004
                if right-left>.012 and top>grade(x)-.13:
                    pale=sin(x*1.7+z*.9)+cos(3.7*z-x*.6)+rng.uniform(-1,1)
                    shade=rng.choice([0,1,2,2,3,4,7] if pale<1.35 else [1,3,4,5,5,7])
                    if rng.random()<.043 or (top-grade(x)<.33 and rng.random()<.40):
                        shade=6
                    y=base-.008
                    m.poly('Brick'+str(shade),[(left,y,z+.004),(right,y,z+.004),
                          (right,y,top-.004),(left,y,top-.004)],[(0,1,2,3)])
                x+=.211
        z+=.068
        row+=1

def sash(m,w,h,nx,ny,depth=.095,metal="Steel",frame=.04,bar=.019,tones=("Glass","BlueGlass")):
    for a in (0,w-frame):
        m.box(metal,a,a+frame,depth-.045,depth+.025,0,h)
    for b in (0,h-frame):
        m.box(metal,frame,w-frame,depth-.045,depth+.025,b,b+frame)
    for i in range(1,nx):
        x=w*i/nx
        m.box(metal,x-bar/2,x+bar/2,depth-.025,depth+.01,frame,h-frame)
    for j in range(1,ny):
        z=h*j/ny
        m.box(metal,frame,w-frame,depth-.028,depth+.008,z-bar/2,z+bar/2)
    for i in range(nx):
        for j in range(ny):
            m.box(tones[min(len(tones)-1,j*len(tones)//ny)],w*i/nx+.006,w*(i+1)/nx-.006,
                  depth,depth+.016,h*j/ny+.006,h*(j+1)/ny-.006)

def arch(m,width,z,rise,depth=.16,n=13):
    def point(t,h,y):
        return (width*(t-.5),y,z+4*rise*t*(1-t)+h)
    for i in range(n):
        a,b=(i+.018)/n,(i+.982)/n
        mat='Brick'+str(rng.choice([0,1,2,6]))
        m.poly(mat,[point(t,h,y) for y in (-.042,.012) for t,h in [(a,0),(b,0),(b,depth),(a,depth)]],
               [(0,1,2,3),(7,6,5,4),(0,4,5,1),(3,2,6,7),(1,5,6,2),(0,3,7,4)])

# Caroline frontage. Preserve the measured glass openings, absorbing the
# footprint discrepancy in the opaque end piers until the party line is known.
height=T+9.017
recess=1.422
left=(W-5.747)/2
right=W-left
pier=left-3.175
sill=T+.4572
lintel=T+2.8956
uppers=[2.23,5.06,8.08,10.70]
m=Part("FrontShell")
wall(m,"Lime",0,W,lintel,height,[(x-.48,x+.48,4.93,6.72) for x in uppers],.36)
m.box("Reveal",0,W,.36,1.78,lintel,lintel+.31)
m.box("Lime",0,.28,.36,3.98,lintel,height)
m.box("Lime",0,.28,3.98,4.015,7.38,height)
m.box("Lime",.012,.27,.32,3.98,-.62,lintel)
for x,X in [(0,pier),(W-pier,W)]:
    m.box("Joints",x+.007,X-.007,0,.44,-.64,lintel)
for x,X in [(pier,left),(right,W-pier)]:
    m.box("Stone",x,X,0,.29,-.64,sill)
    m.box("Threshold",x-.01,X+.01,-.052,.295,sill-.066,sill)
m.place(front)

m=Part("Cornice")
m.box("Zinc",-.018,W,-.04,.37,height,height+.041)
m.box("Zinc",-.023,.31,.37,4.039,height,height+.041)
m.box("Reveal",-.01,W,-.034,.015,height-.25,height-.223)
m.box("Zinc",-.05,W,-.074,.27,lintel+.305,lintel+.348)
m.box("Porcelain",-.02,W,-.045,.01,lintel,lintel+.307)
m.box("Bronze",-.025,W,-.056,.05,lintel-.022,lintel+.005)
m.box("Porcelain",-.05,0,.01,3.97,lintel,lintel+.307)
m.box("Zinc",-.071,.018,.01,4.01,lintel+.305,lintel+.348)
for x in [0,W-pier]:
    m.box("Stone",x,x+pier,-.033,.05,-.26,sill-.01)
    for i in range(6):
        h=(lintel-sill)/6
        m.box("Porcelain",x+.003,x+pier-.003,-.025,.01,sill+i*h,sill+(i+1)*h-.005)
for i in range(8):
    m.box("Porcelain",-.02,0,i*.493+.004,(i+1)*.493,sill,lintel)
m.box("Stone",-.038,0,0,3.97,-.26,sill)
m.place(front)
m=Part("SteelCasement")
sash(m,.96,1.79,1,1,.143,"Steel",.044,.024)
for z in [.51,1.29]:
    m.box("Steel",.035,.925,.098,.145,z,z+.035)
m.box("Threshold",-.035,.995,-.047,.245,-.056,0)
m.box("Zinc",-.015,.975,-.058,.12,-.013,.005)
for i,x in enumerate(uppers):
    m.place(front,(x-.48,0,4.93),tag=f"_{i+1:02}")

m=Part("Shopfront")
sash(m,3.175,2.4384,2,1,.075,"Bronze",.056,.047,("Glass",))
m.box("Bronze",0,3.175,.019,.088,1.66,1.717)
for i in range(2):
    m.box("LightGlass",.052+i*1.5875,1.535+i*1.5875,.065,.073,1.717,2.39)
m.box("Edge",0,3.175,.006,.038,.012,.028)
for i,x in enumerate([pier,right]):
    m.place(shop,(x,0,sill),tag=f"_{i+1:02}")

m=Part("Entry")
m.box("Stone",left,right,-.018,recess+.28,-.27,T)
for i in range(10):
    for j in range(3):
        x=left+i*(right-left)/10
        y=j*recess/3
        m.box("Threshold",x,x+(right-left)/10-.005,y,y+recess/3-.005,T,T+.009)
m.box("Reveal",left,right,0,recess+.12,lintel-.008,lintel)
for x in [left,right,5.79]:
    m.box("Bronze",x-.048,x+.048,.008,.11,T,lintel)
    m.box("Edge",x-.051,x+.051,.002,.116,T,T+.095)
for x in [left,right]:
    m.box("Bronze",x-.042,x+.042,recess-.08,recess+.13,T,lintel)
for x in [left+.86,right-.86]:
    m.rod("Bronze",(x,.81,lintel-.027),(x,.81,lintel),.105,20)
    m.rod("Threshold",(x,.81,lintel-.03),(x,.81,lintel-.025),.077,20)
m.place(shop)

m=Part("ShopDoor")
sash(m,.9144,2.134,1,1,.066,"Bronze",.068,.03,("DarkGlass",))
m.box("Bronze",.06,.856,.014,.095,0,.207)
m.box("Bronze",.057,.862,.01,.10,.907,.974)
m.box("Edge",0,.9144,-.022,.116,0,.022)
for z in [.81,1.32]:
    m.rod("Edge",(.839,-.068,z),(.839,.036,z),.012)
m.rod("Edge",(.839,-.068,.76),(.839,-.068,1.37),.017)
m.place(shop,(left+.039,recess,T),tag="_01")
m.place(shop,(left+3.431,recess,T),tag="_02")
m.place(shop,(right,1.395,T),-90,"_Return")

m=Part("EntryGlass")
for a,b in [(.954,2.208),(2.208,3.43),(4.345,right-left)]:
    m.box("Glass",a,b,.077,.094,.037,2.17)
    m.box("Bronze",a,a+.049,.015,.108,0,2.17)
    m.box("Bronze",a,b,.015,.108,0,.077)
for a,b in [(0,.954),(.954,2.208),(2.208,3.43),(3.43,4.345),(4.345,right-left)]:
    m.box("BlueGlass",a,b,.075,.093,2.19,2.866)
    m.box("Bronze",a,a+.048,.014,.107,2.15,2.89)
m.box("Bronze",0,right-left,.011,.099,2.132,2.212)
m.box("Bronze",0,right-left,.012,.10,2.84,2.896)
for a in [0,right-left-.042]:
    m.box("Bronze",a,a+.042,.009,.109,0,2.89)
m.place(shop,(left,recess,T))
m=Part("EntryReturn")
sash(m,recess,2.8956,1,1,.084,"Bronze",.049,.02,("Glass",))
m.box("Bronze",0,recess,.024,.117,2.13,2.20)
m.place(shop,(left,0,T),90)
m=Part("DoorReturn")
m.box("Glass",.919,recess,.084,.106,.04,2.15)
m.box("BlueGlass",0,recess,.084,.106,2.17,2.86)
m.box("Bronze",.912,.968,.018,.106,0,2.9)
m.box("Bronze",0,recess,.02,.114,2.132,2.201)
m.box("Bronze",0,recess,.02,.11,2.844,2.895)
m.box("Bronze",.918,recess,.02,.11,0,.073)
m.place(shop,(right,recess,T),-90)

# Alley. Local elevation runs from the square at 0 toward Caroline at D.
top=7.49
tall=[1.61,7.57,12.97,18.34,23.64,28.72,33.62]
low=[7.57,12.97,15.62,18.34,20.99,23.64,26.22,28.72,31.2,33.62,35.69]
rain_lines=(5.94,10.94,18.58,26.55,34.45)
# Keep the narrow brick strip in sheet 5 between the sill and the plaster.
# Check the widest sill and pipe clamp, including the rainwater collars.
assert D-max(low)-.823-4.015 > .07
assert min(abs(D-x-y) for x in low for y in rain_lines) > .823+.094+.02
vents=[1.61,4.56]
holes=[(x-.50,x+.50,4.94,6.68) for x in tall]
holes += [(x-.762,x+.762,2.72,3.482) for x in low]
holes += [(x-.775,x+.775,1.98,2.71) for x in vents]
# Sheet 7, type 2. The 3 by 7 ft dimension describes the leaf inside the
# hollow metal frame. Keep its original center and uphill threshold datum.
door_origin,door_z=9.27,1.24
inch=.0254
jamb,gap=2*inch,.003
dl,dr=.475-18*inch,.475+18*inch
db=.023
dh=db+84*inch
jl,jr,jh=dl-gap-jamb,dr+gap+jamb,dh+gap+jamb
holes += [(door_origin+jl,door_origin+jr,door_z-.12,door_z+jh)]
m=Part("AlleyShell")
wall(m,"Mortar",0,D-3.94,-.43,top,holes)
m.box("Stone",D-3.94,D,-.012,.29,-.34,sill)
m.place(side,(0,D,0),-90)
m=Part("RunningBond")
masonry(m,0,D-3.94,0,top,holes,grade=lambda x:1.94*(1-x/D)**1.3)
m.place(side,(0,D,0),-90)
m=Part("ArchedSash")
sash(m,1,1.74,3,6,.104,"Steel",.046,.024,("DarkGlass","Glass","BlueGlass"))
m.box("Stone",-.083,1.083,-.09,.218,-.09,.002)
m.box("Threshold",-.09,1.09,-.094,.15,-.031,.004)
for i,x in enumerate(tall):
    m.place(side,(0,D-x+.5,4.94),-90,f"_{i+1:02}")
m=Part("SegmentalArch")
arch(m,1.26,0,.15,.157)
for i,x in enumerate(tall):
    m.place(side,(0,D-x,6.67),-90,f"_{i+1:02}")
m=Part("SixLight")
sash(m,1.524,.762,3,2,.117,"Steel",.047,.024)
m.box("Stone",-.061,1.585,-.065,.163,-.064,0)
m.box("Brick0",-.06,1.584,-.025,.115,.763,.827)
for i,x in enumerate(low):
    m.place(side,(0,D-x+.762,2.72),-90,f"_{i+1:02}")
m=Part("Grille")
m.box("Black",0,1.55,.118,.14,0,.73)
for j in range(17):
    m.box("Steel",j*.094,j*.094+.033,.047,.115,0,.73)
for z in (0,.34,.68):
    m.box("Zinc",0,1.55,.026,.119,z,z+.047)
m.box("Stone",-.069,1.62,-.042,.24,-.07,0)
for i,x in enumerate(vents):
    m.place(side,(0,D-x+.775,1.98),-90,f"_{i+1:02}")
m=Part("ServiceDoor")
# Sill, jambs, folded face and recessed stop. The black seal shows through
# the 3 mm perimeter reveal around the closed leaf.
m.box("Stone",jl,jr,-.13,.285,-.12,0)
m.box("Zinc",jl,jr,-.085,.19,0,.016)
for x,X in [(jl,dl-gap),(dr+gap,jr)]:
    m.box("Steel",x,X,.063,.19,.016,dh+gap)
    a=x if x==jl else X-.029
    m.box("Zinc",a,a+.029,.048,.063,.016,dh+gap)
m.box("Steel",jl,jr,.063,.19,dh+gap,jh)
m.box("Zinc",jl,jr,.048,.063,jh-.029,jh)
for x,X in [(dl-gap,dl+.013),(dr-.013,dr+gap)]:
    m.box("Black",x,X,.108,.114,.016,dh-.013)
    m.box("Steel",x,X,.114,.164,.016,dh-.013)
m.box("Black",dl-gap,dr+gap,.108,.114,dh-.013,dh+gap)
m.box("Steel",dl-gap,dr+gap,.114,.164,dh-.013,dh+gap)

# A continuous hollow-metal leaf profile around the 7 × 22 inch vision lite.
# The schedule shows the light on the latch side, seven inches below the
# head and seven inches from that edge. The face slopes into a dark seal.
lite=(dr-14*inch,dr-7*inch,dh-29*inch,dh-7*inch)
def rim(pad):
    a,b,c,d=lite
    return (a-pad,b+pad,c-pad,d+pad)

outline=(dl,dr,db,dh)
profile=[(outline,.108,"MetalDoor"),(outline,.063,"MetalDoor"),
         (rim(.036),.063,"MetalDoor"),(rim(.032),.055,"Steel"),
         (rim(.022),.055,"Zinc"),(rim(.008),.075,"MetalDoor"),
         (rim(.008),.080,"Steel"),(lite,.082,"Black"),(lite,.092,"Black"),
         (rim(.008),.095,"Black"),(rim(.022),.108,"Steel")]
# Close the profile around the cutout, with shared edges between the finishes.
start=len(m.verts)
for i,((a,b,c,d),y,mat) in enumerate(profile):
    base=start+4*i
    prev=start+4*((i-1)%len(profile))
    m.verts.extend([(a,y,c),(b,y,c),(b,y,d),(a,y,d)])
    if mat not in m.keys:
        m.keys.append(mat)
    for k in range(4):
        j=(k+1)%4
        m.faces.append((prev+k,prev+j,base+j,base+k))
        m.ids.append(m.keys.index(mat))
a,b,c,d=lite
m.poly("BlueGlass",[(a,.086,c),(b,.086,c),(b,.086,d),(a,.086,d)],[(0,1,2,3)])

# Hinge barrels on the left, keyed cylinder and return lever on the right.
pin=dl-.0015
for z in (db+.242,db+1.105,dh-.182):
    for a,b,finish in [(-.057,-.028,"Steel"),(-.028,.028,"Zinc"),(.028,.057,"Steel")]:
        m.rod(finish,(pin,.048,z+a),(pin,.048,z+b),.0095,12)
    for a,b in [(pin-.025,dl-gap),(dl,pin+.025)]:
        m.box("Steel",a,b,.0575,.063,z-.056,z+.056)
lock=dr-.07
for z in (1.002,1.112):
    m.rod("Steel",(lock,.054,z),(lock,.063,z),.036,20)
m.rod("Zinc",(lock,.046,1.112),(lock,.054,1.112),.016,16)
m.box("Black",lock-.002,lock+.002,.044,.046,1.104,1.12)
m.rod("Zinc",(lock,.001,1.002),(lock,.054,1.002),.014)
m.rod("Zinc",(lock-.144,-.011,1.002),(lock+.014,-.011,1.002),.012)
m.rod("Zinc",(lock-.132,.001,1.002),(lock-.132,.03,1.002),.01)
m.place(side,(0,D-door_origin,door_z),-90)
m=Part("Rainwater")
m.rod("Zinc",(-.104,3.99,7.434),(-.104,D,7.434),.089,16)
m.box("Steel",-.048,.333,3.974,D,top,top+.059)
for y in rain_lines:
    foot=.04*y+.14
    m.rod("Zinc",(-.102,y,foot),(-.102,y,7.46),.067,16)
    m.rod("Zinc",(-.102,y,7.09),(-.102,y,7.39),.094)
    m.rod("Steel",(-.102,y,foot-.3),(-.102,y,foot+.3),.076)
    for z in [foot+.4,foot+1.85,4.82,6.85]:
        m.rod("Steel",(-.102,y,z),(-.102,y,z+.045),.082)
        m.box("Zinc",-.103,.026,y-.046,y+.046,z,z+.04)
m.place(side)

# Stepped massing. Rear width and inner-court roof changes follow 2A seams.
m=Part("RoofAndPartyWall")
m.box("Roof",.245,W,.32,11.69,7.30,7.42)
m.box("Roof",.24,5.64,11.69,D-.1,7.30,7.42)
m.box("Mortar",5.37,5.64,11.69,D-5,4.03,7.53)
m.box("Zinc",5.34,5.68,11.65,D-5,7.53,7.58)
m.box("Mortar",5.64,W,11.45,11.69,5.27,7.47)
m.box("Mortar",W-.24,W,.36,11.69,-.62,7.51)
m.box("Mortar",W-.24,W,11.69,35.46,-.62,5.32)
m.box("Mortar",5.43,W,35.26,35.46,-.63,4.13)
m.box("Roof",5.52,W,11.69,25,5.15,5.32)
m.box("Roof",5.52,W,25,35.46,4.03,4.13)
m.box("Mortar",5.52,W,24.76,25,4.05,5.15)
m.box("Mortar",6.05,6.26,35.46,D,-.6,7.85)
m.box("Roof",5.54,6.21,35.46,D,7.30,7.42)
m.box("Mortar",5.55,6.26,35.46,35.69,4,7.85)
for y in (7,15,21,27,35):
    m.rod("Zinc",(3.74,y,7.4),(3.74,y,7.73),.093)
    m.rod("Steel",(3.74,y,7.73),(3.74,y,7.79),.151)
m.place(shell)
m=Part("SquareElevation")
m.box("Mortar",0,6.26,0,.23,-.52,7.84)
m.box("Mortar",0,3.25,0,.23,7.84,8.137)
m.box("Zinc",0,3.26,-.03,.26,8.137,8.207)
m.box("Zinc",3.25,6.29,-.03,.26,7.84,7.91)
masonry(m,0,6.26,1.25,7.84,[],grade=lambda x:1.47)
masonry(m,0,3.25,7.84,8.137,[])
m.place(back,(6.26,D,0),180)
for label,x,width,z,Z in [('Upper',.89,.92,4.28,6.62),('Loading',4.77,1.98,2.27,5.77)]:
    m=Part('Infill'+label)
    m.box("Infill",0,width,-.024,0,z,Z)
    masonry(m,0,width,z,Z,[],base=-.026)
    m.box("Stone",-.07,width+.07,-.116,.014,z-.12,z)
    m.place(back,(6.26-x+width/2,D,0),180)
    m=Part("Arch"+label)
    arch(m,width+.29,0,.205,.178,19)
    m.place(back,(6.26-x,D+.03,Z-.068),180)
m=Part("CourtGate")
m.box("Mortar",6.25,W,35.48,35.68,1.11,4.33)
m.box("Stone",6.25,W,35.42,35.73,4.33,4.43)
m.box("Steel",9.14,10.35,35.67,35.715,1.23,3.94)
for i in range(13):
    m.box("Zinc",9.18+i*.09,9.225+i*.09,35.71,35.755,1.23,3.91)
m.place(back)
# Review lights and a ground model are deliberately outside the building.
def stage_object(name,data,where):
    o=bpy.data.objects.new(name,data)
    stage.objects.link(o)
    o.location=where
    return o

def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def camera(name,eye,target,lens):
    c=stage_object(name,bpy.data.cameras.new(name),eye)
    c.data.lens=lens
    aim(c,target)
    return c

scene.camera=camera('Caroline',(-11,-24,6.1),(6.1,2.2,4.3),48)
camera('Along the alley',(-7,-6,3.1),(1,10,3.8),32)
camera('Square end',(-8,54,7),(3,39,4.32),47)
camera('Storefront',(6.5,-15,3.65),(6.5,0,4.36),36)
sun=stage_object("Sun",bpy.data.lights.new("Sun","SUN"),(-26,-22,35))
sun.data.energy=3.1
sun.data.angle=.085
aim(sun,(0,0,0))
scene.world=bpy.data.worlds.new('Sky')
sky=scene.world.node_tree.nodes['Background']
sky.inputs['Color'].default_value=(.71,.812,1,1)
sky.inputs['Strength'].default_value=.64
# Presentation surface rises along the alley. Hidden in the modeling viewport.
plane=bpy.data.meshes.new('Study grade')
seq=[(-110,.005),(0,.005),(15,.46),(28,1.05),(36,1.51),(40.6,2.025),(160,2.025)]
plane.from_pydata([(x,y,z) for y,z in seq for x in [-160,160]],[],
                   [(i,i+1,i+3,i+2) for i in range(0,2*len(seq)-2,2)])
plane.materials.append(mats['Threshold'])
stage_object("Display ground",plane,(0,0,0))
scene.render.engine='CYCLES'
scene.cycles.samples=8
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.render.resolution_x,scene.render.resolution_y=1360,850
scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.filepath="//../Saved/phase3/front.png"
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.shading.color_type='MATERIAL'
        space.shading.show_cavity=True
        space.shading.cavity_type='WORLD'
        space.overlay.show_floor=False
        space.overlay.show_extras=False
        space.region_3d.view_location=(5,3,4.3)
        space.region_3d.view_distance=24
        space.region_3d.view_rotation=scene.camera.rotation_euler.to_quaternion()
stage.hide_viewport=True
bpy.context.preferences.filepaths.save_version=0
if publishing:
    shared["publish"](mats, replace="--replace-library" in flags)
else:
    path=ROOT/'Art/Caroline922.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    assert {m.name for m in bpy.data.meshes if m.library} == set(shared["MESHES"])
    assert all(not m.is_missing and m.library and m.library.filepath.startswith("//")
               for m in bpy.data.materials)
    runpy.run_path(str(ROOT/'tools/phase3/export.py'),run_name='__main__')
