"""Fredericksburg Old Town Hall. Run in Blender 5.2, with factory startup."""
import sys, json
from math import sin, cos, pi
from pathlib import Path
from types import SimpleNamespace
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import stone
import ends
import street
ROOT=HERE.parents[1]
OUT=ROOT/'Art/OldTownHall'
OUT.mkdir(parents=True,exist_ok=True)
if '--reuse-maps' not in sys.argv:
    stone.generate(OUT)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
B,A,Q='OTH_Brick','OTH_Ashlar','OTH_Aquia'
F,I='OTH_Flemish','OTH_Iron'
T,S,G,L='OTH_Paint','OTH_Stucco','Glass','BlueGlass'
R,D='OTH_Slate','OTH_Door'
SLATE='OTH_SlateField'
RIDGE,ROOF_RUN=5.5,5.76
PITCH=3.675
DEPTH=11.0
SPRING=1.98
RAD=1.32
RECESS=.43
JAMB_STEP=.332
JAMB_START=-1.812
JAMB_JOINT=.007
CENTERS=[(i-3.5)*PITCH for i in range(8)]
DOORS=(3,6)
SAMPLE=dict(bay=4,door_bays=DOORS,door_z=[17.055,17.055],bay_centers=[round(41.75-x,5) for x in CENTERS])
out=dict(materials={},meshes=[],instances=[],origin=[79.6,41.75,17.0],sample=SAMPLE)
mats={}

def color(k,v):
    m=mats[k]=bpy.data.materials.new(k)
    tree=m.node_tree
    bs=tree.nodes['Principled BSDF']
    m.diffuse_color=(*v[:3],1)
    for attr,val in zip(('Base Color','Roughness','Metallic'),(m.diffuse_color,*v[3:])):
        bs.inputs[attr].default_value=val
    if k not in stone.SIZE:return
    def add(tag,x,y):
        a=tree.nodes.new('ShaderNode'+tag)
        a.location=(x,y)
        return a
    def tex(suffix,y,space):
        a=add('TexImage',-1140,y)
        a.image=bpy.data.images.load(str(OUT/f'T_{k}_{suffix}.png'))
        a.image.colorspace_settings.name=space
        a.image.alpha_mode='CHANNEL_PACKED'
        return a
    rgb=tex('C',320,'sRGB')
    n=tex('N',-30,'Non-Color')
    flip=add('VectorMath',-780,-50)
    flip.operation='MULTIPLY_ADD'
    flip.inputs[1].default_value=(1,-1,1)
    flip.inputs[2].default_value=(0,1,0)
    flip.label='DirectX to OpenGL'
    nm=add('NormalMap',-530,-50)
    for a,b in [(rgb.outputs[0],bs.inputs['Base Color']),(rgb.outputs[1],bs.inputs['Roughness']),
                (n.outputs[0],flip.inputs[0]),(flip.outputs[0],nm.inputs['Color']),(nm.outputs[0],bs.inputs['Normal'])]:
        tree.links.new(a,b)

for k,v in {B:(.205,.055,.038,.9,0),A:(.404,.33,.27,.9,0),Q:(.46,.377,.295,.91,0),
            F:(.205,.055,.038,.9,0),I:(.022,.027,.032,.43,.28),
            T:(.831,.809,.751,.57,0),S:(.735,.67,.539,.9,0),
            R:(.070,.092,.113,.755,.10),SLATE:(.090,.102,.119,.75,0),
            D:(.025,.039,.055,.48,.02)}.items():color(k,v)
with bpy.data.libraries.load(str(ROOT/'Art/Library/Architecture.blend'),link=True) as (src,dst):
    dst.materials=[G,L,'Steel']
for m in dst.materials: mats[m.name]=m
def group(title):
    c=bpy.data.collections.new(title)
    scene.collection.children.link(c)
    return c
