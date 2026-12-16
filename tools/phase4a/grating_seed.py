"""U07. Seed once with Blender 5.2 and -- --seed, then edit Grating.blend.

W13 local study only. Bill Freehling / Fredericksburg Free Press, published
18 Nov 2024, and undated Galvin's listing. Capture dates and rights unknown.
Original geometry and grain. No source pixels or inferred service badges.
"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import grating
from plates_seed import fitted, ROOT, LIB

QA = ROOT/'Saved/phase4a3/grating'
W, D = grating.WIDTH/2, grating.DEPTH/2
CENTER = .10
FRAME = .611
HEIGHT = .404


def finish(path):
    """Separate end stones and curb-facing sill. Scuffed blue-black iron."""
    rng = np.random.default_rng(40307)
    h,w = 1024,2048
    j,i = np.mgrid[:h,:w]
    x,y = ((i+.5)/w-.5)*2.1*W, ((j+.5)/h-.5)*2.1*D

    def noise(step):
        a = rng.standard_normal((h//step+2,w//step+2))
        u,v = i//step,j//step
        s,t = i%step/step,j%step/step
        return ((1-t)*((1-s)*a[v,u]+s*a[v,u+1])+t*((1-s)*a[v+1,u]+s*a[v+1,u+1]))

    def band(z,r):
        return np.exp(-(z/r)**2)

    def mix(a,b,t):
        return a+(b-a)*t.clip(0,1)[...,None]

    cloud, fleck, pit, grain = noise(75),noise(12),noise(3),noise(1)
    edge = np.minimum(W-abs(x),D-abs(y))
    trim = np.minimum(FRAME-abs(x),HEIGHT-abs(y-CENTER))
    stains = .28*cloud+.14*fleck+.075*pit
    grit = 8*fleck+11*pit+12*grain+22*(pit>1.46)-26*(grain<-1.58)
    # The front course has a greyer tone than the two pale cheeks.
    seam = y-CENTER+HEIGHT+.012+.0015*pit
    stone = mix(np.array([179,177,160]),np.array([118,122,111]),
                .34+stains+.49*(seam<0)+.48*band(edge,.036))
    stain = (.36+.45*stains)*band(seam,.05)*band(x+.69,.15)
    stone = mix(stone,np.array([71,84,47]),stain)
    stone += (grit+7*noise(5)-68*band(seam,.0025))[...,None]
    joint = abs(x-.012)-.56+.016*(y+D)+.0008*pit
    stone -= (53*band(joint,.0028)*(seam<0))[...,None]
    stone += (18*band(joint-.004,.0018)*(seam<0))[...,None]
    metal = mix(np.array([50,54,56]),np.array([98,64,39]),stains+.08)
    middle = abs(y-CENTER)
    silver = band(middle,.012)
    metal += (.6*grit+64*silver+17*band(trim-.018,.002))[...,None]
    metal -= (33*band(middle-.018,.002)+19*band(trim-.023,.002))[...,None]
    rgb = mix(stone,metal,.5+trim/.005)
    rgb *= (1-.71*band(trim,.006)-.48*band(edge,.005))[...,None]
    rgba = np.ones((h,w,4),dtype='f')
    rgba[:,:,:3] = rgb.clip(5,255)/255
    image = bpy.data.images.new('Grating',width=w,height=h,alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = str(path)
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)


def materials(path):
    image = bpy.data.images.load(str(path))
    image.filepath = '//'+path.name
    result = []
    for name,rough,metal in [('Stone',.89,0),('Iron',.60,.48),('Recess',1.,0)]:
        mat = bpy.data.materials.new('M_Fred_Grating'+name)
        graph = mat.node_tree
        shader = graph.nodes['Principled BSDF']
        shader.inputs['Roughness'].default_value = rough
        shader.inputs['Metallic'].default_value = metal
        if name=='Recess':
            shader.inputs['Base Color'].default_value = (.0021,.0025,.0032,1)
        else:
            mat['fred_texture'] = path.relative_to(ROOT).as_posix()
            tex = graph.nodes.new('ShaderNodeTexImage')
            tex.location = (-480,210)
            tex.image = image
            graph.links.new(tex.outputs['Color'],shader.inputs['Base Color'])
        result.append(mat)
    return result


def pattern():
    """A continuous relief surface. Recess floors hide the retained brick.

    Each opening has four sloping walls, joined to the bars without a
    second layer. Heights below are relative to the 2.5 mm placement lift.
    """
    xyz,faces,tags = [],[],[]
    ids = {}

    def loop(a,b,c,d,z):
        indices = []
        for x,y in ((a,b),(c,b),(c,d),(a,d)):
            p = (round(x,7),round(y,7),z/1000)
            if p not in ids:
                ids[p] = len(xyz)
                xyz.append(p)
            indices.append(ids[p])
        return indices

    def face(quad,group,slot):
        faces.append(tuple(quad))
        tags.append((group,slot))

    def surround(outer,inner,group,slot):
        for k in range(4):
            face((outer[k-1],outer[k],inner[k],inner[k-1]),group,slot)

    old = loop(-W,-D,W,D,-4.5)
    for a,b,c,d,z,label,slot in [
            (-W+.004,-D+.004,W-.004,D-.004,-.43,'Turn',0),
            (-W+.010,-D+.010,W-.010,D-.010,.14,'Stone',0),
            (-FRAME-.008,CENTER-HEIGHT-.008,FRAME+.008,CENTER+HEIGHT+.008,.14,'Stone',0),
            (-FRAME-.003,CENTER-HEIGHT-.003,FRAME+.003,CENTER+HEIGHT+.003,-1,'Seat',0),
            (-FRAME+.003,CENTER-HEIGHT+.003,FRAME-.003,CENTER+HEIGHT-.003,-1,'Seat',2),
            (-FRAME+.007,CENTER-HEIGHT+.007,FRAME-.007,CENTER+HEIGHT-.007,.86,'Rim',1),
            (-.583,CENTER-.377,.583,CENTER+.377,.86,'Rim',1)]:
        ring = loop(a,b,c,d,z)
        surround(old,ring,label,slot)
        old = ring

    face(loop(-.583,CENTER-.02,.583,CENTER+.02,.86),'Divider',1)
    for y,group in ((CENTER-.377,'Street'),(CENTER+.02,'Window')):
        for i in range(30):
            x = -.583+i*1.166/30
            r = -.583+(i+1)*1.166/30
            for j in range(4):
                b,d = y+j*.357/4,y+(j+1)*.357/4
                cell = loop(x,b,r,d,.86)
                rolled = loop(x+.003,b+.003,r-.003,d-.003,.86)
                base = loop(x+.005,b+.005,r-.005,d-.005,-1.08)
                surround(cell,rolled,group+' bars',1)
                surround(rolled,base,group+' webs',1)
                face(base,group+' shadow',2)
    return xyz,faces,tags


def seed(dest):
    blend,png = dest/'Grating.blend',dest/'T_Fred_Grating.png'
    if blend.exists() or png.exists():
        raise FileExistsError('Preserving the authored grating and grain')
    dest.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = 'U07 | Twin grating under 216 display'
    scene.unit_settings.system = 'METRIC'
    row, = grating.placements()
    xyz,faces,tags = pattern()
    xyz,xy,faces,refs = fitted(grating.plates.Brick(),row,xyz,faces)
    mesh = bpy.data.meshes.new(row['mesh'])
    mesh.from_pydata(xyz,[],faces)
    mesh.update()
    assert not mesh.validate()
    finish(png)
    for m in materials(png):
        mesh.materials.append(m)
    groups = {}
    for poly,ref in zip(mesh.polygons,refs,strict=True):
        label,slot = tags[ref]
        poly.material_index = slot
        groups.setdefault(label,set()).update(poly.vertices)
    uv = mesh.uv_layers.new(name='Grating')
    for loop in mesh.loops:
        x,y = xy[loop.vertex_index]
        uv.uv[loop.index].vector = (.5+x/(2.1*W),.5+y/(2.1*D))
    obj = bpy.data.objects.new(mesh.name,mesh)
    scene.collection.objects.link(obj)
    for label,indices in groups.items():
        obj.vertex_groups.new(name=label).add(sorted(indices),1.,'REPLACE')
    obj['fred_collision'] = 'none'
    obj['observation'] = 'W13'
    obj.asset_mark()
    obj.asset_data.author = 'Fredericksburg'
    obj.asset_data.description = 'U07 | 216 William. X along curb. Graded for the uphill display.'
    for tag in ('U07','Streetscape','Utilities'):
        obj.asset_data.tags.new(tag)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            view = area.spaces.active
            view.region_3d.view_rotation = Vector((.19,.72,-1)).to_track_quat('-Z','Y')
            view.region_3d.view_distance = 1.88
            view.shading.type = 'MATERIAL'
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),relative_remap=False,compress=True)


if __name__=='__main__':
    if '--draft' in sys.argv:
        seed(QA/'draft')
    elif '--seed' in sys.argv:
        seed(LIB)