shell=group('01   Envelope')
bays=group('02   Market Square')
trim=group('03   Arcade trim and openings')
class Part:
    def __init__(self,name):
        self.name=name
        self.pts,self.faces,self.mat,self.ids=[],[],[],[]
        self.mesh=None
    def poly(self,k,pts,faces):
        if k not in self.mat:self.mat.append(k)
        off=len(self.pts)
        self.pts.extend(pts)
        self.faces.extend(tuple(i+off for i in f) for f in faces)
        self.ids.extend([self.mat.index(k)]*len(faces))
    def box(self,k,x,X,y,Y,z,Z):
        assert x<X and y<Y and z<Z, (self.name,x,X,y,Y,z,Z)
        self.poly(k,[(a,b,c) for c in (z,Z) for a,b in ((x,y),(X,y),(X,Y),(x,Y))],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def prism(self,k,outline,y,Y):
        # Counterclockwise as seen from Market Square.
        n=len(outline)
        self.poly(k,[(x,b,z) for b in (y,Y) for x,z in outline],
                  [tuple(range(n)),tuple(reversed(range(n,2*n)))]+
                  [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)])
    def ring(self,k,r,R,z,y,Y,count,spaced=False):
        if not spaced:
            self.molding(k,z,[(r,Y),(r,y),(R,y),(R,Y)],count)
            return
        for i in range(count):
            a=(i+.014)*pi/count
            b=(i+1-.014)*pi/count
            h=R+.0018*sin(i*5)
            self.prism(k,[(dist*cos(t),z+dist*sin(t)) for t,dist in ((a,r),(a,h),(b,h),(b,r))],
                       y+.003*sin(i*7),Y)
    def molding(self,k,z,profile,count,base=None):
        # Sweep a single stepped profile, with no internal faces at segment
        # boundaries. Optional straight legs continue down to the sill.
        n=len(profile)
        path=[(cos(i*pi/count),sin(i*pi/count),z) for i in range(count+1)]
        if base is not None:
            path=[(1,0,base),*path,(-1,0,base)]
        pts=[(r*c,y,h+r*s) for c,s,h in path for r,y in profile]
        end=len(pts)-n
        faces=[tuple(reversed(range(n))),tuple(range(end,end+n))]
        for a in range(0,end,n):
            for i in range(n):
                l,r=a+i,a+(i+1)%n
                faces.append((l,r,r+n,l+n))
        self.poly(k,pts,faces)
    def place(self,col,x=0,y=0,z=0,tag=''):
        if not self.mesh:
            m=self.mesh=bpy.data.meshes.new('SM_OTH_'+self.name)
            m.from_pydata(self.pts,[],self.faces)
            for k in self.mat:m.materials.append(mats[k])
            m.polygons.foreach_set('material_index',self.ids)
            assert not m.validate(verbose=True)
            m.update()
            uv=m.uv_layers.new(name='UVMap')
            for p in m.polygons:
                key=self.mat[p.material_index]
                w,h=stone.SIZE.get(key,(1,1))
                n=p.normal
                axis=max(range(3),key=lambda j:abs(n[j]))
                if key==SLATE:
                    base=min(m.vertices[i].co[1 if axis==2 else 2] for i in p.vertices)
                    if axis==0:
                        # Follow the bottom edge of each rake and ridge end.
                        pts=[m.vertices[i].co for i in p.vertices]
                        low=min(pts,key=lambda t:(t.y,t.z))
                        high=min(pts,key=lambda t:(-t.y,t.z))
                        slope=(high.z-low.z)/(high.y-low.y)
                for j in p.loop_indices:
                    a,b,c=m.vertices[m.loops[j].vertex_index].co
                    # Reuse a physical course scale through openings and over gables.
                    u,v=((b,c) if axis==0 else (a,c) if axis==1 else (a,b))
                    if key==SLATE:
                        if axis==2 and abs(n.y)>.1:
                            # Both pitches start at a complete eave course.
                            # Unfold each slope, reversing U across the ridge.
                            u=a if n.y*n.z<0 else -a
                            v=(ROOF_RUN-abs(b-RIDGE))/abs(n.z)
                        else:
                            # One long cap course, also used along thin edges.
                            offset=c-low.z-(b-low.y)*slope if axis==0 else v-base
                            v=(.030 if axis==2 else .024)+.72*offset
                    if key==A and axis!=2:
                        # Eight bed joints in the ashlar tile. Match the center of each
                        # mortar line to the narrow gap at each jamb course.
                        h=8*JAMB_STEP
                        v-=SPRING+JAMB_START-.5*JAMB_JOINT
                    if key==B and self.name=='TallSash' and axis==1:
                        u,v=c,a/(1+.32*(c-2.27))
                    uv.uv[j].vector=(u/w,v/h)
        ob=bpy.data.objects.new(self.name+tag,self.mesh)
        col.objects.link(ob)
        ob.location=(x,y,z)
        return ob

# One center block and two equal nominal wings, all ridges parallel to the square.
def massing():
    walls=Part('Envelope')
    roofs=Part('Roofs')
    cornice=Part('Cornice')
    foot=Part('Foundation')
    # Leave room for the real doorway reveals at each end and along Princess Anne.
    foot.box(A,-14.12,14.12,.70,10.65,-1.1,3.71)
    for a,b in [(-14.7,-14.40),(14.40,14.7)]:foot.box(A,a,b,.678,.70,-1.1,3.71)
    foot.box(Q,-14.704,14.704,-.041,.79,3.586,3.722)
    foot.box(Q,-14.693,14.693,-.15,.69,-.46,.055)
    for i,x in enumerate(CENTERS):
        h=11.79 if 2<=i<=5 else 7.715
        z=3.71
        for base in ([4.46,8.54] if 2<=i<=5 else [4.46]):
            walls.box(B,x-PITCH/2,x+PITCH/2,.039,.65,z,base)
            for s in (-1,1):
                a,b=sorted((x+s*.623,x+s*PITCH/2))
                walls.box(B,a,b,.039,.65,base,base+2.27)
            z=base+2.27
        walls.box(B,x-PITCH/2,x+PITCH/2,.039,.65,z,h)
    for l,r,peak in [(-14.70,-7.35,11.61),(-7.35,7.35,15.70),(7.35,14.70,11.61)]:
        center=peak>12
        e=11.79 if center else 7.715
        walls.box(B,max(l,-14.35),r,.65,10.65,3.71,e)
        # Lead the gable caps into ends.py for the sash and louver cutouts.
        walls.poly(B,[(x,y,z) for x in (l,r) for y,z in ((.039,e),(DEPTH,e),(5.5,peak-.105))],
                   ([(3,4,5)] if l<-14 else [(2,1,0)] if r>14 else [])+
                   [(0,1,4,3),(1,2,5,4),(2,0,3,5)])
        for sign in (-1,1):
            y,Y=sorted((RIDGE,RIDGE+sign*ROOF_RUN))
            heights=[peak-abs(t-RIDGE)*(peak-e-.105)/5.46 for t in (y,Y)]
            roofs.poly(SLATE,[(x,t,a-h) for h in (.123,0) for t,a in zip((y,Y),heights) for x in (l-.018,r+.018)],
                       [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)])
        roofs.box(SLATE,l-.023,r+.023,5.403,5.597,peak-.10,peak+.029)
        for ext,z,Z in [(.065,-.379,-.290),(.115,-.29,-.242),(.092,-.242,-.062),(.209,-.062,.027)]:
            cornice.box(T,l,r,-ext,.079,e+z,e+Z)
            cornice.box(T,l,r,DEPTH-.025,DEPTH+ext,e+z,e+Z)
        cornice.box('Steel',l,r,-.30,-.182,e-.017,e+.092)
    chimney=Part('Chimney')
    chimney.box(B,-.303,.303,-.73,.73,-1.07,.978)
    for a,b,d in [(.978,1.060,.035),(1.060,1.179,.075),(1.179,1.25,.035)]:
        chimney.box(B,-.303-d,.303+d,-.73-d,.73+d,a,b)
    chimney.box(R,-.358,.358,-.795,.795,1.25,1.292)
    for i,x in enumerate((-14.38,-7.025,7.025,14.38)):
        chimney.place(shell,x,5.50,11.61 if abs(x)>10 else 15.7,'_'+str(i))
    for obj in [foot,walls,roofs,cornice]:obj.place(shell)

def sash():
    o=Part('TallSash')
    # Splayed header and stepped timber surround around 9 over 9 glazing.
    o.prism(B,[(-.623,2.27),(.623,2.27),(.752,2.545),(-.752,2.545)],.027,.040)
    o.box(G,-.63,.63,.151,.226,-.02,2.28)
    for side in (-1,1):
        l,r=sorted((side*.527,side*.624))
        o.box(T,l,r,.064,.174,0,2.27)
        l,r=sorted((side*.489,side*.527))
        o.box(T,l,r,.101,.171,.058,2.192)
        u=side*.163
        o.box(T,u-.011,u+.011,.125,.153,.084,2.188)
    o.box(T,-.527,.527,.064,.174,2.184,2.27)
    o.box(T,-.527,.527,.066,.174,0,.091)
    o.box(T,-.492,.492,.078,.166,1.106,1.166)
    for i in (1,2,4,5):
        h=.09+i*.349
        o.box(T,-.489,.489,.128,.154,h-.011,h+.011)
    o.box(T,-.65,.65,-.003,.163,-.046,.033)
    for i,x in enumerate(CENTERS):
        for j,b in enumerate((4.46,8.54) if 2<=i<=5 else (4.46,)):
            o.place(bays,x,0,b,f'_{i+1}_{j+1}')

def casing(o,base,h):
    o.molding(T,h,[(.485,.433),(.485,.361),(.53,.361),(.53,.334),
                   (.551,.334),(.551,.354),(.578,.354),(.578,.433)],24,base)

def rays(o,h,length):
    for a in (.25*pi,.50*pi,.75*pi):
        o.prism(T,[(r*cos(a)-w*sin(a),h+r*sin(a)+w*cos(a)) for r,w in
                   ((length,-.011),(.49,-.011),(.49,.011),(length,.011))],.374,.412)

def panel_door():
    # Both leaves are light in the 2022 view. Keep the fanlight color neutral.
    o=Part('PanelDoor')
    h=2.32
    casing(o,.055,h)
    o.prism(L,[(.494*cos(t*pi/24),h+.494*sin(t*pi/24)) for t in range(25)],.407,.44)
    # Solid half-round hub beneath three radiating bars and four panes of glass.
    rays(o,h,.061)
    o.prism(T,[(.077*cos(t*pi/12),h+.077*sin(t*pi/12)) for t in range(13)],.361,.405)
    o.box(T,-.485,.485,.343,.433,2.23,h)
    o.box(T,-.485,.485,.325,.343,2.238,2.259)
    # Inset six recessed panels in the face of one leaf.
    xs=[-.485,-.399,-.046,.046,.399,.485]
    zs=[.055,.222,.789,.986,1.888,1.975,2.145,2.23]
    def frame(x,X,z,Z,y,pad=0):
        return [(x+pad,y,z+pad),(X-pad,y,z+pad),(X-pad,y,Z-pad),(x+pad,y,Z-pad)]
    for i,(x,X) in enumerate(zip(xs,xs[1:])):
        for j,(z,Z) in enumerate(zip(zs,zs[1:])):
            # A narrow bevel catches light along the stile and panel edges.
            profile=[(0,.365)]
            if i%2 and j%2:
                profile.extend([(.009,.373),(.013,.397),(.026,.397),(.043,.388)])
            pts=[pt for pad,y in profile for pt in frame(x,X,z,Z,y,pad)]
            end=len(pts)-4
            faces=[tuple(range(end,end+4))]
            for a in range(0,end,4):
                for b in range(4):
                    l,r=a+b,a+(b+1)%4
                    faces.append((l,r,r+4,l+4))
            o.poly(T,pts,faces)
    o.poly(T,frame(-.485,.485,.055,2.23,.365)+frame(-.485,.485,.055,2.23,.437),
           [(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)])
    o.prism(I,[(.436+.034*cos(a*pi/8),1.097+.034*sin(a*pi/8)) for a in range(16)],.344,.366)
    return o

def arcade():
    # Outer masonry and recessed stucco behind each opening.
    a=Part('Arcade')
    for i,x in enumerate(CENTERS):
        low=x-PITCH/2
        high=x+PITCH/2
        for p,q in [(low,x-RAD),(x+RAD,high)]:
            a.box(A,p,q,0,.678,-.475,3.586)
        arc=[(x+RAD*cos(t*pi/25),SPRING+RAD*sin(t*pi/25)) for t in range(26)]
        for (r,h),(l,g) in zip(arc,arc[1:]):
            a.poly(A,[(l,0,g),(r,0,h),(r,0,3.586),(l,0,3.586)],[(0,1,2,3)])
            a.poly(Q,[(l,0,g),(l,RECESS,g),(r,RECESS,h),(r,0,h)],[(0,1,2,3)])
        a.box(S,x-RAD-.01,x+RAD+.01,RECESS,.72,-.476,3.42)
    a.place(bays)
    def aperture(o,k,r,base,spring,y,Y):
        o.prism(k,[(-r,base),(r,base)]+[(r*cos(t*pi/20),spring+r*sin(t*pi/20)) for t in range(21)],y,Y)
    # The jambs and voussoirs project only slightly ahead of the ashlar.
    o=Part('AquiaArch')
    o.ring(Q,1.297,1.579,0,-.041,.083,25,True)
    for s in (-1,1):
        for j in range(5):
            a,b=sorted((s*1.301,s*(1.58+.053*(j%2))))
            h=JAMB_START+j*JAMB_STEP
            o.box(Q,a,b,-.033+.004*sin(j*7+s),.075,h,h+JAMB_STEP-JAMB_JOINT)
        for start,end,r,w,d in [(-.155,-.12,1.257,1.665,.065),(-.12,-.026,1.225,1.68,.088),
                                (-.026,0,1.244,1.658,.076),(-2.04,-1.814,1.247,1.672,.086)]:
            a,b=sorted((s*r,s*w))
            o.box(Q,a,b,-d,.372,start,end)
    arch=o
    door=panel_door()
    # The long pull is visible only on the third bay. Its curvature is estimated.
    grip=Part('ArcadePull')
    for z,r in ((.802,.021),(.993,.033)):
        grip.prism(I,[(r*cos(a*pi/6),z+1.3*r*sin(a*pi/6)) for a in range(12)],.341,.366)
    ends.pipe(grip,I,[(0,.346,.802),(0,.303,.844),(0,.286,.96),(0,.343,.995)],.015,8)
    grip.place(trim,CENTERS[2]+.436)
    o=Part('RoundHeadSash')
    h=2.327
    aperture(o,L,.531,.744,h,.407,.44)
    casing(o,.744,h)
    o.box(T,-.59,.59,.283,.44,.688,.757)
    o.box(T,-.545,.545,.32,.424,.756,.802)
    # The arcade has two rows above the rail and three below the rail.
    # The main brick elevation uses the separate nine-over-nine sash.
    row=(h-.802)/5
    rail=.802+3*row
    o.box(T,-.485,.485,.333,.416,rail-.03,rail+.03)
    for j in (1,2,4):
        a=.802+row*j
        o.box(T,-.485,.485,.377,.408,a-.012,a+.012)
    for side in (-1,1):
        a=.1617*side
        o.box(T,a-.011,a+.011,.375,.412,.781,h)
        l,r=sorted((side*.1617,side*.485))
        o.box(T,l,r,.374,.415,h-.011,h+.011)
    o.ring(T,.15,.173,h,.374,.416,16)
    rays(o,h,.166)
    for i,x in enumerate(CENTERS,1):
        arch.place(trim,x,0,SPRING,f'_{i}')
        (door if i in DOORS else o).place(trim,x,0,0,f'_{i}')

def export():
    """UV seams are split in the geometry transfer only."""
    for obj in sorted(scene.objects,key=lambda ob:ob.name):
        if obj.type!='MESH': continue
        m=obj.data
        assert tuple(obj.scale)==(1,1,1) and tuple(obj.rotation_euler)==(0,0,0)
        out['instances'].append(dict(name=obj.name,mesh=m.name,
            position=[round(c,6) for c in obj.location],yaw=0))
        if any(a['name']==m.name for a in out['meshes']):continue
        for mat in m.materials:
            prop=mat.node_tree.nodes['Principled BSDF'].inputs
            vals=(*prop['Base Color'].default_value[:3],prop['Roughness'].default_value,prop['Metallic'].default_value)
            out['materials'][mat.name]=[round(c,6) for c in vals]
        rec=dict(name=m.name,materials=[mat.name for mat in m.materials],vertices=[],faces=[],uv0=[],slots=[])
        uv=m.uv_layers.active.uv
        seen={}
        m.calc_loop_triangles()
        for tri in m.loop_triangles:
            face=[]
            assert tri.area>1e-9,(m.name,tri.index)
            for n,j in zip(tri.vertices,tri.loops):
                u,v=uv[j].vector
                key=(n,round(u,8),round(1-v,8))
                if key not in seen:
                    rec['vertices'].append([round(a,6) for a in m.vertices[n].co])
                    rec['uv0'].append(key[1:])
                    seen[key]=len(seen)
                face.append(seen[key])
            rec['faces'].append(face)
            rec['slots'].append(tri.material_index)
        out['meshes'].append(rec)
    (OUT/'OldTownHall.json').write_text(json.dumps(out,allow_nan=False,separators=(',',':')))
    counts={m['name']:len(m['faces']) for m in out['meshes']}
    print('Triangles',sum(counts[i['mesh']] for i in out['instances']),counts)
massing()
sash()
arcade()
api=SimpleNamespace(**globals())
ends.build(api)
street.build(api)
target=OUT/'OldTownHall.blend'
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_location=(0,3,7.5)
        a.spaces.active.region_3d.view_distance=33
        a.spaces.active.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=True)
bpy.ops.wm.open_mainfile(filepath=str(target))
scene=bpy.context.scene
assert all(lib.filepath.startswith('//') for lib in bpy.data.libraries)
assert all(img.filepath.startswith('//') and img.size[0]==1024 for img in bpy.data.images if img.source=='FILE')
export()
